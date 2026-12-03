"""Granite Docling V2 2B whole-page trial through MLX, following its model card.

Requires configs/environments/granite-docling.txt. Each page image becomes DocLang;
docling-core converts DocLang to Markdown, whose heading tokens are scored unchanged.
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
from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
from mlx_vlm import load, stream_generate
from mlx_vlm.prompt_utils import apply_chat_template

from pdf_heading_benchmark.field_output import markdown_headings

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = "granite_docling_v2"
PROMPT = "<doclang>"
RENDER_DPI = 144
MAX_TOKENS = 16384
PACKAGES = ("mlx", "mlx-vlm", "transformers", "pymupdf", "docling-core")


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def recognize(model, processor, image):
    prompt = apply_chat_template(processor, model.config, PROMPT, num_images=1)
    started = time.perf_counter()
    text, tokens, timeout = "", 0, False
    for chunk in stream_generate(
        model, processor, prompt, image=[image], max_tokens=MAX_TOKENS, temperature=0
    ):
        text += chunk.text
        tokens = chunk.generation_tokens
        if time.perf_counter() - started > 600:
            timeout = True
            break
    return dict(
        raw=text,
        tokens=tokens,
        timeout=timeout,
        hit_token_limit=tokens >= MAX_TOKENS,
        generation_seconds=time.perf_counter() - started,
    )


def process_page(model, processor, doc, page):
    started = time.perf_counter()
    image = doc[page - 1].get_pixmap(matrix=pymupdf.Matrix(RENDER_DPI / 72, RENDER_DPI / 72)).pil_image()
    record = recognize(model, processor, image)
    text = DocLangDocDeserializer().deserialize_str(record["raw"]).export_to_markdown()
    return dict(
        page=page,
        image_size=list(image.size),
        text=text,
        regions=[record],
        headings=markdown_headings(text, page),
        seconds=time.perf_counter() - started,
        tokens=record["tokens"],
        timeout=record["timeout"],
        hit_token_limit=record["hit_token_limit"],
        error=None,
        peak_mlx_memory_gb=mx.get_peak_memory() / 1e9,
    )


def protocol(args, pins, pages):
    return dict(
        created_at=datetime.now(UTC).isoformat(),
        candidate=CANDIDATE,
        models=pins,
        pages=pages,
        smoke=args.smoke,
        prompt=PROMPT,
        render_dpi=RENDER_DPI,
        max_tokens=MAX_TOKENS,
        temperature=0,
        seed=42,
        page_concurrency=1,
        recognition_device=str(mx.default_device()),
        device_info=mx.device_info(),
        source_sha256={str(Path(__file__).relative_to(REPO)): digest(Path(__file__))},
        input_sha256={key: digest(args.input_data / "corpus" / f"{key}.pdf") for key in pages},
        packages={name: importlib.metadata.version(name) for name in PACKAGES},
        scope="Rendering, MLX recognition and docling-core DocLang-to-Markdown conversion; "
        "load recorded separately. Original weights, no quantization or speculative decoding.",
    )


def load_model(args, pin):
    if not mx.metal.is_available() or mx.default_device() != mx.gpu:
        raise RuntimeError("Metal GPU required; no CPU recognition fallback")
    record = read(args.downloads / (pin["repo"].split("/")[-1] + ".download.json"))
    if any(record[k] != pin[k] for k in ("repo", "revision")):
        raise ValueError("Downloaded weights differ from the declared model revision")
    started = time.perf_counter()
    model, processor = load(record["path"])
    mx.random.seed(42)
    return model, processor, time.perf_counter() - started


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
    write(args.output / "protocol.json", protocol(args, pins, pages))
    model, processor, load_seconds = load_model(args, pins[CANDIDATE])
    predictions, totals = {}, []
    for key, selected in pages.items():
        predictions[key] = []
        with pymupdf.open(args.input_data / "corpus" / f"{key}.pdf") as doc:
            for page in selected:
                record = process_page(model, processor, doc, page)
                write(args.output / key / f"{page}.json", record)
                predictions[key].extend(record["headings"])
                totals.append(record)
                print("DONE", key, page, round(record["seconds"], 2), len(record["headings"]), flush=True)
                mx.clear_cache()
    write(args.output / "predictions.json", predictions)
    write(
        args.output / "timing.json",
        dict(
            load_seconds=load_seconds,
            seconds=sum(r["seconds"] for r in totals),
            pages=len(totals),
            errors=0,
            timeouts=sum(r["timeout"] for r in totals),
            token_limits=sum(r["hit_token_limit"] for r in totals),
        ),
    )


if __name__ == "__main__":
    main()
