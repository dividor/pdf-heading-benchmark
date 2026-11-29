"""The collated reference page covers every published configuration."""

import runpy

from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import report_rows

REPORT = runpy.run_path(str(REPO / "scripts/references_report.py"))


def test_every_published_configuration_has_a_section_and_only_outside_links():
    page = REPORT["build"]()
    rows = report_rows("league_table.json")
    assert page.count("\n## ") == len(rows) + 1
    for row in rows:
        assert f"## {row['name']}\n" in page
    body = page.split("## ", 1)[1]
    assert "github.com/dividor/pdf-heading-benchmark" not in body


def test_references_come_from_the_method_records():
    techniques = read_json(REPO / "configs/techniques.json")
    links = REPORT["external"](techniques["chandra2_mlx"]["sources"])
    assert links
    assert all(link["url"] in REPORT["build"]() for link in links)
