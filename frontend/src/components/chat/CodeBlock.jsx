import { useRef, useState } from "react";
import { Check, Copy } from "lucide-react";

function languageOf(children) {
  const child = Array.isArray(children) ? children[0] : children;
  const cls = child?.props?.className || "";
  const m = /language-([\w+#-]+)/.exec(cls);
  return m ? m[1] : "";
}

// Renders a fenced code block with a language label and a copy button.
// `children` is the <code> element produced by react-markdown (already highlighted).
export default function CodeBlock({ children }) {
  const ref = useRef(null);
  const [copied, setCopied] = useState(false);
  const language = languageOf(children);

  const copy = async () => {
    const text = ref.current?.textContent ?? "";
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Fallback for non-secure contexts (http on a LAN IP)
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="group my-3 overflow-hidden rounded-lg border border-slate-700 bg-[#0d1117]">
      <div className="flex items-center justify-between border-b border-slate-700/70 bg-slate-800/60 px-3 py-1.5 text-xs text-slate-400">
        <span className="font-mono">{language || "code"}</span>
        <button
          type="button"
          onClick={copy}
          aria-label={copied ? "Copied" : "Copy code"}
          className="flex items-center gap-1 rounded px-1.5 py-0.5 hover:bg-slate-700 hover:text-slate-100"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre ref={ref} className="overflow-x-auto p-4 text-[13px] leading-relaxed">
        {children}
      </pre>
    </div>
  );
}
