"""Article results retain every configuration, metric and code link."""

import pytest
from bs4 import BeautifulSoup

from pdf_heading_benchmark.article_export import (
    TABLE_CAPTION,
    article_cells,
    markdown_results,
    medium_results,
    result_image_cells,
    table_svg,
)
from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import HEADERS, cells, report_rows


def test_article_formats_include_all_report_rows():
    rows, methods = report_rows("league_table.json"), read_json(REPO / "configs/methods.json")
    markdown = markdown_results(rows, methods)
    soup = BeautifulSoup(medium_results(rows, methods), "html.parser")
    assert not soup.select("li")
    assert len(soup.select("tbody tr")) == len(rows)
    for row, element in zip(rows, soup.select("tbody tr"), strict=True):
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
        assert cells[6] == (f"${row['usd_per_page'] * 500:.2f}" if "usd_per_page" in row else "Not priced")


def test_table_images_preserve_scores_and_flag_estimates():
    rows = report_rows("league_table.json")
    for row in rows:
        cells = result_image_cells(row)
        assert cells[2] == f"{row['joint_f05']:.1%}"
        assert cells[3] == f"{row['joint_recall']:.1%}"
        assert ("(est.)" in cells[1]) == ("Estimated" in article_cells(row, {"code": "test.py"})[1])
        svg = BeautifulSoup(table_svg(["Name", "Score"], [[cells[0], cells[2]]], [470, 105]), "html.parser")
        assert cells[2] in svg.get_text()
        assert all(float(text["y"]) < float(svg.svg["height"]) for text in svg.find_all("text"))


def test_table_renderer_rejects_mismatched_columns():
    with pytest.raises(ValueError, match="column widths"):
        table_svg(["Name"], [["Name", "Extra"]], [400])


def test_error_counts_partition_incorrect_predictions():
    rows = report_rows("league_table.json")
    expected = {"structure_precision": 5, "qwen36_visual_memory": 12, "mineru_pro_mlx": 69}
    for row in rows:
        cells = result_image_cells(row)
        assert (
            int(cells[4]) + row["matched"] - row["correct_level"] == row["predicted"] - row["correct_level"]
        )
        assert cells[5] == f"{(row['matched'] - row['correct_level']) / row['gold']:.1%}"
        if row["method"] in expected:
            assert cells[5] == f"{expected[row['method']] / row['gold']:.1%}"


def test_article_table_defines_percentages_and_count():
    rows = report_rows("league_table.json")
    methods = read_json(REPO / "configs/methods.json")
    soup = BeautifulSoup(medium_results(rows, methods), "html.parser")
    assert len(soup.select("table")) == 1
    assert "Extra Headings" in soup.select_one("thead").get_text()
    assert TABLE_CAPTION in soup.get_text()
    for row, element in zip(rows, soup.select("tbody tr"), strict=True):
        values = [cell.get_text() for cell in element.select("td")]
        assert values[3].endswith("%")
        assert values[4].isdigit()
        assert values[5] == f"{(row['matched'] - row['correct_level']) / row['gold']:.1%}"


def test_report_and_article_use_the_same_error_columns():
    methods = read_json(REPO / "configs/methods.json")
    for row in report_rows("league_table.json"):
        report_values = dict(zip(HEADERS, cells(row, methods[row["method"]]), strict=True))
        article_values = article_cells(row, methods[row["method"]])
        assert report_values["Extra Headings"] == article_values[4]
        assert report_values["Incorrect level (%)"] == article_values[5]
