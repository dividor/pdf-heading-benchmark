"""The published API scores derive from checked inputs and unmodified predictions."""

import pymupdf
import pytest

from pdf_heading_benchmark import api_evidence as evidence
from pdf_heading_benchmark.io import REPO, read_json, write_json


def test_saved_api_scores_recompute():
    for path in (REPO / "outputs/api-runs").glob("*.json"):
        data = read_json(path)
        if "timing" not in data:
            continue
        row, details = evidence.score_evidence(data)
        published = next(
            r for r in read_json(REPO / "outputs/league_table.json") if r["method"] == row["method"]
        )
        for field in ("gold", "predicted", "matched", "correct_level", "joint_f05", "processed_pages"):
            assert row[field] == published[field]
        assert len(details) == 4
        assert row["processed_pages"] == 32


@pytest.fixture
def artifact(tmp_path, monkeypatch):
    repo, run, data = (tmp_path / name for name in ("repo", "run", "data"))
    (data / "corpus").mkdir(parents=True)
    (run / "example").mkdir(parents=True)
    (repo / "configs").mkdir(parents=True)
    (repo / "runner.py").write_text("# recorded runner\n")
    text = " ".join(["This paragraph supplies reference prose for the repeatable test."] * 10)
    pdf = data / "corpus/example.pdf"
    with pymupdf.open() as document:
        for _ in range(32):
            document.new_page().insert_textbox((40, 40, 550, 750), text, fontsize=10)
        document.save(pdf)
    (run / "example/input.pdf").write_bytes(pdf.read_bytes())
    write_json(run / "example/response.json", {"synthetic": True})
    pages = {"example": list(range(1, 33))}
    heads = [{"page": 1, "title": "Summary", "level": 1}]
    write_json(repo / "configs/corpus.json", [{"id": "example", "sha256": evidence.file_hash(pdf)}])
    write_json(repo / "configs/audit_pages.json", pages)
    write_json(repo / "configs/gold.json", {"example": heads})
    write_json(
        run / "protocol.json",
        {
            "provider": "azure",
            "pages": pages,
            "usd_per_page": 0.01,
            "input_sha256": {"example": evidence.file_hash(pdf)},
            "source_sha256": {"runner.py": evidence.file_hash(repo / "runner.py")},
        },
    )
    write_json(
        run / "example/record.json",
        {
            "pages": 32,
            "seconds": 2.0,
            "headings": heads,
            "response_sha256": evidence.file_hash(run / "example/response.json"),
            "input_sha256": evidence.file_hash(pdf),
        },
    )
    write_json(run / "example/pages.json", [{"page": n, "text": text} for n in pages["example"]])
    write_json(run / "timing.json", {"pages": 32, "seconds": 2.0})
    write_json(repo / "outputs/league_table.json", [])
    write_json(repo / "outputs/league_details.json", [])
    write_json(repo / "outputs/audit_predictions.json", {})
    monkeypatch.setattr(evidence, "REPO", repo)
    return repo, run, data


def test_import_and_publish_preserve_heading_levels(artifact):
    repo, run, data = artifact
    record = evidence.import_run(run, data)
    assert record["protocol"]["source_sha256"] == [
        {"path": "runner.py", "sha256": evidence.file_hash(repo / "runner.py")}
    ]
    row = evidence.publish_evidence(record)
    assert row["joint_f05"] == 1
    assert row["native_prose_retention"] == 1
    assert read_json(repo / "outputs/audit_predictions.json")["azure_layout_api"]["example"][0]["level"] == 1


@pytest.mark.parametrize("modified", ["runner.py", "response.json", "input.pdf", "pages.json"])
def test_import_rejects_changed_artifacts(artifact, modified):
    repo, run, data = artifact
    path = repo / modified if modified == "runner.py" else run / "example" / modified
    if modified == "pages.json":
        write_json(path, [])
    else:
        path.write_bytes(b"changed")
    with pytest.raises(ValueError):
        evidence.import_run(run, data)
