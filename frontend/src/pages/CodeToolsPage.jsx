import { useState } from "react";
import { Link } from "react-router";
import { Bug, ExternalLink, FileCode2, Wand2 } from "lucide-react";
import { codeApi } from "../api";
import { getErrorMessage } from "../api/client";
import Markdown from "../components/chat/Markdown";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

const LANGUAGES = [
  ["python", "Python"], ["java", "Java"], ["c", "C"], ["cpp", "C++"], ["javascript", "JavaScript"],
  ["typescript", "TypeScript"], ["sql", "SQL"], ["go", "Go"], ["rust", "Rust"], ["csharp", "C#"],
  ["kotlin", "Kotlin"],
];

const TOOLS = {
  explain: { label: "Explain code", icon: FileCode2, blurb: "Line-by-line walkthrough, functions, algorithm and complexity." },
  debug: { label: "Debug code", icon: Bug, blurb: "Root cause, explanation, fix and corrected code." },
  generate: { label: "Generate code", icon: Wand2, blurb: "Code from a requirement, with sample I/O, edge cases and complexity." },
};

const textarea =
  "w-full rounded-lg border border-slate-700 bg-slate-950 p-3 font-mono text-[13px] outline-none focus:border-indigo-500";

export default function CodeToolsPage() {
  const [tool, setTool] = useState("explain");
  const [form, setForm] = useState({ code: "", error_message: "", expected_behavior: "", requirement: "", notes: "", language: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const canSubmit =
    tool === "generate" ? form.requirement.trim().length >= 5 : form.code.trim().length > 0;

  const submit = async (e) => {
    e.preventDefault();
    if (!canSubmit || busy) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const lang = form.language || undefined;
      let res;
      if (tool === "explain") res = await codeApi.explain({ code: form.code, language: lang });
      else if (tool === "debug")
        res = await codeApi.debug({
          code: form.code,
          language: lang,
          error_message: form.error_message || undefined,
          expected_behavior: form.expected_behavior || undefined,
        });
      else
        res = await codeApi.generate({ requirement: form.requirement, language: form.language || "python", notes: form.notes || undefined });
      setResult(res);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto px-3 py-6 sm:px-6">
      <div className="mx-auto max-w-5xl">
        <h1 className="text-2xl font-semibold">Code tools</h1>
        <p className="mt-1 text-sm text-slate-400">Results are saved to your conversation history.</p>

        <div role="tablist" className="mt-5 grid gap-2 sm:grid-cols-3">
          {Object.entries(TOOLS).map(([key, t]) => (
            <button
              key={key}
              role="tab"
              aria-selected={tool === key}
              onClick={() => { setTool(key); setResult(null); setError(""); }}
              className={`rounded-xl border p-3 text-left transition ${
                tool === key ? "border-indigo-500 bg-indigo-600/15" : "border-slate-800 bg-slate-900 hover:border-slate-600"
              }`}
            >
              <span className="flex items-center gap-2 font-medium"><t.icon className="h-4 w-4" /> {t.label}</span>
              <span className="mt-1 block text-xs text-slate-400">{t.blurb}</span>
            </button>
          ))}
        </div>

        <form onSubmit={submit} className="mt-5 space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
          <label className="flex items-center gap-2 text-sm text-slate-300">
            Language
            <select value={form.language} onChange={set("language")} aria-label="Language"
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-1">
              <option value="">{tool === "generate" ? "Python (default)" : "Auto-detect"}</option>
              {LANGUAGES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>

          {tool === "generate" ? (
            <>
              <textarea rows={5} value={form.requirement} onChange={set("requirement")} maxLength={5000}
                        aria-label="Requirement" className={textarea.replace("font-mono ", "")}
                        placeholder="Describe what the code should do, e.g. 'Find the longest palindromic substring of a string'" />
              <input value={form.notes} onChange={set("notes")} maxLength={2000} aria-label="Constraints"
                     placeholder="Optional constraints (e.g. no external libraries, O(n) time)"
                     className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm outline-none focus:border-indigo-500" />
            </>
          ) : (
            <>
              <textarea rows={12} value={form.code} onChange={set("code")} maxLength={20000} spellCheck={false}
                        aria-label="Source code" className={textarea} placeholder="Paste your code here…" />
              {tool === "debug" && (
                <>
                  <textarea rows={4} value={form.error_message} onChange={set("error_message")} maxLength={10000}
                            aria-label="Error message" className={textarea}
                            placeholder="Paste the error message / stack trace (optional)" />
                  <input value={form.expected_behavior} onChange={set("expected_behavior")} maxLength={2000}
                         aria-label="Expected behaviour" placeholder="What should the code do? (optional)"
                         className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm outline-none focus:border-indigo-500" />
                </>
              )}
            </>
          )}
          <div className="flex items-center justify-end gap-3">
            <span className="text-xs text-slate-500">
              {tool === "generate" ? `${form.requirement.length}/5000` : `${form.code.length}/20000`}
            </span>
            <button type="submit" disabled={!canSubmit || busy}
                    className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium hover:bg-indigo-500 disabled:opacity-40">
              {busy && <Spinner size="sm" />} {TOOLS[tool].label}
            </button>
          </div>
        </form>

        <ErrorAlert message={error} className="mt-4" onDismiss={() => setError("")} />

        {result && (
          <article className="mt-5 rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-slate-400">
              {result.detected_language && (
                <span className="rounded bg-slate-800 px-2 py-0.5">Language: {result.detected_language}</span>
              )}
              {result.assistant_message.latency_ms != null && (
                <span>{(result.assistant_message.latency_ms / 1000).toFixed(1)}s</span>
              )}
              <Link to={`/chat/${result.conversation_id}`} className="ml-auto flex items-center gap-1 text-indigo-400 hover:underline">
                Continue in chat <ExternalLink className="h-3.5 w-3.5" />
              </Link>
            </div>
            <Markdown>{result.assistant_message.content}</Markdown>
          </article>
        )}
      </div>
    </div>
  );
}
