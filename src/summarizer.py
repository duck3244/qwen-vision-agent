import torch

import config
from src.model_loader import get_model
from src.utils import logger


def _load_prompt() -> str:
    prompt_file = config.PROMPTS_DIR / "summary.txt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8").strip()
    return (
        "Based on the following search results, provide a comprehensive summary.\n\n"
        "Original query: {query}\n\nSearch results:\n{results}\n\n"
        "Provide a clear summary in Korean."
    )


def _format_results(results: list[dict]) -> str:
    parts = []
    for i, r in enumerate(results, 1):
        parts.append(f"{i}. [{r['title']}]({r['url']})\n   {r['snippet']}")
    return "\n\n".join(parts)


def summarize(query: str, search_results: list[dict]) -> str:
    """검색 결과를 종합하여 요약 생성."""
    if not search_results:
        return "검색 결과가 없어 요약을 생성할 수 없습니다."

    model, processor = get_model()
    prompt_template = _load_prompt()
    prompt_text = prompt_template.format(
        query=query,
        results=_format_results(search_results),
    )

    messages = [{"role": "user", "content": prompt_text}]

    chat_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True,
    )
    inputs = processor(text=chat_text, return_tensors="pt").to(model.device)

    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=config.SUMMARY_MAX_TOKENS,
        )

    input_len = inputs["input_ids"].shape[-1]
    summary = processor.decode(output_ids[0][input_len:], skip_special_tokens=True)
    logger.info("Summary generated (%d chars)", len(summary))
    return summary.strip()
