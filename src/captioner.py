import torch
from PIL import Image
from qwen_vl_utils import process_vision_info

import config
from src.model_loader import get_model
from src.utils import logger


def _load_prompt() -> str:
    prompt_file = config.PROMPTS_DIR / "caption.txt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8").strip()
    return "Describe this image in detail."


def generate_caption(image: Image.Image) -> str:
    """이미지에서 캡션을 생성."""
    model, processor = get_model()
    prompt_text = _load_prompt()

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": prompt_text},
            ],
        }
    ]

    chat_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True,
    )
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(
        text=chat_text,
        images=image_inputs,
        videos=video_inputs,
        return_tensors="pt",
    ).to(model.device)

    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=config.CAPTION_MAX_TOKENS,
        )

    input_len = inputs["input_ids"].shape[-1]
    caption = processor.decode(output_ids[0][input_len:], skip_special_tokens=True)
    logger.info("Caption generated: %s", caption[:100])
    return caption.strip()
