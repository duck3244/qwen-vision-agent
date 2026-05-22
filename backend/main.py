import argparse

from PIL import Image

from src.model_loader import load_model
from src.pipeline import run_pipeline
from src.utils import logger, log_gpu_usage


def main():
    parser = argparse.ArgumentParser(description="Qwen Vision Agent CLI")
    parser.add_argument("--image", type=str, help="이미지 파일 경로")
    parser.add_argument("--text", type=str, help="텍스트 입력")
    parser.add_argument("--no-save", action="store_true", help="결과 저장 안 함")
    args = parser.parse_args()

    if not args.image and not args.text:
        parser.error("--image 또는 --text 중 하나는 반드시 지정해야 합니다.")

    # 모델 로딩
    logger.info("Initializing model...")
    load_model()
    log_gpu_usage("model_loaded")

    # 이미지 로딩
    image = None
    if args.image:
        image = Image.open(args.image).convert("RGB")
        logger.info("Image loaded: %s", args.image)

    # 파이프라인 실행
    result = run_pipeline(image=image, text=args.text, save=not args.no_save)

    # 결과 출력
    print("\n" + "=" * 60)
    if result["caption"]:
        print(f"[캡션] {result['caption']}")
    if result["keywords"]:
        print(f"[키워드] {', '.join(result['keywords'])}")
    if result["search_results"]:
        print(f"[검색] {len(result['search_results'])}건의 결과")
        for r in result["search_results"]:
            print(f"  - {r['title']}: {r['url']}")
    print("-" * 60)
    if result["summary"]:
        print(f"[요약]\n{result['summary']}")
    if result["error"]:
        print(f"\n[오류] {result['error']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
