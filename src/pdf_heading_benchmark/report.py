"""Deterministic HTML and Markdown reports from the frozen run summaries."""

from markdown_it import MarkdownIt

from pdf_heading_benchmark.field_explorer import enhance_field
from pdf_heading_benchmark.io import REPO, read_json, write_json
from pdf_heading_benchmark.joint_metrics import scored_counts
from pdf_heading_benchmark.reference_documents import (
    annotations_markdown,
    embed_annotations,
    training_document_tables,
)
from pdf_heading_benchmark.report_layout import tabbed_report
from pdf_heading_benchmark.report_styles import data_uri, embedded_styles
from pdf_heading_benchmark.techniques import enhance_html, markdown_appendix, method_records
from pdf_heading_benchmark.timing_format import readable_time
from pdf_heading_benchmark.timing_updates import latest_timings

REMOTE = "https://github.com/dividor/pdf-heading-benchmark/blob/main/"
DISPLAY_NAMES = {
    "structure_recall": "Trained Extra Trees — coverage trial",
    "structure_learned_groups": "Trained Extra Trees — learned grouping",
    "structure_expanded_line": "Trained Extra Trees — more annotations",
    "supervised_extra_trees": "Trained Extra Trees — original line classifier",
    "structure_context_relations": "Trained Extra Trees — grouped context (previous selection)",
    "structure_precision": "Trained Extra Trees — confidence-filtered (F0.5-selected)",
}
HEADERS = [
    "Configuration",
    "Time for 32 pages",
    "Primary score: joint F0.5",
    "Joint precision",
    "Correct level (%)",
    "Method / code",
    "Status",
    "Headings recovered",
    "Extra Headings",
    "Incorrect level (%)",
    "Native prose retention",
    "Time per page",
    "API USD / 500 pages",
]


def percent(value):
    return "—" if value is None else f"{value:.1%}"


def duration(row):
    seconds, pages = row["measured_seconds"], row["processed_pages"]
    if seconds is None:
        return "—"
    if not pages:
        return f"Page average unavailable<br>{readable_time(seconds)} for the hierarchy stage"
    source = ""
    if row.get("timing_source"):
        source = (
            "<br>Latest sequential run"
            if row["timing_source"] == "sequential rerun"
            else "<br>Original run; see timing comparison"
        )
    return f"**{readable_time(seconds / pages)}**{source}"


def time_for_32_pages(row):
    seconds, pages = row["measured_seconds"], row["processed_pages"]
    if seconds is None or not pages:
        return "Unavailable"
    if pages == 32:
        return f"**{readable_time(seconds)}**<br>Measured"
    return (
        f"**{readable_time(seconds / pages * 32)}**<br>Estimated from "
        f"{readable_time(seconds)} measured over {pages} pages"
    )


def cells(row, method):
    completed = row["status"] == "completed"
    precision = percent(row.get("joint_precision"))
    recall = percent(row.get("joint_recall"))
    recovered = percent(row["heading_recall"])
    if completed:
        precision += f" ({row['correct_level']}/{row['predicted']})"
        recovered += f" ({row['matched']}/{row['gold']})"
    configuration = f"[{row['name']}]({row['source_url']})"
    if row["method"] == "structure_context_relations":
        configuration = f'<span id="our-original-model"></span>[{row["name"]}]({row["source_url"]})'
    if row["method"] == "structure_precision":
        configuration = f'<span id="our-trained-model"></span>[**{row["name"]}**]({row["source_url"]})'
    return [
        configuration,
        time_for_32_pages(row),
        f"**{percent(row.get('joint_f05'))}**",
        precision,
        recall,
        f"[{method['description']}]({method.get('code_url', REMOTE + method['code'])})",
        row["status"],
        recovered,
        str(row["false_headings"]) if completed else "—",
        percent((row["matched"] - row["correct_level"]) / row["gold"]) if completed else "—",
        percent(row["native_prose_retention"]),
        duration(row),
        f"${row['usd_per_page'] * 500:.2f}<br>Published rate"
        if "usd_per_page" in row
        else "Local; not priced",
    ]


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines += ["| " + " | ".join(str(x).replace("|", "\\|") for x in row) + " |" for row in rows]
    return "\n".join(lines)


def corpus_table():
    corpus = read_json(REPO / "configs/corpus.json")
    audit = read_json(REPO / "configs/audit_pages.json")
    gold = read_json(REPO / "configs/gold.json")
    documents = [
        [
            f"[{r['title']}]({r['url']})",
            {"en": "English", "es": "Spanish"}[r["language"]],
            r["pages"],
            ", ".join(str(page) for page in audit[r["id"]]),
            len(gold[r["id"]]),
            f"[View annotations](annotations.md#benchmark-{r['id']})",
        ]
        for r in corpus
    ]
    return table(
        [
            "WFP report / official PDF",
            "Language",
            "PDF pages",
            "Audited PDF pages",
            "Reference headings",
            "Expected headings",
        ],
        documents,
    )


def report_rows(filename):
    selected = set(read_json(REPO / "configs/report-methods.json"))
    rows = [
        {key: value for key, value in row.items() if not key.startswith("api_")}
        for row in read_json(REPO / "outputs" / filename)
        if row["method"] in selected
    ]
    for row in rows:
        if row["method"] in DISPLAY_NAMES and "name" in row:
            row["name"] = DISPLAY_NAMES[row["method"]]
    if filename == "league_table.json":
        rows = [scored_counts(row) if row["status"] == "completed" else row for row in rows]
        rows = latest_timings(rows)
        rows.sort(key=lambda row: row.get("joint_f05", -1), reverse=True)
    return rows


def results_table():
    rows = report_rows("league_table.json")
    methods = read_json(REPO / "configs/methods.json")
    return table(HEADERS, [cells(row, methods[row["method"]]) for row in rows])


def build_report():
    methods = read_json(REPO / "configs/methods.json")
    intro = (REPO / "docs/report-introduction.md").read_text()
    notes = (REPO / "docs/report-notes.md").read_text()
    protocol = (REPO / "docs/report-protocol.md").read_text()
    details = report_rows("league_details.json")
    per_report = [
        [
            methods[r["method"]]["code"].split("/")[-1] + " / " + r["method"],
            r["document"],
            f"{r['matched']}/{r['gold']}",
            percent(r["correct_level"] / r["gold"]),
            percent((r["matched"] - r["correct_level"]) / r["gold"]),
            r["predicted"] - r["matched"],
            percent(r["matched"] / r["predicted"] if r["predicted"] else 0),
        ]
        for r in details
    ]
    markdown = intro + "\n" + results_table()
    markdown += "\n\n" + (REPO / "docs/report-table-notes.md").read_text()
    markdown += "\n\n" + (REPO / "docs/published-comparison.md").read_text()
    markdown += "\n\n" + (REPO / "docs/report-documents.md").read_text() + "\n" + corpus_table()
    markdown += "\n\n" + training_document_tables(table)
    markdown += "\n\n" + protocol
    markdown += "\n\n" + (REPO / "docs/report-training.md").read_text()
    markdown += "\n\n" + (REPO / "docs/report-limitations.md").read_text()
    markdown += "\n\n" + (REPO / "docs/report-future-work.md").read_text()
    markdown += "\n\n" + (REPO / "docs/level-audit.md").read_text()
    metric = (REPO / "docs/joint-metric.md").read_text()
    markdown += "\n\n" + metric + "\n\n" + notes
    repeat = REPO / "outputs/sequential-repeat/summary.md"
    if repeat.exists():
        markdown += "\n\n" + repeat.read_text()
    markdown += "\n\n## Results by report\n\n" + table(
        [
            "Runner / configuration",
            "Report",
            "Recovered",
            "Correct level (%)",
            "Incorrect level (%)",
            "Extra Headings",
            "Heading-only precision (diagnostic)",
        ],
        per_report,
    )
    markdown += "\n"
    output = REPO / "outputs/report"
    output.mkdir(exist_ok=True)
    (output / "annotations.md").write_text(annotations_markdown())
    write_json(output / "results.json", report_rows("league_table.json"))
    summary_keys = ("method", "document", "gold", "matched", "correct_level", "predicted")
    write_json(output / "details.json", [{key: row[key] for key in summary_keys} for row in details])
    rows = report_rows("league_table.json")
    (output / "league_table.md").write_text(markdown + markdown_appendix(rows, methods))
    (output / "method-records.md").write_text(method_records(rows, methods))
    rendered = MarkdownIt("commonmark").enable("table").render(markdown)
    # The field chart image is a placeholder that the interactive chart replaces.
    rendered = rendered.replace("../../docs/images/ocr-text-layout.png", "ocr-text-layout.png")
    for diagram in ("heading-relevance.png", "heading-classification.png"):
        rendered = rendered.replace(
            f"../../docs/images/{diagram}", data_uri(REPO / "docs/images" / diagram, "image/png")
        )
    rendered = rendered.replace(
        "<h2>Published comparison</h2>", '<h2 id="published-comparison">Published comparison</h2>'
    )
    rendered = enhance_html(embed_annotations(tabbed_report(rendered)), rows, methods)
    rendered = enhance_field(rendered, read_json(REPO / "configs/field-overview.json"))
    css = embedded_styles()
    css += (REPO / "docs/report-tabs.css").read_text()
    css += (REPO / "docs/reference-annotations.css").read_text()
    html = (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Parsing PDF Document Structure</title><style>" + css + "</style></head>"
        "<body><main>" + rendered + "</main></body></html>\n"
    )
    (output / "index.html").write_text(html)
