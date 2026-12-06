import type { ChatResult, DocumentItem, RetrievalMode } from "../types";

async function ensureSuccess(response: Response): Promise<Response> {
  if (response.ok) return response;
  let body: { detail?: string };
  try {
    body = (await response.json()) as { detail?: string };
  } catch {
    throw new Error("Something went wrong. Please try again.");
  }
  throw new Error(body.detail ?? "Something went wrong. Please try again.");
}

export async function getDocuments(): Promise<DocumentItem[]> {
  const response = await ensureSuccess(await fetch("/api/v1/documents"));
  const data = (await response.json()) as { documents: DocumentItem[] };
  return data.documents;
}

export async function checkApiHealth(): Promise<boolean> {
  try {
    return (await fetch("/api/v1/health")).ok;
  } catch {
    return false;
  }
}

export async function uploadDocuments(files: File[]): Promise<void> {
  for (const file of files) {
    const body = new FormData();
    body.append("file", file);
    await ensureSuccess(
      await fetch("/api/v1/documents", {
        method: "POST",
        body,
      }),
    );
  }
}

export async function askQuestion(
  question: string,
  mode: RetrievalMode,
  threadId?: string,
): Promise<ChatResult> {
  const response = await ensureSuccess(
    await fetch("/api/v1/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        mode,
        ...(threadId ? { thread_id: threadId } : {}),
      }),
    }),
  );
  return (await response.json()) as ChatResult;
}

export async function removeDocument(documentId: string): Promise<void> {
  await ensureSuccess(
    await fetch(`/api/v1/documents/${documentId}`, { method: "DELETE" }),
  );
}
