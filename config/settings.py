import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_URL = os.getenv("OPENAI_API_URL")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_CHAT_ID = os.getenv("TELEGRAM_BOT_CHAT_ID")

MODEL_CONTEXT_FILE = Path(os.getenv("MODEL_CONTEXT_FILE", "./agent_prompts/model_context.txt")).resolve()
AGENT_PROMPT_FILE = Path(os.getenv("AGENT_PROMPT_FILE", "./agent_prompts/analysis_prompt.txt")).resolve()

AU_DATA_SOURCE = os.getenv("AU_DATA_SOURCE")
FX_DATA_SOURCE = os.getenv("FX_DATA_SOURCE")

AU_DATA_SOURCE_BASE_URL = os.getenv("AU_DATA_SOURCE_BASE_URL")
FX_DATA_SOURCE_BASE_URL = os.getenv("FX_DATA_SOURCE_BASE_URL")

def load_file_content(path: Path) -> str | None:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return None

MODEL_CONTEXT = load_file_content(MODEL_CONTEXT_FILE)
AGENT_PROMPT = load_file_content(AGENT_PROMPT_FILE)


FAISS_USE_GPU = os.getenv("FAISS_USE_GPU", "false").lower() in ("true", "1", "yes")

def validate_env():
    missing = [k for k, v in globals().items() if k.isupper() and v in (None, "")]
    if missing:
        print(f"⚠️ Missing required environment variables: {missing}")

validate_env()
