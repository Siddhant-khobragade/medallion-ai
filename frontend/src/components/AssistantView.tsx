import { useEffect, useState } from "react";
import { Bot, Check, Code2, Copy, Download, FileJson, FileSpreadsheet, Send, ShieldCheck } from "lucide-react";
import { api } from "../api";
import type { PipelineOverview } from "../types";

interface Props {
  pipelineId: string;
  overview: PipelineOverview;
}

interface Msg {
  role: "user" | "assistant";
  text: string;
  highlights?: string[];
}

export function AssistantView({ pipelineId, overview }: Props) {
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "assistant",
      text: `Hi! I'm the **MedallionAI Data Doctor**. Ask me anything about **${overview.pipeline.name}** in plain English — like how the Brain fixed errors, why rows are in Quarantine, or how overlapping IDs were protected.`,
      highlights: [`${overview.counts.gold} Gold rows`, `${overview.counts.bronze} Bronze rows`],
    },
  ]);
  const [input, setInput] = useState("");
  const [asking, setAsking] = useState(false);
  const [codeTab, setCodeTab] = useState<"pyspark" | "sql">("pyspark");
  const [code, setCode] = useState({ pyspark: "", sql: "" });
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api.getCode(pipelineId).then(setCode);
  }, [pipelineId, overview.last_run?.run_id]);

  const ask = async (q: string) => {
    if (!q.trim()) return;
    setMessages((m) => [...m, { role: "user", text: q }]);
    setInput("");
    setAsking(true);
    try {
      const res = await api.askDoctor(pipelineId, q);
      setMessages((m) => [...m, { role: "assistant", text: res.answer, highlights: res.highlights }]);
    } finally {
      setAsking(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(code[codeTab]);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };

  const quickPrompts = [
    "How did the Brain fix the issues?",
    "Explain overlapping IDs",
    "Why are rows in Quarantine?",
    "Prove nothing was lost",
    "How do watermarks prevent duplicates?",
  ];

  const renderMarkdownLite = (text: string) =>
    text.split("\n").map((line, i) => {
      const formatted = line
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-slate-100 font-mono text-[11px] text-indigo-800">$1</code>');
      return <p key={i} className={line.startsWith("-") ? "pl-3" : ""} dangerouslySetInnerHTML={{ __html: formatted || "&nbsp;" }} />;
    });

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Export Gold Bar */}
      <div className="rounded-2xl bg-white border border-slate-200 p-5">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Export AI-Ready Gold Data & Audit Reports</h2>
            <p className="text-sm text-slate-600 mt-0.5">
              Download clean, deduplicated, balanced outputs ready for chatbots, RAG, fine-tuning, or enterprise compliance.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <a
              href={api.exportUrl(pipelineId, "jsonl")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-amber-500 hover:bg-amber-600 text-white transition"
            >
              <FileJson className="w-3.5 h-3.5" /> Gold AI JSONL
            </a>
            <a
              href={api.exportUrl(pipelineId, "csv")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white transition"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" /> Gold Clean CSV
            </a>
            <a
              href={api.exportUrl(pipelineId, "audit")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white transition"
            >
              <ShieldCheck className="w-3.5 h-3.5" /> Audit Proof JSON
            </a>
            <a
              href={api.exportUrl(pipelineId, "pyspark")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 transition"
            >
              <Download className="w-3.5 h-3.5" /> PySpark Script
            </a>
          </div>
        </div>
      </div>

      {/* Main Split: Plain-English AI Doctor + Generated Production Code */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* AI Doctor Chat */}
        <div className="lg:col-span-5 rounded-2xl bg-white border border-slate-200 flex flex-col h-[540px] overflow-hidden">
          <div className="px-4 py-3.5 border-b border-slate-200 flex items-center gap-2.5 bg-indigo-50/50">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">AI Data Doctor</h3>
              <p className="text-[11px] text-slate-500">Explains every error & Brain fix in plain English</p>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[90%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed space-y-1 ${
                    m.role === "user"
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-50 border border-slate-200 text-slate-800"
                  }`}
                >
                  {m.role === "assistant" ? renderMarkdownLite(m.text) : m.text}
                  {m.highlights && m.highlights.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1.5">
                      {m.highlights.map((h, hi) => (
                        <span key={hi} className="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 font-semibold text-[10px]">
                          {h}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {asking && <p className="text-xs text-slate-400 animate-pulse-soft">Checking live SQL tables...</p>}
          </div>

          <div className="px-3 pt-2 pb-1 flex gap-1.5 overflow-x-auto border-t border-slate-100">
            {quickPrompts.map((qp) => (
              <button
                key={qp}
                onClick={() => ask(qp)}
                className="shrink-0 text-[11px] font-medium px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-100 hover:text-indigo-700 text-slate-600 transition cursor-pointer"
              >
                {qp}
              </button>
            ))}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              ask(input);
            }}
            className="p-3 flex items-center gap-2 border-t border-slate-200"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about this run..."
              className="flex-1 text-xs rounded-xl border border-slate-200 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
            <button
              type="submit"
              disabled={asking || !input.trim()}
              className="p-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-40 cursor-pointer"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>

        {/* Auto-Generated Production Code Viewer */}
        <div className="lg:col-span-7 rounded-2xl bg-slate-950 border border-slate-800 flex flex-col h-[540px] overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Code2 className="w-4 h-4 text-indigo-400" />
              <div className="flex rounded-lg bg-slate-900 p-0.5 border border-slate-800">
                <button
                  onClick={() => setCodeTab("pyspark")}
                  className={`px-3 py-1 rounded-md text-xs font-semibold transition cursor-pointer ${
                    codeTab === "pyspark" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
                  }`}
                >
                  PySpark + Delta MERGE
                </button>
                <button
                  onClick={() => setCodeTab("sql")}
                  className={`px-3 py-1 rounded-md text-xs font-semibold transition cursor-pointer ${
                    codeTab === "sql" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
                  }`}
                >
                  Reconciliation SQL
                </button>
              </div>
            </div>
            <button
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 transition cursor-pointer"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <pre className="flex-1 overflow-auto p-4 text-[12px] leading-relaxed font-mono text-slate-200">
            {code[codeTab] || "# Loading generated pipeline code..."}
          </pre>
        </div>
      </div>
    </div>
  );
}
