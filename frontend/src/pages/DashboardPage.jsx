import { useEffect, useState } from "react";
import { Link } from "react-router";
import { analyticsApi } from "../api";
import { getErrorMessage } from "../api/client";
import { BarList, ColumnChart } from "../components/dashboard/Charts";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

const PRETTY = {
  cpp: "C++", javascript: "JavaScript", typescript: "TypeScript", csharp: "C#", dsa: "DSA",
  dbms: "DBMS", os: "Operating systems", networks: "Computer networks", oop: "OOP", ml: "ML / AI",
  sql: "SQL", chat: "Q&A chat", explain: "Code explanation", debug: "Debugging", generate: "Code generation",
};
const pretty = (s) => PRETTY[s] ?? s.charAt(0).toUpperCase() + s.slice(1);

function Stat({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

function Card({ title, children, className = "" }) {
  return (
    <section className={`rounded-xl border border-slate-800 bg-slate-900 p-4 ${className}`}>
      <h2 className="mb-3 text-sm font-medium text-slate-200">{title}</h2>
      {children}
    </section>
  );
}

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = () => {
    setError("");
    analyticsApi.summary().then(setData).catch((e) => setError(getErrorMessage(e)));
  };
  useEffect(load, []);

  if (error) return <div className="p-6"><ErrorAlert message={error} onRetry={load} /></div>;
  if (!data) return <div className="flex h-full items-center justify-center"><Spinner label="Loading analytics…" /></div>;

  const daily = data.daily_activity.map((d) => {
    const date = new Date(`${d.day}T00:00:00`);
    return {
      label: date.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" }),
      short: date.toLocaleDateString(undefined, { day: "numeric", month: "short" }),
      value: d.count,
    };
  });
  const toBars = (rows) => rows.map((r) => ({ label: pretty(r.label), value: r.count }));

  return (
    <div className="h-full overflow-y-auto px-3 py-6 sm:px-6">
      <div className="mx-auto max-w-6xl space-y-5">
        <div>
          <h1 className="text-2xl font-semibold">Developer analytics</h1>
          <p className="mt-1 text-sm text-slate-400">Your usage of DevAssist.</p>
        </div>

        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
          <Stat label="Total questions" value={data.total_questions} />
          <Stat label="Conversations" value={data.total_conversations} />
          <Stat label="Questions (7 days)" value={data.questions_last_7_days} />
          <Stat label="Documents" value={data.total_documents} />
          <Stat label="Answers with sources" value={data.rag_answers_with_sources} hint="grounded by RAG" />
          <Stat label="Avg. response" value={data.avg_response_ms != null ? `${(data.avg_response_ms / 1000).toFixed(1)}s` : "–"} />
        </div>

        <Card title="Questions per day · last 14 days">
          <ColumnChart data={daily} label="Questions per day" />
        </Card>

        <div className="grid gap-5 md:grid-cols-3">
          <Card title="Most discussed languages">
            <BarList data={toBars(data.top_languages)} emptyText="Ask a coding question to see languages" />
          </Card>
          <Card title="Frequent technical topics">
            <BarList data={toBars(data.top_topics)} emptyText="No topics detected yet" />
          </Card>
          <Card title="How you use DevAssist">
            <BarList data={toBars(data.modes)} />
          </Card>
        </div>

        <Card title="Recent activity">
          {data.recent_activity.length === 0 ? (
            <p className="text-sm text-slate-500">No activity yet. <Link to="/chat" className="text-indigo-400 hover:underline">Start a conversation</Link>.</p>
          ) : (
            <ul className="divide-y divide-slate-800">
              {data.recent_activity.map((r, i) => (
                <li key={i}>
                  <Link to={`/chat/${r.conversation_id}`} className="flex flex-wrap items-center gap-2 py-2.5 text-sm hover:text-white">
                    <span className="min-w-0 flex-1 truncate text-slate-300">{r.question}</span>
                    <span className="rounded bg-slate-800 px-1.5 text-xs text-slate-400">{pretty(r.mode)}</span>
                    {r.language && <span className="rounded bg-slate-800 px-1.5 text-xs text-slate-400">{pretty(r.language)}</span>}
                    <time className="text-xs text-slate-500" dateTime={r.created_at}>
                      {new Date(r.created_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}
                    </time>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
