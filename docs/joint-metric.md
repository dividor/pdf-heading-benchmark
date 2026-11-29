## Primary metric: heading-and-level F0.5

A prediction earns credit when its **title matches on the same physical PDF page and its level is exactly right**. Title matching is approximate, not character-perfect. The scorer removes punctuation and whitespace, normalizes Unicode and case, then finds a one-to-one assignment maximizing total title similarity. Assigned pairs need at least 90% similarity; levels are checked afterward. [Matching code](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/src/pdf_heading_benchmark/evaluation.py).

Let **C** be accepted pairs with the correct level, **P** all predicted headings on the audited pages, and **G** reference headings. Counts are pooled across the four reports before scoring; **G = 77**. The score is not an average of report percentages.

| Measure | Formula | Meaning |
| --- | --- | --- |
| **Joint F0.5** | **1.25C / (P + 0.25G)** | Primary ranking score; gives more weight to precision than recall. |
| Joint precision | C / P | Fraction of predictions with a matching title, page and level. |
| Correct level (%) / joint recall | C / G | Fraction of reference headings recovered with the correct level. |
| Incorrect level (%) | (M − C) / G | Fraction of reference headings matched by title and page but given a wrong or absent level; M is the number of matched titles. |
| Joint F1 | 2C / (P + G) | Equal emphasis on precision and recall. |

Joint false positives are **P − C**; joint false negatives are **G − C**. A matched title with a wrong or unknown level contributes one of each. An unmatched prediction contributes a false positive; an unmatched reference contributes a false negative. Extra duplicates cannot share credit for one reference. A heading on the wrong page cannot match that reference.

Equivalently, **F0.5 = C / (C + 0.8 × false positives + 0.2 × false negatives)**. This makes the precision preference explicit. **It is not the percentage of reference headings recovered.** Trained Extra Trees scores **70.5%** from C = 34, P = 41 and G = 77, while its joint recall is **44.2% (34/77)**. It has seven joint false positives: two extra titles and five wrong levels.

**Examples:** C = 9, P = 12, G = 10 gives precision **75%**, recall **90%** and F0.5 **77.6%**. The four-heading example in the score details has C = 2, P = 4, G = 4 and scores **50%**. Empty output scores zero. A zero denominator gives zero by the implementation’s convention. [Metric code](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/src/pdf_heading_benchmark/joint_metrics.py).

The league table ranks all completed configurations by joint F0.5, without a PASS/FAIL gate. Heading-only precision ignores level errors and remains a diagnostic. Historically, Trained Extra Trees’s confidence filter maximized validation joint F0.5 **among settings with at least 95% heading-only precision**. That selection rule remains unchanged in the [experiment record](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/outputs/structure-precision/report.md).

These scores measure agreement with GPT-6 Astra annotations checked by Matthew Harris on the sampled test pages. They do not establish full-document accuracy, independent human agreement or performance on other document collections.

Recheck all displayed percentages against the saved model predictions with `uv run pytest tests/test_metric_audit.py -q`. The test replays title matching for every configuration and document, counts correct, wrong-level, missed and extra headings, and checks the generated HTML cells. It does not run model inference or call APIs.
