import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router";
import { Menu, Sparkles, X } from "lucide-react";
import { chatApi, conversationApi } from "../api";
import { getErrorMessage } from "../api/client";
import ConversationSidebar from "../components/chat/ConversationSidebar";
import MessageBubble from "../components/chat/MessageBubble";
import ChatInput from "../components/chat/ChatInput";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

const SUGGESTIONS = [
  "What are the four conditions for a deadlock?",
  "Explain the difference between WHERE and HAVING with an example",
  "How does useEffect cleanup work in React?",
  "When should I use a HashMap vs a TreeMap in Java?",
  "Explain the TCP three-way handshake",
  "What is the time complexity of quicksort and why?",
];

export default function ChatPage() {
  const { conversationId } = useParams();
  const id = conversationId ? Number(conversationId) : null;
  const navigate = useNavigate();
  const location = useLocation();

  const [messages, setMessages] = useState([]);
  const [title, setTitle] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [lastFailed, setLastFailed] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [options, setOptions] = useState({ useRag: true, scope: "all", subject: "" });
  const [pinnedDoc, setPinnedDoc] = useState(location.state?.document ?? null);
  const justCreated = useRef(null); // id of a conversation we just created (keep local state)
  const bottomRef = useRef(null);

  // Load history whenever the selected conversation changes.
  useEffect(() => {
    setError("");
    if (id && justCreated.current === id) {
      justCreated.current = null;
      return;
    }
    if (!id) {
      setMessages([]);
      setTitle("");
      return;
    }
    let cancelled = false;
    setLoadingHistory(true);
    Promise.all([conversationApi.get(id), conversationApi.messages(id, { limit: 200 })])
      .then(([conv, msgs]) => {
        if (cancelled) return;
        setTitle(conv.title);
        setMessages(msgs);
      })
      .catch((e) => !cancelled && (setMessages([]), setError(getErrorMessage(e))))
      .finally(() => !cancelled && setLoadingHistory(false));
    return () => {
      cancelled = true;
    };
  }, [id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  const send = useCallback(
    async (text) => {
      const temp = { id: `tmp-${Date.now()}`, role: "user", content: text, mode: "chat", pending: true };
      setMessages((prev) => [...prev, temp]);
      setSending(true);
      setError("");
      setLastFailed(null);
      try {
        const res = await chatApi.send({
          message: text,
          conversation_id: id ?? undefined,
          use_rag: options.useRag,
          scope: options.scope,
          subject: options.subject || undefined,
          document_ids: pinnedDoc ? [pinnedDoc.id] : undefined,
        });
        setMessages((prev) => [...prev.filter((m) => m.id !== temp.id), res.user_message, res.assistant_message]);
        setTitle(res.conversation_title);
        setRefreshKey((k) => k + 1);
        if (!id) {
          justCreated.current = res.conversation_id;
          navigate(`/chat/${res.conversation_id}`, { replace: true, state: location.state });
        }
      } catch (e) {
        setMessages((prev) => prev.filter((m) => m.id !== temp.id));
        setError(getErrorMessage(e));
        setLastFailed(text);
      } finally {
        setSending(false);
      }
    },
    [id, options, pinnedDoc, navigate, location.state]
  );

  const sidebar = (
    <ConversationSidebar activeId={id} refreshKey={refreshKey} onNavigate={() => setSidebarOpen(false)} />
  );

  return (
    <div className="flex h-full">
      {/* Desktop sidebar */}
      <div className="hidden w-72 shrink-0 border-r border-slate-800 md:block">{sidebar}</div>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-80 max-w-[85%] border-r border-slate-800 bg-slate-950">{sidebar}</div>
          <button aria-label="Close sidebar" className="flex-1 bg-black/60" onClick={() => setSidebarOpen(false)} />
        </div>
      )}

      <section className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-2 border-b border-slate-800 px-3 py-2.5 sm:px-6">
          <button
            className="rounded p-1.5 text-slate-300 hover:bg-slate-800 md:hidden"
            aria-label="Open conversations"
            onClick={() => setSidebarOpen(true)}
          >
            {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
          <h1 className="truncate text-sm font-medium text-slate-200">{title || "New conversation"}</h1>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-3 py-6 sm:px-6">
          <div className="mx-auto max-w-4xl space-y-6">
            {loadingHistory ? (
              <div className="flex justify-center py-10"><Spinner label="Loading conversation…" /></div>
            ) : messages.length === 0 && !sending ? (
              <div className="py-10 text-center">
                <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-600">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="text-xl font-semibold">How can I help you code today?</h2>
                <p className="mx-auto mt-2 max-w-lg text-sm text-slate-400">
                  Ask about Python, Java, C/C++, JavaScript, React, SQL, DSA, DBMS, operating systems or networks.
                  Answers grounded in documentation show their sources.
                </p>
                <div className="mx-auto mt-6 grid max-w-2xl gap-2 sm:grid-cols-2">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      onClick={() => send(s)}
                      className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 text-left text-sm text-slate-300 hover:border-indigo-500/60 hover:text-white"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => <MessageBubble key={m.id} message={m} />)
            )}
            {sending && (
              <div className="flex items-center gap-3 pl-11 text-sm text-slate-400" aria-live="polite">
                <Spinner size="sm" /> DevAssist is thinking…
              </div>
            )}
            {error && (
              <ErrorAlert
                message={error}
                onRetry={lastFailed ? () => send(lastFailed) : undefined}
                onDismiss={() => setError("")}
              />
            )}
            <div ref={bottomRef} />
          </div>
        </div>

        <ChatInput
          onSend={send}
          disabled={sending || loadingHistory}
          options={options}
          setOptions={setOptions}
          pinnedDocument={pinnedDoc}
          onClearDocument={() => setPinnedDoc(null)}
        />
      </section>
    </div>
  );
}
