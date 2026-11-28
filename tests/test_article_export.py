"""Article results retain every configuration, metric and code link."""

from bs4 import BeautifulSoup

from pdf_heading_benchmark.article_export import article_cells, markdown_results, medium_results
from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import report_rows


def test_article_formats_include_all_report_rows():
    rows, methods = report_rows("league_table.json"), read_json(REPO / "configs/methods.json")
    markdown = markdown_results(rows, methods)
    soup = BeautifulSoup(medium_results(rows, methods), "html.parser")
    assert len(soup.select("li")) == len(rows)
    for row, element in zip(rows, soup.select("li"), strict=True):
        assert row["name"] in element.get_text()
        assert row["name"] in markdown
        assert len(element.select("a")) == 2
        if row["status"] == "completed":
            assert f"{row['joint_f05']:.1%}" in element.get_text()
        else:
            assert "Not run" in element.get_text()


def test_costs_are_not_invented_for_local_models():
    rows = report_rows("league_table.json")
    methods = read_json(REPO / "configs/methods.json")
    for row in rows:
        cells = article_cells(row, methods[row["method"]])
        assert cells[5] == (f"${row['usd_per_page'] * 500:.2f}" if "usd_per_page" in row else "Not priced")
