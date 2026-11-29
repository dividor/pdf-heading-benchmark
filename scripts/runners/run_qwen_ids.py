"""Generic local hierarchy inference on a full document's heading candidates.

Shared neutral prompt, no labelling rules, no reference labels or page images.
Input/output IDs preserve original parser text. Null rejects non-headings.
"""

import importlib.metadata
import json
import re
import sys
import time

import mlx.core as mx
from mlx_vlm import load, stream_generate
from mlx_vlm.prompt_utils import apply_chat_template
from runtime import ROOT, sha256, source_sha256

from pdf_heading_benchmark.llm_prompt import candidate_instruction

PROMPT = candidate_instruction()


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "pymupdf4llm"
    info = json.loads((ROOT / "models/qwen_revision.json").read_text())
    start = time.perf_counter()
    model, processor = load(info["model"], revision=info["revision"])
    load_sec = time.perf_counter() - start
    mx.random.seed(42)
    for item in json.loads((ROOT / "corpus/manifest.json").read_text()):
        out = ROOT / "results" / item["id"]
        name = "qwen_ids_" + source
        if (out / f"{name}.headings.json").exists():
            continue
        records = json.loads((out / f"{source}.headings.json").read_text())
        text = PROMPT + json.dumps(
            [dict(id=f"h{i:04d}", page=h["page"], text=h["title"]) for i, h in enumerate(records)],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        prompt = apply_chat_template(processor, model.config, text, num_images=0, enable_thinking=False)
        begin = time.perf_counter()
        response = ""
        print("START", item["id"], source, len(records), flush=True)
        for gen in stream_generate(
            model, processor, prompt, max_tokens=4096, temperature=0, prefill_step_size=256
        ):
            response += gen.text
            if gen.generation_tokens % 200 == 0:
                print("TOKENS", item["id"], source, gen.generation_tokens, flush=True)
        raw = response.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        try:
            levels = json.loads(raw)
            if not isinstance(levels, dict) or set(levels) != {f"h{i:04d}" for i in range(len(records))}:
                raise ValueError("IDs missing, extra, or wrong JSON type")
            levels = [levels[f"h{i:04d}"] for i in range(len(records))]
            if not all(v is None or (type(v) is int and 1 <= v <= 20) for v in levels):
                raise ValueError("levels must be null or integers 1 through 20")
            status = "valid"
        except (ValueError, KeyError, TypeError) as exc:
            status = f"invalid: {exc}"
            levels = [None] * len(records)
        metadata = dict(
            **info,
            source=source,
            status=status,
            seconds=time.perf_counter() - begin,
            load_seconds=load_sec,
            tokens=gen.generation_tokens,
            prompt_tokens=gen.prompt_tokens,
            peak_memory=gen.peak_memory,
            finish_reason=gen.finish_reason,
            quantization="MLX 4-bit",
            mlx_vlm=importlib.metadata.version("mlx-vlm"),
            source_sha256=source_sha256(
                "scripts/runners/run_qwen_ids.py", "src/pdf_heading_benchmark/llm_prompt.py"
            ),
            input_sha256={
                name: sha256(ROOT / name)
                for name in (f"corpus/{item['id']}.pdf", f"results/{item['id']}/{source}.headings.json")
            },
            candidates=len(records),
        )
        (out / f"{name}.raw.json").write_text(
            json.dumps(dict(prompt=text, response=response, metadata=metadata), ensure_ascii=False, indent=2)
        )
        (out / f"{name}.run.json").write_text(json.dumps(metadata, indent=2))
        predicted = [
            dict(h, level=level) for h, level in zip(records, levels, strict=False) if level is not None
        ]
        (out / f"{name}.headings.json").write_text(json.dumps(predicted, ensure_ascii=False, indent=2))
        print("DONE", item["id"], metadata["seconds"], status, len(predicted), flush=True)
        mx.clear_cache()


if __name__ == "__main__":
    main()
