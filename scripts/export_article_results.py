"""Write current article result tables without credentials, models or API requests."""

import argparse
from pathlib import Path

from pdf_heading_benchmark.article_export import markdown_results, medium_results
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


if __name__ == "__main__":
    main()
