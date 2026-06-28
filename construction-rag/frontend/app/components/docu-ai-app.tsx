"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  deleteDocument,
  listDocuments,
  queryDocuments,
  uploadDocument,
  type Document,
  type Source,
} from "@/lib/api";

type Message = {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function DocuAiApp() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [querying, setQuerying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const loadDocuments = useCallback(async () => {
    setLoadingDocs(true);
    setError(null);
    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load documents");
    } finally {
      setLoadingDocs(false);
    }
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, querying]);

  async function handleUpload(files: FileList | null) {
    if (!files?.length) return;

    setUploading(true);
    setError(null);

    try {
      for (const file of Array.from(files)) {
        await uploadDocument(file);
      }
      await loadDocuments();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleDelete(id: string) {
    setError(null);
    try {
      await deleteDocument(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || querying) return;

    setQuestion("");
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setQuerying(true);
    setError(null);

    try {
      const result = await queryDocuments(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources,
        },
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Query failed");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Sorry, something went wrong while searching your documents.",
        },
      ]);
    } finally {
      setQuerying(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-stone-100 text-stone-900">
      <header className="border-b border-stone-200 bg-white px-6 py-4">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-amber-700">
              Construction
            </p>
            <h1 className="text-xl font-semibold tracking-tight">Docu-ai</h1>
            <p className="text-sm text-stone-500">
              Ask questions across invoices, agreements, and project documents.
            </p>
          </div>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 p-6">
        <aside className="flex w-80 shrink-0 flex-col rounded-2xl border border-stone-200 bg-white shadow-sm">
          <div className="border-b border-stone-100 p-4">
            <h2 className="font-medium">Documents</h2>
            <p className="mt-1 text-xs text-stone-500">PDF and DOCX supported</p>
          </div>

          <div className="p-4">
            <label
              className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-8 text-center transition-colors ${
                uploading
                  ? "border-amber-300 bg-amber-50"
                  : "border-stone-200 hover:border-amber-400 hover:bg-amber-50/50"
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                multiple
                className="hidden"
                disabled={uploading}
                onChange={(e) => handleUpload(e.target.files)}
              />
              <span className="text-sm font-medium">
                {uploading ? "Processing…" : "Drop files or click to upload"}
              </span>
              <span className="mt-1 text-xs text-stone-500">
                Extracts text, chunks, and indexes for search
              </span>
            </label>
          </div>

          <div className="flex-1 overflow-y-auto px-2 pb-4">
            {loadingDocs ? (
              <p className="px-2 text-sm text-stone-500">Loading documents…</p>
            ) : documents.length === 0 ? (
              <p className="px-2 text-sm text-stone-500">
                No documents yet. Upload a contract or invoice to get started.
              </p>
            ) : (
              <ul className="space-y-2">
                {documents.map((doc) => (
                  <li
                    key={doc.id}
                    className="group rounded-lg border border-stone-100 px-3 py-2 hover:bg-stone-50"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{doc.name}</p>
                        <p className="text-xs text-stone-500">
                          {doc.file_type.toUpperCase()} · {formatBytes(doc.size_bytes)} ·{" "}
                          {formatDate(doc.created_at)}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleDelete(doc.id)}
                        className="shrink-0 rounded px-2 py-1 text-xs text-stone-400 opacity-0 transition-opacity hover:bg-red-50 hover:text-red-600 group-hover:opacity-100"
                        aria-label={`Delete ${doc.name}`}
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </aside>

        <main className="flex min-h-[70vh] flex-1 flex-col rounded-2xl border border-stone-200 bg-white shadow-sm">
          <div className="flex-1 overflow-y-auto p-6">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <p className="max-w-md text-lg font-medium text-stone-700">
                  What do you need from your documents?
                </p>
                <p className="mt-2 max-w-lg text-sm text-stone-500">
                  Try: &ldquo;What is the payment due date?&rdquo; or &ldquo;Who is the
                  subcontractor on the electrical scope?&rdquo;
                </p>
              </div>
            ) : (
              <div className="space-y-6">
                {messages.map((msg, i) => (
                  <div
                    key={i}
                    className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                        msg.role === "user"
                          ? "bg-amber-600 text-white"
                          : "bg-stone-100 text-stone-800"
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                      {msg.sources && msg.sources.length > 0 && (
                        <div className="mt-3 border-t border-stone-200 pt-3">
                          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">
                            Sources
                          </p>
                          <ul className="space-y-1">
                            {msg.sources.map((src, j) => (
                              <li key={j} className="text-xs text-stone-600">
                                {src.document}
                                {src.page != null ? `, page ${src.page}` : ""}
                                {" · "}
                                {Math.round(src.similarity * 100)}% match
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {querying && (
                  <div className="flex justify-start">
                    <div className="rounded-2xl bg-stone-100 px-4 py-3 text-sm text-stone-500">
                      Searching documents…
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>
            )}
          </div>

          {error && (
            <div className="mx-6 mb-2 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <form
            onSubmit={handleSubmit}
            className="border-t border-stone-100 p-4"
          >
            <div className="flex gap-3">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder={
                  documents.length === 0
                    ? "Upload a document first…"
                    : "Ask about your documents…"
                }
                disabled={documents.length === 0 || querying}
                className="flex-1 rounded-xl border border-stone-200 px-4 py-3 text-sm outline-none ring-amber-500 focus:ring-2 disabled:bg-stone-50 disabled:text-stone-400"
              />
              <button
                type="submit"
                disabled={documents.length === 0 || querying || !question.trim()}
                className="rounded-xl bg-amber-600 px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-amber-700 disabled:cursor-not-allowed disabled:bg-stone-300"
              >
                Ask
              </button>
            </div>
          </form>
        </main>
      </div>
    </div>
  );
}
