## Future

This was a quick study to identify promising approaches for parsing PDFs and recovering document structure. Potential next steps include:

1. **More test data.** Four documents were used in the scored comparison to keep the study manageable. A more rigorous study should test more documents and better represent different languages.
2. **Feature and model tuning.** Most methods used documented default settings or fixed configurations, alongside limited tuning of Trained Extra Trees. No prompts were tuned: the language models shared one plain instruction. A dedicated project could invest in prompt design, feature engineering, model settings and pipeline refinement. This may improve scores; improvements should be verified on new test documents.
3. **Other methods.** This comparison is not exhaustive. Other techniques and newer models may perform better and should be tested using the same scoring procedure.

4. **Different document types.** This study focused on World Food Program (WFP) evaluation reports. Test other organizations and document families, including research papers, policy documents, manuals and scanned PDFs, to learn whether the results generalize beyond these reports.
