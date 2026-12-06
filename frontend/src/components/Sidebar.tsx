import {
  ChevronDown,
  FileText,
  FolderOpen,
  Layers3,
  MessageSquareText,
  MoreHorizontal,
  Plus,
  ShieldCheck,
} from "lucide-react";

import type { DocumentItem } from "../types";

type Props = {
  documents: DocumentItem[];
  onNewChat: () => void;
  onShowDocuments: () => void;
  onBrowseFiles: () => void;
};

export function Sidebar({
  documents,
  onNewChat,
  onShowDocuments,
  onBrowseFiles,
}: Props) {
  return (
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="Atlas home">
        <span className="brand-mark"><Layers3 size={19} strokeWidth={2.2} /></span>
        <span>atlas<span className="brand-period">.</span></span>
      </a>

      <button className="workspace-switch" type="button" onClick={onShowDocuments}>
        <span className="workspace-avatar">W</span>
        <span className="workspace-copy"><strong>Workspace</strong><small>Personal space</small></span>
        <ChevronDown size={15} />
      </button>

      <div className="nav-caption">WORKSPACE</div>
      <nav className="sidebar-nav" aria-label="Main navigation">
        <button className="nav-link active" type="button" onClick={onNewChat}>
          <MessageSquareText size={17} /> <span>Ask your docs</span>
          <span className="nav-indicator" />
        </button>
        <button className="nav-link" type="button" onClick={onShowDocuments}>
          <FolderOpen size={17} /> <span>Documents</span>
          <span className="nav-count">{documents.length}</span>
        </button>
      </nav>

      <div className="sidebar-section-heading">
        <span>YOUR LIBRARY</span>
        <button className="icon-button subtle" type="button" aria-label="Add documents" onClick={onBrowseFiles}>
          <Plus size={16} />
        </button>
      </div>
      <div className="library-list">
        {documents.slice(0, 5).map((document) => (
          <button className="library-item" key={document.id} type="button" onClick={onShowDocuments} title={document.filename}>
            <FileText size={15} />
            <span>{document.filename}</span>
          </button>
        ))}
        {documents.length === 0 && <p className="empty-library">Your documents will show up here.</p>}
        {documents.length > 5 && <button className="show-all" type="button" onClick={onShowDocuments}>View all {documents.length} files <span aria-hidden="true">→</span></button>}
      </div>

      <div className="sidebar-bottom">
        <div className="privacy-note"><ShieldCheck size={16} /><span>Your docs stay yours.<br /><b>Private by design.</b></span></div>
        <div className="profile-row">
          <div className="profile-avatar">A</div>
          <div className="profile-copy"><strong>My workspace</strong><small>Free plan</small></div>
          <MoreHorizontal size={17} className="profile-more" />
        </div>
      </div>
    </aside>
  );
}
