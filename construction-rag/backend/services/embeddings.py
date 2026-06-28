import requests
from openai import OpenAI

from config import (
    EMBEDDING_MODEL,
    EMBEDDING_PROVIDER,
    LOCAL_EMBEDDING_MODEL,
    OLLAMA_BASE_URL,
    OPENAI_API_KEY,
)

openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
_local_model = None


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    if EMBEDDING_PROVIDER == "local":
        return _local_embed(texts)
    if EMBEDDING_PROVIDER == "ollama":
        return _ollama_embed(texts)

    if not openai_client:
        raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")

    response = openai_client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in response.data]


def embed_query(query: str) -> list[float]:
    return embed_texts([query])[0]


def _get_local_model():
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer

        _local_model = SentenceTransformer(LOCAL_EMBEDDING_MODEL)
    return _local_model


def _local_embed(texts: list[str]) -> list[list[float]]:
    model = _get_local_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return [vector.tolist() for vector in vectors]


def _ollama_embed(texts: list[str]) -> list[list[float]]:
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": EMBEDDING_MODEL, "input": texts},
            timeout=120,
        )
        response.raise_for_status()
    except requests.ConnectionError:
        raise ConnectionError(
            "Ollama is not running. Install from ollama.com, then run: "
            f"ollama pull {EMBEDDING_MODEL}"
        ) from None
    except requests.HTTPError as e:
        if response.status_code == 404:
            raise ValueError(
                f"Ollama model '{EMBEDDING_MODEL}' not found. Run: ollama pull {EMBEDDING_MODEL}"
            ) from e
        raise

    data = response.json()
    embeddings = data.get("embeddings")
    if embeddings:
        return embeddings

    result = []
    for text in texts:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/embeddings",
            json={"model": EMBEDDING_MODEL, "prompt": text},
            timeout=120,
        )
        r.raise_for_status()
        result.append(r.json()["embedding"])
    return result
