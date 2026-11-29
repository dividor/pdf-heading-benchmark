"""Concise report wording and correct placement of supporting notes."""

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO, read_json


def test_results_notes_follow_table_and_field_controls_are_concise():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    results = soup.find(id="panel-results")
    assert results.find("h2", string="Results") is not None
    assert "Full configuration results" not in results.get_text()
    assert "Select a row" not in results.get_text()
    table_wrapper = results.select_one(".report-table-scroll")
    note = table_wrapper.find_next_sibling("p")
    assert "77 reference headings" in note.get_text()
    assert "Missed headings" in note.get_text()
    note = note.find_next_sibling("p")
    assert note.get_text().startswith("API inputs contain eight selected pages per report")
    assert note.get_text() == (REPO / "docs/report-table-notes.md").read_text().strip().split("\n\n")[1]
    markdown = (REPO / "outputs/report/league_table.md").read_text()
    assert markdown.index("| Configuration") < markdown.index(note.get_text())
    field = soup.find(id="panel-field")
    assert "Cloud services in this experiment" not in field.get_text()
    assert field.find(id="field-open-model").get_text() == "Model details"


def test_protocol_distinguishes_pipeline_inputs_and_omits_button_instructions():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    panel = soup.find(id="panel-methods")
    text = panel.get_text()
    assert "What is shared across the runs?" not in text
    assert "A row" not in text
    assert "Use the information button" not in soup.get_text()
    assert "Reference labels are not supplied at inference" in text
    assert "Matthew Harris checked all test annotations" in text
    heading = panel.find("h3", string="Inputs and processing by technique")
    table = heading.find_next("table")
    assert len(table.select("tbody tr")) == 6
    assert "EvidenceLab" in table.get_text()
    assert "Heading refinement" in table.get_text()
    assert "Vision models with document context" in table.get_text()


def test_headings_recovered_is_visible_without_a_diagnostic_toggle():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    assert soup.find(id="show-diagnostics") is None
    assert "show-diagnostics" not in soup.get_text()
    headers = soup.select(".league-table th")
    assert headers[7].get_text().startswith("Headings recovered")
    css = (REPO / "docs/report-tabs.css").read_text()
    assert ":nth-child(8)" not in css
    assert "show-diagnostics" not in (REPO / "docs/report-tabs.js").read_text()


def test_introduction_owns_the_opening_and_both_article_diagrams():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    main = soup.find("main")
    assert main.find("p", recursive=False) is None
    intro = soup.find(id="panel-intro")
    assert "World Food Programme (WFP) evaluation reports" in intro.get_text()
    assert "I started" not in soup.get_text()
    assert "This benchmark measures extraction" not in soup.get_text()
    assert "invented examples, not model outputs" not in intro.get_text()
    images = intro.find_all("img")
    assert [image["src"] for image in images] == ["heading-relevance.png", "heading-classification.png"]
    for image in images:
        assert image.get("alt")
        assert (REPO / "outputs/report" / image["src"]).read_bytes() == (
            REPO / "docs/images" / image["src"]
        ).read_bytes()
    assert soup.select_one('[role="tab"]').get_text() == "Introduction"


def test_brand_fonts_are_bundled_and_styles_keep_responsive_tabs():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    styles = "\n".join(style.get_text() for style in soup.find_all("style"))
    brand = (REPO / "docs/report-brand.css").read_text()
    assert brand in styles
    assert "--primary: #4b778d" in brand
    assert "--text: #2c3e50" in brand
    fonts = sorted((REPO / "docs/fonts").glob("*.woff2"))
    assert len(fonts) == 4
    for font in fonts:
        assert f"url('fonts/{font.name}')" in brand
        assert font.read_bytes().startswith(b"wOF2")
        assert (REPO / "outputs/report/fonts" / font.name).read_bytes() == font.read_bytes()
    for family in ("open-sans", "poppins"):
        license_name = f"{family}-LICENSE.txt"
        assert (REPO / "outputs/report/fonts" / license_name).read_bytes() == (
            REPO / "docs/fonts" / license_name
        ).read_bytes()
    assert not soup.select('link[href*="fonts.googleapis.com"]')
    assert "repeat(7, minmax(0, 1fr))" in styles
    assert "repeat(2, minmax(0, 1fr))" in styles


def test_introduction_scope_matches_the_corpus_and_links_to_wfp():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    intro = soup.find(id="panel-intro")
    corpus = read_json(REPO / "configs/corpus.json")
    pages = read_json(REPO / "configs/audit_pages.json")
    gold = read_json(REPO / "configs/gold.json")
    assert len(corpus) == 4
    assert sum(len(value) for value in pages.values()) == 32
    assert sum(len(value) for value in gold.values()) == 77
    assert "77 reference headings on 32 selected pages" in intro.get_text()
    assert "in four World Food Programme" in intro.get_text()
    methods = read_json(REPO / "configs/report-methods.json")
    assert len(methods) == 36
    assert f"compared {len(methods)} configurations" in intro.get_text()
    assert len(intro.find("p").get_text().split()) < 55
    assert "that particular report" not in intro.get_text()
    assert "The study began" not in intro.get_text()
    link = intro.find("a", string="World Food Programme (WFP) evaluation reports")
    assert link["href"] == "https://www.wfp.org/publications?f%5B0%5D=publication_type%3A2146"
    for filename in ("supervised/corpus.json", "structure-v2/corpus.json"):
        training = read_json(REPO / "configs" / filename)
        fitted = {row["sha256"] for row in training if row["split"] in ("train", "validation")}
        assert not fitted.intersection(row["sha256"] for row in corpus)


def test_diagram_titles_are_text_headings_outside_the_images():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    intro = soup.find(id="panel-intro")
    titles = {
        "heading-relevance": "Headings help us find the passages that matter",
        "heading-classification": "Heading labels change the document structure",
    }
    for name, title in titles.items():
        image = intro.find("img", src=f"{name}.png")
        assert image.find_previous("h3").get_text() == title
        svg = BeautifulSoup((REPO / f"docs/images/{name}.svg").read_text(), "html.parser")
        visible_text = " ".join(node.get_text() for node in svg.find_all("text"))
        assert title not in visible_text
        assert "WFP" not in visible_text
        assert "ERP" in visible_text
        for path in ("README.md", "docs/experiment-notes.md", "docs/report-introduction.md"):
            source = (REPO / path).read_text()
            assert f"## {title}" in source
            assert source.index(title) < source.index(f"{name}.png")
