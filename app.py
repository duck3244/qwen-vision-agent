import gradio as gr
from PIL import Image

from src.model_loader import load_model
from src.pipeline import run_pipeline
from src.utils import logger, get_gpu_info


def process(image: Image.Image | None, text: str) -> tuple[str, str, str, str]:
    """Gradio에서 호출되는 메인 처리 함수.

    Returns:
        (caption, keywords, search_results, summary)
    """
    if image is None and not text.strip():
        return "", "", "", "이미지 또는 텍스트를 입력해주세요."

    text_input = text.strip() if text.strip() else None
    result = run_pipeline(image=image, text=text_input, save=True)

    caption = result["caption"] or "(이미지 없음)"
    keywords = ", ".join(result["keywords"]) if result["keywords"] else "(추출 실패)"

    search_text = ""
    if result["search_results"]:
        for r in result["search_results"]:
            search_text += f"**{r['title']}**\n{r['snippet']}\n[링크]({r['url']})\n\n"
    else:
        search_text = "(검색 결과 없음)"

    summary = result["summary"] or "(요약 실패)"
    if result["error"]:
        summary += f"\n\n⚠ {result['error']}"

    return caption, keywords, search_text, summary


def get_status() -> str:
    info = get_gpu_info()
    if not info["available"]:
        return "GPU: 사용 불가"
    return f"GPU: {info['device']} | VRAM: {info['allocated_gb']:.1f} / {info['total_gb']:.1f} GB"


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="Qwen Vision Agent") as demo:
        gr.Markdown("# Qwen Vision Agent\n이미지나 텍스트를 입력하면 웹 검색으로 관련 정보를 찾아 설명합니다.")

        with gr.Row():
            with gr.Column(scale=1):
                image_input = gr.Image(type="pil", label="이미지 업로드")
                text_input = gr.Textbox(label="텍스트 입력", placeholder="질문이나 설명을 입력하세요...")
                submit_btn = gr.Button("분석 시작", variant="primary")
                gpu_status = gr.Textbox(label="GPU 상태", value=get_status, interactive=False)

            with gr.Column(scale=1):
                caption_output = gr.Textbox(label="1. 이미지 캡션", lines=3)
                keyword_output = gr.Textbox(label="2. 추출된 키워드")
                search_output = gr.Markdown(label="3. 검색 결과")
                summary_output = gr.Textbox(label="4. 최종 요약", lines=10)

        submit_btn.click(
            fn=process,
            inputs=[image_input, text_input],
            outputs=[caption_output, keyword_output, search_output, summary_output],
        )

    return demo


if __name__ == "__main__":
    logger.info("Loading model for Gradio app...")
    load_model()
    logger.info("Starting Gradio UI...")
    demo = build_ui()
    demo.launch(server_name="0.0.0.0", server_port=7860)
