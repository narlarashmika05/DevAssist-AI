import { Sparkles } from "lucide-react";

export default function AuthCard({ title, subtitle, children, footer }) {
  return (
    <main className="flex min-h-dvh items-center justify-center bg-slate-950 p-4 text-slate-100">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center justify-center gap-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="text-lg font-semibold">DevAssist AI</span>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl sm:p-8">
          <h1 className="text-xl font-semibold">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-slate-400">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </div>
        {footer && <p className="mt-4 text-center text-sm text-slate-400">{footer}</p>}
      </div>
    </main>
  );
}

export function Field({ label, error, ...props }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block text-slate-300">{label}</span>
      <input
        {...props}
        aria-invalid={Boolean(error)}
        className={`w-full rounded-lg border bg-slate-950 px-3 py-2 outline-none transition focus:border-indigo-500 ${
          error ? "border-red-700" : "border-slate-700"
        }`}
      />
      {error && <span className="mt-1 block text-xs text-red-400">{error}</span>}
    </label>
  );
}
