import type { BrainIteration, CdmFieldMeta, CdmMapping, LearnedRule, Pipeline, PipelineOverview, AuditRun, Watermark } from "./types";

const BASE = "/api";

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: init?.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const errText = await res.text();
    let msg = errText;
    try {
      const parsed = JSON.parse(errText);
      msg = parsed.detail || errText;
    } catch {
      // keep raw text
    }
    throw new Error(msg || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listPipelines: () => req<{ pipelines: Pipeline[]; cdm_fields: Record<string, CdmFieldMeta> }>("/pipelines"),
  getOverview: (id: string) => req<PipelineOverview>(`/pipelines/${id}/overview`),
  runPipeline: (id: string, autoHeal: boolean, maxIterations = 6, mode = "RERUN") =>
    req<{ run_id: string; iterations: BrainIteration[]; status: string; final_score: number; iterations_count: number }>(
      `/pipelines/${id}/run`,
      { method: "POST", body: JSON.stringify({ auto_heal: autoHeal, max_iterations: maxIterations, mode }) }
    ),
  resetAndRun: (id: string, dataset: string, autoHeal: boolean, maxIterations = 6) =>
    req<{ overview: PipelineOverview; result: any }>(`/pipelines/${id}/reset-and-run`, {
      method: "POST",
      body: JSON.stringify({ dataset, auto_heal: autoHeal, max_iterations: maxIterations }),
    }),
  runIncremental: (id: string) =>
    req<{ ingest: any; result: any; overview: PipelineOverview }>(`/pipelines/${id}/incremental`, {
      method: "POST",
    }),
  uploadFile: (form: FormData, pipelineId: string) =>
    req<{ pipeline_id: string; ingest: any; result: any; overview: PipelineOverview }>(
      `/pipelines/${pipelineId}/upload`,
      { method: "POST", body: form }
    ),
  getLayerRows: (id: string, layer: "bronze" | "silver" | "gold" | "quarantine", search = "", source = "", disposition = "") => {
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (source) params.set("source", source);
    if (disposition) params.set("disposition", disposition);
    return req<{ layer: string; rows: any[]; total: number }>(`/pipelines/${id}/layers/${layer}?${params.toString()}`);
  },
  getMappings: (id: string) => req<{ mappings: CdmMapping[]; cdm_fields: Record<string, CdmFieldMeta> }>(`/pipelines/${id}/mappings`),
  updateMappings: (id: string, mappings: { source_system: string; source_column: string; target_field: string }[]) =>
    req<{ status: string; result: any }>(`/pipelines/${id}/mappings`, {
      method: "PUT",
      body: JSON.stringify({ mappings, rerun_after: true }),
    }),
  getAudit: (id: string) => req<{ runs: AuditRun[]; watermarks: Watermark[]; learned_rules: LearnedRule[] }>(`/pipelines/${id}/audit`),
  getRunIterations: (id: string, runId: string) =>
    req<{ run_id: string; iterations: BrainIteration[] }>(`/pipelines/${id}/runs/${runId}/iterations`),
  askDoctor: (id: string, question: string) =>
    req<{ answer: string; highlights: string[] }>(`/pipelines/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  getCode: (id: string) => req<{ pyspark: string; sql: string }>(`/pipelines/${id}/code`),
  exportUrl: (id: string, fmt: "jsonl" | "csv" | "audit" | "pyspark") => `${BASE}/pipelines/${id}/export/${fmt}`,
};
