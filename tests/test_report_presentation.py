"""Concise report wording and correct placement of supporting notes."""

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO


def test_results_notes_follow_table_and_field_controls_are_concise():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    results = soup.find(id="panel-results")
    assert results.find("h2", string="Results") is not None
    assert "Full configuration results" not in results.get_text()
    assert "Select a row" not in results.get_text()
    table_wrapper = results.select_one(".report-table-scroll")
    note = table_wrapper.find_next_sibling("p")
    assert note.get_text().startswith("API inputs contain eight selected pages per report")
    assert note.get_text() == (REPO / "docs/report-table-notes.md").read_text().strip()
    markdown = (REPO / "outputs/report/league_table.md").read_text()
    assert markdown.index("| Configuration") < markdown.index(note.get_text())
    field = soup.find(id="panel-field")
    assert "Cloud services in this experiment" not in field.get_text()
    assert field.find(id="field-open-model").get_text() == "Model details"


def test_protocol_distinguishes_pipeline_inputs_and_omits_button_instructions():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    panel = soup.find(id="panel-methods")
    text = panel.get_text()
    assert "What is shared across the runs?" not in text
    assert "A row" not in text
    assert "Use the information button" not in soup.get_text()
    assert "Reference labels are not supplied at inference" in text
    assert "Matthew Harris checked all test annotations" in text
    heading = panel.find("h3", string="Inputs and processing by technique")
    table = heading.find_next("table")
    assert len(table.select("tbody tr")) == 6
    assert "EvidenceLab" in table.get_text()
    assert "Heading refinement" in table.get_text()
    assert "Vision models with document context" in table.get_text()


def test_headings_recovered_is_visible_without_a_diagnostic_toggle():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    assert soup.find(id="show-diagnostics") is None
    assert "show-diagnostics" not in soup.get_text()
    headers = soup.select(".league-table th")
    assert headers[7].get_text().startswith("Headings recovered")
    css = (REPO / "docs/report-tabs.css").read_text()
    assert ":nth-child(8)" not in css
    assert "show-diagnostics" not in (REPO / "docs/report-tabs.js").read_text()
