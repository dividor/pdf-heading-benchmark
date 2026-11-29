"""Collate every external reference for the tested configurations into one page.

The links come from the method records in configs/techniques.json, so the page
cannot drift from the method dialogs. No model or network access is needed.
"""

from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import report_rows

OUT = REPO / "outputs/references.md"
OWN = "github.com/dividor/pdf-heading-benchmark"
INTRO = """# References for every tested configuration

Model cards, papers, upstream projects and provider documentation for the {count} \
configurations in the results table, in alphabetical order. Links to this repository's own \
code, settings and saved predictions are in the \
[method records](report/method-records.md).

"""
BENCHMARKS = """## Published benchmarks cited

- [OmniParseBench leaderboard, pinned revision]({field})
- [OmniDocBench](https://github.com/opendatalab/OmniDocBench)
"""


def external(sources: list[dict]) -> list[dict]:
    """Keep outside references; this repository's own files are listed elsewhere."""
    return [source for source in sources if OWN not in source["url"]]


def build() -> str:
    techniques = read_json(REPO / "configs/techniques.json")
    rows = sorted(report_rows("league_table.json"), key=lambda row: row["name"].casefold())
    text = INTRO.format(count=len(rows))
    for row in rows:
        text += f"## {row['name']}\n\n"
        links = external(techniques[row["method"]]["sources"])
        text += "".join(f"- [{link['label']}]({link['url']})\n" for link in links)
        text += (
            "\n" if links else "No external reference; this configuration is defined in this repository.\n\n"
        )
    return text + BENCHMARKS.format(field=read_json(REPO / "configs/field-overview.json")["source"])


def main() -> None:
    OUT.write_text(build())
    print(f"Wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
