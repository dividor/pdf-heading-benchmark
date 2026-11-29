"""Import completed `pdf-headings run` outputs for four Qwen rows into the league.

Use --data EXTERNAL_ROOT once to import qwen36_visual_memory and the three qwen_ids
rows from a data directory where each was run. Without it, rebuild the league rows
offline from the compact committed evidence. Failures are recorded, never repaired.
"""

import argparse
import hashlib
from pathlib import Path

from pdf_heading_benchmark.evaluation import evaluate
from pdf_heading_benchmark.io import REPO, read_json, write_json
from pdf_heading_benchmark.joint_metrics import scored_counts

OUT = REPO / "outputs/qwen-runs"
COST_NOTE = "API fees only; hardware/electricity/licensing excluded"
METHODS = {
    "qwen36_visual_memory": dict(
        name="Qwen3.6-27B / MLX 4-bit / sampled visual memory",
        source_url="https://huggingface.co/Qwen/Qwen3.6-27B",
        model="Qwen3.6-27B-4bit",
        processed_pages=32,
    ),
    "qwen_ids_union": dict(
        name="Qwen3.5-4B / union candidates",
        source_url="https://huggingface.co/Qwen/Qwen3.5-4B",
        model="qwen_ids",
        processed_pages=None,
    ),
    "qwen_ids_pymupdf4llm": dict(
        name="Qwen3.5-4B / PyMuPDF candidates",
        source_url="https://huggingface.co/Qwen/Qwen3.5-4B",
        model="qwen_ids",
        processed_pages=None,
    ),
    "qwen_ids_mineru_basic": dict(
        name="Qwen3.5-4B / MinerU candidates",
        source_url="https://huggingface.co/Qwen/Qwen3.5-4B",
        model="qwen_ids",
        processed_pages=None,
    ),
}
PAGE_FIELDS = (
    "page",
    "seconds",
    "tokens",
    "timeout",
    "hit_token_limit",
    "error",
    "peak_mlx_memory_gb",
    "memory_pages",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_run(method: str, document: dict, run: dict) -> None:
    """Reject a run made with other code, another PDF or another model revision."""
    for name, expected in run["source_sha256"].items():
        if digest(REPO / name) != expected:
            raise ValueError(f"Source changed after the run: {name}")
    if run["input_sha256"][f"corpus/{document['id']}.pdf"] != document["sha256"]:
        raise ValueError(f"PDF differs from frozen corpus: {document['id']}")
    pin = read_json(REPO / "configs/models.json")[METHODS[method]["model"]]
    if any(run.get(field) != value for field, value in pin.items()):
        raise ValueError(f"Model identity differs from the pinned configuration: {method}")


def page_telemetry(folder: Path, pages: list[int]) -> list[dict]:
    records = [read_json(folder / f"{page}.json") for page in sorted(pages)]
    return [{field: record.get(field) for field in PAGE_FIELDS} for record in records]


def import_method(root: Path, method: str) -> None:
    pages = read_json(REPO / "configs/audit_pages.json")
    predictions, runs, telemetry = {}, {}, {}
    for document in read_json(REPO / "configs/corpus.json"):
        key = document["id"]
        folder = root / "results" / key
        run = read_json(folder / f"{method}.run.json")
        check_run(method, document, run)
        predictions[key] = read_json(folder / f"{method}.headings.json")
        # The local model path names a user directory; it is not evidence.
        runs[key] = {field: value for field, value in run.items() if field != "path"}
        if method == "qwen36_visual_memory":
            telemetry[key] = page_telemetry(folder / method, pages[key])
    write_json(
        OUT / "evidence" / f"{method}.json",
        dict(
            runs=runs,
            predictions=predictions,
            pages=telemetry,
            timing=dict(seconds=sum(run["seconds"] for run in runs.values())),
        ),
    )


def score(method: str, evidence: dict) -> tuple[dict, list[dict]]:
    gold, pages = read_json(REPO / "configs/gold.json"), read_json(REPO / "configs/audit_pages.json")
    details = [
        dict(document=key, method=method, **evaluate(gold[key], heads, pages[key]))
        for key, heads in evidence["predictions"].items()
    ]
    counts = scored_counts(
        {field: sum(d[field] for d in details) for field in ("gold", "predicted", "matched", "correct_level")}
    )
    row = dict(
        method=method,
        name=METHODS[method]["name"],
        source_url=METHODS[method]["source_url"],
        status="completed",
        documents_scored=len(details),
        **counts,
        heading_recall=counts["matched"] / counts["gold"],
        correct_heading_and_level=counts["correct_level"] / counts["gold"],
        false_headings=counts["predicted"] - counts["matched"],
        native_prose_retention=None,
        api_usd_per_1000_pages=0,
        api_usd_for_523_pages=0.0,
        api_cost_note=COST_NOTE,
        measured_seconds=evidence["timing"]["seconds"],
        processed_pages=METHODS[method]["processed_pages"],
    )
    return row, details


def publish() -> list[dict]:
    imported = [m for m in METHODS if (OUT / "evidence" / f"{m}.json").exists()]
    rows = [r for r in read_json(REPO / "outputs/league_table.json") if r["method"] not in imported]
    details = [r for r in read_json(REPO / "outputs/league_details.json") if r["method"] not in imported]
    predictions = read_json(REPO / "outputs/audit_predictions.json")
    added = []
    for method in imported:
        evidence = read_json(OUT / "evidence" / f"{method}.json")
        row, scores = score(method, evidence)
        rows.append(row)
        added.append(row)
        details.extend(scores)
        predictions[method] = evidence["predictions"]
    rows.sort(key=lambda r: r["correct_heading_and_level"] or -1, reverse=True)
    write_json(REPO / "outputs/league_table.json", rows)
    write_json(REPO / "outputs/league_details.json", details)
    write_json(REPO / "outputs/audit_predictions.json", predictions)
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="External data directory holding completed runs")
    parser.add_argument("methods", nargs="*", help="Rows to import; default all four")
    args = parser.parse_args()
    if unknown := [m for m in args.methods if m not in METHODS]:
        parser.error(f"Unknown rows: {unknown}; choose from {list(METHODS)}")
    if args.methods and not args.data:
        parser.error("Naming rows to import requires --data")
    if args.data:
        for method in args.methods or METHODS:
            import_method(args.data.expanduser().resolve(), method)
    for row in publish():
        print(f"{row['method']}: {row['correct_level']}/{row['gold']} correct, F0.5 {row['joint_f05']:.1%}")


if __name__ == "__main__":
    main()
