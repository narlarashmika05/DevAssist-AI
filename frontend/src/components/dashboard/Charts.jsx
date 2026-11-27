import { useState } from "react";

// Single-series charts for the dashboard. One validated hue (dark mode, passes
// lightness/chroma/contrast vs the slate-900 surface) -> no legend needed; the
// card title names the series. Text always uses text colours, never the series colour.
const SERIES = "#3987e5";

export function ColumnChart({ data, label, height = 160 }) {
  const [hover, setHover] = useState(null);
  const [showTable, setShowTable] = useState(false);
  const max = Math.max(1, ...data.map((d) => d.value));

  return (
    <div>
      <div className="mb-2 flex justify-end">
        <button onClick={() => setShowTable((s) => !s)} className="text-xs text-slate-400 hover:text-slate-200">
          {showTable ? "Show chart" : "Show table"}
        </button>
      </div>
      {showTable ? (
        <DataTable rows={data} label={label} />
      ) : (
        <div className="relative">
          <div className="flex items-end gap-0.5 border-b border-slate-700" style={{ height }} role="img"
               aria-label={`${label}: ${data.map((d) => `${d.label} ${d.value}`).join(", ")}`}>
            {data.map((d, i) => (
              <div
                key={d.label}
                tabIndex={0}
                onMouseEnter={() => setHover(i)}
                onMouseLeave={() => setHover(null)}
                onFocus={() => setHover(i)}
                onBlur={() => setHover(null)}
                aria-label={`${d.label}: ${d.value}`}
                className="group flex h-full flex-1 cursor-default items-end justify-center outline-none"
              >
                <div
                  className={`w-full max-w-6 rounded-t transition-opacity ${hover !== null && hover !== i ? "opacity-50" : ""}`}
                  style={{ height: `${(d.value / max) * 100}%`, minHeight: d.value ? 2 : 0, background: SERIES }}
                />
              </div>
            ))}
          </div>
          <div className="mt-1 flex gap-0.5 text-[10px] text-slate-500">
            {data.map((d, i) => (
              <span key={d.label} className="flex-1 truncate text-center">
                {i % 2 === 0 || data.length <= 7 ? d.short ?? d.label : ""}
              </span>
            ))}
          </div>
          <span className="absolute -top-1 left-0 text-[10px] text-slate-500">{max}</span>
          {hover !== null && (
            <div
              role="tooltip"
              className="pointer-events-none absolute -top-8 rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100 shadow-lg"
              style={{ left: `calc(${((hover + 0.5) / data.length) * 100}% - 40px)` }}
            >
              <span className="text-slate-400">{data[hover].label}</span> · <b>{data[hover].value}</b>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function BarList({ data, emptyText = "No data yet" }) {
  if (!data.length) return <p className="py-6 text-center text-sm text-slate-500">{emptyText}</p>;
  const max = Math.max(1, ...data.map((d) => d.value));
  return (
    <ul className="space-y-2.5">
      {data.map((d) => (
        <li key={d.label} className="text-sm" title={`${d.label}: ${d.value}`}>
          <div className="mb-1 flex justify-between gap-2">
            <span className="truncate text-slate-300">{d.label}</span>
            <span className="tabular-nums text-slate-400">{d.value}</span>
          </div>
          <div className="h-2 rounded-r bg-slate-800">
            <div className="h-2 rounded-r" style={{ width: `${(d.value / max) * 100}%`, background: SERIES }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

function DataTable({ rows, label }) {
  return (
    <div className="max-h-48 overflow-y-auto">
      <table className="w-full text-xs">
        <caption className="sr-only">{label}</caption>
        <thead className="text-left text-slate-400">
          <tr><th className="py-1">Day</th><th className="py-1 text-right">Questions</th></tr>
        </thead>
        <tbody className="text-slate-300">
          {rows.map((r) => (
            <tr key={r.label} className="border-t border-slate-800">
              <td className="py-1">{r.label}</td>
              <td className="py-1 text-right tabular-nums">{r.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
