import { BookOpen, MoreHorizontal, Plus, Sparkles } from "lucide-react";

import type { DocumentItem, Message } from "../types";

type Props = {
  documents: DocumentItem[];
  messages: Message[];
  busy: boolean;
  menuOpen: boolean;
  onMenuToggle: () => void;
  onNewChat: () => void;
};

export function Conversation({
  documents,
  messages,
  busy,
  menuOpen,
  onMenuToggle,
  onNewChat,
}: Props) {
  return (
    <div className="message-list">
      <div className="conversation-title">
        <div className="title-icon"><BookOpen size={16} /></div>
        <div><h2>Document conversation</h2><p>{documents.length} {documents.length === 1 ? "source" : "sources"} in this workspace</p></div>
        <div className="conversation-menu-wrap">
          <button className="icon-button" type="button" aria-label="Conversation options" onClick={onMenuToggle}><MoreHorizontal size={19} /></button>
          {menuOpen && <div className="popover"><button type="button" onClick={onNewChat}><Plus size={14} /> New conversation</button></div>}
        </div>
      </div>
      {messages.map((message, index) => (
        <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
          {message.role === "assistant" && <div className="assistant-avatar"><Sparkles size={15} /></div>}
          <div className="message-body">
            <div className="message-byline">{message.role === "user" ? "You" : "Atlas"} <span>{message.role === "assistant" && <><i /> GROUNDED ANSWER</>}</span></div>
            <p>{message.content}</p>
            {!!message.citations?.length && (
              <div className="citation-list">
                {message.citations.map((citation, citationIndex) => (
                  <div className="citation" key={citation.chunk_id}>
                    <span className="citation-index">{citationIndex + 1}</span>
                    <div><strong>{citation.filename}</strong><p>{citation.excerpt}</p></div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </article>
      ))}
      {busy && <div className="thinking"><div className="assistant-avatar"><Sparkles size={15} /></div><div><span className="thinking-label">SEARCHING YOUR SOURCES</span><div className="thinking-dots"><i /><i /><i /></div></div></div>}
    </div>
  );
}
