"""Run one paid API on the 32 audit pages with a page cap and permanent request ledger."""

import argparse
import hashlib
import time
from datetime import UTC, datetime
from pathlib import Path

import pymupdf
from hosted_clients import METHODS, MODELS, RATES, connection, output_pages, submit
from run_hosted_ocr import load_env

from pdf_heading_benchmark.io import REPO, data_root, read_json, write_json


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protocol(provider, data):
    corpus = read_json(REPO / "configs/corpus.json")
    hashes = {r["id"]: digest(data / "corpus" / (r["id"] + ".pdf")) for r in corpus}
    if hashes != {r["id"]: r["sha256"] for r in corpus}:
        raise ValueError("PDF checksums differ from the benchmark")
    sources = [
        "scripts/runners/" + name
        for name in (
            "run_api_benchmark.py",
            "hosted_clients.py",
            "run_hosted_ocr.py",
            "api_setup.py",
        )
    ]
    return {
        "provider": provider,
        "method": METHODS[provider],
        "model": MODELS[provider],
        "pages": read_json(REPO / "configs/audit_pages.json"),
        "input_sha256": hashes,
        "source_sha256": {name: digest(REPO / name) for name in sources},
        "input_scope": "Eight selected pages per report, concatenated in original order; 32 pages total",
        "usd_per_page": RATES[provider],
        "rate_basis": "Published standard rate, not invoice",
    }


def prepare_pdf(original, selected, target):
    with pymupdf.open(original) as source, pymupdf.open() as result:
        for page in selected:
            result.insert_pdf(source, from_page=page - 1, to_page=page - 1)
        result.save(target)


def run_document(provider, data, run, document, selected, address):
    folder = run / document
    folder.mkdir(exist_ok=True)
    record_path = folder / "record.json"
    if record_path.exists():
        record = read_json(record_path)
        if digest(folder / "response.json") != record["response_sha256"]:
            raise ValueError("Saved response changed")
        return record
    pending = folder / "request-started.json"
    if pending.exists():
        raise SystemExit(
            "An earlier submission has no complete record. Inspect it; do not resubmit automatically."
        )
    pdf = folder / "input.pdf"
    prepare_pdf(data / "corpus" / (document + ".pdf"), selected, pdf)
    write_json(
        pending,
        {"started_at": datetime.now(UTC).isoformat(), "pages": len(selected), "input_sha256": digest(pdf)},
    )
    start = time.perf_counter()
    raw = submit(provider, pdf, folder, address)
    elapsed = time.perf_counter() - start
    # Persist timing before decoding so a decoding error never requires another paid request.
    write_json(folder / "request-completed.json", {"seconds": elapsed})
    headings, pages = output_pages(raw, provider, len(selected))
    for item in [*headings, *pages]:
        item["page"] = selected[item["page"] - 1]
    record = {
        "document": document,
        "pages": len(selected),
        "seconds": elapsed,
        "input_sha256": digest(pdf),
        "response_sha256": digest(folder / "response.json"),
        "headings": headings,
        "usage": raw.get("usage_info"),
        "list_price_usd": len(selected) * RATES[provider],
    }
    write_json(folder / "pages.json", pages)
    (folder / "text.md").write_text("\n\n".join(p["text"] for p in pages))
    write_json(record_path, record)
    return record


def run(provider, data, output, max_pages, max_usd, execute):
    expected = protocol(provider, data)
    count = sum(map(len, expected["pages"].values()))
    cost = count * RATES[provider]
    if count > max_pages or cost > max_usd:
        raise SystemExit("Run exceeds the requested page or published-price limit; no requests made.")
    print(
        f"{provider}: {count} pages; published-rate charge ${cost:.3f}; model {MODELS[provider]}", flush=True
    )
    if not execute:
        print("Dry run only. Add --execute to submit paid requests.")
        return
    address = connection(provider)
    if output.exists():
        if read_json(output / "protocol.json") != expected:
            raise ValueError("Run configuration changed; choose a new output directory")
    else:
        output.mkdir(parents=True)
        write_json(output / "protocol.json", expected)
    records = []
    for document, selected in expected["pages"].items():
        record = run_document(provider, data, output, document, selected, address)
        records.append(record)
        print(
            f"Saved {document}: {record['seconds']:.1f} seconds, {len(record['headings'])} headings",
            flush=True,
        )
    write_json(
        output / "timing.json",
        {
            "pages": count,
            "seconds": sum(r["seconds"] for r in records),
            "list_price_usd": cost,
            "invoice_cost_usd": None,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=MODELS)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--data", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-pages", type=int, default=32)
    parser.add_argument("--max-usd", type=float, default=1.0)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    load_env(args.env_file)
    run(args.provider, args.data or data_root(), args.output, args.max_pages, args.max_usd, args.execute)


if __name__ == "__main__":
    main()
