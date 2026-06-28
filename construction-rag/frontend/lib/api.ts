const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Document = {
  id: string;
  name: string;
  file_type: string;
  size_bytes: number;
  created_at: string;
};

export type Source = {
  document: string;
  page: number | null;
  similarity: number;
};

export type QueryResponse = {
  answer: string;
  sources: Source[];
};

export async function listDocuments(): Promise<Document[]> {
  const res = await fetch(`${API_URL}/documents/`);
  if (!res.ok) throw new Error("Failed to load documents");
  return res.json();
}

export async function uploadDocument(file: File): Promise<{
  document_id: string;
  filename: string;
  chunks_stored: number;
}> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch(`${API_URL}/documents/upload`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? "Upload failed");
  }

  return res.json();
}

export async function deleteDocument(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/documents/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to delete document");
}

export async function queryDocuments(question: string): Promise<QueryResponse> {
  const res = await fetch(`${API_URL}/query/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? "Query failed");
  }

  return res.json();
}
