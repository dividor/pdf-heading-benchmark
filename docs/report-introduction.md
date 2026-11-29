# Parsing PDF Document Structure

Knowing the structure of a document is key to using its content, and section headings play a big role. Any process parsing PDFs in order to use their content in AI must accurately parse section headings and their hierarchy. The tests below explore some methods for this.

## Results at a glance

**33 local configurations + 3 completed APIs · 4 World Food Programme (WFP) reports · 32 audited pages · 77 reference headings**

- **Highest score:** Qwen3.6-27B with visual memory gets **65/77** heading-level pairs right; **54 min 2 sec** for 32 pages. It receives extra PDF text, tags and document context.
- **Image-only alternative:** Chandra OCR 2 gets **53/77** right in **14 min 46 sec**. OvisOCR3 gets **36/77** right in **6 min 58 sec**.
- **OUR METHOD:** small trained CPU classifiers get **34/77** right with two extra headings. Fast, but the missing headings make this configuration unsuitable when coverage matters.

- **Hosted APIs:** Google scores **73.5%** in **3 min 56 sec**; Mistral OCR 3 scores **71.6%** in **32.4 sec**; Azure scores **47.3%** in **50.9 sec**. Mistral gets **50/77** heading-level pairs right, with one extra heading. Published-rate charges for 32 pages: Google/Azure **$0.32** each; Mistral **$0.064**.

See [methods and scoring](#panel-methods) for more details on metrics

## Full configuration results

Select a row’s **i** for its exact model, steps, settings and predictions. **Estimated** times scale longer runs to 32 pages.

API inputs contain eight selected pages per report, with no intervening pages. API timings include network and service time; local runs used an Apple M4 Pro with 48 GB. Costs are published rates, not reconciled invoices.
