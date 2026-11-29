"""Published method links must open the code readers are instructed to clone."""

import re
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

from pdf_heading_benchmark.io import REPO


def test_report_repository_links_use_the_documented_checkout_and_existing_paths():
    prefix = "https://github.com/dividor/pdf-heading-benchmark/"
    branch = "main/"
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    urls = {a["href"] for a in soup.select("a[href]") if a["href"].startswith(prefix)}
    assert len(urls) > 30
    assert not [url for url in urls if "/codex/" in url]
    for url in urls:
        suffix = url.removeprefix(prefix)
        if suffix.startswith(("blob/", "tree/")):
            reference = suffix.split("/", 1)[1]
            if reference.startswith(branch):
                relative = reference.removeprefix(branch)
            else:
                revision, relative = reference.split("/", 1)
                assert re.fullmatch(r"[0-9a-f]{7,40}", revision), url
            path = unquote(urlsplit(relative).path)
            assert (REPO / path).exists(), url
    for link in soup.select("table.league-table tbody tr td:nth-child(6) a"):
        assert link["href"].startswith(prefix + "blob/" + branch)
    readme = (REPO / "README.md").read_text()
    assert "git clone https://github.com/dividor/pdf-heading-benchmark.git" in readme
    assert "git clone --branch" not in readme


def test_no_committed_page_links_to_a_feature_branch():
    """Links must survive branch deletion, so they point at main or a pinned commit."""
    pattern = re.compile(
        r"dividor/pdf-heading-benchmark/(?:blob|tree)/(?!main[/\"#)\s]|[0-9a-f]{7,40}/)[^\s\"')]*"
    )
    folders = [REPO / name for name in ("docs", "outputs", "configs", "src", "scripts")]
    files = [REPO / "README.md", *(p for folder in folders for p in folder.rglob("*") if p.is_file())]
    found = []
    for path in files:
        if path.name.startswith("._") or path.suffix not in {".md", ".html", ".json", ".py", ".js"}:
            continue
        found += [f"{path.relative_to(REPO)}: {match}" for match in pattern.findall(path.read_text())]
    assert found == []
