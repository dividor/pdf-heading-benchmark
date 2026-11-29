"""Document tables and annotation previews must use the actual frozen labels."""

import hashlib
import re
from collections import Counter

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.reference_documents import (
    annotation_dialog,
    annotation_key,
    annotations_markdown,
    reference_documents,
)


def test_document_roles_counts_and_no_benchmark_training_overlap():
    documents = reference_documents()
    assert Counter(d["dataset"] for d in documents) == {"benchmark": 4, "baseline": 24, "expanded": 28}
    counts = Counter((d["dataset"], d["split"]) for d in documents)
    assert counts["baseline", "train"] == 16
    assert counts["expanded", "train"] == 20
    assert counts["expanded", "validation"] == counts["expanded", "test"] == 4
    benchmark = {d["sha256"] for d in documents if d["dataset"] == "benchmark"}
    assert not benchmark & {d["sha256"] for d in documents if d["dataset"] != "benchmark"}
    for dataset in ("baseline", "expanded"):
        selected = [d for d in documents if d["dataset"] == dataset]
        assert len({d["sha256"] for d in selected}) == len(selected)
    expanded_training = [d for d in documents if d["dataset"] == "expanded" and d["split"] == "train"]
    assert sum(len(d["annotations"]) for d in expanded_training) == 887


def test_every_annotation_is_a_dialog_inside_the_report_with_a_link_that_opens_it():
    report = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    for record in reference_documents():
        key = annotation_key(record)
        panel = report.find("dialog", id=f"annotation-{key}")
        expected = BeautifulSoup(annotation_dialog(record), "html.parser").dialog
        assert panel.get_text() == expected.get_text()
        assert len(panel.select(".outline li")) == len(record["annotations"])
        for annotation in record["annotations"]:
            section = panel.find("section", attrs={"data-page": str(annotation["page"])})
            assert annotation.get("title", annotation.get("text")) in section.get_text()
            assert section.find("a")["href"] == f"{record['url']}#page={annotation['page']}"
        for page in record["review_pages"]:
            section = panel.find("section", attrs={"data-page": str(page)})
            assert "Fully annotated page" in section.get_text()
        opener = report.select_one(f'#panel-documents a[data-technique="annotation-{key}"]')
        assert opener["href"] == f"#annotation-{key}"
    assert len(report.select("dialog.annotation-dialog")) == 56
    assert not (REPO / "outputs/report/annotations").exists()


def test_markdown_report_links_reach_the_annotations_in_one_markdown_file():
    annotations = (REPO / "outputs/report/annotations.md").read_text()
    assert annotations == annotations_markdown()
    links = set(
        re.findall(r"\(annotations\.md#([a-z0-9-]+)\)", (REPO / "outputs/report/league_table.md").read_text())
    )
    assert links == {annotation_key(record) for record in reference_documents()}
    for key in links:
        assert f"\n## {key}\n" in annotations


def test_annotation_dialog_escapes_source_text_and_labels_partial_pages():
    record = dict(
        id=1,
        title="<unsafe>",
        dataset="expanded",
        split="train",
        review_pages=[1],
        url="https://example.org/doc.pdf",
        annotations=[dict(page=2, level=2, text="<script>")],
    )
    soup = BeautifulSoup(annotation_dialog(record), "html.parser")
    assert soup.find("script") is None
    assert soup.h2.get_text() == "<unsafe>"
    assert "No reference headings" in soup.find("section", attrs={"data-page": "1"}).get_text()
    assert "Positive labels only" in soup.find("section", attrs={"data-page": "2"}).get_text()


def test_review_confirmation_preserves_frozen_labels():
    review = read_json(REPO / "configs/annotation-review.json")
    assert review["annotator"] == "ChatGPT GPT-6 Astra"
    assert review["reviewer"] == "Matthew Harris"
    for path, digest in review["annotation_sha256"].items():
        assert hashlib.sha256((REPO / path).read_bytes()).hexdigest() == digest


def test_limitations_follow_documents_and_training_is_described():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    tabs = soup.select('[role="tab"]')
    assert [tab.get_text() for tab in tabs] == [
        "Introduction",
        "Results",
        "The OCR field",
        "Methods",
        "Documents",
        "Limitations",
        "Future",
    ]
    methods = soup.find(id="panel-methods").get_text()
    assert "Which models were trained?" in methods
    assert "887 heading groups" in methods
    assert "36 decision settings" in methods
    limitations = soup.find(id="panel-limitations").get_text()
    assert "training set may still contain errors" in limitations
    assert "Further tuning might improve" in limitations


def test_supporting_results_are_collapsed_below_the_main_table():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    assert soup.find(id="panel-evidence") is None
    results = soup.find(id="panel-results")
    assert results.find("h2", string="Results") is not None
    for title in ("Results by report", "Sequential GPU reruns"):
        summary = results.find("summary", string=title)
        assert summary is not None
        section = summary.parent
        assert section.name == "details" and not section.has_attr("open")
        assert section.find("table") is not None
        assert results.select_one(".league-table") in section.find_all_previous("table")


def test_future_work_has_four_actions_without_guaranteeing_improvement():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    panel = soup.find(id="panel-future")
    assert len(panel.select("ol > li")) == 4
    assert "Four documents" in panel.get_text()
    assert "may improve scores" in panel.get_text()
    assert "not exhaustive" in panel.get_text()


def test_future_work_explicitly_extends_beyond_wfp_evaluations():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    future = soup.find(id="panel-future").get_text()
    assert "focused on World Food Program (WFP) evaluation reports" in future
    assert "research papers, policy documents, manuals and scanned PDFs" in future
