import os
import os as _os

# Force offline mode for HuggingFace (model already cached in local disk)
_os.environ['HF_HUB_OFFLINE'] = '1'
_os.environ['TRANSFORMERS_OFFLINE'] = '1'

from dotenv import load_dotenv

load_dotenv()

# HuggingFace mirror config
hf_endpoint = os.getenv("HF_ENDPOINT", "https://hf-mirror.com").strip()
if hf_endpoint:
    os.environ["HF_ENDPOINT"] = hf_endpoint

# Suppress transformers warnings
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

# LLM config
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

if not LLM_API_KEY:
    print("Please set LLM_API_KEY (see .env.example)")

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHROMA_DIR = os.path.join(BASE_DIR, "chroma_db")