import { ArrowRight, FileUp, LoaderCircle, Sparkles } from "lucide-react";

const suggestions = [
  "What are the key takeaways?",
  "Summarize the main topics",
  "What should I know before getting started?",
];

type Props = {
  uploading: boolean;
  dragging: boolean;
  busy: boolean;
  onBrowseFiles: () => void;
  onSuggestion: (question: string) => void;
};

export function WelcomeScreen({
  uploading,
  dragging,
  busy,
  onBrowseFiles,
  onSuggestion,
}: Props) {
  return (
    <div className="welcome">
      <div className="eyebrow"><span className="eyebrow-dot" /> YOUR KNOWLEDGE, IN CONVERSATION</div>
      <h1>Good questions<br />find <span>good answers.</span></h1>
      <p className="welcome-copy">Bring your documents. Get answers you can trace back<br className="desktop-break" /> to the source — no digging required.</p>

      <button className={`dropzone ${dragging ? "drag-active" : ""}`} type="button" onClick={onBrowseFiles}>
        <span className="upload-icon"><FileUp size={19} /></span>
        <span className="drop-copy">
          <strong>{uploading ? "Adding your documents…" : "Start with your documents"}</strong>
          <span>Drop files here or <b>browse files</b></span>
        </span>
        {uploading ? <LoaderCircle className="spin upload-right" size={18} /> : <span className="file-format">PDF · TXT · MD · CSV</span>}
      </button>

      <div className="suggestion-label"><Sparkles size={14} /> A FEW PLACES TO START</div>
      <div className="suggestions">
        {suggestions.map((suggestion, index) => (
          <button className="suggestion-card" key={suggestion} type="button" disabled={busy} onClick={() => onSuggestion(suggestion)}>
            <span className="suggestion-number">0{index + 1}</span><span>{suggestion}</span><ArrowRight size={14} />
          </button>
        ))}
      </div>
    </div>
  );
}
