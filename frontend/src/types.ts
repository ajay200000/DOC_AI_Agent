export type DocumentItem = {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
  chunk_count: number;
};

export type Citation = {
  chunk_id: string;
  document_id: string;
  filename: string;
  excerpt: string;
};

export type Message = {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
};

export type RetrievalMode = "hybrid" | "semantic";

export type ChatResult = {
  answer: string;
  citations: Citation[];
  thread_id: string;
};
