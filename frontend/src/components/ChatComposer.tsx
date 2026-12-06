import type { FormEvent } from "react";
import { ArrowUp, ChevronDown, LoaderCircle, Search, ShieldCheck, X } from "lucide-react";

import type { RetrievalMode } from "../types";

type Props = {
  documentCount: number;
  question: string;
  mode: RetrievalMode;
  busy: boolean;
  error: string;
  onQuestionChange: (value: string) => void;
  onModeChange: (mode: RetrievalMode) => void;
  onDismissError: () => void;
  onSubmit: (event?: FormEvent, suggested?: string) => void;
};

export function ChatComposer({
  documentCount,
  question,
  mode,
  busy,
  error,
  onQuestionChange,
  onModeChange,
  onDismissError,
  onSubmit,
}: Props) {
  return (
    <div className="composer-wrap">
      {error && <div className="error-banner" role="alert"><span>{error}</span><button type="button" aria-label="Dismiss error" onClick={onDismissError}><X size={15} /></button></div>}
      <form className="composer" onSubmit={(event) => onSubmit(event)}>
        <textarea
          aria-label="Ask your documents"
          placeholder={documentCount ? "Ask a question about your documents…" : "Ask anything — upload a document to get started"}
          rows={2}
          maxLength={2000}
          value={question}
          onChange={(event) => onQuestionChange(event.target.value)}
          onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); onSubmit(); } }}
        />
        <div className="composer-controls">
          <div className="composer-tools">
            <label className="mode-select" htmlFor="retrieval-mode"><Search size={14} />
              <select id="retrieval-mode" value={mode} onChange={(event) => onModeChange(event.target.value as RetrievalMode)}>
                <option value="hybrid">Hybrid search</option>
                <option value="semantic">Semantic search</option>
              </select>
              <ChevronDown size={12} />
            </label>
            <span className="mode-hint">{mode === "hybrid" ? "Meaning + keywords" : "Meaning-based"} · ≥0.60</span>
          </div>
          <div className="send-controls">
            <span className="char-count">{question.length}/2000</span>
            <button className="send-button" type="submit" disabled={!question.trim() || busy} aria-label="Send question">
              {busy ? <LoaderCircle className="spin" size={16} /> : <ArrowUp size={17} />}
            </button>
          </div>
        </div>
      </form>
      <div className="composer-footnote"><ShieldCheck size={12} /> Answers are grounded in your sources. Always verify what matters.</div>
    </div>
  );
}
