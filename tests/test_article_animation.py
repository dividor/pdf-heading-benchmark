"""The animated summary card takes its numbers from the saved results."""

import runpy

from pdf_heading_benchmark.io import REPO
from pdf_heading_benchmark.report import report_rows

CARD = runpy.run_path(str(REPO / "scripts/article_animation.py"))


def test_selection_is_the_best_configuration_of_each_type_in_score_order():
    rows = CARD["selection"]()
    assert sorted(row["kind"] for row in rows) == sorted(CARD["TYPES"])
    assert [row["joint_f05"] for row in rows] == sorted(row["joint_f05"] for row in rows)
    assert rows[-1]["joint_f05"] == max(row["joint_f05"] for row in report_rows("league_table.json"))


def test_types_come_from_the_method_family():
    kind = CARD["kind"]
    assert kind("Hosted document parsing API") == "api"
    assert kind("Learned classifiers · local CPU") == "trained"
    assert kind("Layout parser · CPU") == "parser"
    assert kind("Page vision model · local MLX") == "ocr"
    assert kind("Vision + document context · local MLX") == "llm"
    assert kind("Text-only LLM refinement · local MLX") is None


def test_whole_document_times_are_scaled_to_32_pages():
    row = {"measured_seconds": 523.0, "processed_pages": 523}
    assert CARD["seconds_for_32_pages"](row) == 32.0
    assert CARD["duration"](32.0) == "32 s"
    assert CARD["duration"](3120.0) == "52 min"
    assert CARD["short"]("Chandra OCR 2 / MLX") == "Chandra OCR 2"


def test_a_frame_has_the_card_size():
    rows = CARD["selection"]()
    assert CARD["frame"](8.0, rows, 36).size == CARD["SIZE"]
