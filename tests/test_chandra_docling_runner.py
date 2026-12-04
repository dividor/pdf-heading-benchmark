"""Chandra-through-Docling runner: Docling's preset, pinned weights and Docling's own levels."""

import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from pdf_heading_benchmark.cli import runner_command
from pdf_heading_benchmark.io import REPO, read_json

RUNNER = REPO / "scripts/runners/run_chandra_docling.py"
PIN = read_json(REPO / "configs/field-candidates.json")["models"]["chandra2_docling"]
TOKEN_LIMIT = 12384


class Title:
    def __init__(self, text, position):
        self.text, self.prov = text, [SimpleNamespace(page_no=position)]


class Section:
    def __init__(self, text, position, level):
        self.text, self.prov, self.level = text, [SimpleNamespace(page_no=position)], level


def response(tokens):
    return SimpleNamespace(
        text="<h1>raw</h1>", generation_time=2.0, num_tokens=tokens, stop_reason=SimpleNamespace(value="eos")
    )


class Converter:
    """Stands in for Docling: two pages, a title and two section headings."""

    status = "success"
    page_breaks = 1

    def __init__(self, format_options=None):
        self.format_options, self.converted = format_options, []

    def initialize_pipeline(self, kind):
        self.initialized = kind

    def convert(self, path):
        self.converted.append(Path(path))
        texts = [Title("Report", 1), Section("1 Introduction", 1, 1), Section("1.1 Scope", 2, 2)]
        document = SimpleNamespace(
            texts=texts,
            export_to_markdown=lambda page_break_placeholder: (
                "text of page 1" + page_break_placeholder * self.page_breaks + "text of page 2"
            ),
        )
        pages = [
            SimpleNamespace(predictions=SimpleNamespace(vlm_response=response(tokens)))
            for tokens in (40, TOKEN_LIMIT)
        ]
        return SimpleNamespace(status=self.status, document=document, pages=pages)


class Options(SimpleNamespace):
    @classmethod
    def from_preset(cls, name, engine_options):
        shipped = SimpleNamespace(repo_id="eight-bit/copy", revision="x", min_engine_version="0.6.17")
        spec = SimpleNamespace(
            engine_overrides={"mlx": shipped},
            prompt="layout prompt",
            max_new_tokens=TOKEN_LIMIT,
            temperature=0.0,
        )
        return cls(preset=name, model_spec=spec, scale=2.0)


@pytest.fixture
def runner(monkeypatch):
    core = SimpleNamespace(
        metal=SimpleNamespace(is_available=lambda: True),
        gpu="gpu",
        default_device=lambda: "gpu",
        get_peak_memory=lambda: 2e9,
        clear_cache=lambda: None,
    )
    document = SimpleNamespace(SectionHeaderItem=Section, TitleItem=Title)
    modules = {
        "mlx": SimpleNamespace(core=core),
        "mlx.core": core,
        "docling": SimpleNamespace(),
        "docling.datamodel": SimpleNamespace(),
        "docling.datamodel.base_models": SimpleNamespace(
            ConversionStatus=SimpleNamespace(SUCCESS="success"), InputFormat=SimpleNamespace(PDF="pdf")
        ),
        "docling.datamodel.pipeline_options": SimpleNamespace(
            VlmConvertOptions=Options, VlmPipelineOptions=SimpleNamespace
        ),
        "docling.datamodel.stage_model_specs": SimpleNamespace(EngineModelConfig=SimpleNamespace),
        "docling.datamodel.vlm_engine_options": SimpleNamespace(
            MlxVlmEngineOptions=SimpleNamespace, VlmEngineType=SimpleNamespace(MLX="mlx")
        ),
        "docling.document_converter": SimpleNamespace(
            DocumentConverter=Converter, PdfFormatOption=SimpleNamespace
        ),
        "docling.pipeline": SimpleNamespace(),
        "docling.pipeline.vlm_pipeline": SimpleNamespace(VlmPipeline="pipeline"),
        "docling_core": SimpleNamespace(),
        "docling_core.types": SimpleNamespace(),
        "docling_core.types.doc": SimpleNamespace(),
        "docling_core.types.doc.document": document,
    }
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    return runpy.run_path(str(RUNNER))


def arguments(tmp_path):
    corpus = tmp_path / "data/corpus"
    corpus.mkdir(parents=True)
    with pymupdf.open() as pdf:
        for _ in range(12):
            pdf.new_page()
        pdf.save(corpus / "targeting.pdf")
    output = tmp_path / "run"
    output.mkdir()
    return SimpleNamespace(input_data=tmp_path / "data", downloads=tmp_path, output=output)


def test_preset_keeps_docling_settings_but_uses_the_pinned_original_weights(runner):
    options = runner["preset_options"](PIN)
    weights = options.model_spec.engine_overrides["mlx"]
    assert options.preset == "chandra_ocr2"
    assert (weights.repo_id, weights.revision) == (PIN["repo"], PIN["revision"])
    assert weights.min_engine_version == "0.6.17"


def test_report_pages_go_in_as_one_pdf_and_docling_levels_are_kept(runner, tmp_path):
    args, converter = arguments(tmp_path), Converter()
    first, second = runner["convert_report"](converter, args, "targeting", [7, 11], TOKEN_LIMIT)
    with pymupdf.open(converter.converted[0]) as subset:
        assert len(subset) == 2
    assert first["headings"] == [
        dict(page=7, title="Report", level=1),
        dict(page=7, title="1 Introduction", level=1),
    ]
    assert second["headings"] == [dict(page=11, title="1.1 Scope", level=2)]
    assert (first["text"], second["text"]) == ("text of page 1", "text of page 2")
    assert first["regions"] == [dict(raw="<h1>raw</h1>", stop_reason="eos")]
    assert not first["hit_token_limit"] and second["hit_token_limit"]
    # Page times add up to the report's measured conversion time, which is near zero here.
    assert first["generation_seconds"] == 2.0
    assert first["seconds"] + second["seconds"] == pytest.approx(0, abs=1)


def test_an_unfinished_conversion_stops_the_run(runner, tmp_path):
    converter = Converter()
    converter.status = "partial_success"
    with pytest.raises(RuntimeError, match="did not finish targeting"):
        runner["convert_report"](converter, arguments(tmp_path), "targeting", [7, 11], TOKEN_LIMIT)


def test_page_text_that_does_not_split_into_the_pages_stops_the_run(runner, tmp_path):
    converter = Converter()
    converter.page_breaks = 0
    with pytest.raises(RuntimeError, match="1 pages of text for 2 pages"):
        runner["convert_report"](converter, arguments(tmp_path), "targeting", [7, 11], TOKEN_LIMIT)


def test_weights_from_another_revision_are_rejected(runner, tmp_path):
    args = arguments(tmp_path)
    record = tmp_path / "chandra-ocr-2.download.json"
    record.write_text(json.dumps(dict(PIN, revision="other", path=str(tmp_path))))
    with pytest.raises(ValueError, match="declared model revision"):
        runner["weights_folder"](args, PIN)
    record.write_text(json.dumps(dict(PIN, path=str(tmp_path / "data"))))
    folder = runner["weights_folder"](args, PIN)
    assert (folder / "datalab-to--chandra-ocr-2").resolve() == (tmp_path / "data").resolve()


def test_cli_runs_chandra_through_docling_in_its_own_pinned_environment(monkeypatch, tmp_path):
    step = read_json(REPO / "configs/methods.json")["chandra2_docling"]["steps"][0]
    environment = REPO / "configs/environments/chandra-docling.txt"
    assert str(environment) in runner_command(step)
    assert "docling[vlm]==2.156.0" in environment.read_text().splitlines()
    commands = []
    driver = runpy.run_path(str(REPO / step["script"]))
    monkeypatch.setitem(
        driver["main"].__globals__,
        "subprocess",
        SimpleNamespace(run=lambda command, check, env: commands.append(command)),
    )
    monkeypatch.setenv("PDF_BENCHMARK_DATA", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["driver", "chandra2_docling"])
    driver["main"]()
    assert commands[1][1] == str(RUNNER)
    assert commands[1][2] == "chandra2_docling"
