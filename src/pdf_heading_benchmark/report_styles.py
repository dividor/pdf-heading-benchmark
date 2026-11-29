"""Bundle Evidence Lab styling and local fonts with each generated HTML report."""

from pathlib import Path
from shutil import copytree

from pdf_heading_benchmark.io import REPO


def report_styles(output: Path) -> str:
    """Copy licensed font assets beside the report and return its shared CSS."""
    copytree(REPO / "docs/fonts", output / "fonts", dirs_exist_ok=True)
    return (REPO / "docs/report-brand.css").read_text() + (REPO / "docs/report.css").read_text()
