from pathlib import Path

# 프로젝트 루트
PROJECT_ROOT = Path(__file__).parent

# 모델 설정
MODEL_ID = "Qwen/Qwen3.5-2B"
MODEL_CACHE_DIR = PROJECT_ROOT / "model_cache"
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
