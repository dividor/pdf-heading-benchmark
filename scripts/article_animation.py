"""Draw the article's animated summary card from the saved results.

Every number comes from the committed league table, so the card cannot drift from
the report. It needs no models, credentials or network. Output: a looping GIF and
a still PNG of the finished card. Uses the fonts bundled with the report.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.report import report_rows

FONTS = {
    "Regular": "open-sans-latin-400-normal",
    "Medium": "open-sans-latin-400-normal",
    "Semibold": "open-sans-latin-600-normal",
    "Bold": "open-sans-latin-700-normal",
    "Title": "poppins-latin-600-normal",
}
SIZE, SCALE, FPS, SECONDS = (800, 936), 2, 15, 16
INK, MUTED, FAINT, LINE, TRACK = "#111827", "#6b7280", "#c4c9d2", "#dfe3ea", "#eef0f4"
BLUE, GREEN, RED = "#2563eb", "#16a34a", "#dc2626"
# Type of configuration: (pill text, colour, pill background, one-line description).
TYPES = {
    "parser": ("Parser", "#374151", "#e5e7eb", "Reads the PDF's own text and layout"),
    "trained": ("Trained", "#6b7280", "#eceef1", "Small classifiers on text and layout features"),
    "ocr": ("OCR model", "#0f766e", "#ccfbf1", "Vision model reading page images"),
    "api": ("API", "#7c3aed", "#ede9fe", "Hosted document parsing service"),
    "llm": ("LLM + context", "#ca8a04", "#fdecc8", "Page image plus text, candidates and PDF tags"),
}
# Configurations the author chose not to feature on the card; they stay in the report.
LEFT_OUT = {"evidencelab"}
OUTLINE = [(1, "Executive summary"), (2, "Key findings"), (3, "Finding 1"), (1, "Acronyms")]
EXAMPLES = [
    ("H1 Executive summary", "H1 Executive summary", True),
    ("H2 Key findings", "H1 Key findings", False),
    ("H3 Finding 1", "H3 Finding 1", True),
    ("H1 Acronyms", "missed", False),
]


def kind(family: str) -> str | None:
    """Sort a method family into one of five types; refinement steps are left out."""
    if "API" in family:
        return "api"
    if family.startswith("Learned classifiers"):
        return "trained"
    if "refinement" in family or "post-processing · local" in family:
        return None
    if "document context" in family or "visual memory" in family:
        return "llm"
    if "CPU" in family and "Metal" not in family and "vision" not in family:
        return "parser"
    return "ocr"


def seconds_for_32_pages(row: dict) -> float:
    """Whole-document runs are scaled to 32 pages, as in the results table."""
    return row["measured_seconds"] / row["processed_pages"] * 32


def duration(seconds: float) -> str:
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min"


def short(name: str) -> str:
    for mark in (" / ", " — ", " (", " 4-bit", " basic"):
        name = name.split(mark)[0]
    return name


def selection() -> list[dict]:
    """The best-scoring configuration of each type, lowest score first."""
    families = {key: value["family"] for key, value in read_json(REPO / "configs/techniques.json").items()}
    best: dict[str, dict] = {}
    for row in report_rows("league_table.json"):
        group = None if row["method"] in LEFT_OUT else kind(families[row["method"]])
        if group and (group not in best or row["joint_f05"] > best[group]["joint_f05"]):
            best[group] = {**row, "kind": group}
    rows = sorted(best.values(), key=lambda row: row["joint_f05"])
    # The three highest scores are drawn in green; the others keep their type's colour.
    for place, row in enumerate(reversed(rows)):
        row["bar"] = GREEN if place < 3 else TYPES[row["kind"]][1]
    return rows


def mix(colour: str, amount: float, base: str = "#ffffff") -> tuple[int, ...]:
    """Blend a colour towards the base; amount 1 keeps the colour."""
    a, b = (tuple(int(c[i : i + 2], 16) for i in (1, 3, 5)) for c in (colour, base))
    return tuple(round(y + (x - y) * amount) for x, y in zip(a, b, strict=True))


def ease(now: float, start: float, length: float = 0.8) -> float:
    step = min(1.0, max(0.0, (now - start) / length))
    return step * step * (3 - 2 * step)


class Card:
    """Drawing helpers in card coordinates; the image is drawn larger, then reduced."""

    def __init__(self) -> None:
        self.image = Image.new("RGB", (SIZE[0] * SCALE, SIZE[1] * SCALE), "white")
        self.draw = ImageDraw.Draw(self.image)
        self.fonts: dict[tuple[float, str], ImageFont.FreeTypeFont] = {}

    def font(self, size: float, weight: str) -> ImageFont.FreeTypeFont:
        if (size, weight) not in self.fonts:
            path = REPO / "docs/fonts" / f"{FONTS[weight]}.woff2"
            self.fonts[(size, weight)] = ImageFont.truetype(str(path), round(size * SCALE))
        return self.fonts[(size, weight)]

    def box(self, area, fill=None, outline=None, radius=8, width=1) -> None:
        scaled = [value * SCALE for value in area]
        self.draw.rounded_rectangle(
            scaled, radius * SCALE, fill=fill, outline=outline, width=round(width * SCALE)
        )

    def text(self, at, value, size=11, weight="Regular", fill=INK, anchor="la") -> None:
        point = (at[0] * SCALE, at[1] * SCALE)
        self.draw.text(point, value, font=self.font(size, weight), fill=fill, anchor=anchor)

    def line(self, points, fill, width=1.5) -> None:
        scaled = [(x * SCALE, y * SCALE) for x, y in points]
        self.draw.line(scaled, fill=fill, width=round(width * SCALE), joint="curve")

    def bar(self, area, share, colour, shown=1.0) -> None:
        x0, y0, x1, y1 = area
        self.box(area, fill=TRACK, radius=4)
        if share * shown > 0:
            self.box((x0, y0, x0 + max(4, (x1 - x0) * share * shown), y1), fill=colour, radius=4)

    def mark(self, at, good: bool) -> None:
        x, y = at
        self.box((x - 9, y - 9, x + 9, y + 9), fill=GREEN if good else RED, radius=9)
        ticks = [(x - 4, y), (x - 1, y + 3), (x + 4, y - 3)] if good else [(x - 3, y - 3), (x + 3, y + 3)]
        self.line(ticks, "white", 2)
        if not good:
            self.line([(x - 3, y + 3), (x + 3, y - 3)], "white", 2)


def heading(card: Card, rows: list[dict]) -> None:
    card.box((36, 28, 42, 66), fill=BLUE, radius=3)
    card.text((56, 26), "Extracting Document Structure from PDFs", 27, "Title")
    types = "parsers, OCR models, LLMs and APIs"
    card.text((56, 64), f"{len(rows)} configurations of {types}, tested on WFP reports", 14.5, fill=MUTED)


def page_and_outline(card: Card, now: float) -> None:
    card.text((52, 116), "THE JOB", 10.5, "Semibold", MUTED)
    card.box((52, 138, 158, 268), fill="white", outline=LINE)
    card.box((52, 138, 158, 160), fill="#dbeafe", radius=8)
    card.text((62, 143), "PDF page", 11, "Semibold", BLUE)
    for index, (indent, dark) in enumerate([(0, 1), (0, 0), (0, 0), (8, 1), (8, 0), (8, 0), (0, 1), (0, 0)]):
        y = 172 + index * 11
        width = 52 if dark else 82 - indent
        card.box(
            (62 + indent, y, 62 + indent + width, y + 4), fill="#374151" if dark else "#e5e7eb", radius=2
        )
    card.line([(168, 203), (196, 203)], BLUE)
    card.line([(190, 198), (196, 203), (190, 208)], BLUE)
    card.text((212, 138), "Heading outline", 13, "Semibold")
    for index, (level, title) in enumerate(OUTLINE):
        shown = ease(now, 0.6 + index * 0.4, 0.4)
        x, y = 212 + (level - 1) * 16, 166 + index * 26
        card.box((x, y, x + 24, y + 17), fill=mix("#dbeafe", shown, "#f3f4f6"), radius=4)
        card.text((x + 12, y + 8.5), f"H{level}", 10, "Bold", mix(BLUE, shown, FAINT), "mm")
        card.text((x + 31, y + 8.5), title, 12, "Medium", mix(INK, shown, FAINT), "lm")


def scoring_example(card: Card, now: float) -> None:
    card.text((415, 116), "Scoring one tool's headings", 13, "Semibold")
    card.text((492, 140), "Reference", 10, fill=MUTED, anchor="ma")
    card.text((651, 140), "Tool", 10, fill=MUTED, anchor="ma")
    for index, (reference, tool, good) in enumerate(EXAMPLES):
        shown = ease(now, 2.3 + index * 0.5, 0.4)
        y = 156 + index * 27
        # The reference is the answer key, so it is always green; only the tool's side can be wrong.
        cells = ((415, 570, reference, True), (576, 726, tool, good))
        for x0, x1, value, right in cells:
            colour, tint = (GREEN, "#dcfce7") if right else (RED, "#fee2e2")
            card.box((x0, y, x1, y + 22), fill=mix(tint, shown), outline=mix(colour, shown, LINE), radius=5)
            card.text(((x0 + x1) / 2, y + 11), value, 10.5, "Medium", mix(INK, 0.35 + 0.65 * shown), "mm")
        if shown > 0.5:
            card.mark((746, y + 11), good)
    card.text((415, 268), "Credit needs the right text, page and level", 10.5, "Semibold")


def result_rows(card: Card, rows: list[dict], now: float) -> None:
    card.text((52, 318), "JOINT F0.5 ON 32 PAGES, 77 HEADINGS · BEST OF EACH TYPE", 10.5, "Semibold", MUTED)
    card.text((478, 318), "time for 32 pages", 10, fill=MUTED, anchor="ma")
    for tick in range(5):
        card.text((540 + tick * 41, 318), f"{tick * 25}", 9.5, fill=MUTED, anchor="ma")
    for index, row in enumerate(rows):
        start = 4.6 + index * 1.1
        shown, y = ease(now, start), 350 + index * 62
        label, colour, tint, detail = TYPES[row["kind"]]
        if start <= now < start + 1.1:
            card.box((44, y - 6, 756, y + 44), fill=mix(tint, 0.45), radius=8)
        card.box((52, y + 2, 150, y + 24), fill=tint, radius=11)
        card.text((101, y + 13), label, 10.5, "Semibold", colour, "mm")
        card.text((162, y), short(row["name"]), 13.5, "Semibold")
        card.text((162, y + 20), detail, 10.5, fill=MUTED)
        time = duration(seconds_for_32_pages(row)) if shown > 0 else "—"
        card.text((478, y + 13), time, 12, "Semibold", mix(INK, max(shown, 0.3)), "mm")
        card.bar((540, y + 5, 704, y + 21), row["joint_f05"], row["bar"], shown)
        score = f"{row['joint_f05']:.1%}" if shown > 0.95 else "—"
        card.text((714, y + 13), score, 14, "Bold", INK if shown > 0.95 else FAINT, "lm")
    if now > 4.6 + len(rows) * 1.1:
        y = 350 + (len(rows) - 1) * 62
        card.box((578, y + 27, 666, y + 45), fill=rows[-1]["bar"], radius=9)
        card.text((622, y + 36), "Top score", 10.5, "Bold", "white", "mm")


def found_and_levelled(card: Card, rows: list[dict], now: float) -> None:
    card.text((52, 690), "FINDING HEADINGS VS GETTING THE LEVEL RIGHT", 10.5, "Semibold", MUTED)
    shown = ease(now, 10.8)
    for index, row in enumerate(rows):
        y = 712 + index * 54
        colour = row["bar"]
        card.text((52, y), short(row["name"]), 11.5, "Semibold")
        for line, (label, count, tone) in enumerate(
            (("found", row["matched"], mix(colour, 0.4)), ("right level", row["correct_level"], colour))
        ):
            top = y + 17 + line * 15
            card.text((52, top + 5), label, 10, fill=MUTED, anchor="lm")
            card.bar((116, top, 316, top + 10), count / row["gold"], tone, shown)
            value = f"{count} of {row['gold']}" if shown > 0.95 else "—"
            card.text((324, top + 5), value, 10.5, "Semibold", INK if shown > 0.95 else FAINT, "lm")


def time_panel(card: Card, rows: list[dict], now: float) -> None:
    card.text((424, 690), "TIME FOR 32 PAGES", 10.5, "Semibold", MUTED)
    shown = ease(now, 11.8)
    slowest = max(seconds_for_32_pages(row) for row in rows)
    for index, row in enumerate(reversed(rows)):
        y = 712 + index * 21
        seconds = seconds_for_32_pages(row)
        card.text((424, y + 6), short(row["name"]), 10.5, "Medium", anchor="lm")
        card.bar((574, y, 700, y + 12), seconds / slowest, row["bar"], shown)
        value = duration(seconds) if shown > 0.95 else "—"
        card.text((708, y + 6), value, 10.5, "Semibold", INK if shown > 0.95 else FAINT, "lm")
    card.text((424, 824), "Local runs used one 48 GB Mac; API time includes the network.", 9.5, fill=MUTED)


def takeaway(card: Card, rows: list[dict], now: float) -> None:
    top = rows[-1]
    fast = min((row for row in rows if row["kind"] in ("api", "ocr")), key=seconds_for_32_pages)
    lit = ease(now, 13.0, 0.6)
    card.box(
        (36, 852, 764, 916), fill=mix("#dbeafe", lit, "#f8fafc"), outline=mix(BLUE, lit, LINE), width=1.5
    )
    slow = duration(seconds_for_32_pages(top))
    first = f"The best score was {top['joint_f05']:.1%}, and that run took {slow} for 32 pages."
    second = (
        f"{short(fast['name'])} scored {fast['joint_f05']:.1%} in {duration(seconds_for_32_pages(fast))}. "
        "Finding headings was easier than getting their levels right."
    )
    for index, sentence in enumerate((first, second)):
        card.text((54, 866 + index * 21), sentence, 12.5, "Semibold", mix(INK, 0.3 + 0.7 * lit))


def frame(now: float, rows: list[dict], total: int) -> Image.Image:
    card = Card()
    heading(card, [None] * total)
    card.box((36, 104, 764, 290), fill="#f8fafc", outline=LINE, radius=10)
    page_and_outline(card, now)
    scoring_example(card, now)
    card.box((36, 304, 764, 664), fill="white", outline=LINE, radius=10)
    result_rows(card, rows, now)
    card.box((36, 676, 392, 840), fill="white", outline=LINE, radius=10)
    found_and_levelled(card, [rows[-1], next(row for row in rows if row["kind"] == "ocr")], now)
    card.box((408, 676, 764, 840), fill="white", outline=LINE, radius=10)
    time_panel(card, rows, now)
    takeaway(card, rows, now)
    image = card.image.resize(SIZE, Image.Resampling.LANCZOS)
    fade = ease(now, SECONDS - 0.8, 0.8)
    return Image.blend(image, Image.new("RGB", SIZE, "white"), 0.65 * fade) if fade else image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("blog"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows, total = selection(), len(report_rows("league_table.json"))
    frames = [frame(index / FPS, rows, total) for index in range(FPS * SECONDS)]
    frame(SECONDS - 1.5, rows, total).save(args.output / "summary-animation.png")
    # One shared palette without dithering keeps unchanged areas identical between frames,
    # so the file stays small. It is taken from one frame per second, to include every tint.
    strip = Image.new("RGB", (SIZE[0] * SECONDS, SIZE[1]))
    for second in range(SECONDS):
        strip.paste(frames[second * FPS + FPS // 2], (second * SIZE[0], 0))
    shared = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    palette = [image.quantize(palette=shared, dither=Image.Dither.NONE) for image in frames]
    palette[0].save(
        args.output / "summary-animation.gif",
        save_all=True,
        append_images=palette[1:],
        duration=round(1000 / FPS),
        loop=0,
        optimize=True,
    )
    print(f"Wrote {args.output / 'summary-animation.gif'} and its still PNG")


if __name__ == "__main__":
    main()
