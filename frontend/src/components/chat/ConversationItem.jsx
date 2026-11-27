import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import { Check, FolderInput, MoreHorizontal, Pencil, Pin, PinOff, Trash2, X } from "lucide-react";

export default function ConversationItem({ conversation, active, folders, onOpen, onRename, onTogglePin, onMove, onDelete }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(conversation.title);
  const menuRef = useRef(null);

  useEffect(() => setTitle(conversation.title), [conversation.title]);

  // close the menu on outside click
  useEffect(() => {
    if (!menuOpen) return;
    const close = (e) => menuRef.current && !menuRef.current.contains(e.target) && setMenuOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [menuOpen]);

  const saveTitle = async (e) => {
    e?.preventDefault();
    const t = title.trim();
    if (t && t !== conversation.title) await onRename(conversation.id, t);
    setEditing(false);
  };

  if (editing) {
    return (
      <form onSubmit={saveTitle} className="flex items-center gap-1 rounded-lg bg-slate-800 px-2 py-1.5">
        <input
          autoFocus
          value={title}
          maxLength={200}
          onChange={(e) => setTitle(e.target.value)}
          onKeyDown={(e) => e.key === "Escape" && setEditing(false)}
          aria-label="Conversation title"
          className="min-w-0 flex-1 bg-transparent text-sm outline-none"
        />
        <button type="submit" aria-label="Save title" className="text-emerald-400">
          <Check className="h-4 w-4" />
        </button>
        <button type="button" onClick={() => setEditing(false)} aria-label="Cancel" className="text-slate-400">
          <X className="h-4 w-4" />
        </button>
      </form>
    );
  }

  return (
    <div
      className={`group relative flex items-center rounded-lg text-sm ${
        active ? "bg-slate-800 text-white" : "text-slate-300 hover:bg-slate-800/60"
      }`}
    >
      <Link to={`/chat/${conversation.id}`} onClick={onOpen} className="min-w-0 flex-1 px-3 py-2" title={conversation.title}>
        <span className="flex items-center gap-1.5">
          {conversation.is_pinned && <Pin className="h-3 w-3 shrink-0 text-indigo-400" aria-label="Pinned" />}
          <span className="truncate">{conversation.title}</span>
        </span>
        {conversation.last_message_preview && (
          <span className="block truncate text-xs text-slate-500">{conversation.last_message_preview}</span>
        )}
      </Link>
      <div ref={menuRef} className="relative pr-1">
        <button
          onClick={() => setMenuOpen((o) => !o)}
          aria-label={`Actions for ${conversation.title}`}
          className={`rounded p-1 text-slate-400 hover:bg-slate-700 hover:text-white ${
            menuOpen ? "opacity-100" : "opacity-100 md:opacity-0 md:group-hover:opacity-100"
          }`}
        >
          <MoreHorizontal className="h-4 w-4" />
        </button>
        {menuOpen && (
          <div className="absolute right-0 top-8 z-20 w-48 rounded-lg border border-slate-700 bg-slate-900 py-1 text-sm shadow-xl">
            <button onClick={() => { setMenuOpen(false); setEditing(true); }} className="menu-item">
              <Pencil className="h-4 w-4" /> Rename
            </button>
            <button onClick={() => { setMenuOpen(false); onTogglePin(conversation); }} className="menu-item">
              {conversation.is_pinned ? <PinOff className="h-4 w-4" /> : <Pin className="h-4 w-4" />}
              {conversation.is_pinned ? "Unpin" : "Pin"}
            </button>
            <div className="menu-item cursor-default">
              <FolderInput className="h-4 w-4" />
              <select
                aria-label="Move to folder"
                value={conversation.folder_id ?? ""}
                onChange={(e) => { setMenuOpen(false); onMove(conversation.id, e.target.value ? Number(e.target.value) : null); }}
                className="min-w-0 flex-1 rounded bg-slate-800 px-1 py-0.5 text-xs"
              >
                <option value="">No folder</option>
                {folders.map((f) => (
                  <option key={f.id} value={f.id}>{f.name}</option>
                ))}
              </select>
            </div>
            <button
              onClick={() => { setMenuOpen(false); onDelete(conversation); }}
              className="menu-item text-red-300! hover:text-red-200!"
            >
              <Trash2 className="h-4 w-4" /> Delete
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
