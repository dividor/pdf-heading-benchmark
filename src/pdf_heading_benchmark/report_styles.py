"""Bundle Evidence Lab styling and local fonts with each generated HTML report."""

import re
from base64 import b64encode
from pathlib import Path
from shutil import copytree

from pdf_heading_benchmark.io import REPO

FONT_LICENSE = (
    "/* Open Sans and Poppins are embedded under the SIL Open Font License. License texts: "
    "https://github.com/dividor/pdf-heading-benchmark/tree/main/docs/fonts */\n"
)
FONT_URL = re.compile(r"url\('fonts/([^']+\.woff2)'\)")


def shared_css() -> str:
    return (REPO / "docs/report-brand.css").read_text() + (REPO / "docs/report.css").read_text()


def report_styles(output: Path) -> str:
    """Copy licensed font assets beside the report and return its shared CSS."""
    copytree(REPO / "docs/fonts", output / "fonts", dirs_exist_ok=True)
    return shared_css()


def data_uri(path: Path, media_type: str) -> str:
    return f"data:{media_type};base64," + b64encode(path.read_bytes()).decode("ascii")


def embedded_styles() -> str:
    """The shared CSS with its fonts written into the file, for a single-file report."""

    def embed(match: re.Match) -> str:
        return f"url('{data_uri(REPO / 'docs/fonts' / match[1], 'font/woff2')}')"

    return FONT_LICENSE + FONT_URL.sub(embed, shared_css())
