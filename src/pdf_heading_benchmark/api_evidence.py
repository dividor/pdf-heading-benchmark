"""Import compact API evidence using the same frozen labels as local parsers."""

import hashlib
from pathlib import Path

from pdf_heading_benchmark.evaluation import evaluate
from pdf_heading_benchmark.field_evidence import retention
from pdf_heading_benchmark.io import REPO, read_json, write_json
from pdf_heading_benchmark.joint_metrics import scored_counts

PROVIDERS = {
    "mistral": ("mistral_ocr3_api", "Mistral OCR 3 (API)", "https://docs.mistral.ai/models/ocr-3-25-12"),
    "azure": (
        "azure_layout_api",
        "Azure Document Intelligence Layout (API)",
        "https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout",
    ),
    "google": (
        "google_layout_api",
        "Google Gemini Layout Parser (API)",
        "https://docs.cloud.google.com/document-ai/docs/layout-parse-chunk",
    ),
}


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def import_run(run: Path, data: Path):
    protocol = read_json(run / "protocol.json")
    audit = read_json(REPO / "configs/audit_pages.json")
    if protocol["pages"] != audit:
        raise ValueError("API run does not use the complete fixed audit pages")
    for name, expected in protocol["source_sha256"].items():
        if file_hash(REPO / name) != expected:
            raise ValueError("Runner source changed after the run")
    predictions, prose, records = {}, {}, []
    for doc in read_json(REPO / "configs/corpus.json"):
        key = doc["id"]
        pdf = data / "corpus" / (key + ".pdf")
        if file_hash(pdf) != doc["sha256"] or protocol["input_sha256"][key] != doc["sha256"]:
            raise ValueError("API corpus checksum differs")
        record = read_json(run / key / "record.json")
        if record["response_sha256"] != file_hash(run / key / "response.json"):
            raise ValueError("Raw API response changed")
        if record["input_sha256"] != file_hash(run / key / "input.pdf"):
            raise ValueError("Submitted API input changed")
        pages = read_json(run / key / "pages.json")
        if [p["page"] for p in pages] != audit[key] or record["pages"] != len(audit[key]):
            raise ValueError("API page mapping differs")
        predictions[key] = record["headings"]
        prose[key] = retention(pdf, pages)
        records.append(record)
    timing = read_json(run / "timing.json")
    if timing["pages"] != 32 or abs(timing["seconds"] - sum(r["seconds"] for r in records)) > 0.001:
        raise ValueError("API timing summary differs")
    return {
        "protocol": {
            **protocol,
            "source_sha256": [
                {"path": name, "sha256": digest} for name, digest in protocol["source_sha256"].items()
            ],
        },
        "predictions": predictions,
        "prose": prose,
        "documents": records,
        "timing": timing,
    }


def score_evidence(evidence):
    provider = evidence["protocol"]["provider"]
    method, name, source = PROVIDERS[provider]
    gold, pages = read_json(REPO / "configs/gold.json"), read_json(REPO / "configs/audit_pages.json")
    details = [
        dict(method=method, document=key, **evaluate(gold[key], heads, pages[key]))
        for key, heads in evidence["predictions"].items()
    ]
    counts = scored_counts(
        {field: sum(d[field] for d in details) for field in ("gold", "predicted", "matched", "correct_level")}
    )
    prose = list(evidence["prose"].values())
    row = dict(
        method=method,
        name=name,
        source_url=source,
        status="completed",
        **counts,
        documents_scored=len(details),
        heading_recall=counts["matched"] / counts["gold"],
        correct_heading_and_level=counts["correct_level"] / counts["gold"],
        false_headings=counts["predicted"] - counts["matched"],
        native_prose_retention=sum(p["retained"] for p in prose) / sum(p["total"] for p in prose),
        measured_seconds=evidence["timing"]["seconds"],
        processed_pages=32,
        deployment="Hosted API",
        usd_per_page=evidence["protocol"]["usd_per_page"],
        cost_basis="Published rate applied to submitted pages; invoice not reconciled",
    )
    return row, details


def publish_evidence(evidence):
    row, details = score_evidence(evidence)
    method = row["method"]
    for filename, additions in (("league_table.json", [row]), ("league_details.json", details)):
        current = [r for r in read_json(REPO / "outputs" / filename) if r["method"] != method]
        write_json(REPO / "outputs" / filename, current + additions)
    predictions = read_json(REPO / "outputs/audit_predictions.json")
    predictions[method] = evidence["predictions"]
    write_json(REPO / "outputs/audit_predictions.json", predictions)
    write_json(REPO / "outputs/api-runs" / (method + ".json"), evidence)
    return row
