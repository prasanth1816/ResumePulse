import os
from pathlib import Path

from dotenv import load_dotenv

# config.py is at backend/core/config.py
BACKEND_DIR = Path(__file__).resolve().parents[1]   # .../ResumePulse/backend
BASE_DIR    = Path(__file__).resolve().parents[2]   # .../ResumePulse (project root)

load_dotenv(BACKEND_DIR / ".env")
#API METADATA

APP_TITLE = 'RESUME PULSE'  # Title of our app
APP_VERSION = '1.0.0'   # Recent version
APP_DESCRIPTION = 'Analyzes the resume with respective JD(if any) using NLP + ML'   # Main Theme

ALLOWED_ORIGINS = [                           # Allowed origins -> URLs that our backend allows to make requests to it from a browser.
    "http://localhost:5173",     
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]

# FILE
MAX_ACCEPTABLE_FILE_SIZE_MB = 5      # Max.FileSize  = 5 MB
MAX_FILE_SIZE_BYTES = MAX_ACCEPTABLE_FILE_SIZE_MB * 1024 * 1024 

# MIME TYPES
SUPPORTED_MIME_TYPES = {
    'application/pdf' :'pdf',
    'application/msword':'doc',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document' :'docx'
}

SUPPORTED_EXTENSIONS = {f".{ext}" for ext in SUPPORTED_MIME_TYPES.values()}

SPACY_MODEL_PRIMARY = "en_core_web_md"  # Better Accuracy 
SPACY_MODEL_SECONDARY = "en_core_web_sm" # Secondary (incase of fallback)


# os.getenv("NAME", "default") --> Get NAME from the env. If it doesn't exist, use default.”
    
SENTENCE_TRANSFORMER_MODEL = os.getenv(  
    "SENTENCE_TRANSFORMER_MODEL",              
    "all-MiniLM-L6-v2"
)
# Resolve local model paths relative to the project root.
model_path = Path(SENTENCE_TRANSFORMER_MODEL)

if not model_path.is_absolute():
    local_model_path = BASE_DIR / model_path

    if local_model_path.exists():
        SENTENCE_TRANSFORMER_MODEL = str(
            local_model_path.resolve()
        )


GROQ_API_KEY = os.getenv('GROQ_API_KEY')
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY environment variable is missing.")

GROQ_MODEL          = os.getenv('GROQ_MODEL')
SUPABASE_URL        = os.getenv('SUPABASE_URL')
SUPABASE_KEY        = os.getenv('SUPABASE_KEY')
SUPABASE_ANON_KEY   = os.getenv('SUPABASE_ANON_KEY')
SUPABASE_JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')
AUTH_REDIRECT_URL   = os.getenv('AUTH_REDIRECT_URL')

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in backend/.env")