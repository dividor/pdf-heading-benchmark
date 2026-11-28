# Can AI recover document headings?

Headings tell a search system what a passage is for: an executive summary may answer a user’s question; an acronyms list may not. We tested local tools and hosted APIs on World Food Programme (WFP) evaluation reports to see whether they preserve both headings and their hierarchy.

## Results at a glance

**33 local configurations + 2 completed APIs · Mistral billing blocked · 4 WFP reports · 32 audited pages · 77 reference headings**

- **Highest score:** Qwen3.6-27B with visual memory gets **65/77** heading-level pairs right; **54 min 2 sec** for 32 pages. It receives extra PDF text, tags and document context.
- **Image-only alternative:** Chandra OCR 2 gets **53/77** right in **14 min 46 sec**. OvisOCR3 gets **36/77** right in **6 min 58 sec**.
- **OUR METHOD:** small trained CPU classifiers get **34/77** right with two extra headings. Fast, but the missing headings make this configuration unsuitable when coverage matters.

- **Hosted APIs:** Google Gemini Layout Parser gets **56/77** right, one extra heading and **73.5% joint F0.5** in **3 min 56 sec**. Azure gets **33/77**, three extras and **47.3%** in **51 sec**. Each submitted 32 pages; $0.32 each at published rates. Mistral OCR 3 returned HTTP 402 and has no score.

**Score = correct title, page and level.** F0.5 favors precision; recall shows what is missing. References are assistant annotations without independent review.

## Full configuration results

Select a row’s **i** for its exact model, steps, settings and predictions. **Estimated** times scale longer runs to 32 pages.

API inputs contain eight selected pages per report, with no intervening pages. API timings include network and service time; local runs used an Apple M4 Pro with 48 GB. Costs are published rates, not reconciled invoices.
