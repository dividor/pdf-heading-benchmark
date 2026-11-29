### How the annotations were made and checked

ChatGPT GPT-6 Astra inspected rendered pages, extracted text, contents pages and surrounding sections to assign heading text, physical PDF page and H level. Main chapters and individual annexes are H1. Training labels also identify the source lines that form a wrapped heading. Contents entries, captions, running headers and inline bold lead-ins are not body-section headings.

On fully annotated training pages, remaining text lines are non-headings. The expanded dataset also includes additional positive headings on other pages; unmarked text on those pages stays unlabeled. The catalogue’s machine-generated heading columns were not used as reference labels.

Matthew Harris confirmed checking all training and test annotations on November 29, 2026. This review does not establish error-free labels or agreement between independent annotators. [Review record](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/annotation-review.json) · [Documents and annotations](#panel-documents).

### Which models were trained?

We trained classical CPU classifiers for **Trained Extra Trees**. We did not fine-tune the other local language/OCR models or hosted services.

| Experiment | Training data | Models and selection |
| --- | --- | --- |
| Original baseline | 16 reports; 154 heading groups on 112 fully annotated pages. Four separate validation reports contain 21 groups. | Compare logistic regression with a 200-tree Extra Trees classifier using 33 text/layout features. Select Extra Trees by validation exact-level line F1. |
| Expanded method | 20 reports; 887 heading groups, including additional positive-only labels. Reuse the four validation reports. | Compare line classification, learned line joining, and document-context variants. The contextual pipeline has three 200-tree Extra Trees classifiers: joining (100 features), levels (47), and neighboring-heading relationships (142). Select by validation exact-group-and-level F1. |
| Confidence-filtered method | Reuse the expanded models and validation reports. No new fitting. | Search 36 decision settings. Select a 0.70 heading-score cutoff by validation joint F0.5 among candidates with at least 95% heading-only precision. |
| Coverage trial | Refit on the same 20 training reports. | Compare eight tree settings and eight decision settings. No candidate met both 80% joint precision and 80% joint recall on validation; the table records the diagnostic selection. |

The baseline and original expanded trees use maximum depth 16, at least two samples per leaf, 80% of features per split, balanced class weights and seed 42. The coverage trial changes tree settings. The four baseline test reports and four expanded test reports were separate from fitting; both sets have since been inspected and are now regression sets. The main 77-heading benchmark is another separate regression comparison.

[Baseline training](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/scripts/supervised/train.py) · [Expanded training](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/scripts/structure/train.py) · [Confidence selection](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/scripts/structure/optimize_precision.py) · [Coverage trial](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/scripts/structure/retrain_recall.py) · [Rebuild notebook and instructions](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/docs/rebuild-heading-model.md).
