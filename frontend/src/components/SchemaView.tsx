import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, GitCompareArrows, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../api";
import type { CdmFieldMeta, CdmMapping, PipelineOverview } from "../types";

interface Props {
  pipelineId: string;
  overview: PipelineOverview;
  onUpdated: () => void;
}

export function SchemaView({ pipelineId, overview, onUpdated }: Props) {
  const [mappings, setMappings] = useState<CdmMapping[]>([]);
  const [cdmFields, setCdmFields] = useState<Record<string, CdmFieldMeta>>({});
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getMappings(pipelineId).then((res) => {
      setMappings(res.mappings);
      setCdmFields(res.cdm_fields);
      setDirty(false);
    });
  }, [pipelineId, overview.last_run?.run_id]);

  const bySource = mappings.reduce<Record<string, CdmMapping[]>>((acc, m) => {
    (acc[m.source_system] ||= []).push(m);
    return acc;
  }, {});

  const handleChange = (sourceSystem: string, sourceCol: string, newTarget: string) => {
    setMappings((prev) =>
      prev.map((m) =>
        m.source_system === sourceSystem && m.source_column === sourceCol
          ? { ...m, target_field: newTarget, confidence: newTarget === "unmapped" ? 0 : 1 }
          : m
      )
    );
    setDirty(true);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.updateMappings(
        pipelineId,
        mappings.map((m) => ({
          source_system: m.source_system,
          source_column: m.source_column,
          target_field: m.target_field,
        }))
      );
      setDirty(false);
      onUpdated();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5 animate-slide-up">
      <div className="rounded-2xl bg-white border border-slate-200 p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <GitCompareArrows className="w-5 h-5 text-indigo-600" />
            <h2 className="text-lg font-bold text-slate-900">Common Data Model (CDM) Schema Matcher</h2>
          </div>
          <p className="text-sm text-slate-600 mt-1">
            Standardizes different source column names (like <code className="text-xs bg-slate-100 px-1 rounded">pat_id</code> and{" "}
            <code className="text-xs bg-slate-100 px-1 rounded">mrn</code>) into one clean format so multiple systems combine safely.
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {overview.pipeline.use_composite_key ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-50 border border-indigo-200 text-xs font-semibold text-indigo-700">
              <ShieldCheck className="w-4 h-4" /> Composite Key Guard Active
            </span>
          ) : null}
          <button
            onClick={handleSave}
            disabled={!dirty || saving}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-40 transition cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${saving ? "animate-spin" : ""}`} />
            {saving ? "Saving & Healing..." : "Save & Re-run Brain"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {Object.entries(bySource).map(([sourceSystem, cols]) => (
          <div key={sourceSystem} className="rounded-2xl bg-white border border-slate-200 overflow-hidden">
            <div className="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-xs font-bold">{sourceSystem}</span>
                <span className="text-xs text-slate-500">{cols.length} source columns</span>
              </div>
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                <CheckCircle2 className="w-3.5 h-3.5" />
                {cols.filter((c) => c.target_field !== "unmapped").length} mapped
              </span>
            </div>
            <div className="divide-y divide-slate-100">
              {cols.map((m) => (
                <div key={m.source_column} className="px-4 py-3 flex items-center gap-3">
                  <div className="w-36 shrink-0">
                    <code className="text-xs font-mono font-semibold text-slate-800">{m.source_column}</code>
                  </div>
                  <ArrowRight className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <select
                    value={m.target_field}
                    onChange={(e) => handleChange(sourceSystem, m.source_column, e.target.value)}
                    className={`flex-1 text-xs font-medium rounded-lg border px-2.5 py-1.5 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-200 ${
                      m.target_field === "unmapped" ? "border-amber-300 text-amber-800 bg-amber-50/60" : "border-slate-200 text-slate-900"
                    }`}
                  >
                    <option value="unmapped">— Unmapped / Ignore —</option>
                    {Object.entries(cdmFields).map(([k, meta]) => (
                      <option key={k} value={k}>
                        {k} ({meta.label})
                      </option>
                    ))}
                  </select>
                  <div className="w-16 text-right shrink-0">
                    <span
                      className={`text-[11px] font-mono-num font-bold ${
                        m.confidence >= 0.9 ? "text-emerald-700" : m.confidence > 0 ? "text-indigo-700" : "text-slate-400"
                      }`}
                    >
                      {Math.round(m.confidence * 100)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
