"""Runs made with other code, PDFs or models must not become league rows."""

import runpy

import pytest

from pdf_heading_benchmark.io import REPO, read_json, write_json

REPORT = runpy.run_path(str(REPO / "scripts/qwen_runs_report.py"))
CORPUS = read_json(REPO / "configs/corpus.json")
PAGES = read_json(REPO / "configs/audit_pages.json")
GOLD = read_json(REPO / "configs/gold.json")
PROMPT = "src/pdf_heading_benchmark/llm_prompt.py"


def run_record(document, **changes):
    record = dict(
        read_json(REPO / "configs/models.json")["qwen_ids"],
        seconds=2.5,
        source_sha256={PROMPT: REPORT["digest"](REPO / PROMPT)},
        input_sha256={f"corpus/{document['id']}.pdf": document["sha256"]},
        path="/private/model/location",
    )
    return {**record, **changes}


def write_run(root, method, **changes):
    for document in CORPUS:
        folder = root / "results" / document["id"]
        write_json(folder / f"{method}.run.json", run_record(document, **changes))
        write_json(folder / f"{method}.headings.json", GOLD[document["id"]][:2])


def test_import_keeps_predictions_and_drops_the_local_model_path(tmp_path, monkeypatch):
    write_run(tmp_path, "qwen_ids_union")
    monkeypatch.setitem(REPORT["import_method"].__globals__, "OUT", tmp_path / "out")
    REPORT["import_method"](tmp_path, "qwen_ids_union")
    evidence = read_json(tmp_path / "out/evidence/qwen_ids_union.json")
    assert evidence["timing"]["seconds"] == 2.5 * len(CORPUS)
    assert all("path" not in run for run in evidence["runs"].values())
    row, details = REPORT["score"]("qwen_ids_union", evidence)
    assert (row["gold"], row["predicted"], row["correct_level"]) == (77, 8, 8)
    assert row["measured_seconds"] == 2.5 * len(CORPUS)
    assert len(details) == len(CORPUS)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"source_sha256": {PROMPT: "0" * 64}}, "Source changed"),
        ({"input_sha256": {f"corpus/{CORPUS[0]['id']}.pdf": "0" * 64}}, "PDF differs"),
        ({"revision": "another-revision"}, "Model identity"),
    ],
)
def test_import_rejects_other_code_pdfs_and_models(tmp_path, changes, message):
    write_run(tmp_path, "qwen_ids_union", **changes)
    with pytest.raises(ValueError, match=message):
        REPORT["import_method"](tmp_path, "qwen_ids_union")


def test_visual_memory_import_keeps_page_telemetry_without_raw_text(tmp_path, monkeypatch):
    method = "qwen36_visual_memory"
    pin = read_json(REPO / "configs/models.json")["Qwen3.6-27B-4bit"]
    write_run(tmp_path, method, **pin)
    for document in CORPUS:
        for page in PAGES[document["id"]]:
            write_json(
                tmp_path / "results" / document["id"] / method / f"{page}.json",
                {"page": page, "seconds": 1.0, "error": None, "prompt": "full prompt", "raw": "reply"},
            )
    monkeypatch.setitem(REPORT["import_method"].__globals__, "OUT", tmp_path / "out")
    REPORT["import_method"](tmp_path, method)
    pages = read_json(tmp_path / f"out/evidence/{method}.json")["pages"]
    first = pages[CORPUS[0]["id"]][0]
    assert first["page"] == min(PAGES[CORPUS[0]["id"]])
    assert "prompt" not in first and "raw" not in first
