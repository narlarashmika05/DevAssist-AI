import { AlertTriangle, X } from "lucide-react";

export default function ErrorAlert({ message, onRetry, onDismiss, className = "" }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className={`flex items-start gap-3 rounded-lg border border-red-900/60 bg-red-950/60 px-4 py-3 text-sm text-red-200 ${className}`}
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
      <p className="flex-1 break-words">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="font-medium text-red-100 underline hover:text-white">
          Retry
        </button>
      )}
      {onDismiss && (
        <button onClick={onDismiss} aria-label="Dismiss error" className="text-red-300 hover:text-white">
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
