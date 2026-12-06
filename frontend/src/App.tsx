import { FormEvent, useEffect, useRef, useState } from "react";
import { ArrowDown } from "lucide-react";

import { ChatComposer } from "./components/ChatComposer";
import { Conversation } from "./components/Conversation";
import { DocumentsDrawer } from "./components/DocumentsDrawer";
import { Sidebar } from "./components/Sidebar";
import { WelcomeScreen } from "./components/WelcomeScreen";
import {
  askQuestion,
  checkApiHealth,
  getDocuments,
  removeDocument,
  uploadDocuments,
} from "./lib/api";
import type { DocumentItem, Message, RetrievalMode } from "./types";

function App() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [threadId, setThreadId] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [error, setError] = useState("");
  const [drawer, setDrawer] = useState(false);
  const [menu, setMenu] = useState(false);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const scrollArea = useRef<HTMLDivElement>(null);
  const hasConversation = messages.length > 0;

  async function loadDocuments() {
    setDocuments(await getDocuments());
  }

  useEffect(() => {
    void loadDocuments().catch((caught: Error) => setError(caught.message));
    void checkApiHealth().then(setApiOnline);
  }, []);

  useEffect(() => {
    scrollArea.current?.scrollTo({
      top: scrollArea.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, busy]);

  async function handleUpload(files: FileList | File[]) {
    if (!files.length) return;
    setUploading(true);
    setError("");
    try {
      await uploadDocuments(Array.from(files));
      await loadDocuments();
      setDrawer(true);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  async function submitQuestion(event?: FormEvent, suggested?: string) {
    event?.preventDefault();
    const value = (suggested ?? question).trim();
    if (!value || busy) return;
    setError("");
    setQuestion("");
    setMessages((current) => [...current, { role: "user", content: value }]);
    setBusy(true);
    try {
      const result = await askQuestion(value, mode, threadId);
      setThreadId(result.thread_id);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          citations: result.citations,
        },
      ]);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The answer could not be generated.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteDocument(documentId: string) {
    try {
      await removeDocument(documentId);
      await loadDocuments();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The document could not be removed.");
    }
  }

  function startNewChat() {
    setMessages([]);
    setThreadId(undefined);
    setQuestion("");
    setError("");
    setMenu(false);
  }

  return (
    <div className="app-shell">
      <Sidebar
        documents={documents}
        onNewChat={startNewChat}
        onShowDocuments={() => setDrawer(true)}
        onBrowseFiles={() => fileInput.current?.click()}
      />

      <main
        className="main-panel"
        onDragEnter={(event) => { event.preventDefault(); setDragging(true); }}
        onDragOver={(event) => event.preventDefault()}
        onDragLeave={(event) => { if (!event.currentTarget.contains(event.relatedTarget as Node)) setDragging(false); }}
        onDrop={(event) => { event.preventDefault(); setDragging(false); void handleUpload(event.dataTransfer.files); }}
      >
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-slash">/</span><strong>Ask your docs</strong></div>
          <div className="topbar-actions">
            <span className="online-status"><i className={apiOnline === null ? "pending" : apiOnline ? "" : "offline"} />{apiOnline === null ? "Connecting to API" : apiOnline ? "All systems operational" : "API unavailable"}</span>
            <span className="topbar-divider" />
            <button className="help-button" type="button" onClick={() => setDrawer(true)}>How it works <ArrowDown size={13} /></button>
          </div>
        </header>

        <div className="conversation-scroll" ref={scrollArea}>
          <section className={`conversation ${hasConversation ? "has-messages" : ""}`}>
            {hasConversation ? (
              <Conversation
                documents={documents}
                messages={messages}
                busy={busy}
                menuOpen={menu}
                onMenuToggle={() => setMenu((current) => !current)}
                onNewChat={startNewChat}
              />
            ) : (
              <WelcomeScreen
                uploading={uploading}
                dragging={dragging}
                busy={busy}
                onBrowseFiles={() => fileInput.current?.click()}
                onSuggestion={(value) => void submitQuestion(undefined, value)}
              />
            )}
          </section>
        </div>

        <ChatComposer
          documentCount={documents.length}
          question={question}
          mode={mode}
          busy={busy}
          error={error}
          onQuestionChange={setQuestion}
          onModeChange={setMode}
          onDismissError={() => setError("")}
          onSubmit={(event) => void submitQuestion(event)}
        />
      </main>

      <input
        ref={fileInput}
        className="hidden-input"
        type="file"
        accept=".pdf,.txt,.md,.csv"
        multiple
        onChange={(event) => void handleUpload(event.target.files ?? [])}
      />

      {drawer && (
        <DocumentsDrawer
          documents={documents}
          uploading={uploading}
          onClose={() => setDrawer(false)}
          onUpload={() => fileInput.current?.click()}
          onDelete={(documentId) => void handleDeleteDocument(documentId)}
        />
      )}
      <div className="sr-only" aria-live="polite">{busy ? "Generating an answer" : ""}</div>
    </div>
  );
}

export default App;
