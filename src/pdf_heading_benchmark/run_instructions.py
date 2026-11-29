"""Show the actual entry point, working directory and output locations for each row."""

from html import escape

from pdf_heading_benchmark.io import REPO, read_json

REMOTE = "https://github.com/dividor/pdf-heading-benchmark/blob/codex/full-method-verification/"
SETUP = """cd /absolute/path/to/pdf-heading-benchmark
uv sync --locked
export PDF_BENCHMARK_DATA="$PWD/../pdf-heading-benchmark-data"
uv run pdf-headings download"""
FOLDER = (
    "Run from the repository root: the pdf-heading-benchmark folder containing pyproject.toml, "
    "configs/ and scripts/. Replace the example checkout path below with yours. "
    "Keep PDFs, model weights and full outputs in the external data folder."
)


def instructions(method: str) -> dict:
    """Require a reviewed recipe; never invent a command for an unsupported method."""
    recipe = read_json(REPO / "configs/run-instructions.json")[method]
    links = [
        ("Install the repository", "README.md#recalculate-the-published-scores"),
        ("Setup for this configuration", recipe["guide"]),
        ("Driver", recipe["driver"]),
        ("Download and verify PDFs", "src/pdf_heading_benchmark/corpus.py"),
        ("Read PDF and call the model", recipe["input"]),
        ("Read model output", recipe["decoder"]),
        ("Score predictions", recipe["scorer"]),
        ("Validation status", "docs/validation.md"),
    ]
    if recipe["driver"] == "src/pdf_heading_benchmark/cli.py":
        links.append(("Driver arguments and execution order", "configs/methods.json"))
    links.extend(("Execution step: " + path.rsplit("/", 1)[-1], path) for path in recipe["steps"])
    for _, path in links:
        if not (REPO / path.split("#", 1)[0]).is_file():
            raise ValueError(f"Run instructions link to a missing file: {path}")
    return {**recipe, "links": links}


def run_html(method: str) -> str:
    recipe = instructions(method)
    links = "".join(
        f'<li><a href="{REMOTE}{escape(path, quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">{escape(label)}</a></li>'
        for label, path in recipe["links"]
    )
    commands = "\n".join(recipe["commands"])
    return (
        '<details class="technique-run"><summary>Run this configuration</summary>'
        f"<p>{FOLDER}</p><pre><code>{escape(SETUP)}</code></pre>"
        f"<p><strong>Before running:</strong> {escape(recipe['prerequisites'])}</p>"
        f"<pre><code>{escape(commands)}</code></pre>"
        f"<p><strong>Output folder:</strong> {escape(recipe['outputs'])}</p>"
        f'<ul class="run-links">{links}</ul></details>'
    )


def run_markdown(method: str) -> str:
    recipe = instructions(method)
    commands = "\n".join(recipe["commands"])
    links = "\n".join(f"- [{label}]({REMOTE}{path})" for label, path in recipe["links"])
    return (
        "\n<details><summary>Run this configuration</summary>\n\n"
        f"{FOLDER}\n\n```bash\n{SETUP}\n```\n\n"
        f"**Before running:** {recipe['prerequisites']}\n\n```bash\n{commands}\n```\n\n"
        f"**Output folder:** {recipe['outputs']}\n\n{links}\n\n</details>\n"
    )
