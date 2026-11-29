"""Fixed, label-free inputs for the single-image Qwen speed experiment."""

from pdf_heading_benchmark.llm_prompt import TEXT_MEMORY, page_instruction

INSTRUCTION = page_instruction(TEXT_MEMORY)


def content(page: int, native: str, outline: str, tags: str, memory: str) -> str:
    """Preserve all document text context; reduce only image resolution/history."""
    return (
        INSTRUCTION
        + "\nFULL-DOCUMENT CANDIDATE OUTLINE:\n"
        + outline
        + "\nAUTHOR-PROVIDED PDF HEADING TAGS:\n"
        + tags
        + "\nPREVIOUS PREDICTIONS (TEXT MEMORY):\n"
        + memory
        + f"\nCURRENT PAGE: {page}; image 1\nNATIVE PAGE TEXT:\n"
        + native
    )
