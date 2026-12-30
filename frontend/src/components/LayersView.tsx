import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Database, Layers, Search, ShieldCheck, Sparkles, X } from "lucide-react";
import { api } from "../api";
import type { PipelineOverview } from "../types";

interface Props {
  pipelineId: string;
  overview: PipelineOverview;
}

type LayerName = "bronze" | "silver" | "gold" | "quarantine";

export function LayersView({ pipelineId, overview }: Props) {
  const [layer, setLayer] = useState<LayerName>("silver");
  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [dispFilter, setDispFilter] = useState("");
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedRow, setSelectedRow] = useState<any | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setSelectedRow(null);
    api
      .getLayerRows(pipelineId, layer, search, sourceFilter, layer === "quarantine" ? dispFilter : "")
      .then((res) => {
        if (active) setRows(res.rows);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [pipelineId, layer, search, sourceFilter, dispFilter, overview.last_run?.run_id]);

  const tabs: { id: LayerName; label: string; count: number; icon: any; accent: string }[] = [
    { id: "bronze", label: "Bronze (Raw)", count: overview.counts.bronze, icon: Database, accent: "text-amber-700 bg-amber-50 border-amber-300" },
    { id: "silver", label: "Silver (CDM)", count: overview.counts.silver, icon: Layers, accent: "text-slate-800 bg-slate-100 border-slate-400" },
    { id: "gold", label: "Gold (AI-Ready)", count: overview.counts.gold, icon: Sparkles, accent: "text-yellow-800 bg-yellow-50 border-yellow-400" },
    { id: "quarantine", label: "Duplicates & Quarantine", count: overview.counts.duplicates + overview.counts.quarantine, icon: AlertTriangle, accent: "text-rose-700 bg-rose-50 border-rose-300" },
  ];

  return (
    <div className="space-y-5 animate-slide-up">
      {/* Layer Switcher */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = layer === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setLayer(t.id)}
              className={`rounded-2xl border p-4 text-left transition cursor-pointer ${
                active ? `${t.accent} ring-2 ring-indigo-100 shadow-xs` : "bg-white border-slate-200 hover:border-slate-300"
              }`}
            >
              <div className="flex items-center justify-between">
                <Icon className="w-4 h-4" />
                <span className="text-xl font-extrabold tabular-nums">{t.count}</span>
              </div>
              <p className="text-xs font-bold mt-2">{t.label}</p>
            </button>
          );
        })}
      </div>

      {/* Filters */}
      <div className="rounded-2xl bg-white border border-slate-200 p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={`Search ${layer} records...`}
            className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400"
          />
        </div>
        <select
          value={sourceFilter}
          onChange={(e) => setSourceFilter(e.target.value)}
          className="px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-200"
        >
          <option value="">All Sources</option>
          {overview.by_source.map((s) => (
            <option key={s.source_system} value={s.source_system}>
              {s.source_system} ({s.rows})
            </option>
          ))}
        </select>
        {layer === "quarantine" && (
          <select
            value={dispFilter}
            onChange={(e) => setDispFilter(e.target.value)}
            className="px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-200"
          >
            <option value="">All Dispositions</option>
            <option value="QUARANTINE">Quarantined (Needs Human)</option>
            <option value="DUPLICATE">Duplicates Removed</option>
          </select>
        )}
      </div>

      {/* Table + Drawer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className={`${selectedRow ? "lg:col-span-8" : "lg:col-span-12"} rounded-2xl bg-white border border-slate-200 overflow-hidden`}>
          <div className="overflow-x-auto max-h-[540px]">
            <table className="w-full text-left border-collapse">
              <thead className="bg-slate-50 border-b border-slate-200 sticky top-0 z-10">
                {layer === "bronze" && (
                  <tr className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Source</th>
                    <th className="px-4 py-3">Batch</th>
                    <th className="px-4 py-3">Watermark</th>
                    <th className="px-4 py-3">Raw Payload Preview</th>
                  </tr>
                )}
                {layer === "silver" && (
                  <tr className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-3">Entity Key</th>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Date (ISO)</th>
                    <th className="px-4 py-3">Amount</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                )}
                {layer === "gold" && (
                  <tr className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-3">Entity Key</th>
                    <th className="px-4 py-3">Title</th>
                    <th className="px-4 py-3">AI-Ready Context Chunk</th>
                    <th className="px-4 py-3">Score</th>
                  </tr>
                )}
                {layer === "quarantine" && (
                  <tr className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Source</th>
                    <th className="px-4 py-3">Reason Code</th>
                    <th className="px-4 py-3">Plain-English Explanation</th>
                  </tr>
                )}
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {loading && (
                  <tr>
                    <td colSpan={6} className="px-4 py-10 text-center text-slate-400">
                      Loading {layer} records...
                    </td>
                  </tr>
                )}
                {!loading && rows.length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-4 py-10 text-center text-slate-400">
                      No matching rows in {layer}.
                    </td>
                  </tr>
                )}
                {!loading &&
                  rows.map((r, i) => (
                    <tr
                      key={i}
                      onClick={() => setSelectedRow(r)}
                      className={`hover:bg-indigo-50/40 cursor-pointer transition ${
                        selectedRow === r ? "bg-indigo-50/70" : ""
                      }`}
                    >
                      {layer === "bronze" && (
                        <>
                          <td className="px-4 py-2.5 font-mono-num text-slate-500">#{r.bronze_id}</td>
                          <td className="px-4 py-2.5">
                            <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold text-[11px]">
                              {r.source_system}
                            </span>
                          </td>
                          <td className="px-4 py-2.5 font-mono-num text-slate-600">{r.batch_id}</td>
                          <td className="px-4 py-2.5 font-mono-num text-slate-600">{r.source_updated_at || "—"}</td>
                          <td className="px-4 py-2.5 font-mono text-[11px] text-slate-600 max-w-md truncate">{r.raw_json}</td>
                        </>
                      )}
                      {layer === "silver" && (
                        <>
                          <td className="px-4 py-2.5 font-mono-num font-semibold text-slate-900">
                            <div className="flex items-center gap-1.5">
                              {r.entity_key}
                              {r.was_collision_resolved === 1 && (
                                <span
                                  className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-sans font-bold bg-indigo-100 text-indigo-700"
                                  title="Overlapping ID safely separated using composite key"
                                >
                                  <ShieldCheck className="w-3 h-3" /> safe
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-2.5 font-medium text-slate-800">{r.full_name || "—"}</td>
                          <td className="px-4 py-2.5 font-mono-num text-slate-600">{r.event_date || "—"}</td>
                          <td className="px-4 py-2.5 font-mono-num text-slate-800">
                            {r.amount !== null && r.amount !== undefined
                              ? `${r.currency === "INR" ? "₹" : r.currency === "EUR" ? "€" : r.currency === "GBP" ? "£" : "$"}${Number(r.amount).toLocaleString("en-US", { minimumFractionDigits: 2 })} ${r.currency || "USD"}`
                              : "—"}
                          </td>
                          <td className="px-4 py-2.5 text-slate-600">{r.category}</td>
                          <td className="px-4 py-2.5">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                r.status_text === "COMPLETED"
                                  ? "bg-emerald-100 text-emerald-700"
                                  : r.status_text === "PENDING"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-slate-100 text-slate-700"
                              }`}
                            >
                              {r.status_text}
                            </span>
                          </td>
                        </>
                      )}
                      {layer === "gold" && (
                        <>
                          <td className="px-4 py-2.5 font-mono-num font-semibold text-amber-900">{r.entity_key}</td>
                          <td className="px-4 py-2.5 font-semibold text-slate-900 whitespace-nowrap">{r.display_title}</td>
                          <td className="px-4 py-2.5 text-slate-600 max-w-lg truncate">{r.summary_text}</td>
                          <td className="px-4 py-2.5 font-mono-num text-emerald-700 font-bold">{r.quality_score}%</td>
                        </>
                      )}
                      {layer === "quarantine" && (
                        <>
                          <td className="px-4 py-2.5">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                r.disposition === "QUARANTINE"
                                  ? "bg-rose-100 text-rose-700"
                                  : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              {r.disposition}
                            </span>
                          </td>
                          <td className="px-4 py-2.5 font-mono-num text-slate-700">{r.source_system}</td>
                          <td className="px-4 py-2.5 font-mono text-[11px] font-semibold text-slate-800">{r.reason_code}</td>
                          <td className="px-4 py-2.5 text-slate-600 max-w-md">{r.reason_message}</td>
                        </>
                      )}
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Side Detail Inspector */}
        {selectedRow && (
          <div className="lg:col-span-4 rounded-2xl bg-white border border-slate-200 p-4 space-y-3 h-fit sticky top-20">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-bold text-slate-900">Row Inspector</h4>
              <button onClick={() => setSelectedRow(null)} className="p-1 hover:bg-slate-100 rounded-lg cursor-pointer">
                <X className="w-4 h-4 text-slate-500" />
              </button>
            </div>
            {layer === "quarantine" && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 space-y-1.5">
                <p className="text-xs font-bold text-rose-800">{selectedRow.reason_code}</p>
                <p className="text-xs text-rose-900">{selectedRow.reason_message}</p>
                <p className="text-[11px] font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-2 py-1 mt-2">
                  Suggested Fix: {selectedRow.suggested_fix}
                </p>
              </div>
            )}
            {layer === "gold" && (
              <div className="space-y-2">
                <div className="rounded-xl bg-yellow-50 border border-yellow-200 p-3">
                  <p className="text-[10px] font-bold uppercase text-amber-800 mb-1">RAG / Chatbot Context</p>
                  <p className="text-xs text-slate-800 leading-relaxed">{selectedRow.summary_text}</p>
                </div>
                <div className="rounded-xl bg-indigo-50 border border-indigo-200 p-3 space-y-1.5">
                  <p className="text-[10px] font-bold uppercase text-indigo-700">Fine-Tuning Prompt / Completion</p>
                  <p className="text-[11px] text-slate-700"><strong>User:</strong> {selectedRow.ai_prompt}</p>
                  <p className="text-[11px] text-slate-700"><strong>Assistant:</strong> {selectedRow.ai_completion}</p>
                </div>
              </div>
            )}
            {layer === "silver" && selectedRow.was_collision_resolved === 1 && (
              <div className="rounded-xl bg-indigo-50 border border-indigo-200 p-3 flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
                <p className="text-xs text-indigo-900">
                  <strong>Collision prevented!</strong> Source ID <code>{selectedRow.raw_business_key}</code> existed in multiple
                  systems, so the Brain created composite key <code>{selectedRow.entity_key}</code>.
                </p>
              </div>
            )}
            <div>
              <p className="text-[10px] font-bold uppercase text-slate-500 mb-1">Record JSON</p>
              <pre className="text-[11px] font-mono bg-slate-900 text-slate-100 rounded-xl p-3 overflow-x-auto max-h-72">
                {JSON.stringify(
                  layer === "bronze" || layer === "quarantine"
                    ? selectedRow.raw_data
                    : layer === "gold"
                    ? selectedRow.structured
                    : {
                        entity_key: selectedRow.entity_key,
                        source_system: selectedRow.source_system,
                        full_name: selectedRow.full_name,
                        email: selectedRow.email,
                        event_date: selectedRow.event_date,
                        amount: selectedRow.amount,
                        category: selectedRow.category,
                        status_text: selectedRow.status_text,
                        notes: selectedRow.notes,
                        watermark: selectedRow.source_updated_at,
                        completeness: `${selectedRow.completeness_score}%`,
                      },
                  null,
                  2
                )}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
