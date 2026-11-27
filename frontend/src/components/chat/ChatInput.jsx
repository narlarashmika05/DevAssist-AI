import { useEffect, useRef, useState } from "react";
import { Database, FileText, Send, X } from "lucide-react";

export const SUBJECTS = [
  ["", "Any subject"],
  ["python", "Python"],
  ["java", "Java"],
  ["c", "C"],
  ["cpp", "C++"],
  ["javascript", "JavaScript"],
  ["react", "React"],
  ["sql", "SQL"],
  ["dsa", "DSA"],
  ["dbms", "DBMS"],
  ["os", "Operating Systems"],
  ["networks", "Computer Networks"],
];

// Message box + retrieval options. Enter sends, Shift+Enter adds a new line.
export default function ChatInput({ onSend, disabled, options, setOptions, pinnedDocument, onClearDocument }) {
  const [text, setText] = useState("");
  const ref = useRef(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 240)}px`;
  }, [text]);

  const submit = (e) => {
    e?.preventDefault();
    const value = text.trim();
    if (!value || disabled) return;
    onSend(value);
    setText("");
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
  };

  return (
    <form onSubmit={submit} className="border-t border-slate-800 bg-slate-950/90 px-3 pb-3 pt-2 sm:px-6">
      <div className="mx-auto max-w-4xl">
        <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-slate-400">
          <label className="flex cursor-pointer items-center gap-1.5">
            <input
              type="checkbox"
              checked={options.useRag}
              onChange={(e) => setOptions({ ...options, useRag: e.target.checked })}
              className="accent-indigo-500"
            />
            <Database className="h-3.5 w-3.5" /> Use knowledge base (RAG)
          </label>
          {options.useRag && !pinnedDocument && (
            <>
              <select
                aria-label="Search scope"
                value={options.scope}
                onChange={(e) => setOptions({ ...options, scope: e.target.value })}
                className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5"
              >
                <option value="all">Docs + knowledge base</option>
                <option value="kb">Built-in knowledge base</option>
                <option value="documents">My documents only</option>
              </select>
              <select
                aria-label="Subject filter"
                value={options.subject}
                onChange={(e) => setOptions({ ...options, subject: e.target.value })}
                className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5"
              >
                {SUBJECTS.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </>
          )}
          {pinnedDocument && (
            <span className="flex items-center gap-1 rounded-full bg-indigo-600/25 px-2 py-0.5 text-indigo-200">
              <FileText className="h-3.5 w-3.5" /> Asking about: {pinnedDocument.name}
              <button type="button" onClick={onClearDocument} aria-label="Stop asking about this document">
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          )}
        </div>
        <div className="flex items-end gap-2 rounded-xl border border-slate-700 bg-slate-900 p-2 focus-within:border-indigo-500">
          <textarea
            ref={ref}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onKeyDown}
            maxLength={8000}
            placeholder="Ask a technical question… (Shift+Enter for a new line)"
            aria-label="Message"
            className="max-h-60 flex-1 resize-none bg-transparent px-2 py-1.5 text-sm outline-none placeholder:text-slate-500"
          />
          <button
            type="submit"
            disabled={disabled || !text.trim()}
            aria-label="Send message"
            className="rounded-lg bg-indigo-600 p-2 hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </form>
  );
}
