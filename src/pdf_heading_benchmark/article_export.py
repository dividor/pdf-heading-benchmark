"""Compact article results generated from the same rows as the interactive report."""

from html import escape

from markdown_it import MarkdownIt

from pdf_heading_benchmark.report import REMOTE, percent, table, time_for_32_pages

TABLE_CAPTION = (
    "All 35 configurations, scored on 32 pages with 77 reference headings. "
    "F0.5 is the joint title, page and level score. Correct + level is the percentage of "
    "reference headings recovered at the correct level. Incorrect level is the percentage "
    "matched but assigned a wrong or missing level; both percentages use all 77 references. "
    "Extra Headings counts unmatched predictions. Times cover 32 pages; est. means scaled "
    "from a longer run. API prices are published USD per 500 pages; a dash means local costs "
    "were not priced."
)


def article_cells(row, method):
    completed = row["status"] == "completed"
    return [
        f"[{row['name']}]({row['source_url']})",
        time_for_32_pages(row).replace("<br>", "; ").replace("**", ""),
        percent(row.get("joint_f05")),
        percent(row.get("joint_recall")) if completed else "Not run",
        str(row["false_headings"]) if completed else "—",
        percent((row["matched"] - row["correct_level"]) / row["gold"]) if completed else "—",
        f"${row['usd_per_page'] * 500:.2f}" if "usd_per_page" in row else "Not priced",
        f"[Code]({method.get('code_url', REMOTE + method['code'])})",
    ]


def markdown_results(rows, methods):
    return (
        table(
            [
                "Configuration",
                "Time for 32 pages",
                "Joint F0.5",
                "Correct heading + level",
                "Extra Headings",
                "Incorrect level",
                "API USD / 500",
                "Method",
            ],
            [article_cells(r, methods[r["method"]]) for r in rows],
        )
        + f"\n\n*{TABLE_CAPTION}*"
    )


def medium_results(rows, methods):
    """Export a linked HTML table; one table image preserves its layout in Medium."""
    return MarkdownIt().enable("table").render(markdown_results(rows, methods))


def result_image_cells(row):
    """Keep score and timing provenance in the compact image table."""
    timing = time_for_32_pages(row).replace("**", "").split("<br>")
    if len(timing) > 1 and timing[1].startswith("Estimated"):
        timing[0] += " (est.)"
    return [
        row["name"],
        timing[0],
        percent(row.get("joint_f05")),
        percent(row.get("joint_recall")),
        str(row["false_headings"]),
        percent((row["matched"] - row["correct_level"]) / row["gold"]),
        f"${row['usd_per_page'] * 500:.2f}" if "usd_per_page" in row else "—",
    ]


def table_svg(headers, rows, widths):
    """Render a wrapping table from supplied cells, without changing their values."""
    import textwrap

    if len(headers) != len(widths) or any(len(row) != len(headers) for row in rows):
        raise ValueError("Every table row must match the column widths")
    parts = []
    y = 0
    for index, row in enumerate([headers, *rows]):
        lines = [
            textwrap.wrap(str(cell), max(1, (width - 24) // 11))
            for cell, width in zip(row, widths, strict=True)
        ]
        height = max(len(cell) for cell in lines) * 26 + 24
        background = "#4b778d" if index == 0 else ("#f0f5f7" if index % 2 else "white")
        foreground = "white" if index == 0 else "#2c3e50"
        parts.append(f'<rect y="{y}" width="{sum(widths)}" height="{height}" fill="{background}"/>')
        x = 12
        for cell, width in zip(lines, widths, strict=True):
            for line_number, line in enumerate(cell):
                parts.append(
                    f'<text x="{x}" y="{y + 30 + line_number * 26}" font-family="sans-serif" '
                    f'font-size="20" fill="{foreground}">{escape(line)}</text>'
                )
            x += width
        y += height
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{sum(widths)}" height="{y}">'
        + "".join(parts)
        + "</svg>"
    )
