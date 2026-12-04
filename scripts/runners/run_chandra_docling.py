"""Chandra OCR 2 through Docling's own image-model pipeline and its chandra_ocr2 preset.

Requires configs/environments/chandra-docling.txt. Docling renders each page, sends its own
copy of Chandra's layout prompt, and turns the model's HTML into a Docling document. Each
report's audit pages go in as one small PDF, so Docling's adjustment of heading levels
across pages sees those pages only. Docling's own heading levels are scored unchanged.
Gold annotations are never loaded. Each invocation requires a fresh output folder.
"""

import argparse
import hashlib
import importlib.metadata
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import mlx.core as mx
import pymupdf
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
from docling.datamodel.stage_model_specs import EngineModelConfig
from docling.datamodel.vlm_engine_options import MlxVlmEngineOptions, VlmEngineType
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.pipeline.vlm_pipeline import VlmPipeline
from docling_core.types.doc.document import SectionHeaderItem, TitleItem

REPO = Path(__file__).resolve().parents[2]
PAGE_BREAK = "<!-- page break -->"
CANDIDATE = "chandra2_docling"
PRESET = "chandra_ocr2"
PACKAGES = ("docling", "docling-core", "mlx", "mlx-vlm", "transformers", "pymupdf")


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preset_options(pin):
    """Docling's preset, with the pinned original weights in place of its 8-bit Mac copy."""
    options = VlmConvertOptions.from_preset(PRESET, engine_options=MlxVlmEngineOptions())
    shipped = options.model_spec.engine_overrides[VlmEngineType.MLX]
    options.model_spec.engine_overrides[VlmEngineType.MLX] = EngineModelConfig(
        repo_id=pin["repo"], revision=pin["revision"], min_engine_version=shipped.min_engine_version
    )
    return options


def weights_folder(args, pin):
    """Expose the downloaded revision under the folder name Docling looks for."""
    record = read(args.downloads / (pin["repo"].split("/")[-1] + ".download.json"))
    if any(record[k] != pin[k] for k in ("repo", "revision")):
        raise ValueError("Downloaded weights differ from the declared model revision")
    folder = args.output / "weights"
    folder.mkdir()
    (folder / pin["repo"].replace("/", "--")).symlink_to(record["path"], target_is_directory=True)
    return folder


def load_converter(args, pin):
    if not mx.metal.is_available() or mx.default_device() != mx.gpu:
        raise RuntimeError("Metal GPU required; no CPU recognition fallback")
    options = VlmPipelineOptions(vlm_options=preset_options(pin), artifacts_path=weights_folder(args, pin))
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_cls=VlmPipeline, pipeline_options=options)}
    )
    started = time.perf_counter()
    converter.initialize_pipeline(InputFormat.PDF)
    return converter, time.perf_counter() - started


def docling_headings(document, position, page):
    """Headings on one page, at the level Docling gives them: a title is level 1."""
    return [
        dict(page=page, title=item.text, level=1 if isinstance(item, TitleItem) else item.level)
        for item in document.texts
        if isinstance(item, (TitleItem, SectionHeaderItem)) and item.prov[0].page_no == position
    ]


def page_texts(document, count):
    """Docling's Markdown for the whole document, cut at its page breaks.

    Exporting one page at a time leaves out lists and footnotes, so the whole document is
    exported once.
    """
    texts = document.export_to_markdown(page_break_placeholder=PAGE_BREAK).split(PAGE_BREAK)
    if len(texts) != count:
        raise RuntimeError(f"Docling exported {len(texts)} pages of text for {count} pages")
    return texts


def page_record(result, position, page, text, shared_seconds, token_limit):
    response = result.pages[position - 1].predictions.vlm_response
    return dict(
        page=page,
        text=text,
        regions=[dict(raw=response.text, stop_reason=str(response.stop_reason.value))],
        headings=docling_headings(result.document, position, page),
        seconds=response.generation_time + shared_seconds,
        generation_seconds=response.generation_time,
        tokens=response.num_tokens,
        timeout=False,
        hit_token_limit=response.num_tokens >= token_limit,
        error=None,
        peak_mlx_memory_gb=mx.get_peak_memory() / 1e9,
    )


def convert_report(converter, args, key, selected, token_limit):
    """Convert one report's audit pages as a single small PDF; return one record per page."""
    subset = args.output / "inputs" / f"{key}.pdf"
    subset.parent.mkdir(exist_ok=True)
    with pymupdf.open(args.input_data / "corpus" / f"{key}.pdf") as doc:
        doc.select([page - 1 for page in selected])
        doc.save(subset)
    started = time.perf_counter()
    result = converter.convert(subset)
    elapsed = time.perf_counter() - started
    if result.status != ConversionStatus.SUCCESS:
        raise RuntimeError(f"Docling did not finish {key}: {result.status}")
    generation = sum(page.predictions.vlm_response.generation_time for page in result.pages)
    shared = (elapsed - generation) / len(selected)
    texts = page_texts(result.document, len(selected))
    return [
        page_record(result, position, page, texts[position - 1], shared, token_limit)
        for position, page in enumerate(selected, start=1)
    ]


def protocol(args, pins, pages, options):
    spec = options.model_spec
    return dict(
        created_at=datetime.now(UTC).isoformat(),
        candidate=CANDIDATE,
        models=pins,
        pages=pages,
        smoke=args.smoke,
        docling_preset=PRESET,
        prompt=spec.prompt,
        page_image_scale=options.scale,
        max_tokens=spec.max_new_tokens,
        temperature=spec.temperature,
        page_concurrency=1,
        recognition_device=str(mx.default_device()),
        device_info=mx.device_info(),
        source_sha256={str(Path(__file__).relative_to(REPO)): digest(Path(__file__))},
        input_sha256={key: digest(args.input_data / "corpus" / f"{key}.pdf") for key in pages},
        packages={name: importlib.metadata.version(name) for name in PACKAGES},
        scope="Docling page rendering, MLX recognition and document assembly; load recorded separately. "
        "Page seconds are that page's recognition time plus an equal share of the report's remaining time. "
        "Original weights, not Docling's 8-bit copy. Docling sets no page timeout.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", choices=[CANDIDATE])
    parser.add_argument("--input-data", type=Path, required=True)
    parser.add_argument("--downloads", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="One non-audit cover page; no score import")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    pins = read(REPO / "configs/field-candidates.json")["models"]
    pages = {"targeting": [1]} if args.smoke else read(REPO / "configs/audit_pages.json")
    options = preset_options(pins[CANDIDATE])
    write(args.output / "protocol.json", protocol(args, pins, pages, options))
    converter, load_seconds = load_converter(args, pins[CANDIDATE])
    predictions, totals = {}, []
    for key, selected in pages.items():
        records = convert_report(converter, args, key, selected, options.model_spec.max_new_tokens)
        for record in records:
            write(args.output / key / f"{record['page']}.json", record)
            print(
                "DONE", key, record["page"], round(record["seconds"], 2), len(record["headings"]), flush=True
            )
        predictions[key] = [heading for record in records for heading in record["headings"]]
        totals.extend(records)
        mx.clear_cache()
    write(args.output / "predictions.json", predictions)
    write(
        args.output / "timing.json",
        dict(
            load_seconds=load_seconds,
            seconds=sum(r["seconds"] for r in totals),
            pages=len(totals),
            errors=0,
            timeouts=0,
            token_limits=sum(r["hit_token_limit"] for r in totals),
        ),
    )


if __name__ == "__main__":
    main()
