## Documents and their sources

Documents have separate roles: **training** fits model weights; **validation** selects settings; **test/regression** measures the selected configuration. All splits are by report. The tables link official PDFs and readable reference annotations, including exact pages and heading levels.

ChatGPT GPT-6 Astra created the annotations; Matthew Harris checked all training and test labels. Previews show expected headings and source-page links, including fully reviewed pages with no headings. They are sampled annotations, not complete document outlines.

Source URLs and checksums: [baseline manifest](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/supervised/corpus.json) · [expanded manifest](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/structure-v2/corpus.json) · [benchmark manifest](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/corpus.json).

### Main comparison documents — test / regression, never training

Four born-digital WFP evaluation reports: **523 pages**, three English and one Spanish. The league scores **eight selected pages per report**, totaling 77 headings. We scored only eight pages per report to keep run times manageable, because the study tests many configurations. Page numbers count from the PDF cover. Selection spans front matter, chapters, subsections and annexes and is not random. These reports have been inspected during development, so later comparisons are regression results.

The original 2018 resilience report was excluded after document-specific exploratory work.
