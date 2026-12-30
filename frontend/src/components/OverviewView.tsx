import {
  ArrowRight,
  Brain,
  CheckCircle2,
  Database,
  Layers,
  Play,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Upload,
  AlertTriangle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PipelineOverview } from "../types";

interface Props {
  overview: PipelineOverview;
  autoHeal: boolean;
  setAutoHeal: (v: boolean) => void;
  busy: string | null;
  onResetAndRun: () => void;
  onRunIncremental: () => void;
  onSafeRerun: () => void;
  onOpenUpload: () => void;
  onNavigate: (tab: string) => void;
}

export function OverviewView({
  overview,
  autoHeal,
  setAutoHeal,
  busy,
  onResetAndRun,
  onRunIncremental,
  onSafeRerun,
  onOpenUpload,
  onNavigate,
}: Props) {
  const { pipeline, counts, last_run, iterations, by_source, by_category } = overview;

  const statusBadge = (() => {
    const s = last_run?.status || "IDLE";
    if (s === "VERIFIED_CLEAN")
      return { text: "Verified Clean", cls: "bg-emerald-50 text-emerald-700 border-emerald-200", icon: CheckCircle2 };
    if (s === "HEALED_WITH_QUARANTINE")
      return { text: "Self-Healed & Balanced", cls: "bg-emerald-50 text-emerald-700 border-emerald-200", icon: ShieldCheck };
    if (s === "NEEDS_ATTENTION")
      return { text: "Needs Healing (Single Pass)", cls: "bg-amber-50 text-amber-800 border-amber-200", icon: AlertTriangle };
    return { text: s.replaceAll("_", " "), cls: "bg-slate-100 text-slate-700 border-slate-200", icon: Layers };
  })();
  const StatusIcon = statusBadge.icon;

  const isBalanced = counts.balanced;
  const barColors = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#6366f1", "#ec4899"];

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Hero Action & Self-Healing Control Bar */}
      <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-xs">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl font-bold tracking-tight text-slate-900">{pipeline.name}</h2>
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${statusBadge.cls}`}>
                <StatusIcon className="w-3.5 h-3.5" />
                {statusBadge.text}
              </span>
              {last_run && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">
                  <Brain className="w-3.5 h-3.5" />
                  {last_run.iterations_count} {last_run.iterations_count === 1 ? "round" : "rounds"}
                </span>
              )}
            </div>
            <p className="text-sm text-slate-600 max-w-2xl">{pipeline.description}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Auto-Heal Toggle */}
            <button
              onClick={() => setAutoHeal(!autoHeal)}
              className={`inline-flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold border transition cursor-pointer ${
                autoHeal
                  ? "bg-indigo-50 border-indigo-300 text-indigo-700"
                  : "bg-slate-50 border-slate-200 text-slate-600"
              }`}
              title="Compare Single-Pass vs Recursive Self-Healing Brain"
            >
              <span className={`w-2 h-2 rounded-full ${autoHeal ? "bg-indigo-600" : "bg-slate-400"}`} />
              Auto-Heal Brain: {autoHeal ? "ON" : "OFF"}
            </button>

            <button
              onClick={onResetAndRun}
              disabled={busy !== null}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs transition disabled:opacity-50 cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              {busy === "reset" ? "Brain Healing..." : "Reset & Watch Brain Heal"}
            </button>

            {pipeline.domain !== "custom" && (
              <button
                onClick={onRunIncremental}
                disabled={busy !== null}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-white hover:bg-slate-50 text-slate-800 border border-slate-200 transition disabled:opacity-50 cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                {busy === "inc" ? "Loading Batch 2..." : "Run Batch 2 (Delta)"}
              </button>
            )}

            <button
              onClick={onSafeRerun}
              disabled={busy !== null}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 transition disabled:opacity-50 cursor-pointer"
              title="Prove idempotency: re-running creates 0 duplicates"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${busy === "rerun" ? "animate-spin" : ""}`} />
              Safe Re-run
            </button>

            <button
              onClick={onOpenUpload}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white transition cursor-pointer"
            >
              <Upload className="w-3.5 h-3.5" />
              Upload CSV/XLSX
            </button>
          </div>
        </div>
      </div>

      {/* Reconciliation Proof Banner */}
      <div
        className={`rounded-2xl border px-5 py-3.5 flex flex-col md:flex-row md:items-center md:justify-between gap-3 ${
          isBalanced ? "bg-emerald-50/70 border-emerald-200" : "bg-rose-50 border-rose-200"
        }`}
      >
        <div className="flex items-center gap-3">
          {isBalanced ? (
            <ShieldCheck className="w-5 h-5 text-emerald-600 shrink-0" />
          ) : (
            <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0" />
          )}
          <div>
            <p className={`text-xs font-semibold uppercase tracking-wide ${isBalanced ? "text-emerald-700" : "text-rose-700"}`}>
              {isBalanced ? "Reconciliation Proof — Zero Rows Lost" : "Reconciliation Mismatch Detected"}
            </p>
            <p className="text-sm font-mono-num text-slate-800 mt-0.5">
              <strong>{counts.bronze}</strong> Bronze &nbsp;=&nbsp;{" "}
              <strong className="text-amber-700">{counts.gold}</strong> Gold &nbsp;+&nbsp;{" "}
              <strong className="text-slate-700">{counts.duplicates}</strong> Duplicates Removed &nbsp;+&nbsp;{" "}
              <strong className="text-rose-700">{counts.quarantine}</strong> Quarantined
            </p>
          </div>
        </div>
        <button
          onClick={() => onNavigate("brain")}
          className="text-xs font-semibold text-indigo-700 hover:text-indigo-900 inline-flex items-center gap-1 shrink-0 cursor-pointer"
        >
          Inspect Brain Loop <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Interactive Bronze → Silver → Gold Pipeline Flow */}
      <div className="grid grid-cols-1 md:grid-cols-11 gap-3 items-stretch">
        {/* BRONZE */}
        <button
          onClick={() => onNavigate("layers")}
          className="md:col-span-3 text-left rounded-2xl bg-white border border-amber-200/80 hover:border-amber-400 p-5 shadow-xs transition group cursor-pointer"
        >
          <div className="flex items-center justify-between mb-3">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold bg-amber-100 text-amber-800">
              <Database className="w-3.5 h-3.5" /> BRONZE
            </span>
            <span className="text-[11px] font-medium text-slate-500">Raw Layer</span>
          </div>
          <p className="text-3xl font-extrabold tabular-nums text-slate-900">{counts.bronze}</p>
          <p className="text-xs text-slate-600 mt-1">Exact untouched source rows with audit hash & watermark.</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {by_source.map((s) => (
              <span key={s.source_system} className="text-[11px] font-mono-num px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                {s.source_system}: {s.rows}
              </span>
            ))}
          </div>
        </button>

        <div className="hidden md:flex md:col-span-1 items-center justify-center">
          <div className="flex flex-col items-center gap-1 text-slate-400">
            <ArrowRight className="w-5 h-5 text-indigo-500" />
            <span className="text-[10px] font-semibold uppercase text-indigo-600">Clean</span>
          </div>
        </div>

        {/* SILVER */}
        <button
          onClick={() => onNavigate("layers")}
          className="md:col-span-3 text-left rounded-2xl bg-white border border-slate-300 hover:border-slate-500 p-5 shadow-xs transition group cursor-pointer"
        >
          <div className="flex items-center justify-between mb-3">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold bg-slate-200 text-slate-800">
              <Layers className="w-3.5 h-3.5" /> SILVER
            </span>
            <span className="text-[11px] font-medium text-slate-500">CDM + Dedup</span>
          </div>
          <p className="text-3xl font-extrabold tabular-nums text-slate-900">{counts.silver}</p>
          <p className="text-xs text-slate-600 mt-1">Standardized schema, SQL window dedup & upsert MERGE.</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-indigo-50 text-indigo-700">
              {counts.collisions_resolved} overlapping IDs safe
            </span>
            <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-700">
              {counts.duplicates} dups removed
            </span>
          </div>
        </button>

        <div className="hidden md:flex md:col-span-1 items-center justify-center">
          <div className="flex flex-col items-center gap-1 text-slate-400">
            <ArrowRight className="w-5 h-5 text-emerald-500" />
            <span className="text-[10px] font-semibold uppercase text-emerald-600">Promote</span>
          </div>
        </div>

        {/* GOLD */}
        <button
          onClick={() => onNavigate("assistant")}
          className="md:col-span-3 text-left rounded-2xl bg-gradient-to-br from-yellow-50 via-white to-amber-50 border border-yellow-300 hover:border-yellow-500 p-5 shadow-xs transition group cursor-pointer"
        >
          <div className="flex items-center justify-between mb-3">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold bg-yellow-200 text-yellow-900">
              <Sparkles className="w-3.5 h-3.5" /> GOLD
            </span>
            <span className="text-[11px] font-medium text-amber-800">AI-Ready</span>
          </div>
          <p className="text-3xl font-extrabold tabular-nums text-slate-900">{counts.gold}</p>
          <p className="text-xs text-slate-600 mt-1">Verified records ready for RAG, chatbots & fine-tuning JSONL.</p>
          <div className="mt-3 flex items-center gap-1.5 text-[11px] font-semibold text-amber-800">
            Quality Score: {last_run?.final_score ?? 0}% <ArrowRight className="w-3 h-3" /> Export JSONL
          </div>
        </button>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-xs font-medium text-slate-500">Quality Score</p>
          <p className="text-2xl font-bold tabular-nums text-slate-900 mt-1">{last_run?.final_score ?? 0}%</p>
          <p className="text-[11px] text-emerald-600 font-medium mt-1">
            {iterations.length > 1
              ? `Climbed from ${iterations[0].score_before}% → ${last_run?.final_score}%`
              : "6 reliability rules checked"}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-xs font-medium text-slate-500">Overlapping IDs Protected</p>
          <p className="text-2xl font-bold tabular-nums text-indigo-700 mt-1">{counts.collisions_resolved}</p>
          <p className="text-[11px] text-slate-500 mt-1">
            {pipeline.use_composite_key ? "Composite key active" : "Raw key collision risk"}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-xs font-medium text-slate-500">Duplicates Caught</p>
          <p className="text-2xl font-bold tabular-nums text-slate-900 mt-1">{counts.duplicates}</p>
          <p className="text-[11px] text-slate-500 mt-1">SQL ROW_NUMBER() tie-breaker</p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-xs font-medium text-slate-500">Quarantined for Human</p>
          <p className="text-2xl font-bold tabular-nums text-rose-600 mt-1">{counts.quarantine}</p>
          <p className="text-[11px] text-slate-500 mt-1">Never deleted or guessed</p>
        </div>
      </div>

      {/* Bottom 2-Column: Recursive Brain Summary + Gold Breakdown Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Recursive Brain Mini Timeline */}
        <div className="lg:col-span-7 rounded-2xl bg-white border border-slate-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-indigo-100 text-indigo-700 flex items-center justify-center">
                <Brain className="w-4 h-4" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900">Recursive Self-Healing Brain Trail</h3>
                <p className="text-xs text-slate-500">Loops automatically until every fixable check passes</p>
              </div>
            </div>
            <button
              onClick={() => onNavigate("brain")}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
            >
              Open full view →
            </button>
          </div>
          <div className="space-y-2.5">
            {iterations.map((it) => {
              const isFinal = it.status === "VERIFIED_CLEAN" || it.status === "HEALED_WITH_QUARANTINE";
              return (
                <div
                  key={it.iteration_num}
                  className={`rounded-xl border px-3.5 py-2.5 flex items-start justify-between gap-3 ${
                    isFinal
                      ? "bg-emerald-50/70 border-emerald-200"
                      : it.status === "NEEDS_ATTENTION"
                      ? "bg-amber-50 border-amber-200"
                      : "bg-slate-50/80 border-slate-200"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] font-bold font-mono-num px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-700">
                        R{it.iteration_num}
                      </span>
                      <span className="text-xs font-semibold text-slate-900 truncate">{it.phase_label}</span>
                    </div>
                    <p className="text-xs text-slate-600 mt-1 line-clamp-2">{it.brain_thought}</p>
                  </div>
                  <div className="shrink-0 text-right">
                    <span className="text-xs font-mono-num font-bold text-slate-800">
                      {it.score_before === it.score_after
                        ? `${it.score_after}%`
                        : `${it.score_before}% → ${it.score_after}%`}
                    </span>
                  </div>
                </div>
              );
            })}
            {iterations.length === 0 && (
              <p className="text-xs text-slate-500 py-4 text-center">No runs yet. Click Reset & Watch Brain Heal to start.</p>
            )}
          </div>
        </div>

        {/* Category Distribution Chart */}
        <div className="lg:col-span-5 rounded-2xl bg-white border border-slate-200 p-5">
          <div className="mb-4">
            <h3 className="text-sm font-bold text-slate-900">Gold Layer by Category</h3>
            <p className="text-xs text-slate-500">Clean, deduplicated AI-ready record count</p>
          </div>
          {by_category.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={by_category.slice(0, 7)} layout="vertical" margin={{ left: 10, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                  <YAxis dataKey="category" type="category" width={92} tick={{ fontSize: 11, fill: "#334155" }} />
                  <Tooltip
                    contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }}
                    formatter={(val: number) => [`${val} rows`, "Gold Records"]}
                  />
                  <Bar dataKey="rows" radius={[0, 6, 6, 0]}>
                    {by_category.slice(0, 7).map((_, i) => (
                      <Cell key={i} fill={barColors[i % barColors.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-10 text-center">No Gold records yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
