"""The three completed API trials retain their measured results and predictions."""

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO, read_json


def test_table_includes_all_three_measured_apis():
    selected = set(read_json(REPO / "configs/report-methods.json"))
    assert len(selected) >= 21
    for filename in ("results.json", "details.json"):
        rows = read_json(REPO / "outputs/report" / filename)
        assert {row["method"] for row in rows} == selected
    predictions = read_json(REPO / "outputs/audit_predictions.json")
    for method in ("mistral_ocr3_api", "azure_layout_api", "google_layout_api"):
        assert len(predictions[method]) == 4
        row = next(r for r in read_json(REPO / "outputs/report/results.json") if r["method"] == method)
        assert row["status"] == "completed"
        assert row["processed_pages"] == 32
        assert row["measured_seconds"] > 0
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    report = str(soup.select_one(".league-table"))
    for included in ("Azure", "Mistral", "google_layout_api", "API USD"):
        assert included in report
    assert "billing blocked" not in report
    assert "mistral_ocr41" not in report
    field = soup.select_one("#panel-field").get_text()
    methods = ("mistral_ocr3_api", "azure_layout_api", "google_layout_api")
    models = ("mistral-ocr-2512", "prebuilt-layout", "pretrained-layout-parser-v3.5-2026-07-09")
    for method, model in zip(methods, models, strict=True):
        assert model in soup.find(id="technique-" + method).get_text()
    assert "LlamaParse" in field
    assert "Cloud services in this experiment" not in field
