# Report appearance

The report follows [Evidence Lab's design tokens](https://github.com/dividor/evidencelab/blob/906a73a46001bc22e8e4ba107e2dd7461166800d/ui/frontend/src/App.css): Poppins headings, Open Sans body text, steel-blue controls, slate text and pale grey surfaces. The visual reference is Astrobagel's [taxonomy results report](https://www.astrobagel.com/apps/taxonomy-tagger-results/).

`docs/report-brand.css` defines the palette and fonts. `docs/report.css`, `docs/report-tabs.css` and `docs/field-explorer.css` style the table, tabs and dialogs. Scores and chart categories retain their meaning; the theme does not change data.

The four Latin WOFF2 font files are vendored from Fontsource 5.3.0:

- [Poppins archive](https://registry.npmjs.org/@fontsource/poppins/-/poppins-5.3.0.tgz): `package/files/poppins-latin-600-normal.woff2`.
- [Open Sans archive](https://registry.npmjs.org/@fontsource/open-sans/-/open-sans-5.3.0.tgz): `package/files/open-sans-latin-{400,600,700}-normal.woff2`.

Each archive's `package/LICENSE` is retained under `docs/fonts`. Both use the SIL Open Font License. The main report embeds the fonts in `outputs/report/index.html`, with a comment pointing to these license texts, so that one file can be hosted or shared on its own. It also embeds its diagrams and annotation previews. The smaller experiment reports still copy the fonts and licenses into a `fonts` folder beside them; keep that folder with those reports. No report requests remote fonts.

Rebuild with `uv run pdf-headings report`. Run `uv run pytest -q` and `npm test`, then check Introduction, Results, a method dialog and the OCR field at desktop and phone widths.
