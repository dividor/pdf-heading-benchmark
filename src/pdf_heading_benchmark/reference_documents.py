"""Readable reference annotations and document splits from the frozen manifests."""

from html import escape
from pathlib import Path

from pdf_heading_benchmark.io import REPO, read_json

DATASETS = {
    "baseline": ("supervised", "outputs/supervised/evidence/annotations.json"),
    "expanded": ("structure-v2", "configs/structure-v2/annotations.json"),
}
ROLES = {"train": "Training", "validation": "Validation", "test": "Test / regression"}


def reference_documents():
    documents = []
    gold = read_json(REPO / "configs/gold.json")
    pages = read_json(REPO / "configs/audit_pages.json")
    for record in read_json(REPO / "configs/corpus.json"):
        documents.append(
            dict(
                record,
                dataset="benchmark",
                split="test",
                review_pages=pages[record["id"]],
                annotations=gold[record["id"]],
            )
        )
    for dataset, (config, source) in DATASETS.items():
        annotations = read_json(REPO / source)
        for record in read_json(REPO / f"configs/{config}/corpus.json"):
            documents.append(
                dict(
                    record,
                    dataset=dataset,
                    annotations=[a for a in annotations if a["report_id"] == record["id"]],
                )
            )
    return documents


def annotation_link(record):
    return f"annotations/{record['dataset']}-{record['id']}.html"


def annotation_page(record):
    parts = [
        '<p><a href="../index.html#panel-documents">Back to Documents</a></p>',
        f"<h1>{escape(record['title'])}</h1>",
        f"<p>{escape(record['dataset'].title())} labels · {ROLES[record['split']]} · "
        f"{len(record['annotations'])} expected headings</p>",
        "<p>Annotations by ChatGPT GPT-6 Astra. Training and test annotations were checked by "
        "Matthew Harris, confirmed November 29, 2026. Review does not guarantee error-free labels.</p>",
        "<p>These are reference annotations, not model predictions or a complete document outline. "
        "Source links open the original PDF at the numbered page. Page numbers count from the cover.</p>",
    ]
    numbers = sorted(set(record["review_pages"]) | {a["page"] for a in record["annotations"]})
    for number in numbers:
        groups = [a for a in record["annotations"] if a["page"] == number]
        coverage = "Fully annotated page" if number in record["review_pages"] else "Positive labels only"
        parts.append(
            f'<section id="page-{number}"><h2>PDF page {number}</h2><p>{coverage} · '
            f'<a href="{escape(record["url"], quote=True)}#page={number}" '
            'target="_blank" rel="noopener">Open source page</a></p><ul class="outline">'
        )
        for item in groups:
            title = item.get("title", item.get("text", ""))
            parts.append(
                f'<li style="margin-left:{(item["level"] - 1) * 16}px">'
                f"<strong>H{item['level']}</strong> {escape(title)}</li>"
            )
        parts.append(
            "</ul>" + ("" if groups else "<p>No reference headings on this reviewed page.</p>") + "</section>"
        )
    css = (REPO / "docs/reference-annotations.css").read_text()
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Reference annotations — {escape(record['title'])}</title><style>{css}</style>"
        "</head><body><main>" + "\n".join(parts) + "</main></body></html>\n"
    )


def write_annotation_pages(output: Path):
    folder = output / "annotations"
    folder.mkdir(parents=True, exist_ok=True)
    for record in reference_documents():
        (output / annotation_link(record)).write_text(annotation_page(record))


def training_document_tables(table):
    documents = [d for d in reference_documents() if d["dataset"] != "benchmark"]
    parts = []
    for split, heading in (
        ("train", "Training documents — fit model weights"),
        ("validation", "Validation documents — select settings"),
        ("test", "Additional test documents — now regression sets"),
    ):
        selected = [d for d in documents if d["split"] == split]
        rows = []
        for identifier in sorted({d["id"] for d in selected}):
            versions = [d for d in selected if d["id"] == identifier]
            record = versions[-1]
            labels = " · ".join(
                f"[{d['dataset'].title()}: {len(d['annotations'])} headings]({annotation_link(d)})"
                for d in versions
            )
            rows.append([identifier, f"[{record['title']}]({record['url']})", record["language"], labels])
        parts.append(
            f"### {heading}\n\n"
            + table(
                ["ID", "Report / official PDF", "Language", "Expected headings and annotated pages"], rows
            )
        )
    return "\n\n".join(parts)
