import { useState } from "react";
import { BookOpen, ChevronDown, FileText } from "lucide-react";

export function sourceLocation(s) {
  const parts = [];
  if (s.page) parts.push(`p. ${s.page}`);
  if (s.section) parts.push(s.section);
  return parts.join(" · ");
}

// Citations for document-grounded answers. [S1] in the answer = S1 here.
export default function SourceList({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources?.length) return null;
  const ordered = [...sources].sort((a, b) => Number(b.cited) - Number(a.cited));

  return (
    <div className="mt-3 rounded-lg border border-slate-700/70 bg-slate-900/60 text-xs">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full items-center gap-2 px-3 py-2 text-slate-300 hover:text-white"
      >
        <BookOpen className="h-3.5 w-3.5" />
        <span className="font-medium">
          {sources.length} source{sources.length > 1 ? "s" : ""}
        </span>
        <span className="truncate text-slate-500">
          {ordered
            .slice(0, 3)
            .map((s) => s.source + (s.page ? ` p.${s.page}` : ""))
            .join(", ")}
        </span>
        <ChevronDown className={`ml-auto h-3.5 w-3.5 transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <ul className="space-y-2 border-t border-slate-700/70 p-3">
          {ordered.map((s) => (
            <li key={s.label} className="rounded-md bg-slate-800/60 p-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded bg-indigo-600/30 px-1.5 py-0.5 font-mono text-indigo-200">{s.label}</span>
                <FileText className="h-3.5 w-3.5 text-slate-400" />
                <span className="font-medium text-slate-200">{s.source}</span>
                {sourceLocation(s) && <span className="text-slate-400">{sourceLocation(s)}</span>}
                <span className="rounded bg-slate-700 px-1.5 py-0.5 text-slate-300">
                  {s.scope === "kb" ? "Knowledge base" : "Your document"}
                </span>
                {s.cited && <span className="rounded bg-emerald-700/40 px-1.5 py-0.5 text-emerald-200">cited</span>}
                <span className="ml-auto text-slate-500" title="Cosine similarity">
                  {(s.score * 100).toFixed(0)}% match
                </span>
              </div>
              <p className="mt-1.5 line-clamp-3 text-slate-400">{s.snippet}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
