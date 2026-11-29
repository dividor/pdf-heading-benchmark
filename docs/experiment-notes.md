# Experiment notes

How well do PDF parsers recover **heading text, page numbers and hierarchy levels** from long evaluation reports?

This repository packages a small experiment on four public World Food Program reports. It includes runnable extraction methods, frozen annotations and predictions, and a reproducible on-premises league table of 34 completed local configurations with scores, processing times and links to the exact method code.

**Start here to train and use our model:** [fresh-checkout instructions](../docs/rebuild-heading-model.md) and [executable notebook](../notebooks/rebuild_heading_model.ipynb). These rebuild **Trained Extra Trees — confidence-filtered v2** (the combined method), including public downloads, training, validation selection and prediction. They require no private archive or original model files. Other model configurations have separate runners; this rebuild does not verify those installations.

**TL;DR:** Larger models can do a great job of recovering document structure, but their compute overhead and processing times may prevent their use in many practical settings. The strongest configuration here, Qwen3.6-27B with sampled visual memory, recovered 64/77 headings at the correct level (83.1%), 76 of the 77 titles, and eight extra headings. Its heading stage took **52.0 minutes** for 32 sampled pages on a shared 48 GB Apple M4 Pro, excluding candidate extraction. These observations do not establish a universal runtime or isolate model size from the rest of the configuration.

Chandra OCR 2 reached 53/77; LightOnOCR-3-0.8B and 4B each reached 46/77. These are configuration-specific results on 32 selected pages, annotated visually by one assistant. They do not establish general document accuracy. Hardware, electricity, setup, review and licensing costs were not measured in dollars.

[Full local scores, timings and methods (Markdown)](../outputs/report/league_table.md) · [HTML report](../outputs/report/index.html) · [Reproducibility and limitations](../docs/reproducibility.md) · [Source documents](../configs/corpus.json)

## EvidenceLab and full-page OCR

EvidenceLab’s complete parsing pipeline was also run, using the pinned Docker image from the local service. Its saved result is kept in the repository but is not shown in the report’s tables. Its final contents list gets **37/77 heading-level pairs correct**, with **7 extra headings** and **51.8% joint F0.5**. It processes the 523 pages in **9 min 50 sec** on four CPU cores inside Docker. This includes its hierarchical post-processor and final TOC normalization.

Forced full-page RapidOCR in Docling gets **15/77** correct pairs and **21.2% joint F0.5**, compared with **16/77** and **22.4%** without OCR. It took **9 min 23 sec** for 523 pages. OCR did not improve these selectable-text reports.

[Exact settings, model pins and reproduction commands](../docs/evidencelab-and-ocr.md). Each method’s information dialog now shows its own short processing diagram. Settings and predictions expand on demand; shared explanations live in the Methods tab.

## Consistent timing and sequential GPU reruns

The league table reports **average time per page** in readable minutes and seconds, retaining total time and actual processed pages. Verified repeat timings are marked “Latest sequential run”; the original measurements remain in the comparison. Stages without a recorded page denominator show no invented page rate. [Sequential GPU reruns](../outputs/sequential-repeat/report.md) compare fresh one-model-at-a-time executions with the frozen results, including accuracy, whole-process time, GPU activity and paging. [Protocol and limitations](../docs/sequential-repeat.md).

## Original Qwen speed trials

The same 27B 4-bit model with one smaller image took **35.1 minutes** and gets **61/77 correct heading-level pairs** (71.8% joint F0.5; ten extra headings). The sparse **Qwen3.6-35B-A3B 4-bit** took **7.7 minutes** and gets **57/77 levels right** (69.0% F0.5), recovering all titles with seven extras. Restoring visual memory to that sparse model took **9.8 minutes** and gets **52/77 right**, with six titles missed and two extras; two of its replies could not be parsed and were not repaired. None improves the 27B visual-memory result’s joint F0.5 of 77.5%. These are local regression trials on the same 32 pages, not an independent test. All were rerun on November 29, 2026 with [one shared neutral instruction](../docs/reproducibility.md#one-instruction-for-every-instructed-language-model).

[Full speed/quality comparison, telemetry and reproduction](../outputs/qwen-compact/report.md). Each new method has its own diagram, parameters, sources and complete prediction-versus-reference tables in the main HTML report.

## Current objective and precision-selected method

Rank by **joint heading-and-level F0.5 = 1.25C / (P + 0.25G)**, where C is the number of correctly matched heading-level pairs, P all predictions and G all reference headings. A wrong level is both a joint false positive and false negative. Show **joint precision C/P** and **joint recall C/G** alongside the primary score. Heading-only precision ignores level errors and is retained only as a diagnostic; there is no league-table PASS/FAIL gate. Empty output scores zero. [Definitions and worked example](../docs/joint-metric.md).

The new validation-selected filter keeps groups only when the highest heading score is at least **0.70**. On the 77-heading historical benchmark, extra headings fall **23 →2**, joint precision reaches **82.9% (34/41)** and joint recall is **44.2% (34/77)**, and joint F0.5 rises **58.8% →70.5%**. Correct heading-level pairs fall **50 →34**: this precision gain sacrifices recall. Full 523-page CPU parsing takes **11.66 seconds**, excluding model loading and writes. On the inspected 38-heading set, 28 predictions are all correctly leveled, ten headings are missed and F0.5 is 93.3%.

Historical selection maximized validation joint F0.5 subject to at least 95% heading-only precision. That original constraint remains in the recorded experiment, but no longer qualifies configurations in the main table. Selection searched 36 fixed settings on four validation reports; the regression sets did not select the threshold. Trees and labels are unchanged. [Full precision experiment](../outputs/structure-precision/report.md) · [Run on a new PDF](../scripts/runners/run_precision.py) · [All validation scores](../outputs/structure-precision/evidence/selection.json).

[Where our three classifiers were trained: data, code, versions, model hashes and reproduction](../docs/model-provenance.md). They were fitted from scratch locally for this benchmark; the later filter reuses those models.

## Coverage retraining trial

A fresh 64-configuration validation search recovered 66/77 titles on the historical benchmark, with 50 correct levels and 21 extras. None met both 80% validation joint precision and recall. This restores coverage but does not solve the quality problem. [Full trial](../outputs/structure-recall/report.md) · [Qwen quantization and speed options](../docs/qwen-speed-options.md).

## Earlier v2 experiment (selected using F1)

Expanded assistant-reviewed training from **154 to 887 heading groups**, then compared extra data, learned line grouping, and document context/level relationships. On four fresh WFP reports (32 fully reviewed pages, 38 headings), exact group-and-level F1 rose from **71.6% to 85.7%**. The selected model recovered all 38 groups, got 36 levels right, and produced eight false headings. These are assistant labels, not independently adjudicated gold; the split holds out reports, not template families.

On the original diagnostic benchmark, correct heading-plus-level recovery rose from **35/77 to 50/77**. Full 523-page CPU inference took **12.6 seconds**; deployment JSON totals about **23 MiB**. No inference API is used. Annotation work, electricity and hardware costs were not measured.

[Full v2 experiment and reproduction](../outputs/structure-v2/report.md) · [HTML report](../outputs/structure-v2/index.html) · [Frozen annotations](../configs/structure-v2/annotations.json) · [Code](../scripts/structure) · [Review viewer generator](../scripts/structure/review.py)

![Expanded training and learned grouping pipeline](../docs/structure-v2-method.svg)

## Supervised learning pilot on 24 new WFP reports

A separate experiment uses assistant annotations to train small CPU classifiers: **202 heading groups across 152 reviewed pages**, with whole-report train/validation/test splits. The selected Extra Trees model reached **82.0% exact-level F1** on 20 held-out pages (22/27 complete headings correct). These are different documents and metrics from the original league table; the test contains H1–H3 only.

[Experiment, complete report table and runnable commands](../outputs/supervised/report.md) · [HTML](../outputs/supervised/report.html) · [Annotations](../configs/supervised/labels.tsv) · [Source manifest](../configs/supervised/corpus.json) · [Training scripts](../scripts/supervised)

[Visual annotation review: contents pages, overlays and review controls](../docs/annotation-review/README.md)

![How the supervised heading method works](../docs/images/supervised-method.png)

![Real WFP page with frozen assistant heading-level annotations](../docs/images/supervised-annotation-overlay.png)

The frozen classifier has now also been tested on the original four benchmark reports: **35/77 correct heading levels, 59/77 titles recovered, 20 extras**, in 7.7 seconds over all 523 pages. This same-corpus result is included in the main table; it is separate from the 82.0% line F1 above.

## Why heading classification matters

Headings help determine whether a block of text is relevant to the user's question. Someone looking for summary findings may prefer a passage under **Executive summary > Key findings** to an **Acronyms** entry, even if both contain the same search term. The acronyms entry may be exactly what is needed when the question asks for an abbreviation's meaning. Relevance depends on the task; an acronyms section is not inherently unimportant.

### Headings help us find the passages that matter

![For an ERP rollout question, a green check marks the summary with outcomes; a red X marks the glossary entry that only defines ERP.](../docs/images/heading-relevance.png)

*Illustrative example; the sentences are invented, not quotations from the WFP reports.*

Correct classification preserves both a block's role and its place in the hierarchy. In the example below, **Key findings** is an H2 subsection of **Executive summary**, **Acronyms** starts a separate H1 section, and an ordinary sentence remains body text. The incorrect version promotes the subsection and sentence, then incorrectly nests Acronyms under Key findings. Systems that rely on those boundaries could group or label passages incorrectly.

### Heading labels change the document structure

![Correct classification preserves H1 sections, an H2 subsection and body text; incorrect classification promotes a subsection and a sentence and incorrectly nests Acronyms.](../docs/images/heading-classification.png)

*Explanatory classifications of the same text, not outputs attributed to any tested model. H1 and H2 follow this experiment's section-level convention.*

Heading titles and hierarchy provide context for passage selection alongside the text and the user's question. This benchmark measures heading extraction, not downstream search or answer quality. Editable SVGs and PNGs are in [docs/images](../docs/images/README.md).

## Quick start: reproduce the scores without downloading models

Requires Git, [uv](https://docs.astral.sh/uv/) and Python 3.12 (uv can install it).

```bash
git clone https://github.com/dividor/pdf-heading-benchmark.git
cd pdf-heading-benchmark
uv sync --locked
uv run pdf-headings score --historical
uv run pdf-headings report
```

Open `outputs/report/index.html` locally, or read the Markdown version on GitHub. GitHub's file view displays HTML source, not the rendered report. The scorer recomputes the bundled historical predictions. The report selects the 28 local configurations listed in `configs/report-methods.json`; original historical records remain unchanged. Report generation runs entirely offline.

## Run the benchmark yourself

```bash
# Optional: put PDFs, raw model responses and run metadata wherever you have space.
export PDF_BENCHMARK_DATA="$PWD/../pdf-heading-benchmark-data"
uv run pdf-headings download

# CPU parsers (may download layout models on first use):
uv run pdf-headings run pymupdf4llm
uv run pdf-headings run docling_default
uv run pdf-headings score
```

The Docling command writes **default, hierarchy and tolerance-0.15** variants from one conversion. `run docling_hierarchy` and `run docling_tuned` invoke that same three-variant runner. Marker and MinerU basic are also available. Run `uv run pdf-headings run --help` for available configuration identifiers.

Each backend runs in an isolated uv environment using `configs/environments/*.txt`. Tested top-level backend versions are pinned, including **Docling 2.151.1**. The core environment is fully locked in `uv.lock`; backend transitive dependencies are resolved on installation, so these are not complete historical environment locks. Installation and model loading can take substantially longer than the table's processing times.

### Apple Silicon models

The MLX runners require macOS on Apple Silicon. The original machine had 48 GB unified memory. CPU, Linux CUDA and Apple MLX runs are different configurations; these runners do not silently switch backends.

```bash
uv run pdf-headings run lighton_mlx
uv run pdf-headings run chandra2_mlx
uv run pdf-headings run qwen36_visual_memory
uv run pdf-headings score
```

The last command automatically prepares PyMuPDF candidates and PDF-tag context before running Qwen. Exact model revisions are in `configs/models.json`; upstream helper revisions and quantization are fixed in `scripts/runners/prepare_model.py`. Hugging Face caches use their standard location; set `HF_HOME` to move them. Expect large downloads, particularly Qwen and Popo.

### Your own PDF

```bash
uv run pdf-headings extract pymupdf4llm /path/to/report.pdf --output /path/to/new-run
```

Use a **new** output directory. The output includes `results/document/<method>.headings.json`, with original PDF page numbers, and Markdown or structured text depending on the parser. Docling writes three versions. The PDF-tag baseline supplies headings only; Marker retains body text in its structured HTML JSON. Qwen preserves native page text and predicts headings separately; it is not a scanned-document OCR pipeline.

For your own document, image methods process every page, including Qwen's sequential memory. The published Qwen score covers only 32 sampled pages across the WFP reports; full-document behavior has not been validated by this pilot. WFP scoring commands are specific to the frozen WFP corpus. To resume an interrupted custom run, set `PDF_BENCHMARK_DATA` to that run directory and use `run <method>`.

## What is in the repository?

| Directory | Purpose |
| --- | --- |
| `src/pdf_heading_benchmark/` | CLI, corpus verification, scoring, report generation |
| `scripts/runners/` | Backend adapters, prompts, decoding and raw-response persistence |
| `configs/` | Public corpus URLs/hashes, labels, page sample, methods, dependency pins |
| `outputs/` | Frozen summaries and compact audit predictions; no credentials or full PDFs |
| `outputs/report/` | Generated HTML and Markdown league table |
| `tests/` | Offline scoring, decoding, hosted-request and report tests |
| `scripts/quality/` | Complexity and notebook-output checks |
| `docs/` | Protocol, limitations and report narrative |
| `notebooks/` | Reserved for thin exploratory notebooks; no notebook is needed to run the benchmark |

The full original raw experiment archive is not distributed here. New runs save raw responses, timings and errors in your external data directory. Missing levels stay missing; there are no WFP-specific title repairs.

## Quality and contribution

This follows the structure and quality approach in [tiered-taxonomy-tagging](https://github.com/dividor/tiered-taxonomy-tagging): src layout, uv lockfile, pre-commit, Ruff, mypy, Bandit, secret scanning, complexity gates, pytest, dependency auditing, deterministic report checks and an SBOM in CI.

```bash
uv run pre-commit install
uv run pre-commit run --all-files
uv run pytest -q
```

See [CONTRIBUTING.md](../CONTRIBUTING.md). Code is MIT licensed. Models, parsers and source documents retain their own licenses; see [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

### Explore each technique and the calibration follow-up

The [HTML league table](../outputs/report/index.html) opens a diagram modal when you select a configuration or method. Every local configuration has its own pipeline, interpretation notes, benchmark code and relevant project, paper or Hugging Face links. Our methods show training separately from CPU inference. The [Markdown report](../outputs/report/league_table.md) includes equivalent text diagrams and direct source links. The HTML is self-contained and works from a local file or web server.

The [decoding-calibration experiment](../outputs/structure-calibration/report.md) improves exact F1 from **85.7% to 94.7%** on the **previously inspected** 38-heading regression set: eight false headings fall to one, 36 correct heading-and-level predictions remain, and one genuine heading is newly missed. It regresses on the original league corpus, from **50/77 to 47/77** correct heading-and-level matches. This is a separate experimental row; the original v2 model remains highlighted. No new independent test score is claimed.

The report includes the nine-setting validation search, all report sources, frozen audit predictions, measured timings and runnable commands. Pass `--calibration /path/to/calibration-run` to `scripts/structure/predict.py` to try the selected setting; omit it for original v2 behavior. More varied fully reviewed negatives and untouched report-family evaluation are the next priorities.

The timing columns separate **Time per page** from **Time for 32 pages**. The latter is marked **Measured** for actual 32-page runs, or **Estimated** when calculated as 32 times the average from a longer run. Estimates retain the original measured duration and page count; they are not new benchmark measurements.

## Recent OCR field and new local trials

The [field-wide quality/speed diagram](../docs/published-comparison.md) shows OpenBMB’s October 2026 comparison of fourteen OCR systems. It reports broad parsing quality and NVIDIA throughput, separately from this repository’s WFP hierarchy scores. [Local trial protocol and commands](../docs/field-candidates.md) describe MiniCPM-OCR 1.0, Xiaomi-OCR-0 and PaddleOCR-VL-1.6, their pinned weights and Apple Silicon adaptations. Completed trials enter the main table with per-page predictions and measured timings.

### Official pipeline reruns and heading errors

We reran the same 32 pages, one model at a time, with the upstream parsing pipelines or documented inference recipes. These are Mac configurations, with CPU layout and Metal recognition. CUDA-only runs were omitted.

| Configuration | Joint F0.5 | Correct title + level | Extra headings | Measured time for 32 pages |
| --- | ---: | ---: | ---: | --- |
| OvisOCR3, official prompt with vLLM Metal | 65.0% | 36/77 | 1 | 6 min 58 sec |
| Xiaomi-OCR-0, upstream two-stage pipeline with Metal | 42.9% | 31/77 | 3 | 7 min 52 sec |
| PaddleOCR-VL-1.6, official Apple Silicon pipeline | 24.9% | 18/77 | 3 | 4 min 52 sec |
| MiniCPM-OCR 1.0, official package with Ollama Q8 + DSpark | 22.2% | 16/77 | 3 | 7 min 46 sec |

The [level-error audit](../docs/level-audit.md) separates wrong levels from missing titles. Xiaomi’s default formatter assigns H2 to paragraph titles. MiniCPM’s numbering formatter can put a main heading and its subsection at the same depth. Ovis sometimes transcribes titles as ordinary text. These observed output behaviors explain specific errors; the experiment does not isolate model weights from parsing and formatting.

See [commands, pins and runtime differences](../docs/official-pipelines.md), [compact measured evidence](../outputs/official-pipelines), and the [interactive report](../outputs/report/index.html) for each method’s diagram, parameters and full prediction-versus-reference table. The original runs remain visible as separate configurations.
