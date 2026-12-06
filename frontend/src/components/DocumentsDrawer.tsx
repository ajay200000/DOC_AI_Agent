import { Check, FileText, FolderOpen, LoaderCircle, Plus, Trash2, X } from "lucide-react";

import type { DocumentItem } from "../types";

type Props = {
  documents: DocumentItem[];
  uploading: boolean;
  onClose: () => void;
  onUpload: () => void;
  onDelete: (documentId: string) => void;
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentsDrawer({
  documents,
  uploading,
  onClose,
  onUpload,
  onDelete,
}: Props) {
  return (
    <div className="drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <aside className="documents-drawer" aria-label="Documents panel">
        <div className="drawer-header"><div><span className="drawer-kicker">YOUR KNOWLEDGE BASE</span><h2>Documents <span>{documents.length}</span></h2></div><button className="icon-button" type="button" aria-label="Close documents" onClick={onClose}><X size={18} /></button></div>
        <p className="drawer-description">Your files are chunked and indexed for grounded answers. Add more context whenever you need it.</p>
        <button className="drawer-upload" type="button" disabled={uploading} onClick={onUpload}>
          {uploading ? <LoaderCircle className="spin" size={17} /> : <Plus size={17} />}{uploading ? "Indexing documents…" : "Add documents"}
        </button>
        <div className="document-list">
          {documents.map((document) => (
            <div className="document-card" key={document.id}>
              <div className="document-icon"><FileText size={17} /></div>
              <div className="document-info"><strong title={document.filename}>{document.filename}</strong><span>{formatBytes(document.size_bytes)} <i /> {document.chunk_count} chunks</span></div>
              <button className="delete-document" type="button" aria-label={`Remove ${document.filename}`} onClick={() => onDelete(document.id)}><Trash2 size={15} /></button>
            </div>
          ))}
          {documents.length === 0 && <div className="drawer-empty"><FolderOpen size={25} /><strong>A little quiet in here.</strong><span>Add a document and start asking questions.</span></div>}
        </div>
        <div className="drawer-footer"><Check size={14} /> PDF, TXT, Markdown and CSV · 10 MB per file</div>
      </aside>
    </div>
  );
}
