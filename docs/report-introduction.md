# Parsing PDF Document Structure

## Introduction

Knowing the structure of a document is key to using its content, and section headings play a big role. Any process parsing PDFs in order to use their content in AI must accurately parse section headings and their hierarchy. The tests below explore some methods for this.

I started with a World Food Programme (WFP) evaluation report and a fairly simple request: extract its headings accurately, with levels and page numbers. Getting plausible-looking output was easy. Getting the hierarchy right was another matter.

A script corrected for that particular report would not answer the question. The aim was a repeatable method that could work across reports. This experiment covers native PDF parsers, local vision models, small trained classifiers and, now, hosted APIs.

### Why headings matter

Headings help explain whether a passage is useful to the person asking a question. “Executive summary → Key findings” and “Acronyms” may both mention WFP. Someone looking for findings probably wants the first section; someone asking what WFP means may want the second.

The level matters too. Promoting “Key findings” to H1 loses its connection to the summary. Turning an ordinary sentence into a heading creates a misleading boundary. The diagrams below illustrate those errors; they are invented examples, not model outputs.

![A heading path helps distinguish summary findings from an acronyms entry.](../../docs/images/heading-relevance.png)

![Correct and incorrect heading classifications.](../../docs/images/heading-classification.png)

This benchmark measures extraction. It does not measure an improvement in search results or answer quality.

## Results at a glance

**33 local configurations + 3 completed APIs · 4 World Food Programme (WFP) reports · 32 audited pages · 77 reference headings**

- **Highest score:** Qwen3.6-27B with visual memory gets **65/77** heading-level pairs right; **54 min 2 sec** for 32 pages. It receives extra PDF text, tags and document context.
- **Image-only alternative:** Chandra OCR 2 gets **53/77** right in **14 min 46 sec**. OvisOCR3 gets **36/77** right in **6 min 58 sec**.
- **OUR METHOD:** small trained CPU classifiers get **34/77** right with two extra headings. Fast, but the missing headings make this configuration unsuitable when coverage matters.

- **Hosted APIs:** Google scores **73.5%** in **3 min 56 sec**; Mistral OCR 3 scores **71.6%** in **32.4 sec**; Azure scores **47.3%** in **50.9 sec**. Mistral gets **50/77** heading-level pairs right, with one extra heading. Published-rate charges for 32 pages: Google/Azure **$0.32** each; Mistral **$0.064**.

See [methods and scoring](#panel-methods) for more details on metrics

## Results
