from anthropic import Anthropic
from groq import Groq
from supabase import create_client

from services.embeddings import embed_query
from config import (
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
    LLM_PROVIDER,
    SUPABASE_URL,
    SUPABASE_SERVICE_KEY,
)

anthropic_client = Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

SYSTEM_PROMPT = """You are a construction document assistant. You answer questions using only \
the document excerpts provided. If the answer is not in the excerpts, say so clearly. \
Always cite the source document name and page number when available."""


def retrieve_chunks(query_embedding: list[float], match_count: int = 5) -> list[dict]:
    result = supabase.rpc("match_chunks", {
        "query_embedding": query_embedding,
        "match_count": match_count,
        "match_threshold": 0.5,
    }).execute()
    return result.data or []


def build_context(chunks: list[dict]) -> str:
    parts = []
    for chunk in chunks:
        source = chunk["document_name"]
        page = f", page {chunk['page_number']}" if chunk.get("page_number") else ""
        parts.append(f"[Source: {source}{page}]\n{chunk['content']}")
    return "\n\n---\n\n".join(parts)


def generate_answer(question: str, context: str) -> str:
    user_content = f"Context from documents:\n\n{context}\n\nQuestion: {question}"

    if LLM_PROVIDER == "groq":
        if not groq_client:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        response = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=1024,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        )
        return response.choices[0].message.content or ""

    if not anthropic_client:
        raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
    message = anthropic_client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )
    return message.content[0].text


def query_documents(question: str, match_count: int = 5) -> dict:
    """Full RAG pipeline: embed → retrieve → generate."""

    query_embedding = embed_query(question)
    chunks = retrieve_chunks(query_embedding, match_count)

    if not chunks:
        return {
            "answer": "I couldn't find any relevant information in the uploaded documents.",
            "sources": [],
        }

    context = build_context(chunks)
    answer = generate_answer(question, context)

    seen = set()
    sources = []
    for chunk in chunks:
        key = (chunk["document_name"], chunk.get("page_number"))
        if key not in seen:
            seen.add(key)
            sources.append({
                "document": chunk["document_name"],
                "page": chunk.get("page_number"),
                "similarity": round(chunk["similarity"], 3),
            })

    return {"answer": answer, "sources": sources}
