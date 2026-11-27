export default function Spinner({ label, size = "md" }) {
  const dims = size === "sm" ? "h-4 w-4 border-2" : "h-6 w-6 border-2";
  return (
    <span role="status" className="inline-flex items-center gap-2 text-slate-400">
      <span
        className={`${dims} animate-spin rounded-full border-slate-600 border-t-indigo-400`}
        aria-hidden="true"
      />
      {label && <span className="text-sm">{label}</span>}
    </span>
  );
}
