## Limitations

### Annotation errors remain possible

ChatGPT GPT-6 Astra created the reference and training annotations. Matthew Harris confirmed checking all training and test annotations. Human review helps, but the full training set may still contain errors. No separate blind annotation pass or agreement measurement was recorded. We score agreement with these labels, not an independently established ground truth.

### This is a small exploratory study

The main comparison covers 77 headings on 32 selected pages from four World Food Program (WFP) reports. The pages were deliberately chosen, not randomly sampled. These born-digital evaluation reports do not represent scanned documents or the full range of PDF layouts. A larger study should use more test documents, complete-document annotations and new document families.

The four benchmark reports were not used to fit Trained Extra Trees, but their errors informed later development. Previously inspected test sets are now regression sets. A new untouched test set is needed to assess generalization.

### Sampling pages may not suit whole-document models

We scored eight pages per report, not complete documents, to keep run times manageable across 35 configurations. But sampling pages is a poor fit for models that read a whole document in one go. Those models may need the wider context of the complete document to find headings and set their levels.

### Tuning was limited

The aim was to identify promising techniques, not optimize every model. Most parsers and OCR models used documented settings or fixed adaptations. Trained Extra Trees did include engineered text/layout features, comparisons of feature variants, and bounded searches of tree and decision settings. These trials were not an extensive feature-engineering or hyperparameter study across all techniques. No prompt tuning was done: every instructed language model shared one plain instruction that states the task and output format, not the labelling conventions. Further tuning might improve individual results; that remains to be tested.

### Inputs and timings differ

Some configurations read complete PDFs; others receive sampled page images. Qwen variants can receive additional text, candidates and PDF tags. Local runs used a shared Mac; API times include network and provider processing. Some 32-page times are projections of longer runs. The table compares recorded configurations, not isolated model capability or controlled hardware performance.
