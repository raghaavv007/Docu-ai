import io

import pdfplumber
import docx
import tiktoken
from supabase import create_client
from services.embeddings import embed_texts
from config import (
    SUPABASE_URL, SUPABASE_SERVICE_KEY,
    CHUNK_SIZE, CHUNK_OVERLAP
)

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
tokenizer = tiktoken.get_encoding("cl100k_base")


def extract_text_from_pdf(file_bytes: bytes) -> list[dict]:
    """Returns list of {page_number, text} dicts."""
    pages = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({"page_number": i, "text": text})
    return pages


def extract_text_from_docx(file_bytes: bytes) -> list[dict]:
    """Returns single page dict (docx has no page concept)."""
    doc = docx.Document(io.BytesIO(file_bytes))
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return [{"page_number": None, "text": full_text}]


def chunk_text(
    text: str,
    page_number: int | None,
    start_index: int = 0,
) -> list[dict]:
    """Split text into token-bounded chunks with overlap."""
    tokens = tokenizer.encode(text)
    chunks = []
    start = 0
    chunk_index = start_index

    while start < len(tokens):
        end = start + CHUNK_SIZE
        chunk_tokens = tokens[start:end]
        decoded = tokenizer.decode(chunk_tokens)
        chunks.append({
            "content": decoded,
            "chunk_index": chunk_index,
            "page_number": page_number,
        })
        start += CHUNK_SIZE - CHUNK_OVERLAP
        chunk_index += 1

    return chunks


def embed_chunks(chunks: list[dict]) -> list[dict]:
    """Add embedding vector to each chunk."""
    texts = [c["content"] for c in chunks]
    embeddings = embed_texts(texts)
    for i, chunk in enumerate(chunks):
        chunk["embedding"] = embeddings[i]
    return chunks


def process_and_store_document(
    file_bytes: bytes,
    filename: str,
    file_type: str,
) -> dict:
    """Full pipeline: extract → chunk → embed → store. Returns document record."""

    # 1. Extract text
    if file_type == "pdf":
        pages = extract_text_from_pdf(file_bytes)
    else:
        pages = extract_text_from_docx(file_bytes)

    if not pages:
        raise ValueError(
            "No text could be extracted from this document. "
            "Scanned/image-only PDFs are not supported yet."
        )

    # 2. Insert document record
    doc_result = supabase.table("documents").insert({
        "name": filename,
        "file_type": file_type,
        "size_bytes": len(file_bytes),
    }).execute()
    document = doc_result.data[0]
    document_id = document["id"]

    # 3. Chunk all pages (global chunk_index across the document)
    all_chunks = []
    chunk_index = 0
    for page in pages:
        chunks = chunk_text(page["text"], page["page_number"], start_index=chunk_index)
        chunk_index += len(chunks)
        all_chunks.extend(chunks)

    # 4. Embed
    all_chunks = embed_chunks(all_chunks)

    # 5. Store chunks
    rows = [
        {
            "document_id": document_id,
            "content": c["content"],
            "chunk_index": c["chunk_index"],
            "page_number": c["page_number"],
            "embedding": c["embedding"],
        }
        for c in all_chunks
    ]
    supabase.table("document_chunks").insert(rows).execute()

    return {"document": document, "chunks_stored": len(rows)}
