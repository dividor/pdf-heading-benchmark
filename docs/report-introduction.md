# Parsing PDF Document Structure

## Introduction

This study compared 37 configurations of local tools, models and hosted APIs for parsing PDF text and heading structure in four [World Food Program (WFP) evaluation reports](https://www.wfp.org/publications?f%5B0%5D=publication_type%3A2146). Results cover 77 reference headings on 32 selected pages.

### Headings help us find the passages that matter

![For an ERP rollout question, a green check marks the summary with outcomes; a red X marks the glossary entry that only defines ERP.](../../docs/images/heading-relevance.png)

### Heading labels change the document structure

![Correct and incorrect heading classifications.](../../docs/images/heading-classification.png)

## Results at a glance

**34 local configurations + 3 completed APIs · 4 World Food Program (WFP) reports · 32 audited pages · 77 reference headings**

- **Highest score:** Qwen3.6-27B with visual memory gets **64/77** heading-level pairs right; **52 min 2 sec** for 32 pages. It receives extra PDF text, tags and document context.
- **Image-only alternative:** Chandra OCR 2 gets **53/77** right in **14 min 46 sec**. Run through Docling’s pipeline, the same model gets **59/77** in **34 min 31 sec**. OvisOCR3 gets **36/77** right in **6 min 58 sec**.
- **Trained Extra Trees:** small trained CPU classifiers get **34/77** right with two extra headings. Fast, but the missing headings make this configuration unsuitable when coverage matters.

- **Hosted APIs:** Google scores **73.5%** in **3 min 56 sec**; Mistral OCR 3 scores **71.6%** in **32.4 sec**; Azure scores **47.3%** in **50.9 sec**. Mistral gets **50/77** heading-level pairs right, with one extra heading. Published-rate charges for 32 pages: Google/Azure **$0.32** each; Mistral **$0.064**.

See [methods and scoring](#panel-methods) for more details on metrics

## Results
