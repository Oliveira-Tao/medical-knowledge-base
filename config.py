import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR") or os.path.join(BASE_DIR, ".model_cache")
os.environ.setdefault("HF_HOME", os.path.join(MODEL_CACHE_DIR, "huggingface"))
os.environ.setdefault(
    "SENTENCE_TRANSFORMERS_HOME",
    os.path.join(MODEL_CACHE_DIR, "sentence-transformers"),
)

# HuggingFace mirror config
hf_endpoint = os.getenv("HF_ENDPOINT", "https://huggingface.co").strip()
if hf_endpoint:
    os.environ["HF_ENDPOINT"] = hf_endpoint

# Suppress transformers warnings
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

# LLM config
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
) or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
HF_OFFLINE = os.getenv("HF_OFFLINE", "false").lower() == "true"
APP_ACCESS_TOKEN = os.getenv("APP_ACCESS_TOKEN", "")
PORT = int(os.getenv("PORT", "8502"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))

if not LLM_API_KEY:
    print("Please set LLM_API_KEY (see .env.example)")

# Paths
DATA_DIR = os.getenv("DATA_DIR") or os.path.join(BASE_DIR, "data")
CHROMA_DIR = os.getenv("CHROMA_DIR") or os.path.join(BASE_DIR, "chroma_db")
