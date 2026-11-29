"""Replay every published score and the explanations using the production scorer."""

import pytest
from bs4 import BeautifulSoup

from pdf_heading_benchmark.evaluation import evaluate
from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.joint_metrics import joint_metrics, scored_counts


@pytest.mark.parametrize("method", read_json(REPO / "configs/report-methods.json"))
def test_published_metrics_reproduce_from_saved_predictions(method):
    references = read_json(REPO / "configs/gold.json")
    pages = read_json(REPO / "configs/audit_pages.json")
    predictions = read_json(REPO / "outputs/audit_predictions.json")[method]
    records = read_json(REPO / "outputs/report/results.json")
    record = next(row for row in records if row["method"] == method)
    totals = dict.fromkeys(("gold", "predicted", "matched", "correct_level"), 0)
    wrong = missing = extra = 0
    details = read_json(REPO / "outputs/report/details.json")
    for document, truth in references.items():
        result = evaluate(truth, predictions[document], pages[document])
        wrong += sum(pair["reference"]["level"] != pair["prediction"]["level"] for pair in result["matches"])
        missing += len(result["missing"])
        extra += len(result["extras"])
        detail = next(r for r in details if r["method"] == method and r["document"] == document)
        for key in totals:
            assert result[key] == detail[key]
            totals[key] += result[key]
    for key, value in scored_counts(totals).items():
        assert record[key] == value
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    cells = soup.select(".league-table tbody tr")[records.index(record)].find_all("td")
    assert cells[2].get_text(strip=True) == f"{record['joint_f05']:.1%}"
    assert cells[3].get_text(strip=True).startswith(f"{record['joint_precision']:.1%}")
    assert cells[4].get_text(strip=True) == f"{totals['correct_level'] / totals['gold']:.1%}"
    assert cells[9].get_text(strip=True) == f"{wrong / totals['gold']:.1%}"
    assert cells[8].get_text(strip=True) == str(extra)
    assert totals["correct_level"] + wrong + missing == totals["gold"]
    assert totals["matched"] + extra == totals["predicted"]


def test_four_heading_example_uses_the_real_matching_and_metric():
    example = BeautifulSoup((REPO / "docs/joint-score-example.html").read_text(), "html.parser")
    documents = []
    for block in example.find_all("pre"):
        headings = []
        for line in block.get_text().splitlines():
            level, title = line.strip().split(maxsplit=1)
            headings.append({"title": title, "page": 1, "level": int(level[1:])})
        documents.append(headings)
    result = evaluate(documents[0], documents[1], [1])
    score = scored_counts(result)
    assert (score["gold"], score["predicted"], score["correct_level"]) == (4, 4, 2)
    assert score["joint_false_positives"] == score["joint_false_negatives"] == 2
    assert score["joint_f05"] == 0.5
    assert "= 50%" in example.get_text()


def test_metric_example_and_weighted_error_formula():
    score = joint_metrics(gold=10, predicted=12, matched=10, correct=9)
    assert score["joint_precision"] == 0.75
    assert score["joint_recall"] == 0.9
    assert f"{score['joint_f05']:.1%}" == "77.6%"
    weighted = 9 / (9 + 0.8 * score["joint_false_positives"] + 0.2 * score["joint_false_negatives"])
    assert score["joint_f05"] == pytest.approx(weighted)


@pytest.mark.parametrize("gold,predicted", [(77, 0), (0, 0), (0, 2)])
def test_no_correct_predictions_scores_zero(gold, predicted):
    score = joint_metrics(gold, predicted, 0, 0)
    assert score["joint_f05"] == score["joint_f1"] == 0
    assert score["joint_precision"] == score["joint_recall"] == 0


def test_duplicates_wrong_pages_unknown_levels_and_outside_audit_pages():
    truth = [{"title": "Summary", "page": 1, "level": 1}]
    for predictions, count in (
        ([truth[0], truth[0]], 2),
        ([{**truth[0], "page": 2}], 1),
        ([{**truth[0], "level": None}], 1),
        ([{**truth[0], "page": 3}], 0),
    ):
        result = evaluate(truth, predictions, [1, 2])
        assert result["predicted"] == count
        assert result["correct_level"] == (1 if count == 2 else 0)
