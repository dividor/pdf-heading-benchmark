"""Keep per-method run recipes connected to real drivers and rendered dialogs."""

import json
import shlex
import subprocess
from unittest.mock import patch

import pytest
from bs4 import BeautifulSoup

from pdf_heading_benchmark.cli import run_method
from pdf_heading_benchmark.io import REPO, read_json
from pdf_heading_benchmark.run_instructions import SETUP, instructions, run_html, run_markdown

RECIPES = read_json(REPO / "configs/run-instructions.json")


@pytest.mark.parametrize("method", RECIPES)
def test_recipe_links_commands_and_rendering(method):
    recipe = instructions(method)
    shell = SETUP + "\n" + "\n".join(recipe["commands"])
    subprocess.run(["bash", "-n"], input=shell, text=True, check=True)
    soup = BeautifulSoup(run_html(method), "html.parser")
    blocks = soup.select("pre code")
    assert blocks[0].get_text() == SETUP
    assert blocks[1].get_text() == "\n".join(recipe["commands"])
    assert "pyproject.toml" in soup.get_text()
    assert "Output folder:" in soup.get_text()
    assert "Run this configuration" in run_markdown(method)
    assert "\n".join(recipe["commands"]) in run_markdown(method)
    for _, path in recipe["links"]:
        assert (REPO / path.split("#", 1)[0]).is_file()
    for command in recipe["commands"]:
        for argument in shlex.split(command):
            if argument.startswith("scripts/") and argument.endswith(".py"):
                assert (REPO / argument).is_file()


@pytest.mark.parametrize(
    "method",
    [
        key
        for key, value in RECIPES.items()
        if any(c.startswith("uv run pdf-headings run ") for c in value["commands"])
    ],
)
def test_cli_recipe_invokes_the_declared_execution_steps(method, tmp_path):
    commands = RECIPES[method]["commands"]
    cli_methods = [shlex.split(c)[4] for c in commands if c.startswith("uv run pdf-headings run ")]
    for configured in cli_methods:
        assert configured == method
        (tmp_path / "corpus").mkdir()
        (tmp_path / "corpus/manifest.json").write_text(
            json.dumps([{"id": "example", "path": str(tmp_path / "example.pdf")}])
        )
        steps = read_json(REPO / "configs/methods.json")[method]["steps"]
        assert steps
        with patch("pdf_heading_benchmark.cli.subprocess.run") as launch:
            run_method(method, tmp_path)
        assert len(launch.call_args_list) == len(steps)
        for call, step in zip(launch.call_args_list, steps, strict=True):
            argv = call.args[0]
            assert str(REPO / step["script"]) in argv
            for argument in step["args"]:
                assert argument in argv
            if step["per_document"]:
                assert argv[-2:] == [str(tmp_path / "example.pdf"), str(tmp_path / "results/example")]
            assert call.kwargs["cwd"] == REPO
            assert call.kwargs["env"]["PDF_BENCHMARK_DATA"] == str(tmp_path)


def test_every_visible_method_has_run_instructions_at_bottom():
    soup = BeautifulSoup((REPO / "outputs/report/index.html").read_text(), "html.parser")
    dialogs = soup.select('.technique-dialog[id^="technique-"]')
    assert len(dialogs) == 36
    for dialog in dialogs:
        key = dialog["id"].removeprefix("technique-")
        block = dialog.select_one(".technique-run")
        assert block is not None
        assert block.find_next_sibling("p")["class"] == ["technique-footnote"]
        assert instructions(key)["driver"] in str(block)
        assert key.replace("_", "-") in (REPO / "outputs/report/method-records.md").read_text()
    markdown = (REPO / "outputs/report/league_table.md").read_text()
    assert markdown.count("<summary>Run this configuration</summary>") == len(dialogs)


def test_paid_commands_are_explicit_and_have_dry_run_first():
    for method in ("mistral_ocr3_api", "azure_layout_api", "google_layout_api"):
        recipe = instructions(method)
        dry, paid = recipe["commands"][1:3]
        assert "--execute" not in dry
        assert paid == dry + " --max-pages 32 --max-usd 1 --execute"
        assert "incurs charges" in recipe["prerequisites"]
        assert recipe["driver"] == "scripts/runners/run_api_benchmark.py"
        assert recipe["decoder"] == "scripts/runners/hosted_clients.py"


def test_trained_method_links_to_prediction_instead_of_training_only():
    recipe = instructions("structure_precision")
    assert recipe["driver"] == "src/pdf_heading_benchmark/cli.py"
    assert "scripts/runners/run_precision.py" in recipe["steps"]
    assert recipe["input"] == "src/pdf_heading_benchmark/precision_inference.py"
    assert "PDF_HEADING_PRECISION_RUN" in "\n".join(recipe["commands"])
    assert "trees.json" in "\n".join(instructions("supervised_extra_trees")["commands"])


def test_unknown_method_and_missing_source_fail(monkeypatch):
    with pytest.raises(KeyError):
        instructions("not-a-method")
    recipe = {**RECIPES["chandra2_mlx"], "driver": "missing.py"}
    monkeypatch.setattr("pdf_heading_benchmark.run_instructions.read_json", lambda _: {"example": recipe})
    with pytest.raises(ValueError, match="missing file"):
        instructions("example")
