"""FastAPI application for MedallionAI — Self-Healing Recursive Data Reliability Studio."""

from __future__ import annotations

import csv
import io
import json
import uuid
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel

from .codegen import generate_pyspark_code, generate_reconciliation_sql
from .db import get_conn, init_db, parse_json
from .engine import (
    ensure_pipeline,
    get_pipeline_overview,
    ingest_bronze_sources,
    reset_pipeline_data,
    run_recursive_pipeline,
    utc_now,
)
from .explainer import answer_question
from .sample_data import (
    get_healthcare_batch_1,
    get_healthcare_batch_2,
    get_saas_batch_1,
    get_saas_batch_2,
)
from .schemas_cdm import CDM_FIELDS, DOMAIN_META

app = FastAPI(title="MedallionAI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    # Pre-seed the two showcase pipelines so first load is instant and impressive
    hp = ensure_pipeline(
        "healthcare-cdm",
        "Healthcare Multi-Hospital CDM",
        "healthcare",
        DOMAIN_META["healthcare"]["description"],
    )
    sp = ensure_pipeline(
        "saas-support-ai",
        "SaaS Customer Support AI",
        "saas",
        DOMAIN_META["saas"]["description"],
    )
    with get_conn() as conn:
        h_cnt = conn.execute("SELECT COUNT(*) AS c FROM bronze_records WHERE pipeline_id = 'healthcare-cdm'").fetchone()["c"]
        s_cnt = conn.execute("SELECT COUNT(*) AS c FROM bronze_records WHERE pipeline_id = 'saas-support-ai'").fetchone()["c"]
    if h_cnt == 0 and hp:
        ingest_bronze_sources("healthcare-cdm", get_healthcare_batch_1(), "BATCH-01")
        run_recursive_pipeline("healthcare-cdm", mode="FULL", auto_heal=True, max_iterations=6)
    if s_cnt == 0 and sp:
        ingest_bronze_sources("saas-support-ai", get_saas_batch_1(), "BATCH-01")
        run_recursive_pipeline("saas-support-ai", mode="FULL", auto_heal=True, max_iterations=6)


class RunRequest(BaseModel):
    auto_heal: bool = True
    max_iterations: int = 6
    mode: str = "RERUN"


class MappingUpdateItem(BaseModel):
    source_system: str
    source_column: str
    target_field: str


class MappingUpdateRequest(BaseModel):
    mappings: list[MappingUpdateItem]
    rerun_after: bool = True


class QuestionRequest(BaseModel):
    question: str


class DemoRequest(BaseModel):
    dataset: str = "healthcare"  # 'healthcare' or 'saas'
    auto_heal: bool = True
    max_iterations: int = 6


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "MedallionAI"}


@app.get("/api/pipelines")
def list_pipelines() -> dict[str, Any]:
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM pipelines ORDER BY created_at ASC").fetchall()]
        for r in rows:
            r["gold_count"] = conn.execute("SELECT COUNT(*) AS c FROM gold_records WHERE pipeline_id = ?", (r["id"],)).fetchone()["c"]
            r["bronze_count"] = conn.execute("SELECT COUNT(*) AS c FROM bronze_records WHERE pipeline_id = ?", (r["id"],)).fetchone()["c"]
    return {"pipelines": rows, "domains": DOMAIN_META, "cdm_fields": CDM_FIELDS}


@app.get("/api/pipelines/{pipeline_id}/overview")
def pipeline_overview(pipeline_id: str) -> dict[str, Any]:
    try:
        return get_pipeline_overview(pipeline_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/pipelines/{pipeline_id}/run")
def run_pipeline(pipeline_id: str, req: RunRequest) -> dict[str, Any]:
    return run_recursive_pipeline(
        pipeline_id,
        mode=req.mode,
        auto_heal=req.auto_heal,
        max_iterations=req.max_iterations,
    )


@app.post("/api/pipelines/{pipeline_id}/reset-and-run")
def reset_and_run_demo(pipeline_id: str, req: DemoRequest) -> dict[str, Any]:
    """Reset the demo pipeline back to naive rules, re-ingest Batch 1, and watch the Recursive Brain heal it!"""
    if pipeline_id == "healthcare-cdm" or req.dataset == "healthcare":
        ensure_pipeline("healthcare-cdm", "Healthcare Multi-Hospital CDM", "healthcare", DOMAIN_META["healthcare"]["description"])
        reset_pipeline_data("healthcare-cdm", reset_rules=True)
        ingest_bronze_sources("healthcare-cdm", get_healthcare_batch_1(), "BATCH-01")
        result = run_recursive_pipeline("healthcare-cdm", mode="FULL", auto_heal=req.auto_heal, max_iterations=req.max_iterations)
        return {"result": result, "overview": get_pipeline_overview("healthcare-cdm")}
    elif pipeline_id == "saas-support-ai" or req.dataset == "saas":
        ensure_pipeline("saas-support-ai", "SaaS Customer Support AI", "saas", DOMAIN_META["saas"]["description"])
        reset_pipeline_data("saas-support-ai", reset_rules=True)
        ingest_bronze_sources("saas-support-ai", get_saas_batch_1(), "BATCH-01")
        result = run_recursive_pipeline("saas-support-ai", mode="FULL", auto_heal=req.auto_heal, max_iterations=req.max_iterations)
        return {"result": result, "overview": get_pipeline_overview("saas-support-ai")}
    else:
        # Custom uploaded pipeline: just reset rules and re-run on existing Bronze!
        with get_conn() as conn:
            conn.execute("DELETE FROM learned_rules WHERE pipeline_id = ?", (pipeline_id,))
            conn.execute(
                """
                UPDATE pipelines SET
                    use_composite_key=0, enable_date_parser=0, enable_amount_cleaner=0,
                    enable_text_normalizer=0, enable_window_dedup=0, enable_smart_mapping=0
                WHERE id = ?
                """,
                (pipeline_id,),
            )
            conn.execute("DELETE FROM silver_records WHERE pipeline_id = ?", (pipeline_id,))
            conn.execute("DELETE FROM gold_records WHERE pipeline_id = ?", (pipeline_id,))
            conn.execute("DELETE FROM quarantine_records WHERE pipeline_id = ?", (pipeline_id,))
        result = run_recursive_pipeline(pipeline_id, mode="FULL", auto_heal=req.auto_heal, max_iterations=req.max_iterations)
        return {"result": result, "overview": get_pipeline_overview(pipeline_id)}


@app.post("/api/pipelines/{pipeline_id}/incremental")
def run_incremental_batch(pipeline_id: str) -> dict[str, Any]:
    """Ingest delta Batch 2 — shows watermarks, MERGE updates, and learned Brain memory firing in 1 pass!"""
    if pipeline_id == "healthcare-cdm":
        sources = get_healthcare_batch_2()
    elif pipeline_id == "saas-support-ai":
        sources = get_saas_batch_2()
    else:
        raise HTTPException(status_code=400, detail="Built-in Batch 2 is available for Healthcare and SaaS demo pipelines. Use Upload for custom incremental files.")

    ingest = ingest_bronze_sources(pipeline_id, sources, "BATCH-02-DELTA", use_existing_smart_mapping=True)
    result = run_recursive_pipeline(pipeline_id, mode="INCREMENTAL", auto_heal=True, max_iterations=6)
    return {"ingest": ingest, "result": result, "overview": get_pipeline_overview(pipeline_id)}


@app.post("/api/pipelines/{pipeline_id}/upload")
async def upload_file(
    pipeline_id: str,
    file: UploadFile = File(...),
    source_system: str = Form("UPLOADED_SRC"),
    auto_heal: bool = Form(True),
    create_new_pipeline: bool = Form(False),
    new_pipeline_name: str = Form(""),
) -> dict[str, Any]:
    content = await file.read()
    filename = file.filename or "upload.csv"
    lower = filename.lower()

    rows: list[dict[str, Any]] = []
    if lower.endswith(".csv"):
        text = content.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(r) for r in reader]
    elif lower.endswith(".xlsx") or lower.endswith(".xlsm"):
        try:
            import openpyxl
        except ImportError:
            raise HTTPException(status_code=500, detail="openpyxl not installed for Excel files")
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        data = list(ws.iter_rows(values_only=True))
        if not data:
            raise HTTPException(status_code=400, detail="Uploaded Excel sheet is empty")
        headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(data[0])]
        for row_vals in data[1:]:
            if all(v is None or str(v).strip() == "" for v in row_vals):
                continue
            rows.append({headers[i]: ("" if row_vals[i] is None else str(row_vals[i])) for i in range(len(headers))})
    else:
        raise HTTPException(status_code=400, detail="Supported formats: .csv or .xlsx")

    if not rows:
        raise HTTPException(status_code=400, detail="No data rows found in uploaded file")

    target_pid = pipeline_id
    if create_new_pipeline:
        slug = new_pipeline_name.strip().lower().replace(" ", "-") or f"custom-{uuid.uuid4().hex[:6]}"
        target_pid = "".join(ch for ch in slug if ch.isalnum() or ch == "-")[:36] or f"custom-{uuid.uuid4().hex[:6]}"
        ensure_pipeline(
            target_pid,
            new_pipeline_name.strip() or filename.rsplit(".", 1)[0],
            "custom",
            f"Custom uploaded dataset starting from {filename}.",
        )

    batch_id = f"UPLOAD-{uuid.uuid4().hex[:6].upper()}"
    ingest = ingest_bronze_sources(
        target_pid,
        [{"source_system": source_system.strip().upper() or "UPLOADED_SRC", "source_file": filename, "rows": rows}],
        batch_id,
    )
    result = run_recursive_pipeline(target_pid, mode="INCREMENTAL" if not create_new_pipeline else "FULL", auto_heal=auto_heal, max_iterations=6)
    return {
        "pipeline_id": target_pid,
        "ingest": ingest,
        "result": result,
        "overview": get_pipeline_overview(target_pid),
    }


@app.get("/api/pipelines/{pipeline_id}/layers/{layer}")
def get_layer_rows(
    pipeline_id: str,
    layer: str,
    search: str = Query(""),
    source: str = Query(""),
    disposition: str = Query(""),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, Any]:
    layer = layer.lower()
    s_like = f"%{search.strip()}%"
    with get_conn() as conn:
        if layer == "bronze":
            q = "SELECT * FROM bronze_records WHERE pipeline_id = ?"
            params: list[Any] = [pipeline_id]
            if source:
                q += " AND source_system = ?"
                params.append(source)
            if search.strip():
                q += " AND (raw_json LIKE ? OR source_file LIKE ? OR batch_id LIKE ?)"
                params.extend([s_like, s_like, s_like])
            q += " ORDER BY bronze_id DESC LIMIT ?"
            params.append(limit)
            rows = []
            for r in conn.execute(q, params).fetchall():
                d = dict(r)
                d["raw_data"] = parse_json(d["raw_json"], {})
                rows.append(d)
            return {"layer": layer, "rows": rows, "total": len(rows)}

        if layer == "silver":
            q = "SELECT * FROM silver_records WHERE pipeline_id = ?"
            params = [pipeline_id]
            if source:
                q += " AND source_system = ?"
                params.append(source)
            if search.strip():
                q += " AND (entity_key LIKE ? OR full_name LIKE ? OR email LIKE ? OR notes LIKE ? OR category LIKE ?)"
                params.extend([s_like, s_like, s_like, s_like, s_like])
            q += " ORDER BY was_collision_resolved DESC, entity_key ASC LIMIT ?"
            params.append(limit)
            rows = [dict(r) for r in conn.execute(q, params).fetchall()]
            return {"layer": layer, "rows": rows, "total": len(rows)}

        if layer == "gold":
            q = "SELECT * FROM gold_records WHERE pipeline_id = ?"
            params = [pipeline_id]
            if source:
                q += " AND source_system = ?"
                params.append(source)
            if search.strip():
                q += " AND (entity_key LIKE ? OR display_title LIKE ? OR summary_text LIKE ? OR category LIKE ?)"
                params.extend([s_like, s_like, s_like, s_like])
            q += " ORDER BY entity_key ASC LIMIT ?"
            params.append(limit)
            rows = []
            for r in conn.execute(q, params).fetchall():
                d = dict(r)
                d["structured"] = parse_json(d["structured_json"], {})
                rows.append(d)
            return {"layer": layer, "rows": rows, "total": len(rows)}

        if layer == "quarantine":
            q = "SELECT * FROM quarantine_records WHERE pipeline_id = ?"
            params = [pipeline_id]
            if source:
                q += " AND source_system = ?"
                params.append(source)
            if disposition:
                q += " AND disposition = ?"
                params.append(disposition.upper())
            if search.strip():
                q += " AND (reason_code LIKE ? OR reason_message LIKE ? OR raw_json LIKE ?)"
                params.extend([s_like, s_like, s_like])
            q += " ORDER BY disposition DESC, id ASC LIMIT ?"
            params.append(limit)
            rows = []
            for r in conn.execute(q, params).fetchall():
                d = dict(r)
                d["raw_data"] = parse_json(d["raw_json"], {})
                rows.append(d)
            return {"layer": layer, "rows": rows, "total": len(rows)}

    raise HTTPException(status_code=400, detail=f"Unknown layer '{layer}'")


@app.get("/api/pipelines/{pipeline_id}/mappings")
def get_mappings(pipeline_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM cdm_mappings WHERE pipeline_id = ? ORDER BY source_system, id",
                (pipeline_id,),
            ).fetchall()
        ]
    return {"mappings": rows, "cdm_fields": CDM_FIELDS}


@app.put("/api/pipelines/{pipeline_id}/mappings")
def update_mappings(pipeline_id: str, req: MappingUpdateRequest) -> dict[str, Any]:
    with get_conn() as conn:
        for m in req.mappings:
            conn.execute(
                """
                UPDATE cdm_mappings
                SET target_field = ?, confidence = CASE WHEN ? = 'unmapped' THEN 0.0 ELSE 1.0 END
                WHERE pipeline_id = ? AND source_system = ? AND source_column = ?
                """,
                (m.target_field, m.target_field, pipeline_id, m.source_system, m.source_column),
            )
    result = None
    if req.rerun_after:
        result = run_recursive_pipeline(pipeline_id, mode="RERUN", auto_heal=True, max_iterations=6)
    return {"status": "updated", "result": result}


@app.get("/api/pipelines/{pipeline_id}/audit")
def get_audit_history(pipeline_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        runs = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM audit_runs WHERE pipeline_id = ? ORDER BY started_at DESC, rowid DESC",
                (pipeline_id,),
            ).fetchall()
        ]
        wms = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM watermarks WHERE pipeline_id = ? ORDER BY source_system",
                (pipeline_id,),
            ).fetchall()
        ]
        rules = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM learned_rules WHERE pipeline_id = ? ORDER BY id ASC",
                (pipeline_id,),
            ).fetchall()
        ]
    return {"runs": runs, "watermarks": wms, "learned_rules": rules}


@app.get("/api/pipelines/{pipeline_id}/runs/{run_id}/iterations")
def get_run_iterations(pipeline_id: str, run_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        raw = conn.execute(
            "SELECT * FROM brain_iterations WHERE pipeline_id = ? AND run_id = ? ORDER BY iteration_num ASC",
            (pipeline_id, run_id),
        ).fetchall()
        iters = []
        for r in raw:
            d = dict(r)
            d["issues"] = parse_json(d.pop("issues_json"), [])
            d["actions"] = parse_json(d.pop("actions_json"), [])
            d["checks"] = parse_json(d.pop("checks_json"), [])
            d["stats"] = parse_json(d.pop("stats_json"), {})
            iters.append(d)
    return {"run_id": run_id, "iterations": iters}


@app.post("/api/pipelines/{pipeline_id}/ask")
def ask_ai_doctor(pipeline_id: str, req: QuestionRequest) -> dict[str, Any]:
    return answer_question(pipeline_id, req.question)


@app.get("/api/pipelines/{pipeline_id}/code")
def get_generated_code(pipeline_id: str) -> dict[str, str]:
    return {
        "pyspark": generate_pyspark_code(pipeline_id),
        "sql": generate_reconciliation_sql(pipeline_id),
    }


@app.get("/api/pipelines/{pipeline_id}/export/{fmt}")
def export_gold(pipeline_id: str, fmt: str) -> Response:
    fmt = fmt.lower()
    with get_conn() as conn:
        if fmt == "jsonl":
            rows = conn.execute(
                "SELECT entity_key, ai_prompt, ai_completion, summary_text, structured_json FROM gold_records WHERE pipeline_id = ? ORDER BY entity_key",
                (pipeline_id,),
            ).fetchall()
            lines = [
                json.dumps(
                    {
                        "id": r["entity_key"],
                        "messages": [
                            {"role": "user", "content": r["ai_prompt"]},
                            {"role": "assistant", "content": r["ai_completion"]},
                        ],
                        "context": r["summary_text"],
                        "metadata": parse_json(r["structured_json"], {}),
                    },
                    ensure_ascii=False,
                )
                for r in rows
            ]
            return PlainTextResponse(
                "\n".join(lines),
                media_type="application/x-ndjson",
                headers={"Content-Disposition": f'attachment; filename="{pipeline_id}_gold_ai.jsonl"'},
            )

        if fmt == "csv":
            rows = conn.execute(
                "SELECT entity_key, source_system, display_title, event_date, amount, currency, category, quality_score, summary_text FROM gold_records WHERE pipeline_id = ? ORDER BY entity_key",
                (pipeline_id,),
            ).fetchall()
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["entity_key", "source_system", "display_title", "event_date", "amount", "currency", "category", "quality_score", "summary_text"])
            for r in rows:
                writer.writerow([r["entity_key"], r["source_system"], r["display_title"], r["event_date"], r["amount"], r["currency"], r["category"], r["quality_score"], r["summary_text"]])
            return PlainTextResponse(
                buf.getvalue(),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{pipeline_id}_gold_clean.csv"'},
            )

        if fmt == "audit":
            overview = get_pipeline_overview(pipeline_id)
            return Response(
                content=json.dumps(
                    {
                        "generated_at": utc_now(),
                        "pipeline": overview["pipeline"],
                        "reconciliation": overview["counts"],
                        "last_run": overview["last_run"],
                        "watermarks": overview["watermarks"],
                        "learned_rules": overview["learned_rules"],
                        "brain_iterations": overview["iterations"],
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                media_type="application/json",
                headers={"Content-Disposition": f'attachment; filename="{pipeline_id}_reconciliation_report.json"'},
            )

        if fmt == "pyspark":
            return PlainTextResponse(
                generate_pyspark_code(pipeline_id),
                media_type="text/x-python",
                headers={"Content-Disposition": f'attachment; filename="{pipeline_id}_medallion_merge.py"'},
            )

    raise HTTPException(status_code=400, detail="Supported formats: jsonl, csv, audit, pyspark")
