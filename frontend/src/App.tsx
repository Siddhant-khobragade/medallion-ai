import { useCallback, useEffect, useState } from "react";
import {
  Bot,
  Brain,
  CheckCircle2,
  GitCompareArrows,
  History,
  Layers,
  LayoutDashboard,
  Sparkles,
  Table2,
  Upload,
} from "lucide-react";
import { api } from "./api";
import { AssistantView } from "./components/AssistantView";
import { AuditView } from "./components/AuditView";
import { BrainView } from "./components/BrainView";
import { LayersView } from "./components/LayersView";
import { OverviewView } from "./components/OverviewView";
import { SchemaView } from "./components/SchemaView";
import { UploadModal } from "./components/UploadModal";
import type { Pipeline, PipelineOverview } from "./types";

type Tab = "overview" | "brain" | "layers" | "schema" | "audit" | "assistant";

export default function App() {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [activeId, setActiveId] = useState("healthcare-cdm");
  const [overview, setOverview] = useState<PipelineOverview | null>(null);
  const [tab, setTab] = useState<Tab>("overview");
  const [autoHeal, setAutoHeal] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: "ok" | "err" } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const showToast = (msg: string, type: "ok" | "err" = "ok") => {
    setToast({ msg, type });
    window.setTimeout(() => setToast(null), 4000);
  };

  const refresh = useCallback(async (pid: string) => {
    try {
      const [listRes, ovRes] = await Promise.all([api.listPipelines(), api.getOverview(pid)]);
      setPipelines(listRes.pipelines);
      setOverview(ovRes);
      setError(null);
    } catch (e: any) {
      setError(e.message || "Could not connect to MedallionAI backend.");
    }
  }, []);

  useEffect(() => {
    refresh(activeId);
  }, [activeId, refresh]);

  const handleResetAndRun = async (overrideAutoHeal?: boolean) => {
    const ah = overrideAutoHeal ?? autoHeal;
    setBusy("reset");
    try {
      const dataset = activeId === "saas-support-ai" ? "saas" : "healthcare";
      const res = await api.resetAndRun(activeId, dataset, ah, 6);
      setOverview(res.overview);
      const listRes = await api.listPipelines();
      setPipelines(listRes.pipelines);
      showToast(
        ah
          ? `Brain healed pipeline in ${res.result.iterations_count} round(s) → ${res.result.final_score}% score!`
          : `Single-pass stopped with score ${res.result.final_score}%. Turn Auto-Heal ON to self-heal.`
      );
    } catch (e: any) {
      showToast(e.message || "Run failed", "err");
    } finally {
      setBusy(null);
    }
  };

  const handleIncremental = async () => {
    setBusy("inc");
    try {
      const res = await api.runIncremental(activeId);
      setOverview(res.overview);
      const listRes = await api.listPipelines();
      setPipelines(listRes.pipelines);
      showToast(
        `Batch 2 Delta merged! +${res.result.inserted_count} new, ~${res.result.updated_count} updated, ${res.result.iterations_count} round(s) (Brain remembered rules!).`
      );
    } catch (e: any) {
      showToast(e.message || "Incremental load failed", "err");
    } finally {
      setBusy(null);
    }
  };

  const handleSafeRerun = async () => {
    setBusy("rerun");
    try {
      const res = await api.runPipeline(activeId, autoHeal, 6, "RERUN");
      await refresh(activeId);
      showToast(`Safe re-run complete! ${res.iterations_count} round(s) — 0 new duplicates created.`);
    } catch (e: any) {
      showToast(e.message || "Re-run failed", "err");
    } finally {
      setBusy(null);
    }
  };

  const navItems: { id: Tab; label: string; icon: any; badge?: string }[] = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    {
      id: "brain",
      label: "Recursive Brain",
      icon: Brain,
      badge: overview?.last_run ? `${overview.last_run.iterations_count}R` : undefined,
    },
    { id: "layers", label: "Data Layers", icon: Table2 },
    { id: "schema", label: "Schema Matcher", icon: GitCompareArrows },
    { id: "audit", label: "Audit & Watermarks", icon: History },
    { id: "assistant", label: "AI Doctor & Export", icon: Bot },
  ];

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside className="hidden md:flex w-64 shrink-0 flex-col bg-white border-r border-slate-200 sticky top-0 h-screen">
        <div className="px-5 py-5 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-600 via-indigo-700 to-slate-900 text-white flex items-center justify-center shadow-xs">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-extrabold tracking-tight text-slate-900 leading-none">
                Medallion<span className="text-indigo-600">AI</span>
              </h1>
              <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 mt-1">
                Self-Healing Brain
              </p>
            </div>
          </div>
        </div>

        {/* Pipeline Switcher */}
        <div className="px-4 py-3 border-b border-slate-100">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5 px-1">Active Pipeline</p>
          <select
            value={activeId}
            onChange={(e) => setActiveId(e.target.value)}
            className="w-full text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          >
            {pipelines.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition cursor-pointer ${
                  active
                    ? "bg-indigo-50 text-indigo-700 font-semibold"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="w-4 h-4" />
                  {item.label}
                </span>
                {item.badge && (
                  <span className="text-[10px] font-mono-num font-bold px-1.5 py-0.5 rounded-full bg-indigo-100 text-indigo-700">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom CTA */}
        <div className="p-4 border-t border-slate-100 space-y-2.5">
          <button
            onClick={() => setShowUpload(true)}
            className="w-full inline-flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white transition cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5" /> Upload Your CSV / XLSX
          </button>
          <div className="rounded-xl bg-slate-50 border border-slate-200 px-3 py-2 text-[11px] text-slate-500">
            <div className="flex items-center gap-1.5 text-emerald-700 font-semibold">
              <Sparkles className="w-3 h-3" /> Synthetic Demo Data
            </div>
            <p className="mt-0.5">100% fake hospitals & tickets — safe for public portfolio.</p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-20 bg-white/90 backdrop-blur-md border-b border-slate-200 px-4 md:px-8 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="md:hidden w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center shrink-0">
              <Layers className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <p className="text-xs font-medium text-slate-500 truncate">
                {navItems.find((n) => n.id === tab)?.label}
              </p>
              <h2 className="text-sm font-bold text-slate-900 truncate">
                {overview?.pipeline.name || "Loading MedallionAI..."}
              </h2>
            </div>
          </div>

          {/* Mobile Pipeline + Tab Selector */}
          <div className="flex items-center gap-2">
            <div className="md:hidden">
              <select
                value={tab}
                onChange={(e) => setTab(e.target.value as Tab)}
                className="text-xs font-semibold rounded-lg border border-slate-200 px-2 py-1.5 bg-white"
              >
                {navItems.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.label}
                  </option>
                ))}
              </select>
            </div>
            {overview?.counts.balanced && (
              <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                <CheckCircle2 className="w-3.5 h-3.5" /> Balanced
              </span>
            )}
            <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">
              <Brain className="w-3.5 h-3.5" /> Brain {autoHeal ? "Active" : "Manual"}
            </span>
          </div>
        </header>

        {/* Body */}
        <main className="flex-1 p-4 md:p-8 max-w-7xl w-full mx-auto">
          {error && (
            <div className="mb-5 rounded-2xl bg-rose-50 border border-rose-200 p-4 text-sm text-rose-800">
              <strong>Backend offline:</strong> {error}. Start the FastAPI server with{" "}
              <code className="bg-white px-1.5 py-0.5 rounded border border-rose-200">start.ps1</code>.
            </div>
          )}

          {!overview && !error && (
            <div className="py-20 text-center text-sm text-slate-400 animate-pulse-soft">
              Warming up MedallionAI Bronze → Silver → Gold layers...
            </div>
          )}

          {overview && tab === "overview" && (
            <OverviewView
              overview={overview}
              autoHeal={autoHeal}
              setAutoHeal={setAutoHeal}
              busy={busy}
              onResetAndRun={() => handleResetAndRun()}
              onRunIncremental={handleIncremental}
              onSafeRerun={handleSafeRerun}
              onOpenUpload={() => setShowUpload(true)}
              onNavigate={(t) => setTab(t as Tab)}
            />
          )}

          {overview && tab === "brain" && (
            <BrainView
              overview={overview}
              autoHeal={autoHeal}
              setAutoHeal={setAutoHeal}
              busy={busy}
              onResetAndRun={() => handleResetAndRun(true)}
              onRunSinglePass={() => handleResetAndRun(false)}
            />
          )}

          {overview && tab === "layers" && <LayersView pipelineId={activeId} overview={overview} />}

          {overview && tab === "schema" && (
            <SchemaView
              pipelineId={activeId}
              overview={overview}
              onUpdated={() => {
                refresh(activeId);
                showToast("Schema updated & Recursive Brain re-verified pipeline!");
              }}
            />
          )}

          {overview && tab === "audit" && <AuditView pipelineId={activeId} overview={overview} />}

          {overview && tab === "assistant" && <AssistantView pipelineId={activeId} overview={overview} />}
        </main>
      </div>

      {/* Upload Modal */}
      {showUpload && (
        <UploadModal
          pipelineId={activeId}
          onClose={() => setShowUpload(false)}
          onUploaded={(newPid) => {
            setActiveId(newPid);
            refresh(newPid);
            setTab("brain");
            showToast("File uploaded & healed by Recursive Brain!");
          }}
        />
      )}

      {/* Toast */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl shadow-lg text-xs font-semibold border animate-slide-up ${
            toast.type === "err"
              ? "bg-rose-600 text-white border-rose-700"
              : "bg-slate-900 text-white border-slate-700"
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}
