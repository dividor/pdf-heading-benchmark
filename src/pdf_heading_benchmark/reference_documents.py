"""Readable reference annotations and document splits from the frozen manifests."""

from html import escape

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO, read_json

DATASETS = {
    "baseline": ("supervised", "outputs/supervised/evidence/annotations.json"),
    "expanded": ("structure-v2", "configs/structure-v2/annotations.json"),
}
ROLES = {"train": "Training", "validation": "Validation", "test": "Test / regression"}
REVIEW_NOTE = (
    "Annotations by ChatGPT GPT-6 Astra. Training and test annotations were checked by the author, "
    "confirmed November 29, 2026. Review does not guarantee error-free labels."
)
SCOPE_NOTE = (
    "These are reference annotations, not model predictions or a complete document outline. "
    "Source links open the original PDF at the numbered page. Page numbers count from the cover."
)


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


def annotation_key(record):
    return f"{record['dataset']}-{record['id']}"


def annotation_link(record):
    """Markdown target; the HTML report turns it into an opener for the matching dialog."""
    return f"annotations.md#{annotation_key(record)}"


def annotation_summary(record):
    return (
        f"{record['dataset'].title()} labels · {ROLES[record['split']]} · "
        f"{len(record['annotations'])} expected headings"
    )


def annotated_pages(record):
    """Each reviewed or labelled page with its headings, in page order."""
    numbers = sorted(set(record["review_pages"]) | {a["page"] for a in record["annotations"]})
    for number in numbers:
        coverage = "Fully annotated page" if number in record["review_pages"] else "Positive labels only"
        yield number, coverage, [a for a in record["annotations"] if a["page"] == number]


def heading_text(item):
    return item.get("title", item.get("text", ""))


def annotation_dialog(record):
    """One document's reference headings, opened inside the report like a method dialog."""
    key = escape(annotation_key(record), quote=True)
    parts = [
        f'<dialog id="annotation-{key}" aria-labelledby="title-annotation-{key}" '
        'class="technique-dialog annotation-dialog"><div class="technique-shell">'
        '<header class="technique-header"><div>'
        f'<p class="technique-family">{escape(annotation_summary(record))}</p>'
        f'<h2 id="title-annotation-{key}" tabindex="-1">{escape(record["title"])}</h2></div>'
        '<button type="button" class="technique-close" aria-label="Close reference annotations">'
        'Close <span aria-hidden="true">&times;</span></button></header>'
        f'<p class="technique-description">{REVIEW_NOTE}</p>'
        f'<p class="technique-description">{SCOPE_NOTE}</p>'
    ]
    for number, coverage, groups in annotated_pages(record):
        parts.append(
            f'<section class="annotation-page" data-page="{number}"><h3>PDF page {number}</h3>'
            f'<p>{coverage} · <a href="{escape(record["url"], quote=True)}#page={number}" '
            'target="_blank" rel="noopener">Open source page</a></p><ul class="outline">'
        )
        for item in groups:
            parts.append(
                f'<li style="margin-left:{(item["level"] - 1) * 16}px">'
                f"<strong>H{item['level']}</strong> {escape(heading_text(item))}</li>"
            )
        parts.append(
            "</ul>" + ("" if groups else "<p>No reference headings on this reviewed page.</p>") + "</section>"
        )
    return "\n".join(parts) + "</div></dialog>"


def embed_annotations(rendered: str) -> str:
    """Point every annotation link at a dialog in the same file and add those dialogs."""
    soup = BeautifulSoup(rendered, "html.parser")
    documents = {annotation_key(record): record for record in reference_documents()}
    opened = set()
    for anchor in soup.select('a[href^="annotations.md#"]'):
        key = str(anchor["href"]).split("#", 1)[1]
        if key not in documents:
            raise ValueError(f"Report links to unknown annotations: {key}")
        anchor["href"] = f"#annotation-{key}"
        anchor["data-technique"] = f"annotation-{key}"
        opened.add(key)
    if opened != set(documents):
        raise ValueError("Every annotated document needs a link that opens its dialog")
    return str(soup) + "\n".join(annotation_dialog(record) for record in documents.values())


def annotations_markdown() -> str:
    """The same annotations for the Markdown report, one section per document."""
    parts = ["# Reference annotations\n", REVIEW_NOTE + "\n", SCOPE_NOTE + "\n"]
    for record in reference_documents():
        parts += [
            f"## {annotation_key(record)}\n",
            f"**{record['title']}**\n",
            annotation_summary(record) + "\n",
        ]
        for number, coverage, groups in annotated_pages(record):
            parts.append(
                f"### PDF page {number}\n\n{coverage} · [Open source page]({record['url']}#page={number})\n"
            )
            for item in groups:
                # A flat list: Markdown would render a deeply indented first item as code.
                parts.append(f"- **H{item['level']}** {escape(heading_text(item), quote=False)}")
            parts.append("" if groups else "No reference headings on this reviewed page.\n")
    return "\n".join(parts).rstrip("\n") + "\n"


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
