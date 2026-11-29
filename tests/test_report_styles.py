"""Every standalone report receives the same theme and licensed local fonts."""

from pdf_heading_benchmark.io import REPO
from pdf_heading_benchmark.report_styles import report_styles


def test_report_styles_copies_assets_and_rebuilds_identically(tmp_path):
    output = tmp_path / "new-report"
    css = report_styles(output)
    assert css.startswith((REPO / "docs/report-brand.css").read_text())
    assert css.endswith((REPO / "docs/report.css").read_text())
    expected = {p.name: p.read_bytes() for p in (REPO / "docs/fonts").iterdir()}
    assert {p.name: p.read_bytes() for p in (output / "fonts").iterdir()} == expected
    assert report_styles(output) == css
    assert {p.name: p.read_bytes() for p in (output / "fonts").iterdir()} == expected
