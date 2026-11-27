import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { FileText, MessageSquare, Search, Trash2, UploadCloud } from "lucide-react";
import { documentApi } from "../api";
import { getErrorMessage } from "../api/client";
import { SUBJECTS } from "../components/chat/ChatInput";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

const ACCEPT = ".pdf,.md,.txt";
const MAX_MB = 20;

export function formatBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

export default function DocumentsPage() {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [subject, setSubject] = useState("");
  const [upload, setUpload] = useState(null); // {name, progress}
  const [dragging, setDragging] = useState(false);
  const [search, setSearch] = useState({ query: "", scope: "documents", top_k: 5 });
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    documentApi
      .list()
      .then(setDocs)
      .catch((e) => setError(getErrorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(load, [load]);

  const uploadFile = async (file) => {
    if (!file) return;
    const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!ACCEPT.split(",").includes(ext)) return setError("Only PDF, Markdown (.md) and text (.txt) files are supported.");
    if (file.size > MAX_MB * 1024 * 1024) return setError(`File is larger than ${MAX_MB} MB.`);
    setError("");
    setUpload({ name: file.name, progress: 0 });
    try {
      await documentApi.upload(file, subject || undefined, (e) =>
        setUpload({ name: file.name, progress: e.total ? Math.round((e.loaded / e.total) * 100) : 0 })
      );
      load();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setUpload(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const remove = async (doc) => {
    if (!window.confirm(`Delete "${doc.original_name}" and its index?`)) return;
    try {
      await documentApi.remove(doc.id);
      setDocs((d) => d.filter((x) => x.id !== doc.id));
    } catch (e) {
      setError(getErrorMessage(e));
    }
  };

  const runSearch = async (e) => {
    e.preventDefault();
    if (!search.query.trim()) return;
    setSearching(true);
    setError("");
    try {
      setResults(await documentApi.search({ ...search, query: search.query.trim() }));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto px-3 py-6 sm:px-6">
      <div className="mx-auto max-w-5xl space-y-6">
        <div>
          <h1 className="text-2xl font-semibold">Documentation knowledge base</h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload technical PDFs or notes. They are split into chunks, embedded and indexed in your private FAISS index.
          </p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError("")} />

        {/* Upload */}
        <section
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); uploadFile(e.dataTransfer.files[0]); }}
          className={`rounded-xl border-2 border-dashed p-6 text-center transition ${
            dragging ? "border-indigo-500 bg-indigo-600/10" : "border-slate-700 bg-slate-900"
          }`}
        >
          {upload ? (
            <div className="space-y-2">
              <Spinner label={`${upload.progress < 100 ? "Uploading" : "Indexing"} ${upload.name}…`} />
              <div className="mx-auto h-1.5 max-w-sm overflow-hidden rounded bg-slate-800">
                <div className="h-full bg-indigo-500 transition-all" style={{ width: `${upload.progress}%` }} />
              </div>
            </div>
          ) : (
            <>
              <UploadCloud className="mx-auto h-8 w-8 text-slate-400" />
              <p className="mt-2 text-sm">Drag and drop a file, or</p>
              <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                <button onClick={() => inputRef.current?.click()}
                        className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium hover:bg-indigo-500">
                  Choose file
                </button>
                <select value={subject} onChange={(e) => setSubject(e.target.value)} aria-label="Subject tag"
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-sm">
                  {SUBJECTS.map(([v, l]) => <option key={v} value={v}>{v ? `Tag: ${l}` : "No subject tag"}</option>)}
                </select>
              </div>
              <p className="mt-2 text-xs text-slate-500">PDF, Markdown or text · max {MAX_MB} MB</p>
              <input ref={inputRef} type="file" accept={ACCEPT} hidden aria-label="Upload document"
                     onChange={(e) => uploadFile(e.target.files[0])} />
            </>
          )}
        </section>

        {/* Document list */}
        <section className="rounded-xl border border-slate-800 bg-slate-900">
          <h2 className="border-b border-slate-800 px-4 py-3 font-medium">Your documents</h2>
          {loading ? (
            <div className="p-4"><Spinner size="sm" label="Loading…" /></div>
          ) : docs.length === 0 ? (
            <p className="p-4 text-sm text-slate-500">No documents yet. Upload one to ask questions about it.</p>
          ) : (
            <ul className="divide-y divide-slate-800">
              {docs.map((d) => (
                <li key={d.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
                  <FileText className="h-5 w-5 text-indigo-300" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{d.original_name}</p>
                    <p className="text-xs text-slate-500">
                      {d.page_count} page{d.page_count === 1 ? "" : "s"} · {d.chunk_count} chunks · {formatBytes(d.size_bytes)}
                      {d.subject ? ` · ${d.subject}` : ""} · {new Date(d.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <button
                    onClick={() => navigate("/chat", { state: { document: { id: d.id, name: d.original_name } } })}
                    className="flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs hover:border-indigo-500"
                  >
                    <MessageSquare className="h-3.5 w-3.5" /> Ask
                  </button>
                  <button onClick={() => remove(d)} aria-label={`Delete ${d.original_name}`}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-red-300">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Semantic search */}
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Semantic search</h2>
          <p className="text-xs text-slate-500">Finds passages by meaning, not exact words. No AI call is made.</p>
          <form onSubmit={runSearch} className="mt-3 flex flex-wrap gap-2">
            <input value={search.query} onChange={(e) => setSearch({ ...search, query: e.target.value })}
                   maxLength={1000} placeholder="e.g. how is the cache eviction policy configured?" aria-label="Search query"
                   className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm outline-none focus:border-indigo-500" />
            <select value={search.scope} onChange={(e) => setSearch({ ...search, scope: e.target.value })}
                    aria-label="Search in" className="rounded-lg border border-slate-700 bg-slate-950 px-2 text-sm">
              <option value="documents">My documents</option>
              <option value="kb">Built-in knowledge base</option>
              <option value="all">Both</option>
            </select>
            <button disabled={searching || !search.query.trim()}
                    className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium hover:bg-indigo-500 disabled:opacity-40">
              {searching ? <Spinner size="sm" /> : <Search className="h-4 w-4" />} Search
            </button>
          </form>
          {results && (
            <div className="mt-4 space-y-2">
              <p className="text-xs text-slate-500">{results.count} relevant passage{results.count === 1 ? "" : "s"}</p>
              {results.results.map((r, i) => (
                <div key={i} className="rounded-lg bg-slate-800/60 p-3 text-sm">
                  <div className="mb-1 flex flex-wrap gap-2 text-xs text-slate-400">
                    <span className="font-medium text-slate-200">{r.source}</span>
                    {r.page && <span>page {r.page}</span>}
                    {r.section && <span>· {r.section}</span>}
                    <span className="ml-auto">{(r.score * 100).toFixed(0)}% match</span>
                  </div>
                  <p className="whitespace-pre-wrap text-slate-300">{r.text}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
