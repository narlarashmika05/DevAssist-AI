import { Bot, UserRound } from "lucide-react";
import Markdown from "./Markdown";
import SourceList from "./SourceList";

const MODE_LABEL = { explain: "Explain", debug: "Debug", generate: "Generate" };

export default function MessageBubble({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser ? "bg-indigo-600" : "bg-emerald-700"
        }`}
        aria-hidden="true"
      >
        {isUser ? <UserRound className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>
      <div className={`min-w-0 max-w-[min(100%,52rem)] ${isUser ? "items-end" : ""}`}>
        <div
          className={`rounded-2xl px-4 py-3 ${
            isUser ? "rounded-tr-sm bg-indigo-600/25 ring-1 ring-indigo-500/30" : "rounded-tl-sm bg-slate-800/70 ring-1 ring-slate-700/60"
          } ${message.pending ? "opacity-70" : ""}`}
        >
          <Markdown>{message.content}</Markdown>
          {!isUser && <SourceList sources={message.sources} />}
        </div>
        <div className={`mt-1 flex flex-wrap gap-2 px-1 text-[11px] text-slate-500 ${isUser ? "justify-end" : ""}`}>
          {MODE_LABEL[message.mode] && <span className="rounded bg-slate-800 px-1.5">{MODE_LABEL[message.mode]}</span>}
          {message.language && <span className="rounded bg-slate-800 px-1.5">{message.language}</span>}
          {message.topic && <span className="rounded bg-slate-800 px-1.5">{message.topic}</span>}
          {!isUser && message.latency_ms != null && <span>{(message.latency_ms / 1000).toFixed(1)}s</span>}
          {message.created_at && (
            <time dateTime={message.created_at}>
              {new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
            </time>
          )}
        </div>
      </div>
    </div>
  );
}
