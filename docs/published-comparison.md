## Published comparison

### OmniParseBench 1.8.0 · 39 systems

[![39 systems with layout scores above 70. Teal marks models or tools also tested in our WFP study.](../../docs/images/ocr-text-layout.png)](https://github.com/datalab-to/omni_parse_bench#leaderboard)

Published scores from Datalab, retrieved November 28, 2026. The chart includes **12 hosted APIs and services**, including LlamaParse, Mistral OCR, Azure and Reducto. These are external benchmark results, not our WFP measurements. Our trained model has not been evaluated here.

Text score runs left to right; layout runs bottom to top. Only layout scores above 70 are shown. Teal marks eight local methods and two APIs tested in our study. Configuration differences are explained in each dialog. Layout tests classify blocks as text, heading or table. **It does not test heading levels.**

<details><summary>Benchmark caveats and excluded rows</summary>

† Gemini 4 includes retries other systems did not receive. * Starred models helped create or verify tests. Datalab builds the benchmark and several listed systems. Rows without a layout score or scoring 70 or less are omitted. Two rows still scored with version 1.5—GPT-6.1 Sol and Claude Opus 5.5—are excluded. Small score differences should not be overinterpreted.

Direct Gemini, Claude and GPT calls are separate configurations from managed document parsers. Google Document AI has no row here. OmniParseBench is also separate from OpenDataLab’s OmniDocBench; their scores are not combined.

</details>

[Pinned source and run notes](https://github.com/datalab-to/omni_parse_bench/blob/65cc5b63f7f7f7e126416558b03bd107a417ac64/README.md#leaderboard) · [Chart data](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/field-overview.json) · [Reproduce the chart](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/docs/field-overview.md).
