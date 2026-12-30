import { useEffect, useState } from "react";
import {
  Brain,
  CheckCircle2,
  CircleAlert,
  Play,
  RotateCw,
  ShieldCheck,
  Sparkles,
  Wrench,
  XCircle,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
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
  onRunSinglePass: () => void;
}

export function BrainView({
  overview,
  autoHeal,
  setAutoHeal,
  busy,
  onResetAndRun,
  onRunSinglePass,
}: Props) {
  const { iterations, learned_rules, last_run } = overview;
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [replaying, setReplaying] = useState(false);

  useEffect(() => {
    setSelectedIdx(Math.max(0, iterations.length - 1));
  }, [last_run?.run_id, iterations.length]);

  const handleReplay = () => {
    if (iterations.length === 0) return;
    setReplaying(true);
    setSelectedIdx(0);
    let idx = 0;
    const timer = window.setInterval(() => {
      idx += 1;
      if (idx >= iterations.length) {
        window.clearInterval(timer);
        setReplaying(false);
      } else {
        setSelectedIdx(idx);
      }
    }, 950);
  };

  const active = iterations[selectedIdx] || null;
  const chartData = iterations.map((it) => ({
    round: `Round ${it.iteration_num}`,
    before: it.score_before,
    after: it.score_after,
    issues: it.issues_found,
  }));

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Header */}
      <div className="rounded-2xl bg-gradient-to-r from-indigo-950 via-indigo-900 to-slate-900 text-white p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-500/25 border border-indigo-400/30 text-xs font-semibold text-indigo-100">
              <Brain className="w-3.5 h-3.5" /> Recursive Self-Healing Engine
            </div>
            <h2 className="text-2xl font-bold tracking-tight">Watch the Brain Find Issues & Fix Them Until Clean</h2>
            <p className="text-sm text-indigo-200 max-w-2xl">
              Instead of stopping at the first error, MedallionAI diagnoses what broke, saves a repair rule, re-runs{" "}
              <span className="font-semibold text-white">Bronze → Silver → Gold</span>, and checks again recursively until
              every fixable rule passes.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={handleReplay}
              disabled={replaying || iterations.length <= 1}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-white/15 hover:bg-white/25 text-white border border-white/20 transition disabled:opacity-40 cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              {replaying ? "Replaying..." : "Animate Loop"}
            </button>
            <button
              onClick={() => {
                setAutoHeal(false);
                onRunSinglePass();
              }}
              disabled={busy !== null}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-white/10 hover:bg-white/20 text-indigo-100 border border-white/15 transition disabled:opacity-40 cursor-pointer"
            >
              Compare Single Pass
            </button>
            <button
              onClick={() => {
                setAutoHeal(true);
                onResetAndRun();
              }}
              disabled={busy !== null}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-indigo-400 hover:bg-indigo-300 text-indigo-950 transition disabled:opacity-50 cursor-pointer"
            >
              <RotateCw className={`w-3.5 h-3.5 ${busy === "reset" ? "animate-spin" : ""}`} />
              Reset & Run Full Loop
            </button>
          </div>
        </div>
      </div>

      {/* Round Stepper */}
      <div className="rounded-2xl bg-white border border-slate-200 p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-bold text-slate-900">Iteration Timeline ({iterations.length} Rounds)</h3>
          <span className="text-xs text-slate-500">Click any round to inspect what the Brain thought & changed</span>
        </div>

        <div className="flex flex-wrap gap-3">
          {iterations.map((it, idx) => {
            const selected = idx === selectedIdx;
            const isFinal = it.status === "VERIFIED_CLEAN" || it.status === "HEALED_WITH_QUARANTINE";
            const isStopped = it.status === "NEEDS_ATTENTION";
            return (
              <button
                key={it.iteration_num}
                onClick={() => setSelectedIdx(idx)}
                className={`flex-1 min-w-[170px] text-left rounded-xl border p-3.5 transition cursor-pointer ${
                  selected
                    ? isFinal
                      ? "bg-emerald-50 border-emerald-500 ring-2 ring-emerald-200"
                      : "bg-indigo-50 border-indigo-500 ring-2 ring-indigo-200"
                    : "bg-slate-50 hover:bg-white border-slate-200"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono-num font-bold text-slate-600">ROUND {it.iteration_num}</span>
                  {isFinal ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  ) : isStopped ? (
                    <XCircle className="w-4 h-4 text-amber-600" />
                  ) : (
                    <Wrench className="w-3.5 h-3.5 text-indigo-600" />
                  )}
                </div>
                <p className="text-xs font-semibold text-slate-900 mt-1.5 line-clamp-2">{it.phase_label}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] font-mono-num">
                  <span className="text-slate-500">{it.issues_found} findings</span>
                  <span className="font-bold text-indigo-700">
                    {it.score_before}% → {it.score_after}%
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Iteration Detail + Convergence Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: Detailed Brain Step */}
        <div className="lg:col-span-7 space-y-4">
          {active && (
            <div className="rounded-2xl bg-white border border-slate-200 p-5 space-y-4 animate-slide-up" key={active.iteration_num}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-600">
                    Round {active.iteration_num} Diagnosis
                  </span>
                  <h4 className="text-lg font-bold text-slate-900 mt-0.5">{active.phase_label}</h4>
                </div>
                <span className="font-mono-num text-sm font-bold px-3 py-1 rounded-xl bg-slate-100 text-slate-900">
                  {active.score_before}% → {active.score_after}%
                </span>
              </div>

              {/* Plain-English Thought Box */}
              <div className="rounded-xl bg-indigo-50/70 border border-indigo-200/80 p-4 flex items-start gap-3">
                <Brain className="w-5 h-5 text-indigo-600 shrink-0 mt-0.5" />
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-wide text-indigo-700">Brain Reasoning</p>
                  <p className="text-sm text-slate-800 mt-1 leading-relaxed">{active.brain_thought}</p>
                </div>
              </div>

              {/* Actions Applied */}
              {active.actions.length > 0 && (
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-slate-500 mb-2">Fixes Applied Automatically</p>
                  <div className="space-y-2">
                    {active.actions.map((a, i) => (
                      <div key={i} className="rounded-xl bg-emerald-50/70 border border-emerald-200 p-3 flex items-start gap-2.5">
                        <Sparkles className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        <div>
                          <p className="text-xs font-bold text-emerald-900">{a.title}</p>
                          <p className="text-xs text-emerald-800/90 mt-0.5">{a.detail}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Issues Seen in this round */}
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500 mb-2">
                  Issues Detected at Start of Round {active.iteration_num}
                </p>
                <div className="space-y-2">
                  {active.issues.map((iss, i) => (
                    <div key={i} className="rounded-xl border border-slate-200 p-3 flex items-start gap-2.5 bg-slate-50/60">
                      <CircleAlert
                        className={`w-4 h-4 shrink-0 mt-0.5 ${
                          iss.severity === "CRITICAL"
                            ? "text-rose-600"
                            : iss.severity === "HIGH"
                            ? "text-amber-600"
                            : iss.severity === "INFO"
                            ? "text-sky-600"
                            : "text-indigo-600"
                        }`}
                      />
                      <div className="flex-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-bold font-mono-num text-slate-800">{iss.code}</span>
                          <span
                            className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                              iss.fixable ? "bg-indigo-100 text-indigo-700" : "bg-sky-100 text-sky-700"
                            }`}
                          >
                            {iss.fixable ? "AUTO-FIXABLE" : "SAFE ISOLATION"}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600 mt-1">{iss.message}</p>
                      </div>
                    </div>
                  ))}
                  {active.issues.length === 0 && (
                    <p className="text-xs text-emerald-700 font-medium">No issues detected — 100% clean!</p>
                  )}
                </div>
              </div>

              {/* 6 Check Cards */}
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500 mb-2">6 Reliability Gate Checks</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {active.checks.map((ch) => (
                    <div
                      key={ch.id}
                      className={`rounded-xl border px-3 py-2 flex items-start gap-2 ${
                        ch.passed ? "bg-emerald-50/60 border-emerald-200" : "bg-rose-50/60 border-rose-200"
                      }`}
                    >
                      {ch.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      ) : (
                        <XCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                      )}
                      <div>
                        <p className="text-xs font-semibold text-slate-900">{ch.label}</p>
                        <p className="text-[11px] text-slate-600">{ch.detail}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right: Convergence Chart + Learned Rules Memory */}
        <div className="lg:col-span-5 space-y-5">
          <div className="rounded-2xl bg-white border border-slate-200 p-5">
            <h3 className="text-sm font-bold text-slate-900">Quality Convergence Across Rounds</h3>
            <p className="text-xs text-slate-500 mb-4">Score climbs toward 100% as the Brain resolves each layer</p>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                  <defs>
                    <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="round" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} />
                  <Tooltip contentStyle={{ borderRadius: "10px", border: "1px solid #e2e8f0", fontSize: "12px" }} />
                  <Area type="monotone" dataKey="after" name="Score After Fix (%)" stroke="#4f46e5" strokeWidth={2.5} fill="url(#scoreGrad)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-2xl bg-white border border-slate-200 p-5">
            <div className="flex items-center gap-2 mb-3">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <h3 className="text-sm font-bold text-slate-900">Brain Memory ({learned_rules.length} Learned Rules)</h3>
            </div>
            <p className="text-xs text-slate-500 mb-3">
              Rules saved automatically during healing. Next time you load Batch 2, the Brain remembers them and passes in Round 1!
            </p>
            <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
              {learned_rules.map((r) => (
                <div key={r.id} className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-bold text-slate-900">{r.title}</p>
                    <span className="text-[10px] font-mono-num px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-700 font-semibold">
                      applied {r.times_applied}×
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600 mt-1">{r.description}</p>
                  <code className="block text-[10px] font-mono text-slate-700 bg-white border border-slate-200 rounded-lg px-2 py-1 mt-2 overflow-x-auto">
                    {r.sql_hint}
                  </code>
                </div>
              ))}
              {learned_rules.length === 0 && (
                <p className="text-xs text-slate-500 py-4 text-center">No rules learned yet — run the Recursive Brain to train it!</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
