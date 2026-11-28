"""Compact article results generated from the same rows as the interactive report."""

from html import escape

from pdf_heading_benchmark.report import REMOTE, percent, table, time_for_32_pages


def article_cells(row, method):
    completed = row["status"] == "completed"
    return [
        f"[{row['name']}]({row['source_url']})",
        time_for_32_pages(row).replace("<br>", "; ").replace("**", ""),
        percent(row.get("joint_f05")),
        f"{row['correct_level']}/77" if completed else "Not run",
        str(row["false_headings"]) if completed else "—",
        f"${row['usd_per_page'] * 500:.2f}" if "usd_per_page" in row else "Not priced",
        f"[Code]({method.get('code_url', REMOTE + method['code'])})",
    ]


def markdown_results(rows, methods):
    return table(
        [
            "Configuration",
            "Time for 32 pages",
            "Joint F0.5",
            "Correct + level",
            "Extra headings",
            "API USD / 500",
            "Method",
        ],
        [article_cells(r, methods[r["method"]]) for r in rows],
    )


def medium_results(rows, methods):
    """Medium has no native data table; keep every row in a linked, readable list."""
    parts = ["<ol>"]
    for row in rows:
        cells = article_cells(row, methods[row["method"]])
        code = methods[row["method"]].get("code_url", REMOTE + methods[row["method"]]["code"])
        parts.append(
            f'<li><strong><a href="{escape(row["source_url"], quote=True)}">'
            f"{escape(row['name'])}</a></strong>"
            f" — {escape(cells[1])}; F0.5 {cells[2]}; correct + level {cells[3]}; extras {cells[4]}; "
            f'API USD/500 {cells[5]}. <a href="{escape(code, quote=True)}">Method code</a>.</li>'
        )
    return "\n".join([*parts, "</ol>"])
