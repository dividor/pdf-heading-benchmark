"""API runs remain distinct from local runs and blocked requests have no score."""

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO, read_json


def test_table_includes_measured_apis_and_labels_billing_blocked_run():
    selected = set(read_json(REPO / "configs/report-methods.json"))
    assert len(selected) >= 21
    for filename in ("results.json", "details.json"):
        rows = read_json(REPO / "outputs/report" / filename)
        expected = selected if filename == "results.json" else selected - {"mistral_ocr3_api"}
        assert {row["method"] for row in rows} == expected
    assert "mistral_ocr3_api" not in read_json(REPO / "outputs/audit_predictions.json")
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    report = str(soup.select_one(".league-table"))
    for included in ("Azure", "Mistral", "google_layout_api", "API USD"):
        assert included in report
    assert "billing blocked" in report
    assert "mistral_ocr41" not in report
    field = soup.select_one("#panel-field").get_text()
    for candidate in (
        "mistral-ocr-2512",
        "prebuilt-layout",
        "pretrained-layout-parser-v3.5-2026-07-09",
        "LlamaParse",
    ):
        assert candidate in field
    assert "Cloud services in this experiment" in field
