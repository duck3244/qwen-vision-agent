from pathlib import Path

# 프로젝트 루트
PROJECT_ROOT = Path(__file__).parent

# 모델 설정
MODEL_ID = "Qwen/Qwen3.5-2B"
# 모델 캐시는 HuggingFace 기본 경로(~/.cache/huggingface/hub) 사용
TORCH_DTYPE = "bfloat16"
DEVICE_MAP = "auto"

# 생성 파라미터
CAPTION_MAX_TOKENS = 256
KEYWORD_MAX_TOKENS = 128
SUMMARY_MAX_TOKENS = 1024

# 이미지 설정
MAX_IMAGE_SIZE = 1280
MIN_IMAGE_SIZE = 28

# 검색 설정
SEARCH_MAX_RESULTS = 5
SEARCH_DELAY_SEC = 1.0

# 프롬프트 템플릿 경로
PROMPTS_DIR = PROJECT_ROOT / "prompts"

# 출력 경로
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

# 웹 API 설정
API_HOST = "0.0.0.0"
API_PORT = 8000
# 개발 시 Vite dev 서버 origin (proxy를 쓰면 사실상 불필요하나 직접 호출 대비)
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
# 업로드 이미지 최대 크기 (바이트)
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
# 허용 이미지 MIME 타입
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp", "image/gif"}
