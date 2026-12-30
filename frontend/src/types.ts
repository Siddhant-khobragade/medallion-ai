export interface Pipeline {
  id: string;
  name: string;
  domain: string;
  description: string;
  auto_heal: number;
  max_iterations: number;
  use_composite_key: number;
  enable_date_parser: number;
  enable_amount_cleaner: number;
  enable_text_normalizer: number;
  enable_window_dedup: number;
  enable_smart_mapping: number;
  last_status: string;
  last_score: number;
  gold_count?: number;
  bronze_count?: number;
  created_at: string;
  updated_at: string;
}

export interface BrainIssue {
  code: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
  fixable: boolean;
  count: number;
  message: string;
  strategy: string;
}

export interface BrainAction {
  strategy: string;
  title: string;
  detail: string;
}

export interface BrainCheck {
  id: string;
  label: string;
  passed: boolean;
  detail: string;
}

export interface BrainIteration {
  iteration_num: number;
  phase_label: string;
  score_before: number;
  score_after: number;
  issues_found: number;
  issues: BrainIssue[];
  brain_thought: string;
  actions: BrainAction[];
  checks: BrainCheck[];
  stats: {
    bronze: number;
    silver: number;
    gold: number;
    duplicates: number;
    quarantine: number;
    collisions: number;
  };
  status: string;
  created_at?: string;
}

export interface AuditRun {
  run_id: string;
  pipeline_id: string;
  mode: string;
  auto_heal: number;
  status: string;
  iterations_count: number;
  bronze_count: number;
  silver_count: number;
  gold_count: number;
  duplicate_count: number;
  quarantine_count: number;
  collision_count: number;
  inserted_count: number;
  updated_count: number;
  reconciled: number;
  final_score: number;
  watermark_before: string | null;
  watermark_after: string | null;
  duration_ms: number;
  started_at: string;
  finished_at: string;
}

export interface Watermark {
  pipeline_id: string;
  source_system: string;
  watermark_column: string;
  last_watermark: string | null;
  total_rows_seen: number;
  last_run_id: string;
  updated_at: string;
}

export interface LearnedRule {
  id: number;
  pipeline_id: string;
  rule_key: string;
  title: string;
  description: string;
  sql_hint: string;
  learned_at_run: string;
  learned_at_iteration: number;
  times_applied: number;
  created_at: string;
}

export interface CdmFieldMeta {
  label: string;
  required: boolean;
  type: string;
  description: string;
  synonyms: string[];
}

export interface CdmMapping {
  id: number;
  pipeline_id: string;
  source_system: string;
  source_column: string;
  target_field: string;
  confidence: number;
  transform_rule: string;
  active: number;
}

export interface PipelineOverview {
  pipeline: Pipeline;
  counts: {
    bronze: number;
    silver: number;
    gold: number;
    duplicates: number;
    quarantine: number;
    collisions_resolved: number;
    balanced: boolean;
  };
  last_run: AuditRun | null;
  iterations: BrainIteration[];
  learned_rules: LearnedRule[];
  watermarks: Watermark[];
  by_source: { source_system: string; rows: number }[];
  by_category: { category: string; rows: number; usd_amount: number; inr_amount: number }[];
  reason_breakdown: { disposition: string; reason_code: string; count: number }[];
  cdm_fields: Record<string, CdmFieldMeta>;
}
