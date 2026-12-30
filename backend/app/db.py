"""SQLite database setup for MedallionAI (Medallion layers + Recursive Brain state)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "medallion_ai.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            -- Pipeline configurations
            CREATE TABLE IF NOT EXISTS pipelines (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                domain TEXT NOT NULL,
                description TEXT NOT NULL,
                auto_heal INTEGER NOT NULL DEFAULT 1,
                max_iterations INTEGER NOT NULL DEFAULT 6,
                use_composite_key INTEGER NOT NULL DEFAULT 0,
                enable_date_parser INTEGER NOT NULL DEFAULT 0,
                enable_amount_cleaner INTEGER NOT NULL DEFAULT 0,
                enable_text_normalizer INTEGER NOT NULL DEFAULT 0,
                enable_window_dedup INTEGER NOT NULL DEFAULT 0,
                enable_smart_mapping INTEGER NOT NULL DEFAULT 0,
                last_status TEXT DEFAULT 'IDLE',
                last_score REAL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            -- BRONZE Layer: raw, untouched records with source metadata & ingestion watermark
            CREATE TABLE IF NOT EXISTS bronze_records (
                bronze_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_id TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                source_system TEXT NOT NULL,
                source_file TEXT NOT NULL,
                row_index INTEGER NOT NULL,
                raw_json TEXT NOT NULL,
                raw_hash TEXT NOT NULL,
                source_updated_at TEXT,
                ingested_at TEXT NOT NULL,
                UNIQUE(pipeline_id, source_system, raw_hash, row_index, batch_id)
            );
            CREATE INDEX IF NOT EXISTS idx_bronze_pipeline ON bronze_records(pipeline_id);

            -- SILVER Layer: standardized CDM records, deduplicated via SQL window functions + upsert
            CREATE TABLE IF NOT EXISTS silver_records (
                pipeline_id TEXT NOT NULL,
                entity_key TEXT NOT NULL,
                source_system TEXT NOT NULL,
                raw_business_key TEXT,
                full_name TEXT,
                email TEXT,
                event_date TEXT,
                amount REAL,
                currency TEXT NOT NULL DEFAULT 'USD',
                category TEXT,
                status_text TEXT,
                notes TEXT,
                source_updated_at TEXT,
                completeness_score REAL NOT NULL DEFAULT 0.0,
                row_hash TEXT NOT NULL,
                normalized_json TEXT NOT NULL,
                bronze_id INTEGER,
                batch_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                was_collision_resolved INTEGER NOT NULL DEFAULT 0,
                processed_at TEXT NOT NULL,
                PRIMARY KEY (pipeline_id, entity_key)
            );
            CREATE INDEX IF NOT EXISTS idx_silver_pipeline ON silver_records(pipeline_id);

            -- GOLD Layer: AI-ready records formatted for RAG / fine-tuning / analytics
            CREATE TABLE IF NOT EXISTS gold_records (
                pipeline_id TEXT NOT NULL,
                entity_key TEXT NOT NULL,
                source_system TEXT NOT NULL,
                display_title TEXT NOT NULL,
                summary_text TEXT NOT NULL,
                structured_json TEXT NOT NULL,
                ai_prompt TEXT NOT NULL,
                ai_completion TEXT NOT NULL,
                quality_score REAL NOT NULL DEFAULT 100.0,
                event_date TEXT,
                amount REAL,
                currency TEXT NOT NULL DEFAULT 'USD',
                category TEXT,
                run_id TEXT NOT NULL,
                promoted_at TEXT NOT NULL,
                PRIMARY KEY (pipeline_id, entity_key)
            );
            CREATE INDEX IF NOT EXISTS idx_gold_pipeline ON gold_records(pipeline_id);

            -- QUARANTINE Layer: rows safely isolated with plain-English reason (never silently deleted)
            CREATE TABLE IF NOT EXISTS quarantine_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                bronze_id INTEGER NOT NULL,
                source_system TEXT NOT NULL,
                raw_business_key TEXT,
                disposition TEXT NOT NULL,      -- 'DUPLICATE' or 'QUARANTINE'
                reason_code TEXT NOT NULL,
                reason_message TEXT NOT NULL,
                suggested_fix TEXT NOT NULL,
                raw_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_quarantine_pipeline ON quarantine_records(pipeline_id, run_id);

            -- Schema Matcher: source column -> canonical CDM field
            CREATE TABLE IF NOT EXISTS cdm_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_id TEXT NOT NULL,
                source_system TEXT NOT NULL,
                source_column TEXT NOT NULL,
                target_field TEXT NOT NULL,
                confidence REAL NOT NULL DEFAULT 0.0,
                transform_rule TEXT NOT NULL DEFAULT 'identity',
                active INTEGER NOT NULL DEFAULT 1,
                UNIQUE(pipeline_id, source_system, source_column)
            );

            -- Watermarks per source system (tracks incremental high-water mark)
            CREATE TABLE IF NOT EXISTS watermarks (
                pipeline_id TEXT NOT NULL,
                source_system TEXT NOT NULL,
                watermark_column TEXT NOT NULL DEFAULT 'updated_at',
                last_watermark TEXT,
                total_rows_seen INTEGER NOT NULL DEFAULT 0,
                last_run_id TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (pipeline_id, source_system)
            );

            -- Audit Ledger: every pipeline execution
            CREATE TABLE IF NOT EXISTS audit_runs (
                run_id TEXT PRIMARY KEY,
                pipeline_id TEXT NOT NULL,
                mode TEXT NOT NULL,                 -- 'FULL', 'INCREMENTAL', 'RERUN', 'SINGLE_PASS'
                auto_heal INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL,               -- 'VERIFIED_CLEAN', 'HEALED_WITH_QUARANTINE', 'NEEDS_ATTENTION', 'MAX_ITERATIONS_REACHED'
                iterations_count INTEGER NOT NULL DEFAULT 1,
                bronze_count INTEGER NOT NULL DEFAULT 0,
                silver_count INTEGER NOT NULL DEFAULT 0,
                gold_count INTEGER NOT NULL DEFAULT 0,
                duplicate_count INTEGER NOT NULL DEFAULT 0,
                quarantine_count INTEGER NOT NULL DEFAULT 0,
                collision_count INTEGER NOT NULL DEFAULT 0,
                inserted_count INTEGER NOT NULL DEFAULT 0,
                updated_count INTEGER NOT NULL DEFAULT 0,
                reconciled INTEGER NOT NULL DEFAULT 0,
                final_score REAL NOT NULL DEFAULT 0.0,
                watermark_before TEXT,
                watermark_after TEXT,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_audit_pipeline ON audit_runs(pipeline_id, started_at DESC);

            -- Recursive Brain Iterations: exact thought/action/verification trail per round
            CREATE TABLE IF NOT EXISTS brain_iterations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                pipeline_id TEXT NOT NULL,
                iteration_num INTEGER NOT NULL,
                phase_label TEXT NOT NULL,
                score_before REAL NOT NULL,
                score_after REAL NOT NULL,
                issues_found INTEGER NOT NULL,
                issues_json TEXT NOT NULL,
                brain_thought TEXT NOT NULL,
                actions_json TEXT NOT NULL,
                checks_json TEXT NOT NULL,
                stats_json TEXT NOT NULL,
                status TEXT NOT NULL,               -- 'CONTINUING', 'VERIFIED_CLEAN', 'HEALED_WITH_QUARANTINE', 'STOPPED'
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_brain_run ON brain_iterations(run_id, iteration_num);

            -- Learned Self-Healing Rules Memory (persists across incremental batches!)
            CREATE TABLE IF NOT EXISTS learned_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_id TEXT NOT NULL,
                rule_key TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                sql_hint TEXT NOT NULL,
                learned_at_run TEXT NOT NULL,
                learned_at_iteration INTEGER NOT NULL,
                times_applied INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                UNIQUE(pipeline_id, rule_key)
            );
            """
        )
        # Safe lightweight migrations for existing databases
        for tbl in ("silver_records", "gold_records"):
            cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
            if "currency" not in cols:
                conn.execute(f"ALTER TABLE {tbl} ADD COLUMN currency TEXT NOT NULL DEFAULT 'USD'")


def dict_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def parse_json(val: str | None, fallback: Any = None) -> Any:
    if not val:
        return fallback
    try:
        return json.loads(val)
    except Exception:
        return fallback
