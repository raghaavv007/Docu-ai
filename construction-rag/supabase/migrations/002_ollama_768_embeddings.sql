-- Run this in Supabase SQL Editor when switching to Ollama embeddings (768 dimensions).
-- Safe to run on a fresh/dev database with no important data.

drop function if exists match_chunks(vector, integer, double precision);

drop table if exists document_chunks;

create table document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  content text not null,
  chunk_index int not null,
  page_number int,
  embedding vector(768) not null,
  created_at timestamptz not null default now()
);

create index document_chunks_document_id_idx
  on document_chunks (document_id);

create index document_chunks_embedding_idx
  on document_chunks
  using hnsw (embedding vector_cosine_ops);

create function match_chunks(
  query_embedding vector(768),
  match_count int default 5,
  match_threshold float default 0.5
)
returns table (
  id uuid,
  document_id uuid,
  document_name text,
  content text,
  chunk_index int,
  page_number int,
  similarity float
)
language sql
stable
as $$
  select
    dc.id,
    dc.document_id,
    d.name as document_name,
    dc.content,
    dc.chunk_index,
    dc.page_number,
    1 - (dc.embedding <=> query_embedding) as similarity
  from document_chunks dc
  join documents d on d.id = dc.document_id
  where 1 - (dc.embedding <=> query_embedding) > match_threshold
  order by dc.embedding <=> query_embedding
  limit match_count;
$$;
