from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(Path(__file__).parent / ".env")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

# Answers: "groq" (free tier) or "anthropic"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

# Embeddings: "local" (free, pip), "ollama" (free app), or "openai" (paid)
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-mpnet-base-v2"
)
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    {
        "local": LOCAL_EMBEDDING_MODEL,
        "ollama": "nomic-embed-text",
        "openai": "text-embedding-3-small",
    }.get(EMBEDDING_PROVIDER, LOCAL_EMBEDDING_MODEL),
)
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
