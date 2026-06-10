"""
config.py – Centralised configuration for the Engineering Study Assistant.

All tuneable parameters (paths, model names, chunking settings) live here
so they can be changed in one place without touching application logic.
"""

import os

# ──────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
EXTRACTED_IMAGES_FOLDER = os.path.join(BASE_DIR, "static", "extracted")
CHROMA_PERSIST_DIR = os.path.join(BASE_DIR, "chroma_db")

# Create directories if they don't exist
for _dir in (UPLOAD_FOLDER, EXTRACTED_IMAGES_FOLDER, CHROMA_PERSIST_DIR):
    os.makedirs(_dir, exist_ok=True)

# ──────────────────────────────────────────────
# File upload settings
# ──────────────────────────────────────────────
ALLOWED_EXTENSIONS = {"pdf", "pptx", "docx", "txt", "jpg", "jpeg", "png"}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB max upload size

# ──────────────────────────────────────────────
# Ollama / LLM settings
# ──────────────────────────────────────────────
OLLAMA_MODEL = "gemma3:12b"
OLLAMA_BASE_URL = "http://localhost:11434"

# ──────────────────────────────────────────────
# Chunking settings
# ──────────────────────────────────────────────
CHUNK_SIZE = 1000      # characters per chunk
CHUNK_OVERLAP = 100    # overlap between consecutive chunks

# ──────────────────────────────────────────────
# Retrieval settings
# ──────────────────────────────────────────────
TOP_K = 8              # number of chunks to retrieve per query

# ──────────────────────────────────────────────
# Flask settings
# ──────────────────────────────────────────────
SECRET_KEY = os.urandom(24).hex()
DEBUG = True
