import { useEffect, useState } from "react";
import { getHealth } from "../api/health";
import { getErrorMessage } from "../api/client";

// Module 1 page: proves React -> FastAPI -> MySQL communication works.
export default function StatusPage() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const check = () => {
    setLoading(true);
    setError("");
    getHealth()
      .then(setHealth)
      .catch((e) => {
        setHealth(null);
        setError(getErrorMessage(e));
      })
      .finally(() => setLoading(false));
  };

  useEffect(check, []);

  const Row = ({ label, value, ok }) => (
    <div className="flex justify-between border-b border-slate-800 py-2">
      <span className="text-slate-400">{label}</span>
      <span className={ok === undefined ? "" : ok ? "text-emerald-400" : "text-red-400"}>
        {value}
      </span>
    </div>
  );

  return (
    <main className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl">
        <h1 className="text-2xl font-semibold">AI Developer Assistant</h1>
        <p className="mb-6 text-sm text-slate-400">System status</p>

        {loading && <p className="text-slate-400">Checking backend…</p>}

        {error && (
          <div className="rounded-lg border border-red-800 bg-red-950 p-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {health && !loading && (
          <div className="text-sm">
            <Row label="Frontend" value="ok" ok />
            <Row label="Backend API" value={health.status} ok={health.status === "ok"} />
            <Row label="MySQL" value={health.database} ok={health.database === "ok"} />
            <Row label="Version" value={health.version} />
            <Row label="Environment" value={health.environment} />
          </div>
        )}

        <button
          onClick={check}
          className="mt-6 w-full rounded-lg bg-indigo-600 py-2 font-medium hover:bg-indigo-500 disabled:opacity-50"
          disabled={loading}
        >
          Re-check
        </button>
      </div>
    </main>
  );
}
