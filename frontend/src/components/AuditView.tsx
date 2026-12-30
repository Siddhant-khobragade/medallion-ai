import { useEffect, useState } from "react";
import { Activity, CheckCircle2, Clock, History, ShieldCheck, AlertTriangle } from "lucide-react";
import { api } from "../api";
import type { AuditRun, BrainIteration, PipelineOverview, Watermark } from "../types";

interface Props {
  pipelineId: string;
  overview: PipelineOverview;
}

export function AuditView({ pipelineId, overview }: Props) {
  const [runs, setRuns] = useState<AuditRun[]>([]);
  const [watermarks, setWatermarks] = useState<Watermark[]>([]);
  const [selectedRun, setSelectedRun] = useState<string | null>(null);
  const [runIters, setRunIters] = useState<BrainIteration[]>([]);

  useEffect(() => {
    api.getAudit(pipelineId).then((res) => {
      setRuns(res.runs);
      setWatermarks(res.watermarks);
      if (res.runs.length > 0 && !selectedRun) {
        setSelectedRun(res.runs[0].run_id);
      }
    });
  }, [pipelineId, overview.last_run?.run_id]);

  useEffect(() => {
    if (!selectedRun) return;
    api.getRunIterations(pipelineId, selectedRun).then((res) => setRunIters(res.iterations));
  }, [pipelineId, selectedRun]);

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Watermark Tracking Cards */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <Clock className="w-4 h-4 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">Incremental Watermark Tracking</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {watermarks.map((w) => (
            <div key={w.source_system} className="rounded-2xl bg-white border border-slate-200 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-xs font-bold">{w.source_system}</span>
                <span className="text-[11px] text-slate-500 font-mono-num">{w.total_rows_seen} rows seen</span>
              </div>
              <div>
                <p className="text-[10px] font-bold uppercase text-slate-400">High-Watermark ({w.watermark_column})</p>
                <p className="text-sm font-mono-num font-bold text-slate-900 mt-0.5">{w.last_watermark || "—"}</p>
              </div>
              <p className="text-[11px] text-slate-500">Last run: <span className="font-mono-num">{w.last_run_id}</span></p>
            </div>
          ))}
        </div>
      </div>

      {/* Audit Run History Ledger */}
      <div className="rounded-2xl bg-white border border-slate-200 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <History className="w-4 h-4 text-slate-700" />
            <h3 className="text-sm font-bold text-slate-900">Audit Ledger ({runs.length} Runs)</h3>
          </div>
          <span className="text-xs text-slate-500">Click any run to inspect its Recursive Brain trace</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Run ID</th>
                <th className="px-4 py-3">Mode</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Rounds</th>
                <th className="px-4 py-3">Bronze / Gold</th>
                <th className="px-4 py-3">Inserted / Updated</th>
                <th className="px-4 py-3">Reconciled</th>
                <th className="px-4 py-3">Score</th>
                <th className="px-4 py-3">Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((r) => (
                <tr
                  key={r.run_id}
                  onClick={() => setSelectedRun(r.run_id)}
                  className={`cursor-pointer transition hover:bg-indigo-50/40 ${
                    selectedRun === r.run_id ? "bg-indigo-50/70" : ""
                  }`}
                >
                  <td className="px-4 py-3 font-mono-num font-semibold text-slate-900">{r.run_id}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold text-[10px]">{r.mode}</span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        r.status.includes("VERIFIED") || r.status.includes("HEALED")
                          ? "bg-emerald-100 text-emerald-700"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {r.status.includes("NEEDS") ? <AlertTriangle className="w-3 h-3" /> : <CheckCircle2 className="w-3 h-3" />}
                      {r.status.replaceAll("_", " ")}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono-num font-bold text-indigo-700">{r.iterations_count}</td>
                  <td className="px-4 py-3 font-mono-num text-slate-700">
                    {r.bronze_count} → {r.gold_count}
                  </td>
                  <td className="px-4 py-3 font-mono-num text-slate-700">
                    +{r.inserted_count} / ~{r.updated_count}
                  </td>
                  <td className="px-4 py-3">
                    {r.reconciled ? (
                      <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                        <ShieldCheck className="w-3.5 h-3.5" /> Balanced
                      </span>
                    ) : (
                      <span className="text-rose-600 font-semibold">Mismatch</span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono-num font-bold text-slate-900">{r.final_score}%</td>
                  <td className="px-4 py-3 font-mono-num text-slate-500">{r.duration_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Run Iterations */}
      {selectedRun && runIters.length > 0 && (
        <div className="rounded-2xl bg-white border border-slate-200 p-5">
          <div className="flex items-center gap-2 mb-3">
            <Activity className="w-4 h-4 text-indigo-600" />
            <h4 className="text-sm font-bold text-slate-900">Brain Loop Trace for {selectedRun}</h4>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {runIters.map((it) => (
              <div key={it.iteration_num} className="rounded-xl bg-slate-50 border border-slate-200 p-3 space-y-1">
                <div className="flex items-center justify-between text-[11px] font-mono-num">
                  <span className="font-bold text-indigo-700">Round {it.iteration_num}</span>
                  <span className="text-slate-700 font-semibold">
                    {it.score_before}% → {it.score_after}%
                  </span>
                </div>
                <p className="text-xs font-semibold text-slate-900">{it.phase_label}</p>
                <p className="text-[11px] text-slate-600 line-clamp-3">{it.brain_thought}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
