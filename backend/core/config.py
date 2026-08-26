import os
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()   # Loads  the Environment 

#API METADATA

APP_TITLE = 'RESUME PULSE'  # Title of our app
APP_VERSION = '1.0.0'   # Recent version
APP_DESCRIPTION = 'Analyzes the resume with respective JD(if any) using NLP + ML'   # Main Theme

ALLOWED_ORIGINS = [                           # Allowed origins->URLs that our backend allows to make requests to it from a browser.
    "http://localhost:5173",     
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]

# FILE
MAX_ACCEPTABLE_FILE_SIZE_MB = 5      # Max.FileSize  = 5MB
MAX_FILE_SIZE_BYTES = MAX_ACCEPTABLE_FILE_SIZE_MB * 1024 * 1024

# MIME TYPES
SUPPORTED_MIME_TYPES = {
    'application/pdf' :'pdf',
    'application/msword':'doc',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document' :'docx'
}

SUPPORTED_EXTENSIONS = {'.pdf','.doc','.docx'}

SPACY_MODEL_PRIMARY = "en_core_web_md"  # Better Accuracy 
SPACY_MODEL_SECONDARY = "en_core_web_sm" # Secondary (incase of fallback)


# os.getenv("NAME", "default") --> Get NAME from the env. If it doesn't exist, use default.”
    
SENTENCE_TRANSFORMER_MODEL = os.getenv(  
    "SENTENCE_TRANSFORMER_MODEL",              
    "all-MiniLM-L6-v2"
)


GROQ_API_KEY = os.getenv('GROQ_API_KEY','')
