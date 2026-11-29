"""Paid benchmark guards, native level decoding and original PDF page mapping."""

import json
from unittest.mock import Mock

import hosted_clients as clients
import pymupdf
import pytest
import run_api_benchmark as runner


@pytest.fixture
def trial(tmp_path, monkeypatch):
    repo, data = tmp_path / "repo", tmp_path / "data"
    (repo / "configs").mkdir(parents=True)
    (repo / "scripts/runners").mkdir(parents=True)
    (data / "corpus").mkdir(parents=True)
    pdf = data / "corpus/example.pdf"
    with pymupdf.open() as document:
        for number in range(1, 4):
            document.new_page().insert_text((50, 50), f"Original page {number}")
        document.save(pdf)
    (repo / "configs/corpus.json").write_text(json.dumps([{"id": "example", "sha256": runner.digest(pdf)}]))
    (repo / "configs/audit_pages.json").write_text(json.dumps({"example": [1, 3]}))
    for name in ("run_api_benchmark.py", "hosted_clients.py", "run_hosted_ocr.py", "api_setup.py"):
        (repo / "scripts/runners" / name).write_text("# recorded source\n")
    monkeypatch.setattr(runner, "REPO", repo)
    monkeypatch.setattr(runner, "connection", Mock(return_value=("https://example.com", {})))
    return data, tmp_path / "run"


def test_dry_run_and_budget_rejection_never_authenticate(trial):
    data, output = trial
    runner.run("mistral", data, output, 2, 1, False)
    runner.connection.assert_not_called()
    assert not output.exists()
    for limit, cost in [(1, 1), (2, 0.001)]:
        with pytest.raises(SystemExit, match="limit"):
            runner.run("mistral", data, output, limit, cost, True)
    runner.connection.assert_not_called()


def test_paid_run_maps_pages_and_resume_makes_no_new_submission(trial, monkeypatch):
    data, output = trial

    def submit(provider, pdf, folder, address):
        with pymupdf.open(pdf) as document:
            assert len(document) == 2
            assert "Original page 3" in document[1].get_text()
        raw = {"pages": [{"index": 0, "markdown": "# Summary"}, {"index": 1, "markdown": "## Findings"}]}
        (folder / "response.json").write_text(json.dumps(raw))
        return raw

    request = Mock(side_effect=submit)
    monkeypatch.setattr(runner, "submit", request)
    runner.run("mistral", data, output, 2, 1, True)
    record = json.loads((output / "example/record.json").read_text())
    assert [h["page"] for h in record["headings"]] == [1, 3]
    assert [h["level"] for h in record["headings"]] == [1, 2]
    runner.run("mistral", data, output, 2, 1, True)
    assert request.call_count == 1
    assert json.loads((output / "timing.json").read_text())["pages"] == 2


def test_uncertain_paid_request_cannot_be_automatically_repeated(trial, monkeypatch):
    data, output = trial
    request = Mock(side_effect=TimeoutError("synthetic transport interruption"))
    monkeypatch.setattr(runner, "submit", request)
    with pytest.raises(TimeoutError):
        runner.run("azure", data, output, 2, 1, True)
    with pytest.raises(SystemExit, match="earlier submission"):
        runner.run("azure", data, output, 2, 1, True)
    assert request.call_count == 1


def test_changed_source_pdf_rejected(trial):
    data, output = trial
    (data / "corpus/example.pdf").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksums"):
        runner.run("mistral", data, output, 2, 1, True)
    runner.connection.assert_not_called()


def test_google_nested_levels_are_not_rebased():
    raw = {
        "document": {
            "documentLayout": {
                "blocks": [
                    {
                        "pageSpan": {"pageStart": 1},
                        "textBlock": {
                            "text": "Chapter",
                            "type": "heading-2",
                            "blocks": [
                                {
                                    "pageSpan": {"pageStart": 2},
                                    "textBlock": {"text": "Finding", "type": "heading-4"},
                                }
                            ],
                        },
                    }
                ]
            }
        }
    }
    headings, pages = clients.output_pages(raw, "google", 2)
    assert headings == [
        {"page": 1, "title": "Chapter", "level": 2},
        {"page": 2, "title": "Finding", "level": 4},
    ]
    assert pages[1]["text"] == "#### Finding"


def test_mistral_missing_page_is_rejected():
    with pytest.raises(ValueError, match="every submitted page"):
        clients.output_pages({"pages": [{"index": 0, "markdown": "# Heading"}]}, "mistral", 2)


@pytest.mark.parametrize("provider", ["mistral", "google"])
def test_explicit_request_configuration(provider, tmp_path, monkeypatch):
    pdf = tmp_path / "input.pdf"
    pdf.write_bytes(b"example")
    response = Mock(ok=True)
    response.json.return_value = {"pages": []}
    request = Mock(return_value=response)
    monkeypatch.setattr(clients.requests, "post", request)
    clients.submit(provider, pdf, tmp_path, ("https://example.com", {}))
    payload = request.call_args.kwargs["json"]
    if provider == "mistral":
        assert payload["model"] == "mistral-ocr-2512"
        assert payload["include_image_base64"] is False
    else:
        assert payload["rawDocument"]["mimeType"] == "application/pdf"
        assert payload["skipHumanReview"] is True
    assert request.call_count == 1


def test_google_rejects_different_version(monkeypatch):
    monkeypatch.setattr(clients, "google_connection", lambda: ("https://example.com", {}))
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION", "different")
    with pytest.raises(ValueError, match="version differs"):
        clients.connection("google")


def test_payment_error_saved_without_retry(tmp_path, monkeypatch):
    pdf = tmp_path / "input.pdf"
    pdf.write_bytes(b"example")
    response = Mock(ok=False, status_code=402, text='{"message":"Payment required"}')
    request = Mock(return_value=response)
    monkeypatch.setattr(clients.requests, "post", request)
    with pytest.raises(SystemExit, match="HTTP 402"):
        clients.submit("mistral", pdf, tmp_path, ("https://example.com", {}))
    assert (tmp_path / "provider-error.txt").read_text() == response.text
    assert not (tmp_path / "response.json").exists()
    assert request.call_count == 1
