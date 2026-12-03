"""Granite Docling runner: model-card prompt, native heading levels and pinned weights."""

import json
import runpy
import sys
from types import SimpleNamespace

import pymupdf
import pytest

from pdf_heading_benchmark.cli import runner_command
from pdf_heading_benchmark.io import REPO, read_json

RUNNER = REPO / "scripts/runners/run_granite_docling.py"
PIN = read_json(REPO / "configs/field-candidates.json")["models"]["granite_docling_v2"]


class Deserializer:
    def deserialize_str(self, text):
        assert text.startswith("<doclang>")
        return SimpleNamespace(export_to_markdown=lambda: "## 1. Introduction\n\nBody text.\n\n### 1.1 Scope")


@pytest.fixture
def runner(monkeypatch):
    calls = []

    def stream_generate(model, processor, prompt, image, max_tokens, temperature):
        calls.append(dict(prompt=prompt, images=len(image), max_tokens=max_tokens, temperature=temperature))
        yield SimpleNamespace(text='<doclang><heading level="2">1. Introduction', generation_tokens=5)
        yield SimpleNamespace(text="</heading></doclang>", generation_tokens=model.tokens)

    core = SimpleNamespace(
        metal=SimpleNamespace(is_available=lambda: True),
        gpu="gpu",
        default_device=lambda: "gpu",
        get_peak_memory=lambda: 2e9,
        random=SimpleNamespace(seed=lambda value: None),
    )
    modules = {
        "mlx": SimpleNamespace(core=core),
        "mlx.core": core,
        "mlx_vlm": SimpleNamespace(load=lambda path: (path, "processor"), stream_generate=stream_generate),
        "mlx_vlm.prompt_utils": SimpleNamespace(
            apply_chat_template=lambda processor, config, prompt, num_images: f"chat:{prompt}:{num_images}"
        ),
        "docling_core": SimpleNamespace(),
        "docling_core.transforms": SimpleNamespace(),
        "docling_core.transforms.deserializer": SimpleNamespace(),
        "docling_core.transforms.deserializer.doclang": SimpleNamespace(DocLangDocDeserializer=Deserializer),
    }
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    return runpy.run_path(str(RUNNER)), calls


def page(runner, tokens):
    model = SimpleNamespace(config={}, tokens=tokens)
    with pymupdf.open() as pdf:
        pdf.new_page(width=595, height=842)
        return runner["process_page"](model, "processor", pdf, 1)


def test_page_uses_card_prompt_and_keeps_model_heading_levels(runner):
    functions, calls = runner
    record = page(functions, tokens=9)
    assert calls == [dict(prompt="chat:<doclang>:1", images=1, max_tokens=16384, temperature=0)]
    assert record["image_size"] == [1190, 1684]
    assert record["headings"] == [
        dict(page=1, title="1. Introduction", level=2),
        dict(page=1, title="1.1 Scope", level=3),
    ]
    assert record["regions"][0]["raw"].endswith("</heading></doclang>")
    assert record["tokens"] == 9 and not record["hit_token_limit"] and record["error"] is None


def test_page_reaching_the_output_budget_is_recorded(runner):
    assert page(runner[0], tokens=16384)["hit_token_limit"]


def test_weights_from_another_revision_are_rejected(runner, tmp_path):
    record = tmp_path / "granite-docling-v2-2b.download.json"
    args = SimpleNamespace(downloads=tmp_path)
    record.write_text(json.dumps(dict(PIN, revision="other", path="weights")))
    with pytest.raises(ValueError, match="declared model revision"):
        runner[0]["load_model"](args, PIN)
    record.write_text(json.dumps(dict(PIN, path="weights")))
    model, processor, seconds = runner[0]["load_model"](args, PIN)
    assert (model, processor) == ("weights", "processor") and seconds >= 0


def test_cli_runs_granite_in_its_own_pinned_environment(monkeypatch, tmp_path):
    step = read_json(REPO / "configs/methods.json")["granite_docling_v2"]["steps"][0]
    environment = REPO / "configs/environments/granite-docling.txt"
    assert str(environment) in runner_command(step)
    assert "mlx-vlm==0.8.1" in environment.read_text().splitlines()
    commands = []
    driver = runpy.run_path(str(REPO / step["script"]))
    monkeypatch.setitem(
        driver["main"].__globals__,
        "subprocess",
        SimpleNamespace(run=lambda command, check, env: commands.append(command)),
    )
    monkeypatch.setenv("PDF_BENCHMARK_DATA", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["driver", "granite_docling_v2"])
    driver["main"]()
    assert commands[1][1] == str(RUNNER)
    assert commands[1][2] == "granite_docling_v2"
