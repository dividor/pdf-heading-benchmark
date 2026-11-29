"""Column explanations and accessible information controls for the league table."""

from html import escape

from pdf_heading_benchmark.io import REPO

TIMING_CONTEXT = (
    "Local runs used an Apple M4 Pro Mac mini with 48 GB unified memory. "
    "Treat timings as rough comparisons: other applications shared the CPU, GPU and memory, "
    "so system load can affect processing time. More powerful hosts may run local models faster; "
    "we have not measured that speedup. API timings reflect the remote service and network, "
    "not inference on the Mac."
)

COLUMN_DESCRIPTIONS = {
    "API USD / 500 pages": [
        "Provider's published per-page rate multiplied by 500. "
        "This is a normalized price, not a 500-page run.",
        "The API experiments submit 32 pages each. These amounts are not reconciled invoices and exclude "
        "taxes, account credits and unrelated cloud charges. Local hardware and electricity were not priced.",
    ],
    "Configuration": [
        (
            "The exact parser, model and settings used for this measured run. Variants of the same "
            "model are separate configurations."
        ),
    ],
    "Primary score: joint F0.5": [
        (
            "The primary ranking score rewards a heading only when its title matches on the correct "
            "PDF page and its H level is exactly right. Higher is better."
        ),
        (
            "Let C be correct title-and-level pairs, P all predicted headings and G reference "
            "headings. Joint F0.5 = 1.25C / (P + 0.25G). It emphasizes precision more than recall. "
            "Extra headings and wrong levels reduce the score; missing headings also count against "
            "it. Empty output scores zero."
        ),
        "The table is sorted by this score. There is no separate PASS/FAIL qualification gate.",
    ],
    "Joint precision": [
        "The fraction of all emitted headings with the correct title, PDF page and exact H level: "
        "C / P. A wrong level, an absent level or an extra heading counts against precision.",
        "For MinerU basic, 31 of 68 predictions have the correct heading and level: 45.6%. "
        "Matching 66 genuine titles is insufficient because 35 have the wrong level.",
        "The count beside the percentage is correct heading-level pairs / all predictions. "
        "No predictions gives zero precision by this benchmark's convention.",
    ],
    "Method / code": [
        (
            "A summary of the actual execution path: inputs, model or parser, settings and processing "
            "scope. Select the method link to open its detailed diagram and code/source links."
        ),
        (
            "The same model can produce different results with different inputs or settings. These "
            "results describe the recorded configurations, not every possible use of the underlying "
            "package."
        ),
    ],
    "Status": [
        "Whether the benchmark run completed. A blocked API run has no quality score or measured timing.",
        ("Completed does not mean that the configuration is accurate or supplies every required output."),
    ],
    "Correct level (%)": [
        (
            "The percentage of all 77 reference headings recovered on the correct page with "
            "the exact H level: C / G. This is joint recall, not the primary score."
        ),
        (
            "Missing headings and wrong levels reduce this percentage. Extra predictions do not "
            "reduce it directly, which is why joint F0.5 is used for ranking. An absent level earns "
            "no joint credit."
        ),
    ],
    "Headings recovered": [
        (
            "The count and percentage of all 77 reference titles matched on the correct PDF page, "
            "regardless of level: M / G."
        ),
        (
            "Matching normalizes title text, uses one-to-one assignment and requires at least 90% "
            "title similarity on the same page. It tolerates small text differences; it is not a "
            "character-perfect transcription test."
        ),
    ],
    "Incorrect level (%)": [
        "The percentage of reference headings matched on the correct page but assigned a wrong or "
        "missing level: (M minus C) / G. The denominator is all 77 reference headings, just as for "
        "joint recall, rather than only the headings found.",
        "Extra Headings is a separate count of unmatched predictions. A missed reference heading "
        "is not an incorrect-level prediction. Correct and incorrect level percentages therefore "
        "sum to the percentage of headings recovered, not necessarily 100%. Lower is better.",
    ],
    "Extra Headings": [
        (
            "Predictions on audited pages that do not match a reference heading title on that page: P "
            "minus M. Lower is better."
        ),
        (
            "A genuine heading with the wrong level is not included in this extra-heading count, but "
            "it does count as an error in joint F0.5. Counts cover the 32 audit pages, not every page "
            "parsed."
        ),
    ],
    "Native prose retention": [
        (
            "The fraction of five-word sequences from longer native PDF text blocks retained in "
            "extracted text on the audit pages. Higher means more of this reference prose survived "
            "extraction."
        ),
        (
            "This is a limited proxy, not a measure of reading order, table accuracy, semantic "
            "accuracy or downstream search quality. A dash means unavailable or not evaluated, not "
            "zero."
        ),
    ],
    "Time per page": [
        TIMING_CONTEXT,
        (
            "Entries marked Latest sequential run use the newest completed sequential measurement whose "
            "heading titles, "
            "pages and levels exactly reproduce the original predictions. The comparison below retains "
            "the earlier measurements. Other entries retain their historical timing."
        ),
        (
            "Total processing time divided by the number of pages actually processed. "
            "Durations use hours, minutes and seconds, with decimals for short runs. "
            "This is average throughput, "
            "not individual-page latency. Hierarchy-only runs without a recorded page denominator "
            "show an unavailable average and retain their total time; no denominator is invented."
        ),
        (
            "Qwen and Popo hierarchy times exclude upstream extraction. Exact inclusions "
            "and exclusions are described in each method's details."
        ),
        (
            "API rows measure client-observed cloud requests, including upload, processing and polling. "
            "They do not measure Mac inference. Local hardware and electricity were not priced."
        ),
    ],
    "Time for 32 pages": [
        TIMING_CONTEXT,
        "Measured means the recorded processing time for the 32 audit pages.",
        (
            "Estimated means the recorded average time per page multiplied by 32. These methods "
            "were timed over a different page count, shown alongside their actual measured total. "
            "This is a linear projection, not a separate 32-page run or an exact time for the audit pages. "
            "Page complexity and fixed setup costs can change the result."
        ),
        (
            "Unavailable means no processing time or page denominator was recorded. All times retain "
            "the original measurement scope; see each method for included and excluded stages."
        ),
    ],
}


def info_button(soup, target: str, label: str):
    button = soup.new_tag(
        "button",
        attrs={
            "type": "button",
            "class": "info-button",
            "data-technique": target,
            "aria-haspopup": "dialog",
            "aria-controls": target,
            "aria-label": "About " + label,
            "title": "About " + label,
        },
    )
    icon = soup.new_tag("span", attrs={"aria-hidden": "true"})
    icon.string = "i"
    button.append(icon)
    return button


def column_help(soup, results) -> str:
    panels = []
    for index, header in enumerate(results.find_all("th")):
        label = header.get_text()
        target = f"column-help-{index}"
        header.append(" ")
        header.append(info_button(soup, target, label))
        paragraphs = "".join(f"<p>{escape(p)}</p>" for p in COLUMN_DESCRIPTIONS[label])
        if label == "Primary score: joint F0.5":
            paragraphs += (REPO / "docs/joint-score-example.html").read_text()
        panels.append(
            f'<dialog id="{target}" aria-labelledby="title-{target}" '
            'class="technique-dialog column-dialog"><div class="technique-shell">'
            '<header class="technique-header">'
            f'<h2 id="title-{target}" tabindex="-1">{escape(label)}</h2>'
            '<button type="button" class="technique-close" aria-label="Close column description">'
            'Close <span aria-hidden="true">&times;</span></button></header>'
            f"{paragraphs}</div></dialog>"
        )
    return "".join(panels)
