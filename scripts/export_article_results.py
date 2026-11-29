"""Write current article result tables without credentials, models or API requests."""

import argparse
from pathlib import Path

import pymupdf

from pdf_heading_benchmark.article_export import (
    markdown_results,
    medium_results,
    result_image_cells,
    table_svg,
)
from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import report_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("blog"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows, methods = report_rows("league_table.json"), read_json(REPO / "configs/methods.json")
    (args.output / "results.md").write_text(markdown_results(rows, methods) + "\n")
    (args.output / "medium-results.html").write_text(medium_results(rows, methods) + "\n")
    headers = [
        "Configuration",
        "32 pages",
        "F0.5",
        "Correct + level",
        "Extra Headings",
        "Incorrect level",
        "API $ / 500",
    ]
    cells = [result_image_cells(row) for row in rows]
    path = args.output / "results.svg"
    path.write_text(table_svg(headers, cells, [430, 165, 95, 125, 115, 125, 125]))
    with pymupdf.open(path) as vector:
        pdf = vector.convert_to_pdf()
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        document[0].get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6)).save(path.with_suffix(".png"))


if __name__ == "__main__":
    main()
