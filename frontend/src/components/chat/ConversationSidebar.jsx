import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { FolderPlus, Plus, Search, Trash2 } from "lucide-react";
import { conversationApi, folderApi } from "../../api";
import { getErrorMessage } from "../../api/client";
import useDebounce from "../../hooks/useDebounce";
import ConversationItem from "./ConversationItem";
import Spinner from "../common/Spinner";
import ErrorAlert from "../common/ErrorAlert";

// filter: "all" | "unfiled" | "pinned" | <folder id as string>
function filterParams(filter) {
  if (filter === "unfiled") return { unfiled: true };
  if (filter === "pinned") return { pinned: true };
  if (filter !== "all") return { folder_id: Number(filter) };
  return {};
}

export default function ConversationSidebar({ activeId, refreshKey, onNavigate }) {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [folders, setFolders] = useState([]);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [newFolder, setNewFolder] = useState(null); // null = closed, string = input value
  const q = useDebounce(query, 300);

  const load = useCallback(async () => {
    setError("");
    try {
      const [list, fl] = await Promise.all([
        conversationApi.list({ q: q || undefined, limit: 100, ...filterParams(filter) }),
        folderApi.list(),
      ]);
      setItems(list.items);
      setFolders(fl);
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, [q, filter]);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  const act = async (fn) => {
    try {
      await fn();
      await load();
    } catch (e) {
      setError(getErrorMessage(e));
    }
  };

  const handleDelete = (c) =>
    window.confirm(`Delete "${c.title}"? This cannot be undone.`) &&
    act(async () => {
      await conversationApi.remove(c.id);
      if (c.id === activeId) navigate("/chat");
    });

  const createFolder = (e) => {
    e.preventDefault();
    const name = (newFolder || "").trim();
    if (!name) return setNewFolder(null);
    act(async () => {
      const f = await folderApi.create(name);
      setNewFolder(null);
      setFilter(String(f.id));
    });
  };

  const deleteFolder = () => {
    const f = folders.find((x) => String(x.id) === filter);
    if (f && window.confirm(`Delete folder "${f.name}"? Its conversations are kept.`)) {
      act(async () => {
        await folderApi.remove(f.id);
        setFilter("all");
      });
    }
  };

  return (
    <aside className="flex h-full w-full flex-col bg-slate-900/70">
      <div className="space-y-2 border-b border-slate-800 p-3">
        <button
          onClick={() => { navigate("/chat"); onNavigate?.(); }}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-2 text-sm font-medium hover:bg-indigo-500"
        >
          <Plus className="h-4 w-4" /> New conversation
        </button>
        <div className="flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-950 px-2">
          <Search className="h-4 w-4 text-slate-500" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search conversations"
            aria-label="Search conversations"
            className="w-full bg-transparent py-1.5 text-sm outline-none placeholder:text-slate-500"
          />
        </div>
        <div className="flex items-center gap-1">
          <select
            aria-label="Filter conversations"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-sm"
          >
            <option value="all">All conversations</option>
            <option value="pinned">Pinned</option>
            <option value="unfiled">Not in a folder</option>
            {folders.map((f) => (
              <option key={f.id} value={String(f.id)}>
                📁 {f.name} ({f.conversation_count})
              </option>
            ))}
          </select>
          <button onClick={() => setNewFolder("")} title="New folder" aria-label="New folder"
                  className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white">
            <FolderPlus className="h-4 w-4" />
          </button>
          {folders.some((f) => String(f.id) === filter) && (
            <button onClick={deleteFolder} title="Delete folder" aria-label="Delete folder"
                    className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-red-300">
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>
        {newFolder !== null && (
          <form onSubmit={createFolder} className="flex gap-1">
            <input
              autoFocus
              value={newFolder}
              maxLength={100}
              onChange={(e) => setNewFolder(e.target.value)}
              onKeyDown={(e) => e.key === "Escape" && setNewFolder(null)}
              placeholder="Folder name"
              aria-label="Folder name"
              className="min-w-0 flex-1 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-sm outline-none focus:border-indigo-500"
            />
            <button className="rounded bg-slate-700 px-2 text-sm hover:bg-slate-600">Add</button>
          </form>
        )}
      </div>

      <div className="min-h-0 flex-1 space-y-0.5 overflow-y-auto p-2">
        {error && <ErrorAlert message={error} onRetry={load} className="m-1" />}
        {loading ? (
          <div className="p-4"><Spinner size="sm" label="Loading…" /></div>
        ) : items.length === 0 ? (
          <p className="p-4 text-center text-sm text-slate-500">
            {query ? "No conversations match your search." : "No conversations yet."}
          </p>
        ) : (
          items.map((c) => (
            <ConversationItem
              key={c.id}
              conversation={c}
              active={c.id === activeId}
              folders={folders}
              onOpen={onNavigate}
              onRename={(id, title) => act(() => conversationApi.update(id, { title }))}
              onTogglePin={(conv) => act(() => conversationApi.update(conv.id, { is_pinned: !conv.is_pinned }))}
              onMove={(id, folder_id) => act(() => conversationApi.update(id, { folder_id }))}
              onDelete={handleDelete}
            />
          ))
        )}
      </div>
    </aside>
  );
}
