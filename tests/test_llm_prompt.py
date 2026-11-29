"""Every instructed language-model row shares one neutral instruction."""

import importlib
import sys
from types import ModuleType

import pytest

from pdf_heading_benchmark.compact_prompt import INSTRUCTION as SINGLE_IMAGE
from pdf_heading_benchmark.llm_prompt import CORE, candidate_instruction, page_instruction

# Rules the reference labels follow. Telling a model these would favour it over tools that are not told.
LABELLING_RULES = (
    "executive summary",
    "annex",
    "chapter",
    "cover",
    "running header",
    "footer",
    "caption",
    "table cell",
    "sidebar",
    "lead-in",
    "contents",
    "toc",
    "numbered",
    "wfp",
)


@pytest.fixture
def runner_prompts(monkeypatch):
    for name in ("mlx", "mlx.core", "mlx_vlm", "mlx_vlm.prompt_utils", "pymupdf"):
        if name not in sys.modules or name.startswith("mlx"):
            monkeypatch.setitem(sys.modules, name, ModuleType(name))
    sys.modules["mlx_vlm"].load = sys.modules["mlx_vlm"].stream_generate = None
    sys.modules["mlx_vlm.prompt_utils"].apply_chat_template = None
    for name in ("run_qwen_ids", "run_qwen_visual_memory"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    visual = importlib.import_module("run_qwen_visual_memory").INSTRUCTION
    candidates = importlib.import_module("run_qwen_ids").PROMPT
    yield visual, candidates
    for name in ("run_qwen_ids", "run_qwen_visual_memory"):
        sys.modules.pop(name, None)


def test_all_instructed_rows_share_the_same_core_wording(runner_prompts):
    visual, candidates = runner_prompts
    for prompt in (SINGLE_IMAGE, visual, candidates):
        assert CORE in prompt
    assert candidates == candidate_instruction()
    assert visual.split(CORE)[0] == SINGLE_IMAGE.split(CORE)[0] == page_instruction("").split(CORE)[0]


def test_no_prompt_states_a_labelling_rule(runner_prompts):
    for prompt in (SINGLE_IMAGE, *runner_prompts):
        lowered = prompt.lower()
        assert [rule for rule in LABELLING_RULES if rule in lowered] == []
