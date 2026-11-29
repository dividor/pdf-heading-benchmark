## How the experiment works

1. **Set the reference:** ChatGPT GPT-6 Astra annotated heading text, physical PDF page and level on eight pages from each of four WFP reports: 32 pages and 77 headings. Matthew Harris checked all test annotations. [Pages](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/audit_pages.json) · [Reference labels](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/configs/gold.json).
2. **Run each configuration:** inputs and processing differ as shown below. Reference labels are not supplied at inference. All seven Qwen rows share [one neutral instruction](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/src/pdf_heading_benchmark/llm_prompt.py) that gives the task and output format, not the labelling conventions; OCR models keep their publishers’ prompts. Trained Extra Trees learns from assistant annotations on separate training reports, with settings selected on validation reports.
3. **Score the same pages:** retain predictions on the 32 audited pages. Match titles one-to-one on the same page, then accept matches with normalized text similarity of at least 90%. Joint credit requires the correct level too. Unknown levels receive no joint credit. [Scorer](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/src/pdf_heading_benchmark/evaluation.py).
4. **Report time and quality separately:** the table identifies measured and estimated times. Timing scope varies: some records cover full pipelines, others a hierarchy stage. Sequential reruns ran large models one at a time. API time includes network and service time. These are configuration comparisons, not identical-input or identical-hardware tests.

### Inputs and processing by technique

| Technique | Input and processing | Examples |
| --- | --- | --- |
| PDF parsing pipelines | Process complete PDFs using text, layout or OCR. Preserve the pipeline’s final headings, including its hierarchy rules and post-processing. | Docling, Docling with RapidOCR, PyMuPDF4LLM, MinerU basic, Marker |
| Heading refinement | Start with parser candidates. Qwen3.5 assigns or rejects levels from title text and page numbers. MinerU-Popo also receives page images and title positions. These methods depend on the candidate detector. | Qwen candidate-list variants; Docling + MinerU-Popo |
| Image-only OCR pipelines | Process the selected page images, either as whole pages or detected regions. Read heading levels from the model output or the pipeline’s Markdown assembly. Official pipelines and experimental Mac adaptations are separate rows. | Chandra, LightOnOCR, MiniCPM, Xiaomi, PaddleOCR, OvisOCR3, MinerU Pro |
| Vision models with document context | Combine selected page images with native text, a full-document candidate outline and author PDF tags. Some variants also receive earlier sampled images; others retain only text history. | Qwen3.6 compact and visual-memory variants |
| Trained Extra Trees | Extract native PDF text and layout measurements. Extra Trees classifiers identify heading levels; variants also learn line joining and relationships between headings, or reject uncertain predictions. No language model runs at inference. | Original, learned-group, context, confidence-filtered and coverage-trial variants |
| Hosted document APIs | Submit four eight-page PDFs per provider, containing only the selected pages. Read the provider’s native heading output and map pages back to the originals. | Mistral OCR 3, Azure Document Intelligence, Google Document AI |

We score the output of each stated pipeline, including its built-in rules. We do not apply extra per-report level corrections before scoring. Missing headings, extra headings and wrong levels remain in the results.

[Runnable repository](https://github.com/dividor/pdf-heading-benchmark) · [Reproduction guide](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/docs/reproducibility.md) · [API setup and test commands](https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/docs/api-services.md).
