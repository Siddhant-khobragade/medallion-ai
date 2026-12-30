"""MedallionAI Engine — Bronze -> Silver -> Gold with Recursive Self-Healing Brain."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from .db import dict_row, get_conn, parse_json
from .schemas_cdm import CDM_FIELDS, build_naive_mapping, build_smart_mappings

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _normalize_whitespace(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _parse_date_strict(raw: str) -> str | None:
    """Only accepts already-clean ISO YYYY-MM-DD (used before Brain activates multi-format parser)."""
    s = raw.strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        try:
            datetime.strptime(s, "%Y-%m-%d")
            return s
        except ValueError:
            return None
    return None


ACRONYMS = {
    "ENT", "ICU", "MRI", "ECG", "ER", "OPD", "CT", "EEG",
    "CRM", "API", "RAG", "AI", "ML", "LLM", "SQL", "ID", "HR", "IT", "SOC2",
}

CURRENCY_SYMBOLS = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
}


def _format_money(amount: float | None, currency: str = "USD") -> str:
    if amount is None:
        return "N/A"
    sym = CURRENCY_SYMBOLS.get(currency, "")
    return f"{sym}{amount:,.2f} {currency}" if sym else f"{amount:,.2f} {currency}"


def _infer_source_date_orders(
    bronze_rows: list[sqlite3.Row],
    mappings_by_src: dict[str, dict[str, str]],
) -> dict[str, str]:
    """Infer dominant DD/MM (DMY) vs MM/DD (MDY) order per source system."""
    votes: dict[str, dict[str, int]] = {}
    for br in bronze_rows:
        ss = br["source_system"]
        raw = parse_json(br["raw_json"], {})
        col_map = mappings_by_src.get(ss, {})
        date_col = next((c for c, t in col_map.items() if t == "event_date"), None)
        if not date_col:
            continue
        s = _normalize_whitespace(raw.get(date_col, ""))
        m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        bucket = votes.setdefault(ss, {"DMY": 0, "MDY": 0})
        if a > 12 and 1 <= b <= 12:
            bucket["DMY"] += 1
        elif b > 12 and 1 <= a <= 12:
            bucket["MDY"] += 1

    orders: dict[str, str] = {}
    for ss, counts in votes.items():
        orders[ss] = "MDY" if counts["MDY"] > counts["DMY"] else "DMY"
    return orders


def _parse_date_smart(
    raw: str,
    preferred_order: str = "DMY",
    hint_iso_date: str | None = None,
) -> str | None:
    """Multi-format date parser with per-source DMY/MDY consistency & watermark tie-breaking."""
    s = _normalize_whitespace(raw)
    if not s:
        return None
    date_part = s.split("T")[0].split(" ")[0]

    # Year-first unambiguous ISO-like formats
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            dt = datetime.strptime(date_part, fmt)
            if 1900 <= dt.year <= 2100:
                return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    # Day/Month ambiguity resolver
    m = re.match(r"^(\d{1,2})([/.-])(\d{1,2})\2(\d{4})$", date_part)
    if m:
        a, b, y = int(m.group(1)), int(m.group(3)), int(m.group(4))
        if not (1900 <= y <= 2100):
            return None
        dmy_valid = None
        mdy_valid = None
        try:
            dmy_valid = datetime(y, b, a).strftime("%Y-%m-%d")
        except ValueError:
            pass
        try:
            mdy_valid = datetime(y, a, b).strftime("%Y-%m-%d")
        except ValueError:
            pass

        if dmy_valid and not mdy_valid:
            return dmy_valid
        if mdy_valid and not dmy_valid:
            return mdy_valid
        if dmy_valid and mdy_valid:
            # 1. If one matches the row's ISO watermark date, prefer it!
            if hint_iso_date:
                if mdy_valid == hint_iso_date and dmy_valid != hint_iso_date:
                    return mdy_valid
                if dmy_valid == hint_iso_date and mdy_valid != hint_iso_date:
                    return dmy_valid
            # 2. Otherwise stay consistent with the source system's inferred order
            return mdy_valid if preferred_order == "MDY" else dmy_valid
        return None

    return None


def _detect_currency(raw: str) -> str | None:
    s = _normalize_whitespace(raw)
    if not s:
        return None
    if "₹" in s or re.search(r"(?i)\b(inr|rs\.?)\b", s):
        return "INR"
    if "€" in s or re.search(r"(?i)\beur\b", s):
        return "EUR"
    if "£" in s or re.search(r"(?i)\bgbp\b", s):
        return "GBP"
    if "$" in s or re.search(r"(?i)\busd\b", s):
        return "USD"
    return None


def _parse_amount_strict(raw: str) -> float | None:
    s = raw.strip()
    if not s:
        return None
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def _parse_amount_smart(raw: str) -> float | None:
    """Strips currency symbols ($, ₹, INR, Rs., USD, commas) to clean float."""
    s = _normalize_whitespace(raw)
    if not s:
        return None
    if s.upper() in {"N/A", "NA", "NULL", "NONE", "-", "ERR", "ERROR"}:
        return None
    cleaned = re.sub(r"(?i)(inr|usd|eur|gbp|rs\.?|[$₹€£,\s])", "", s)
    if not cleaned:
        return None
    try:
        val = float(cleaned)
        if val < 0:
            return None
        return round(val, 2)
    except ValueError:
        return None


def _title_clean(val: str) -> str:
    s = _normalize_whitespace(val)
    if not s:
        return ""
    words = []
    for w in s.split(" "):
        clean_alpha = re.sub(r"[^A-Za-z0-9]", "", w).upper()
        if clean_alpha in ACRONYMS:
            words.append(clean_alpha)
        else:
            words.append(w.title())
    return " ".join(words)


def _status_clean(val: str) -> str:
    s = _normalize_whitespace(val).upper()
    aliases = {
        "DONE": "COMPLETED",
        "CLOSED": "COMPLETED",
        "OK": "COMPLETED",
        "IN_PROGRESS": "PENDING",
        "WAITING": "PENDING",
    }
    return aliases.get(s, s)


def _completeness_score(row: dict[str, Any]) -> float:
    fields = ["raw_business_key", "full_name", "email", "event_date", "amount", "category", "status_text", "notes"]
    filled = 0.0
    for f in fields:
        v = row.get(f)
        if v is not None and str(v).strip() != "":
            # Bonus for richer notes during watermark tie-breaking
            if f == "notes":
                filled += 1.0 + min(0.5, len(str(v)) / 200.0)
            else:
                filled += 1.0
    return round(filled / (len(fields) + 0.5) * 100.0, 2)


def _is_messy_text(val: str) -> bool:
    if not val:
        return False
    if val != val.strip():
        return True
    if "  " in val:
        return True
    if val.isupper() and len(val) > 3 and not val.endswith("."):
        return True
    if val.islower() and len(val) > 2:
        return True
    return False


def ensure_pipeline(
    pipeline_id: str,
    name: str,
    domain: str,
    description: str,
    reset_rules: bool = False,
) -> dict[str, Any]:
    now = utc_now()
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone()
        if existing:
            if reset_rules:
                conn.execute(
                    """
                    UPDATE pipelines SET
                        use_composite_key = 0,
                        enable_date_parser = 0,
                        enable_amount_cleaner = 0,
                        enable_text_normalizer = 0,
                        enable_window_dedup = 0,
                        enable_smart_mapping = 0,
                        last_status = 'IDLE',
                        last_score = 0.0,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (now, pipeline_id),
                )
            return dict(conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone())
        conn.execute(
            """
            INSERT INTO pipelines (id, name, domain, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (pipeline_id, name, domain, description, now, now),
        )
        return dict(conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone())


def reset_pipeline_data(pipeline_id: str, reset_rules: bool = True) -> None:
    """Clear all medallion rows, audit history, and optionally learned rules for a clean rerun."""
    with get_conn() as conn:
        for tbl in (
            "bronze_records",
            "silver_records",
            "gold_records",
            "quarantine_records",
            "cdm_mappings",
            "watermarks",
            "audit_runs",
            "brain_iterations",
        ):
            conn.execute(f"DELETE FROM {tbl} WHERE pipeline_id = ?", (pipeline_id,))
        if reset_rules:
            conn.execute("DELETE FROM learned_rules WHERE pipeline_id = ?", (pipeline_id,))
            conn.execute(
                """
                UPDATE pipelines SET
                    use_composite_key = 0,
                    enable_date_parser = 0,
                    enable_amount_cleaner = 0,
                    enable_text_normalizer = 0,
                    enable_window_dedup = 0,
                    enable_smart_mapping = 0,
                    last_status = 'IDLE',
                    last_score = 0.0,
                    updated_at = ?
                WHERE id = ?
                """,
                (utc_now(), pipeline_id),
            )


def _detect_watermark_col(columns: list[str]) -> str | None:
    smart = build_smart_mappings(columns)
    for m in smart:
        if m["target_field"] == "updated_at":
            return m["source_column"]
    return None


def ingest_bronze_sources(
    pipeline_id: str,
    sources: list[dict[str, Any]],
    batch_id: str,
    use_existing_smart_mapping: bool = False,
) -> dict[str, Any]:
    """Append raw records verbatim into BRONZE layer (immutable copy + ingestion metadata)."""
    now = utc_now()
    rows_inserted = 0
    rows_skipped_identical = 0

    with get_conn() as conn:
        pipe = dict(conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone())
        smart_active = use_existing_smart_mapping or bool(pipe.get("enable_smart_mapping"))

        for src in sources:
            source_system = src["source_system"].strip().upper()
            source_file = src.get("source_file", f"{source_system.lower()}.csv")
            rows: list[dict[str, Any]] = src["rows"]
            if not rows:
                continue

            cols = list(rows[0].keys())
            wm_col = _detect_watermark_col(cols)

            # Seed CDM column mappings for this source if absent
            existing_map_count = conn.execute(
                "SELECT COUNT(*) AS c FROM cdm_mappings WHERE pipeline_id = ? AND source_system = ?",
                (pipeline_id, source_system),
            ).fetchone()["c"]
            if existing_map_count == 0:
                mappings = build_smart_mappings(cols) if smart_active else build_naive_mapping(cols)
                for m in mappings:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO cdm_mappings
                            (pipeline_id, source_system, source_column, target_field, confidence, transform_rule, active)
                        VALUES (?, ?, ?, ?, ?, ?, 1)
                        """,
                        (
                            pipeline_id,
                            source_system,
                            m["source_column"],
                            m["target_field"],
                            m["confidence"],
                            m["transform_rule"],
                        ),
                    )

            for idx, row in enumerate(rows):
                clean_row = {str(k): ("" if v is None else str(v)) for k, v in row.items()}
                raw_json = json.dumps(clean_row, ensure_ascii=False, sort_keys=True)
                raw_hash = _sha256(f"{source_system}|{raw_json}")
                wm_val = clean_row.get(wm_col, "") if wm_col else ""

                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO bronze_records
                        (pipeline_id, batch_id, source_system, source_file, row_index, raw_json, raw_hash, source_updated_at, ingested_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (pipeline_id, batch_id, source_system, source_file, idx, raw_json, raw_hash, wm_val or None, now),
                )
                if cur.rowcount == 1:
                    rows_inserted += 1
                else:
                    rows_skipped_identical += 1

    return {
        "batch_id": batch_id,
        "rows_inserted": rows_inserted,
        "rows_skipped_identical": rows_skipped_identical,
    }


def _get_mappings_by_source(conn: sqlite3.Connection, pipeline_id: str) -> dict[str, dict[str, str]]:
    rows = conn.execute(
        "SELECT source_system, source_column, target_field FROM cdm_mappings WHERE pipeline_id = ? AND active = 1",
        (pipeline_id,),
    ).fetchall()
    result: dict[str, dict[str, str]] = {}
    for r in rows:
        result.setdefault(r["source_system"], {})[r["source_column"]] = r["target_field"]
    return result


def _apply_smart_mapping_to_db(conn: sqlite3.Connection, pipeline_id: str) -> int:
    """Upgrade naive/unmapped columns to smart fuzzy CDM mappings."""
    updated = 0
    sources = conn.execute(
        "SELECT DISTINCT source_system FROM bronze_records WHERE pipeline_id = ?", (pipeline_id,)
    ).fetchall()
    for s in sources:
        ss = s["source_system"]
        sample = conn.execute(
            "SELECT raw_json FROM bronze_records WHERE pipeline_id = ? AND source_system = ? LIMIT 1",
            (pipeline_id, ss),
        ).fetchone()
        if not sample:
            continue
        cols = list(parse_json(sample["raw_json"], {}).keys())
        proposals = build_smart_mappings(cols)
        for p in proposals:
            prev = conn.execute(
                "SELECT target_field FROM cdm_mappings WHERE pipeline_id = ? AND source_system = ? AND source_column = ?",
                (pipeline_id, ss, p["source_column"]),
            ).fetchone()
            if not prev or prev["target_field"] == "unmapped":
                if p["target_field"] != "unmapped":
                    updated += 1
                conn.execute(
                    """
                    INSERT INTO cdm_mappings
                        (pipeline_id, source_system, source_column, target_field, confidence, transform_rule, active)
                    VALUES (?, ?, ?, ?, ?, ?, 1)
                    ON CONFLICT(pipeline_id, source_system, source_column) DO UPDATE SET
                        target_field = excluded.target_field,
                        confidence = excluded.confidence,
                        transform_rule = excluded.transform_rule
                    """,
                    (pipeline_id, ss, p["source_column"], p["target_field"], p["confidence"], p["transform_rule"]),
                )
    return updated


def _record_learned_rule(
    conn: sqlite3.Connection,
    pipeline_id: str,
    rule_key: str,
    title: str,
    description: str,
    sql_hint: str,
    run_id: str,
    iteration_num: int,
) -> None:
    now = utc_now()
    conn.execute(
        """
        INSERT INTO learned_rules
            (pipeline_id, rule_key, title, description, sql_hint, learned_at_run, learned_at_iteration, times_applied, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        ON CONFLICT(pipeline_id, rule_key) DO UPDATE SET
            times_applied = times_applied + 1
        """,
        (pipeline_id, rule_key, title, description, sql_hint, run_id, iteration_num, now),
    )


def _evaluate_snapshot(
    conn: sqlite3.Connection,
    pipeline_id: str,
    state: dict[str, bool],
) -> dict[str, Any]:
    """Run Bronze -> Silver -> Gold in a dry-run SQLite staging pass and inspect every rule."""
    bronze_rows = conn.execute(
        "SELECT * FROM bronze_records WHERE pipeline_id = ? ORDER BY bronze_id ASC",
        (pipeline_id,),
    ).fetchall()
    bronze_count = len(bronze_rows)
    mappings_by_src = _get_mappings_by_source(conn, pipeline_id)

    # 1. Check schema mapping coverage across sources
    unmapped_sources: list[str] = []
    unmapped_cols_detail: list[str] = []
    for ss, col_map in mappings_by_src.items():
        mapped_targets = {t for t in col_map.values() if t != "unmapped"}
        if "business_key" not in mapped_targets:
            unmapped_sources.append(ss)
        unmapped_cols = [c for c, t in col_map.items() if t == "unmapped"]
        if unmapped_cols:
            # Count how many of those unmapped columns actually match a CDM field
            smart_check = build_smart_mappings(unmapped_cols)
            fixable_cols = [p["source_column"] for p in smart_check if p["target_field"] != "unmapped"]
            if fixable_cols:
                unmapped_cols_detail.extend([f"{ss}.{c}" for c in fixable_cols])

    # 2. Infer dominant date order per source & map every Bronze row into candidate Silver rows
    source_date_orders = _infer_source_date_orders(bronze_rows, mappings_by_src)
    candidates: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    dirty_dates_recoverable = 0
    dirty_amounts_recoverable = 0
    messy_text_count = 0
    raw_key_sources: dict[str, set[str]] = {}
    corrupt_date_rows = 0
    invalid_email_rows = 0

    for br in bronze_rows:
        ss = br["source_system"]
        raw = parse_json(br["raw_json"], {})
        col_map = mappings_by_src.get(ss, {})

        mapped: dict[str, str] = {}
        for col, target in col_map.items():
            if target != "unmapped" and col in raw:
                mapped[target] = str(raw[col])

        raw_key = mapped.get("business_key", "").strip()
        raw_name = mapped.get("full_name", "")
        raw_email = mapped.get("email", "")
        raw_date = mapped.get("event_date", "")
        raw_amt = mapped.get("amount", "")
        raw_cat = mapped.get("category", "")
        raw_status = mapped.get("status_text", "")
        raw_notes = mapped.get("notes", "")
        raw_wm = mapped.get("updated_at", "") or (br["source_updated_at"] or "")
        wm_hint = _parse_date_smart(raw_wm) if raw_wm else None
        pref_order = source_date_orders.get(ss, "DMY")

        if raw_key:
            raw_key_sources.setdefault(raw_key, set()).add(ss)

        # Unrecoverable: blank business key when column IS mapped
        if "business_key" in col_map.values() and not raw_key:
            quarantine.append({
                "bronze_id": br["bronze_id"],
                "source_system": ss,
                "raw_business_key": None,
                "disposition": "QUARANTINE",
                "reason_code": "MISSING_PRIMARY_KEY",
                "reason_message": f"Record from {ss} has an empty primary ID — cannot safely merge without guessing who this row belongs to.",
                "suggested_fix": f"Fix export truncation in {br['source_file']} (row {br['row_index'] + 1}) and re-upload.",
                "raw_json": br["raw_json"],
            })
            continue

        # Date parsing
        parsed_date: str | None = None
        if raw_date.strip():
            if state["enable_date_parser"]:
                parsed_date = _parse_date_smart(raw_date, preferred_order=pref_order, hint_iso_date=wm_hint)
                if parsed_date is None:
                    corrupt_date_rows += 1
            else:
                parsed_date = _parse_date_strict(raw_date)
                if parsed_date is None:
                    if _parse_date_smart(raw_date, preferred_order=pref_order, hint_iso_date=wm_hint) is not None:
                        dirty_dates_recoverable += 1
                    else:
                        corrupt_date_rows += 1

        # Amount & currency parsing (None when no explicit symbol — resolved from sibling/source below)
        parsed_amount: float | None = None
        currency_code = _detect_currency(raw_amt)
        if raw_amt.strip():
            if state["enable_amount_cleaner"]:
                parsed_amount = _parse_amount_smart(raw_amt)
            else:
                parsed_amount = _parse_amount_strict(raw_amt)
                if parsed_amount is None and _parse_amount_smart(raw_amt) is not None:
                    dirty_amounts_recoverable += 1

        # Text & Email normalization
        norm_name = _title_clean(raw_name) if state["enable_text_normalizer"] else raw_name
        norm_cat = _title_clean(raw_cat) if state["enable_text_normalizer"] else raw_cat
        norm_status = _status_clean(raw_status) if state["enable_text_normalizer"] else raw_status
        norm_notes = _normalize_whitespace(raw_notes) if state["enable_text_normalizer"] else raw_notes
        norm_email = _normalize_whitespace(raw_email).lower() if state["enable_text_normalizer"] else raw_email

        if not state["enable_text_normalizer"]:
            if (
                _is_messy_text(raw_name)
                or (raw_email and raw_email != raw_email.strip().lower())
                or ("  " in raw_notes)
                or _is_messy_text(raw_cat)
            ):
                messy_text_count += 1

        email_valid = True
        if norm_email.strip() and not EMAIL_RE.match(norm_email.strip()):
            email_valid = False
            invalid_email_rows += 1

        # If a row is severely corrupted (invalid date AND unparseable amount AND bad email), quarantine instead of polluting Gold
        is_severely_corrupt = (
            raw_date.strip()
            and _parse_date_smart(raw_date) is None
            and raw_amt.strip()
            and _parse_amount_smart(raw_amt) is None
            and not email_valid
        )
        if is_severely_corrupt:
            quarantine.append({
                "bronze_id": br["bronze_id"],
                "source_system": ss,
                "raw_business_key": raw_key or None,
                "disposition": "QUARANTINE",
                "reason_code": "CORRUPT_SOURCE_RECORD",
                "reason_message": f"Multiple fields are corrupted at source (date='{raw_date}', amount='{raw_amt}', email='{raw_email}').",
                "suggested_fix": f"Repair row {br['row_index'] + 1} in {br['source_file']} and re-upload.",
                "raw_json": br["raw_json"],
            })
            continue

        # Key strategy: composite surrogate key prevents cross-system collisions!
        entity_key = f"{ss}:{raw_key}" if (state["use_composite_key"] and raw_key) else (raw_key or f"{ss}:ROW_{br['bronze_id']}")
        was_collision_resolved = 1 if (state["use_composite_key"] and raw_key and len(raw_key_sources.get(raw_key, set())) > 1) else 0

        wm_iso = _parse_date_smart(raw_wm) or ""
        wm_full = _normalize_whitespace(raw_wm) if raw_wm else (br["ingested_at"] or "")
        row_hash = _sha256(f"{entity_key}|{norm_name}|{norm_email}|{parsed_date}|{parsed_amount}|{norm_status}|{norm_notes}")

        cand = {
            "bronze_id": br["bronze_id"],
            "batch_id": br["batch_id"],
            "entity_key": entity_key,
            "source_system": ss,
            "raw_business_key": raw_key,
            "full_name": norm_name,
            "email": norm_email if email_valid else f"[INVALID] {norm_email}",
            "email_valid": 1 if email_valid else 0,
            "event_date": parsed_date or "",
            "amount": parsed_amount,
            "currency": currency_code,
            "category": norm_cat or "General",
            "status_text": norm_status or "OPEN",
            "notes": norm_notes,
            "source_updated_at": wm_full or wm_iso,
            "row_hash": row_hash,
            "raw_json": br["raw_json"],
            "was_collision_resolved": was_collision_resolved,
        }
        cand["completeness_score"] = _completeness_score(cand)
        candidates.append(cand)

    # Re-evaluate collision flag & inherit explicit currency for unmarked duplicate rows
    colliding_keys = {k for k, sset in raw_key_sources.items() if len(sset) > 1}
    collision_count_total = sum(1 for c in candidates if c["raw_business_key"] in colliding_keys)
    unresolved_collisions = 0 if state["use_composite_key"] else len(colliding_keys)

    currency_by_key: dict[str, str] = {}
    currency_votes_by_src: dict[str, dict[str, int]] = {}
    for c in candidates:
        cur = c["currency"]
        if cur:
            currency_by_key.setdefault(c["entity_key"], cur)
            src_votes = currency_votes_by_src.setdefault(c["source_system"], {})
            src_votes[cur] = src_votes.get(cur, 0) + 1

    for c in candidates:
        c["was_collision_resolved"] = 1 if (state["use_composite_key"] and c["raw_business_key"] in colliding_keys) else 0
        if not c["currency"]:
            if c["entity_key"] in currency_by_key:
                c["currency"] = currency_by_key[c["entity_key"]]
            elif c["source_system"] in currency_votes_by_src:
                src_votes = currency_votes_by_src[c["source_system"]]
                c["currency"] = max(src_votes, key=src_votes.get)
            else:
                c["currency"] = "USD"

    # 3. Real SQLite CTE + Window Function deduplication (or pass-through when disabled!)
    conn.execute("DROP TABLE IF EXISTS _stg_candidates")
    conn.execute(
        """
        CREATE TEMP TABLE _stg_candidates (
            bronze_id INTEGER,
            batch_id TEXT,
            entity_key TEXT,
            source_system TEXT,
            raw_business_key TEXT,
            full_name TEXT,
            email TEXT,
            email_valid INTEGER,
            event_date TEXT,
            amount REAL,
            currency TEXT,
            category TEXT,
            status_text TEXT,
            notes TEXT,
            source_updated_at TEXT,
            completeness_score REAL,
            row_hash TEXT,
            raw_json TEXT,
            was_collision_resolved INTEGER
        )
        """
    )
    conn.executemany(
        """
        INSERT INTO _stg_candidates VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            (
                c["bronze_id"], c["batch_id"], c["entity_key"], c["source_system"],
                c["raw_business_key"], c["full_name"], c["email"], c["email_valid"],
                c["event_date"], c["amount"], c["currency"], c["category"], c["status_text"],
                c["notes"], c["source_updated_at"], c["completeness_score"],
                c["row_hash"], c["raw_json"], c["was_collision_resolved"],
            )
            for c in candidates
        ],
    )

    duplicates_rows: list[dict[str, Any]] = []
    silver_winners: list[dict[str, Any]] = []
    duplicate_key_groups = 0

    # Count duplicate entity keys BEFORE dedup
    dup_groups = conn.execute(
        """
        SELECT entity_key, COUNT(*) AS cnt
        FROM _stg_candidates
        GROUP BY entity_key
        HAVING COUNT(*) > 1
        """
    ).fetchall()
    duplicate_key_groups = len(dup_groups)
    total_extra_dups = sum(r["cnt"] - 1 for r in dup_groups)

    if state["enable_window_dedup"]:
        # Real SQL CTE + ROW_NUMBER() window function for deterministic deduplication & tie-breaking!
        ranked = conn.execute(
            """
            WITH ranked AS (
                SELECT *,
                    ROW_NUMBER() OVER (
                        PARTITION BY entity_key
                        ORDER BY source_updated_at DESC, completeness_score DESC, bronze_id DESC
                    ) AS rn
                FROM _stg_candidates
            )
            SELECT * FROM ranked ORDER BY bronze_id ASC
            """
        ).fetchall()
        for r in ranked:
            rd = dict(r)
            if rd["rn"] == 1:
                silver_winners.append(rd)
            else:
                # Differentiate cross-hospital collision drop vs true duplicate
                duplicates_rows.append({
                    "bronze_id": rd["bronze_id"],
                    "source_system": rd["source_system"],
                    "raw_business_key": rd["raw_business_key"],
                    "disposition": "DUPLICATE",
                    "reason_code": "DUPLICATE_SUPERSEDED",
                    "reason_message": f"Older or less-complete duplicate of key '{rd['entity_key']}' — kept newest record via SQL ROW_NUMBER() tie-breaker.",
                    "suggested_fix": "No action needed — Delta-style MERGE kept the winning record automatically.",
                    "raw_json": rd["raw_json"],
                })
        unresolved_dups_in_gold = 0
    else:
        silver_winners = [dict(r) for r in conn.execute("SELECT * FROM _stg_candidates ORDER BY bronze_id ASC").fetchall()]
        unresolved_dups_in_gold = total_extra_dups

    silver_count = len(silver_winners)
    gold_count = silver_count
    dup_count = len(duplicates_rows)
    quar_count = len(quarantine)
    reconciled = (bronze_count == gold_count + dup_count + quar_count) and (unresolved_dups_in_gold == 0)

    # 4. Build concrete Issues List + 6 Check Cards
    issues: list[dict[str, Any]] = []

    if unmapped_sources or unmapped_cols_detail:
        issues.append({
            "code": "SCHEMA_UNMAPPED",
            "severity": "HIGH",
            "fixable": True,
            "count": len(unmapped_cols_detail) or len(unmapped_sources),
            "message": f"Found {len(unmapped_cols_detail)} messy source column(s) not mapped to the Common Data Model ({', '.join(unmapped_cols_detail[:4])}{'...' if len(unmapped_cols_detail) > 4 else ''}).",
            "strategy": "ENABLE_SMART_MAPPING",
        })

    if unresolved_collisions > 0 and not unmapped_sources:
        sample_keys = sorted(colliding_keys)[:4]
        issues.append({
            "code": "KEY_COLLISION",
            "severity": "CRITICAL",
            "fixable": True,
            "count": unresolved_collisions,
            "message": f"{unresolved_collisions} business key(s) collide across different source systems ({', '.join(sample_keys)}) — records from different entities would overwrite each other!",
            "strategy": "USE_COMPOSITE_KEY",
        })

    if dirty_dates_recoverable > 0:
        issues.append({
            "code": "MIXED_DATE_FORMATS",
            "severity": "MEDIUM",
            "fixable": True,
            "count": dirty_dates_recoverable,
            "message": f"{dirty_dates_recoverable} date value(s) use non-standard formats (DD/MM/YYYY, YYYY.MM.DD, MM-DD-YYYY) instead of ISO YYYY-MM-DD.",
            "strategy": "ENABLE_DATE_PARSER",
        })

    if dirty_amounts_recoverable > 0:
        issues.append({
            "code": "DIRTY_CURRENCY_AMOUNTS",
            "severity": "MEDIUM",
            "fixable": True,
            "count": dirty_amounts_recoverable,
            "message": f"{dirty_amounts_recoverable} amount value(s) contain currency symbols/commas ($, INR, ₹, Rs.) and cannot be summed safely.",
            "strategy": "ENABLE_AMOUNT_CLEANER",
        })

    if messy_text_count > 0:
        issues.append({
            "code": "TEXT_NORMALIZATION",
            "severity": "LOW",
            "fixable": True,
            "count": messy_text_count,
            "message": f"{messy_text_count} record(s) have inconsistent casing, extra spaces, or un-normalized emails.",
            "strategy": "ENABLE_TEXT_NORMALIZER",
        })

    if unresolved_dups_in_gold > 0:
        issues.append({
            "code": "DUPLICATES_IN_GOLD",
            "severity": "HIGH",
            "fixable": True,
            "count": unresolved_dups_in_gold,
            "message": f"{unresolved_dups_in_gold} duplicate record(s) across {duplicate_key_groups} key(s) are still present in Silver/Gold (including possible watermark ties).",
            "strategy": "ENABLE_WINDOW_DEDUP",
        })

    # Non-auto-fixable (correctly quarantined/flagged for humans!)
    if quar_count > 0:
        issues.append({
            "code": "UNRECOVERABLE_SOURCE_ROWS",
            "severity": "INFO",
            "fixable": False,
            "count": quar_count,
            "message": f"{quar_count} corrupt or missing-ID row(s) safely isolated in Quarantine for human review (Brain never invents fake IDs or data).",
            "strategy": "QUARANTINE_SAFE",
        })

    if invalid_email_rows > 0:
        issues.append({
            "code": "INVALID_EMAIL_FLAGGED",
            "severity": "INFO",
            "fixable": False,
            "count": invalid_email_rows,
            "message": f"{invalid_email_rows} record(s) have invalid email syntax flagged as [INVALID] so AI/apps won't bounce or hallucinate.",
            "strategy": "FLAG_FOR_HUMAN",
        })

    schema_ok = not (unmapped_sources or unmapped_cols_detail)
    blocked = bool(unmapped_sources)

    checks = [
        {"id": "schema", "label": "CDM Schema Mapping", "passed": schema_ok, "detail": "All source columns aligned" if schema_ok else f"{len(unmapped_cols_detail)} unmapped aliases"},
        {"id": "keys", "label": "Zero Key Collisions", "passed": (not blocked) and unresolved_collisions == 0, "detail": "Waiting for schema mapping" if blocked else (f"{len(colliding_keys)} collisions isolated with composite keys" if (state["use_composite_key"] and colliding_keys) else ("No collisions" if unresolved_collisions == 0 else f"{unresolved_collisions} colliding IDs"))},
        {"id": "dates", "label": "ISO Date Standard", "passed": (not blocked) and dirty_dates_recoverable == 0, "detail": "Waiting for schema mapping" if blocked else ("All recoverable dates normalized" if dirty_dates_recoverable == 0 else f"{dirty_dates_recoverable} mixed formats")},
        {"id": "amounts", "label": "Clean Numeric Amounts", "passed": (not blocked) and dirty_amounts_recoverable == 0, "detail": "Waiting for schema mapping" if blocked else ("Currency symbols stripped" if dirty_amounts_recoverable == 0 else f"{dirty_amounts_recoverable} dirty strings")},
        {"id": "text", "label": "Text & Email Hygiene", "passed": (not blocked) and messy_text_count == 0, "detail": "Waiting for schema mapping" if blocked else ("Trimmed & case-standardized" if messy_text_count == 0 else f"{messy_text_count} messy records")},
        {"id": "dedup", "label": "Duplicate-Free Gold & Balance", "passed": (not blocked) and unresolved_dups_in_gold == 0 and reconciled, "detail": "Waiting for schema mapping" if blocked else (f"{bronze_count} = {gold_count} Gold + {dup_count} Dup + {quar_count} Quar" if reconciled else f"{unresolved_dups_in_gold} duplicates in Gold")},
    ]

    passed_checks = sum(1 for ch in checks if ch["passed"])
    score = round((passed_checks / len(checks)) * 100.0, 1)

    return {
        "bronze_count": bronze_count,
        "silver_count": silver_count,
        "gold_count": gold_count,
        "duplicate_count": dup_count,
        "quarantine_count": quar_count,
        "collision_count": len(colliding_keys),
        "unresolved_collisions": unresolved_collisions,
        "unresolved_dups": unresolved_dups_in_gold,
        "reconciled": reconciled,
        "score": score,
        "issues": issues,
        "fixable_issues": [i for i in issues if i["fixable"]],
        "checks": checks,
        "silver_winners": silver_winners,
        "duplicates_rows": duplicates_rows,
        "quarantine_rows": quarantine,
    }


def _persist_layers(
    conn: sqlite3.Connection,
    pipeline_id: str,
    run_id: str,
    snapshot: dict[str, Any],
    domain: str,
) -> tuple[int, int, str | None, str | None]:
    """Commit Silver (via Delta-style SQL UPSERT/MERGE), Gold, Quarantine, and Watermarks."""
    now = utc_now()

    # Track watermark before
    wm_rows = conn.execute(
        "SELECT source_system, last_watermark FROM watermarks WHERE pipeline_id = ?",
        (pipeline_id,),
    ).fetchall()
    wm_before = max((r["last_watermark"] for r in wm_rows if r["last_watermark"]), default=None)

    # Track existing Silver hashes for accurate inserted vs updated metrics
    existing_silver = {
        r["entity_key"]: r["row_hash"]
        for r in conn.execute(
            "SELECT entity_key, row_hash FROM silver_records WHERE pipeline_id = ?",
            (pipeline_id,),
        ).fetchall()
    }

    inserted_count = 0
    updated_count = 0
    winner_keys: set[str] = set()

    # Delta-style MERGE/UPSERT into Silver
    for w in snapshot["silver_winners"]:
        ek = w["entity_key"]
        winner_keys.add(ek)
        norm_obj = {
            "entity_key": ek,
            "source_system": w["source_system"],
            "raw_business_key": w["raw_business_key"],
            "full_name": w["full_name"],
            "email": w["email"],
            "event_date": w["event_date"],
            "amount": w["amount"],
            "currency": w["currency"],
            "category": w["category"],
            "status_text": w["status_text"],
            "notes": w["notes"],
            "source_updated_at": w["source_updated_at"],
            "was_collision_resolved": bool(w["was_collision_resolved"]),
        }
        if ek not in existing_silver:
            inserted_count += 1
        elif existing_silver[ek] != w["row_hash"]:
            updated_count += 1

        conn.execute(
            """
            INSERT INTO silver_records (
                pipeline_id, entity_key, source_system, raw_business_key,
                full_name, email, event_date, amount, currency, category, status_text, notes,
                source_updated_at, completeness_score, row_hash, normalized_json,
                bronze_id, batch_id, run_id, was_collision_resolved, processed_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(pipeline_id, entity_key) DO UPDATE SET
                source_system = excluded.source_system,
                raw_business_key = excluded.raw_business_key,
                full_name = excluded.full_name,
                email = excluded.email,
                event_date = excluded.event_date,
                amount = excluded.amount,
                currency = excluded.currency,
                category = excluded.category,
                status_text = excluded.status_text,
                notes = excluded.notes,
                source_updated_at = excluded.source_updated_at,
                completeness_score = excluded.completeness_score,
                row_hash = excluded.row_hash,
                normalized_json = excluded.normalized_json,
                bronze_id = excluded.bronze_id,
                batch_id = excluded.batch_id,
                run_id = excluded.run_id,
                was_collision_resolved = excluded.was_collision_resolved,
                processed_at = excluded.processed_at
            WHERE excluded.row_hash != silver_records.row_hash
               OR excluded.was_collision_resolved != silver_records.was_collision_resolved
            """,
            (
                pipeline_id, ek, w["source_system"], w["raw_business_key"],
                w["full_name"], w["email"], w["event_date"], w["amount"], w["currency"],
                w["category"], w["status_text"], w["notes"], w["source_updated_at"],
                w["completeness_score"], w["row_hash"], json.dumps(norm_obj, ensure_ascii=False),
                w["bronze_id"], w["batch_id"], run_id, w["was_collision_resolved"], now,
            ),
        )

    # Remove stale Silver/Gold rows if pipeline rules changed keys (e.g., naive -> composite key upgrade)
    if existing_silver:
        stale_keys = set(existing_silver.keys()) - winner_keys
        for sk in stale_keys:
            conn.execute("DELETE FROM silver_records WHERE pipeline_id = ? AND entity_key = ?", (pipeline_id, sk))
            conn.execute("DELETE FROM gold_records WHERE pipeline_id = ? AND entity_key = ?", (pipeline_id, sk))

    # Promote Silver -> Gold (AI-ready RAG/fine-tuning records)
    entity_word = "Patient Encounter" if domain == "healthcare" else ("Support Case" if domain == "saas" else "Entity Record")
    for w in snapshot["silver_winners"]:
        ek = w["entity_key"]
        name = w["full_name"] or ek
        amt_str = _format_money(w["amount"], w["currency"])
        date_str = w["event_date"] or "Unknown Date"
        title = f"{name} ({w['category'] or 'General'})"
        summary = (
            f"[{ek}] {entity_word} from {w['source_system']} | "
            f"Name: {name} | Date: {date_str} | Dept: {w['category']} | "
            f"Status: {w['status_text']} | Amount: {amt_str} | "
            f"Notes: {w['notes'] or 'No notes provided.'}"
        )
        prompt = f"Summarize the verified {entity_word.lower()} record for key {ek} ({name})."
        completion = (
            f"Source {w['source_system']} reports {w['status_text'].lower()} {entity_word.lower()} "
            f"in {w['category']} on {date_str} (Amount: {amt_str}). Context: {w['notes'] or 'None'}."
        )
        structured = {
            "entity_key": ek,
            "source_system": w["source_system"],
            "name": name,
            "email": w["email"],
            "event_date": w["event_date"],
            "amount": w["amount"],
            "currency": w["currency"],
            "category": w["category"],
            "status": w["status_text"],
            "notes": w["notes"],
            "collision_resolved": bool(w["was_collision_resolved"]),
        }
        conn.execute(
            """
            INSERT INTO gold_records (
                pipeline_id, entity_key, source_system, display_title, summary_text,
                structured_json, ai_prompt, ai_completion, quality_score,
                event_date, amount, currency, category, run_id, promoted_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(pipeline_id, entity_key) DO UPDATE SET
                source_system = excluded.source_system,
                display_title = excluded.display_title,
                summary_text = excluded.summary_text,
                structured_json = excluded.structured_json,
                ai_prompt = excluded.ai_prompt,
                ai_completion = excluded.ai_completion,
                quality_score = excluded.quality_score,
                event_date = excluded.event_date,
                amount = excluded.amount,
                currency = excluded.currency,
                category = excluded.category,
                run_id = excluded.run_id,
                promoted_at = excluded.promoted_at
            """,
            (
                pipeline_id, ek, w["source_system"], title, summary,
                json.dumps(structured, ensure_ascii=False), prompt, completion,
                w["completeness_score"], w["event_date"], w["amount"], w["currency"], w["category"],
                run_id, now,
            ),
        )

    # Refresh quarantine ledger for this run
    conn.execute("DELETE FROM quarantine_records WHERE pipeline_id = ?", (pipeline_id,))
    all_q = snapshot["duplicates_rows"] + snapshot["quarantine_rows"]
    conn.executemany(
        """
        INSERT INTO quarantine_records (
            pipeline_id, run_id, bronze_id, source_system, raw_business_key,
            disposition, reason_code, reason_message, suggested_fix, raw_json, created_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            (
                pipeline_id, run_id, q["bronze_id"], q["source_system"],
                q["raw_business_key"], q["disposition"], q["reason_code"],
                q["reason_message"], q["suggested_fix"], q["raw_json"], now,
            )
            for q in all_q
        ],
    )

    # Update high-water marks per source system
    src_wms = conn.execute(
        """
        SELECT source_system, MAX(source_updated_at) AS max_wm, COUNT(*) AS cnt
        FROM bronze_records
        WHERE pipeline_id = ?
        GROUP BY source_system
        """,
        (pipeline_id,),
    ).fetchall()
    wm_after = None
    for sr in src_wms:
        mwm = sr["max_wm"] or now
        if wm_after is None or mwm > wm_after:
            wm_after = mwm
        conn.execute(
            """
            INSERT INTO watermarks (pipeline_id, source_system, watermark_column, last_watermark, total_rows_seen, last_run_id, updated_at)
            VALUES (?, ?, 'updated_at', ?, ?, ?, ?)
            ON CONFLICT(pipeline_id, source_system) DO UPDATE SET
                last_watermark = MAX(COALESCE(watermarks.last_watermark, ''), excluded.last_watermark),
                total_rows_seen = excluded.total_rows_seen,
                last_run_id = excluded.last_run_id,
                updated_at = excluded.updated_at
            """,
            (pipeline_id, sr["source_system"], mwm, sr["cnt"], run_id, now),
        )

    return inserted_count, updated_count, wm_before, wm_after


def _brain_choose_actions(
    conn: sqlite3.Connection,
    pipeline_id: str,
    run_id: str,
    iteration: int,
    state: dict[str, bool],
    fixable_issues: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]], dict[str, bool]]:
    """Brain diagnoses issues and chooses 1–2 targeted fixes per recursive iteration."""
    new_state = dict(state)
    actions: list[dict[str, Any]] = []
    thoughts: list[str] = []

    codes = {i["code"] for i in fixable_issues}

    # Priority order lets the Brain visibly reason step-by-step like a real senior data engineer
    if "SCHEMA_UNMAPPED" in codes and not state["enable_smart_mapping"]:
        mapped_cnt = _apply_smart_mapping_to_db(conn, pipeline_id)
        new_state["enable_smart_mapping"] = True
        actions.append({
            "strategy": "ENABLE_SMART_MAPPING",
            "title": "Auto-map messy columns to Common Data Model",
            "detail": f"Aligned {mapped_cnt} source column alias(es) (e.g., pat_id/mrn → business_key, dob_str/visit_dt → event_date).",
        })
        thoughts.append(
            f"I found {mapped_cnt} unmapped column aliases that prevented the Bronze rows from lining up with our Common Data Model. "
            "I'm activating fuzzy CDM schema matching and re-running the check immediately."
        )
        _record_learned_rule(
            conn, pipeline_id, "smart_cdm_mapping",
            "Fuzzy CDM Schema Auto-Mapping",
            "Automatically maps source aliases (pat_id, mrn, dob_str, bill_amt, etc.) into canonical Common Data Model columns.",
            "SELECT COALESCE(pat_id, mrn) AS business_key, COALESCE(dob_str, visit_dt) AS event_date ...",
            run_id, iteration,
        )
        return (" ".join(thoughts), actions, new_state)

    if "KEY_COLLISION" in codes and not state["use_composite_key"]:
        new_state["use_composite_key"] = True
        issue = next(i for i in fixable_issues if i["code"] == "KEY_COLLISION")
        actions.append({
            "strategy": "USE_COMPOSITE_KEY",
            "title": "Upgrade primary key to composite surrogate key",
            "detail": f"Resolved {issue['count']} colliding ID(s) across source systems using SOURCE_SYSTEM:BUSINESS_KEY (e.g., HOSP_A:101 vs HOSP_B:101).",
        })
        thoughts.append(
            f"Danger caught! {issue['count']} IDs appear in multiple source systems for DIFFERENT people. "
            "If I merged on raw ID alone, one entity would overwrite another. I'm upgrading the key strategy to "
            "composite keys (`SOURCE_SYSTEM:ID`) and looping back to verify."
        )
        _record_learned_rule(
            conn, pipeline_id, "composite_surrogate_key",
            "Composite Surrogate Keys (Collision Guard)",
            "Prefixes every business key with source_system (SOURCE:ID) so Hospital A #101 and Hospital B #101 never overwrite each other.",
            "CONCAT(UPPER(source_system), ':', TRIM(business_key)) AS entity_key",
            run_id, iteration,
        )
        return (" ".join(thoughts), actions, new_state)

    # Round for formatting & parsing repairs (dates + currency + text hygiene)
    formatting_applied = False
    if "MIXED_DATE_FORMATS" in codes and not state["enable_date_parser"]:
        new_state["enable_date_parser"] = True
        issue = next(i for i in fixable_issues if i["code"] == "MIXED_DATE_FORMATS")
        actions.append({
            "strategy": "ENABLE_DATE_PARSER",
            "title": "Enable multi-format ISO date parser",
            "detail": f"Parsed {issue['count']} mixed date value(s) into standard ISO YYYY-MM-DD.",
        })
        thoughts.append(f"Detected {issue['count']} non-standard date strings — enabling multi-format ISO date standardization.")
        _record_learned_rule(
            conn, pipeline_id, "multi_format_dates",
            "Multi-Format Date Parser → ISO-8601",
            "Normalizes DD/MM/YYYY, MM/DD/YYYY, YYYY.MM.DD, and DD-MM-YYYY strings into ISO YYYY-MM-DD.",
            "COALESCE(TRY_TO_DATE(d, 'YYYY-MM-DD'), TRY_TO_DATE(d, 'DD/MM/YYYY'), TRY_TO_DATE(d, 'YYYY.MM.DD'))",
            run_id, iteration,
        )
        formatting_applied = True

    if "DIRTY_CURRENCY_AMOUNTS" in codes and not state["enable_amount_cleaner"]:
        new_state["enable_amount_cleaner"] = True
        issue = next(i for i in fixable_issues if i["code"] == "DIRTY_CURRENCY_AMOUNTS")
        actions.append({
            "strategy": "ENABLE_AMOUNT_CLEANER",
            "title": "Strip currency symbols & cast to float",
            "detail": f"Cleaned {issue['count']} dirty numeric amount(s) ($, ₹, INR, Rs., commas).",
        })
        thoughts.append(f"Detected {issue['count']} currency-polluted amounts — enabling numeric sanitizer.")
        _record_learned_rule(
            conn, pipeline_id, "numeric_currency_cleaner",
            "Currency & Comma Sanitizer",
            "Strips $, ₹, INR, Rs., and thousand commas before casting amount to DOUBLE/DECIMAL(12,2).",
            "TRY_CAST(REGEXP_REPLACE(bill_amt, '[^0-9.-]', '') AS DOUBLE)",
            run_id, iteration,
        )
        formatting_applied = True

    if "TEXT_NORMALIZATION" in codes and not state["enable_text_normalizer"]:
        new_state["enable_text_normalizer"] = True
        issue = next(i for i in fixable_issues if i["code"] == "TEXT_NORMALIZATION")
        actions.append({
            "strategy": "ENABLE_TEXT_NORMALIZER",
            "title": "Normalize casing, whitespace & emails",
            "detail": f"Standardized {issue['count']} record(s) (trimmed spaces, title-cased names/depts, lowercased emails).",
        })
        thoughts.append(f"Found {issue['count']} records with sloppy spacing/casing — activating text & email hygiene rules.")
        _record_learned_rule(
            conn, pipeline_id, "text_email_hygiene",
            "Text, Casing & Email Hygiene",
            "Trims extra spaces, title-cases names/departments, uppercases statuses, and lowercases + validates emails.",
            "INITCAP(TRIM(REGEXP_REPLACE(name, '\\s+', ' '))), LOWER(TRIM(email))",
            run_id, iteration,
        )
        formatting_applied = True

    if formatting_applied:
        thoughts.append("Re-running Silver → Gold now to verify everything parses cleanly.")
        return (" ".join(thoughts), actions, new_state)

    if "DUPLICATES_IN_GOLD" in codes and not state["enable_window_dedup"]:
        new_state["enable_window_dedup"] = True
        issue = next(i for i in fixable_issues if i["code"] == "DUPLICATES_IN_GOLD")
        actions.append({
            "strategy": "ENABLE_WINDOW_DEDUP",
            "title": "Apply SQL ROW_NUMBER() dedup + Delta MERGE",
            "detail": f"Eliminated {issue['count']} duplicate row(s) by ordering on (updated_at DESC, completeness_score DESC, bronze_id DESC).",
        })
        thoughts.append(
            f"Almost clean! I still see {issue['count']} duplicate record(s) (including watermark ties where two rows share the exact same timestamp). "
            "I'm deploying a SQL window-function deduplicator with completeness tie-breaking and Delta-style MERGE upsert, then verifying the final balance."
        )
        _record_learned_rule(
            conn, pipeline_id, "window_dedup_merge",
            "SQL Window-Function Dedup + Tie-Breaker",
            "Keeps only the newest, most complete record per entity_key during reruns and incremental loads.",
            "ROW_NUMBER() OVER (PARTITION BY entity_key ORDER BY source_updated_at DESC, completeness_score DESC) = 1",
            run_id, iteration,
        )
        return (" ".join(thoughts), actions, new_state)

    return ("No further automatic repair rules available for the remaining issues.", actions, new_state)


def run_recursive_pipeline(
    pipeline_id: str,
    mode: str = "FULL",
    auto_heal: bool = True,
    max_iterations: int = 6,
) -> dict[str, Any]:
    """
    Execute the Medallion pipeline with a true RECURSIVE self-healing Brain loop.
    Calls `_recursive_step` repeatedly until all auto-fixable checks pass (or safety limit hit).
    """
    t0 = time.perf_counter()
    started_at = utc_now()
    run_id = f"RUN-{uuid.uuid4().hex[:8].upper()}"
    max_iterations = max(1, min(10, int(max_iterations)))

    with get_conn() as conn:
        pipe = dict(conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone())
        domain = pipe["domain"]
        state = {
            "enable_smart_mapping": bool(pipe["enable_smart_mapping"]),
            "use_composite_key": bool(pipe["use_composite_key"]),
            "enable_date_parser": bool(pipe["enable_date_parser"]),
            "enable_amount_cleaner": bool(pipe["enable_amount_cleaner"]),
            "enable_text_normalizer": bool(pipe["enable_text_normalizer"]),
            "enable_window_dedup": bool(pipe["enable_window_dedup"]),
        }

        iterations_log: list[dict[str, Any]] = []

        def _recursive_step(iteration: int, cur_state: dict[str, bool]) -> tuple[dict[str, Any], dict[str, bool], str]:
            snap = _evaluate_snapshot(conn, pipeline_id, cur_state)
            score_before = snap["score"]
            fixable = snap["fixable_issues"]

            # Base Case 1: Clean! (No auto-fixable issues left)
            if len(fixable) == 0:
                status = "VERIFIED_CLEAN" if snap["quarantine_count"] == 0 else "HEALED_WITH_QUARANTINE"
                phase_label = "Verified & Balanced" if iteration > 1 else "Clean on First Pass (Memory Applied)"
                thought = (
                    f"All 6 data-reliability checks passed ({snap['score']}%)! "
                    f"Reconciliation balanced: {snap['bronze_count']} Bronze = "
                    f"{snap['gold_count']} Gold + {snap['duplicate_count']} Deduplicated + "
                    f"{snap['quarantine_count']} Quarantined."
                )
                if snap["quarantine_count"] > 0:
                    thought += " I left unrecoverable corrupt/blank-ID rows in Quarantine rather than inventing fake data."
                if iteration == 1 and any(cur_state.values()):
                    thought = "My learned rules from previous runs handled every edge case on the first pass! " + thought

                entry = {
                    "iteration_num": iteration,
                    "phase_label": phase_label,
                    "score_before": score_before,
                    "score_after": snap["score"],
                    "issues_found": len(snap["issues"]),
                    "issues": snap["issues"],
                    "brain_thought": thought,
                    "actions": [],
                    "checks": snap["checks"],
                    "stats": {
                        "bronze": snap["bronze_count"],
                        "silver": snap["silver_count"],
                        "gold": snap["gold_count"],
                        "duplicates": snap["duplicate_count"],
                        "quarantine": snap["quarantine_count"],
                        "collisions": snap["collision_count"],
                    },
                    "status": status,
                }
                iterations_log.append(entry)
                conn.execute(
                    """
                    INSERT INTO brain_iterations (
                        run_id, pipeline_id, iteration_num, phase_label, score_before, score_after,
                        issues_found, issues_json, brain_thought, actions_json, checks_json, stats_json, status, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        run_id, pipeline_id, iteration, phase_label, score_before, snap["score"],
                        len(snap["issues"]), json.dumps(snap["issues"]), thought, json.dumps([]),
                        json.dumps(snap["checks"]), json.dumps(entry["stats"]), status, utc_now(),
                    ),
                )
                return snap, cur_state, status

            # Base Case 2: Auto-Heal is OFF (Single-pass comparison mode)
            if not auto_heal:
                status = "NEEDS_ATTENTION"
                thought = (
                    f"Auto-Heal Brain is OFF, so I stopped after 1 pass. Found {len(fixable)} auto-fixable issue(s) "
                    f"(quality score {score_before}%). Turn on Recursive Auto-Heal to let me fix and re-verify automatically."
                )
                entry = {
                    "iteration_num": iteration,
                    "phase_label": "Single-Pass Check (Auto-Heal Off)",
                    "score_before": score_before,
                    "score_after": score_before,
                    "issues_found": len(snap["issues"]),
                    "issues": snap["issues"],
                    "brain_thought": thought,
                    "actions": [],
                    "checks": snap["checks"],
                    "stats": {
                        "bronze": snap["bronze_count"],
                        "silver": snap["silver_count"],
                        "gold": snap["gold_count"],
                        "duplicates": snap["duplicate_count"],
                        "quarantine": snap["quarantine_count"],
                        "collisions": snap["collision_count"],
                    },
                    "status": status,
                }
                iterations_log.append(entry)
                conn.execute(
                    """
                    INSERT INTO brain_iterations (
                        run_id, pipeline_id, iteration_num, phase_label, score_before, score_after,
                        issues_found, issues_json, brain_thought, actions_json, checks_json, stats_json, status, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        run_id, pipeline_id, iteration, entry["phase_label"], score_before, score_before,
                        len(snap["issues"]), json.dumps(snap["issues"]), thought, json.dumps([]),
                        json.dumps(snap["checks"]), json.dumps(entry["stats"]), status, utc_now(),
                    ),
                )
                return snap, cur_state, status

            # Base Case 3: Safety loop cap
            if iteration >= max_iterations:
                status = "MAX_ITERATIONS_REACHED"
                thought = f"Reached safety cap of {max_iterations} iterations with {len(fixable)} issue(s) remaining. Stopping for human review."
                entry = {
                    "iteration_num": iteration,
                    "phase_label": "Safety Limit Reached",
                    "score_before": score_before,
                    "score_after": score_before,
                    "issues_found": len(snap["issues"]),
                    "issues": snap["issues"],
                    "brain_thought": thought,
                    "actions": [],
                    "checks": snap["checks"],
                    "stats": {
                        "bronze": snap["bronze_count"],
                        "silver": snap["silver_count"],
                        "gold": snap["gold_count"],
                        "duplicates": snap["duplicate_count"],
                        "quarantine": snap["quarantine_count"],
                        "collisions": snap["collision_count"],
                    },
                    "status": status,
                }
                iterations_log.append(entry)
                conn.execute(
                    """
                    INSERT INTO brain_iterations (
                        run_id, pipeline_id, iteration_num, phase_label, score_before, score_after,
                        issues_found, issues_json, brain_thought, actions_json, checks_json, stats_json, status, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        run_id, pipeline_id, iteration, entry["phase_label"], score_before, score_before,
                        len(snap["issues"]), json.dumps(snap["issues"]), thought, json.dumps([]),
                        json.dumps(snap["checks"]), json.dumps(entry["stats"]), status, utc_now(),
                    ),
                )
                return snap, cur_state, status

            # Recursive Case: Brain diagnoses -> applies targeted fix -> re-evaluates -> calls itself!
            thought, actions, next_state = _brain_choose_actions(conn, pipeline_id, run_id, iteration, cur_state, fixable)

            if not actions:
                status = "NEEDS_ATTENTION"
                entry = {
                    "iteration_num": iteration,
                    "phase_label": "Escalated to Human",
                    "score_before": score_before,
                    "score_after": score_before,
                    "issues_found": len(snap["issues"]),
                    "issues": snap["issues"],
                    "brain_thought": thought,
                    "actions": [],
                    "checks": snap["checks"],
                    "stats": {
                        "bronze": snap["bronze_count"],
                        "silver": snap["silver_count"],
                        "gold": snap["gold_count"],
                        "duplicates": snap["duplicate_count"],
                        "quarantine": snap["quarantine_count"],
                        "collisions": snap["collision_count"],
                    },
                    "status": status,
                }
                iterations_log.append(entry)
                conn.execute(
                    """
                    INSERT INTO brain_iterations (
                        run_id, pipeline_id, iteration_num, phase_label, score_before, score_after,
                        issues_found, issues_json, brain_thought, actions_json, checks_json, stats_json, status, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        run_id, pipeline_id, iteration, entry["phase_label"], score_before, score_before,
                        len(snap["issues"]), json.dumps(snap["issues"]), thought, json.dumps([]),
                        json.dumps(snap["checks"]), json.dumps(entry["stats"]), status, utc_now(),
                    ),
                )
                return snap, cur_state, status

            # Measure immediate score improvement after applying the fix
            after_snap = _evaluate_snapshot(conn, pipeline_id, next_state)
            phase_label = actions[0]["title"]
            entry = {
                "iteration_num": iteration,
                "phase_label": phase_label,
                "score_before": score_before,
                "score_after": after_snap["score"],
                "issues_found": len(snap["issues"]),
                "issues": snap["issues"],
                "brain_thought": thought,
                "actions": actions,
                "checks": snap["checks"],
                "stats": {
                    "bronze": snap["bronze_count"],
                    "silver": snap["silver_count"],
                    "gold": snap["gold_count"],
                    "duplicates": snap["duplicate_count"],
                    "quarantine": snap["quarantine_count"],
                    "collisions": snap["collision_count"],
                },
                "status": "CONTINUING",
            }
            iterations_log.append(entry)
            conn.execute(
                """
                INSERT INTO brain_iterations (
                    run_id, pipeline_id, iteration_num, phase_label, score_before, score_after,
                    issues_found, issues_json, brain_thought, actions_json, checks_json, stats_json, status, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    run_id, pipeline_id, iteration, phase_label, score_before, after_snap["score"],
                    len(snap["issues"]), json.dumps(snap["issues"]), thought, json.dumps(actions),
                    json.dumps(snap["checks"]), json.dumps(entry["stats"]), "CONTINUING", utc_now(),
                ),
            )

            # 🔁 TRUE RECURSION: Work on it again until clean!
            return _recursive_step(iteration + 1, next_state)

        final_snap, final_state, final_status = _recursive_step(1, state)

        # Persist winning state + Medallion layers + watermarks
        inserted_cnt, updated_cnt, wm_before, wm_after = _persist_layers(
            conn, pipeline_id, run_id, final_snap, domain
        )

        finished_at = utc_now()
        duration_ms = int((time.perf_counter() - t0) * 1000)

        conn.execute(
            """
            UPDATE pipelines SET
                auto_heal = ?,
                max_iterations = ?,
                enable_smart_mapping = ?,
                use_composite_key = ?,
                enable_date_parser = ?,
                enable_amount_cleaner = ?,
                enable_text_normalizer = ?,
                enable_window_dedup = ?,
                last_status = ?,
                last_score = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                1 if auto_heal else 0,
                max_iterations,
                1 if final_state["enable_smart_mapping"] else 0,
                1 if final_state["use_composite_key"] else 0,
                1 if final_state["enable_date_parser"] else 0,
                1 if final_state["enable_amount_cleaner"] else 0,
                1 if final_state["enable_text_normalizer"] else 0,
                1 if final_state["enable_window_dedup"] else 0,
                final_status,
                final_snap["score"],
                finished_at,
                pipeline_id,
            ),
        )

        conn.execute(
            """
            INSERT INTO audit_runs (
                run_id, pipeline_id, mode, auto_heal, status, iterations_count,
                bronze_count, silver_count, gold_count, duplicate_count, quarantine_count,
                collision_count, inserted_count, updated_count, reconciled, final_score,
                watermark_before, watermark_after, duration_ms, started_at, finished_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                run_id, pipeline_id, mode, 1 if auto_heal else 0, final_status,
                len(iterations_log), final_snap["bronze_count"], final_snap["silver_count"],
                final_snap["gold_count"], final_snap["duplicate_count"], final_snap["quarantine_count"],
                final_snap["collision_count"], inserted_cnt, updated_cnt,
                1 if final_snap["reconciled"] else 0, final_snap["score"],
                wm_before, wm_after, duration_ms, started_at, finished_at,
            ),
        )

    return {
        "run_id": run_id,
        "pipeline_id": pipeline_id,
        "mode": mode,
        "status": final_status,
        "iterations_count": len(iterations_log),
        "final_score": final_snap["score"],
        "reconciled": final_snap["reconciled"],
        "bronze_count": final_snap["bronze_count"],
        "silver_count": final_snap["silver_count"],
        "gold_count": final_snap["gold_count"],
        "duplicate_count": final_snap["duplicate_count"],
        "quarantine_count": final_snap["quarantine_count"],
        "collision_count": final_snap["collision_count"],
        "inserted_count": inserted_cnt,
        "updated_count": updated_cnt,
        "watermark_before": wm_before,
        "watermark_after": wm_after,
        "duration_ms": duration_ms,
        "iterations": iterations_log,
    }


def get_pipeline_overview(pipeline_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        pipe = dict_row(conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone())
        if not pipe:
            raise ValueError(f"Pipeline '{pipeline_id}' not found")

        last_run = dict_row(
            conn.execute(
                "SELECT * FROM audit_runs WHERE pipeline_id = ? ORDER BY started_at DESC, rowid DESC LIMIT 1",
                (pipeline_id,),
            ).fetchone()
        )
        bronze_cnt = conn.execute("SELECT COUNT(*) AS c FROM bronze_records WHERE pipeline_id = ?", (pipeline_id,)).fetchone()["c"]
        silver_cnt = conn.execute("SELECT COUNT(*) AS c FROM silver_records WHERE pipeline_id = ?", (pipeline_id,)).fetchone()["c"]
        gold_cnt = conn.execute("SELECT COUNT(*) AS c FROM gold_records WHERE pipeline_id = ?", (pipeline_id,)).fetchone()["c"]
        dup_cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM quarantine_records WHERE pipeline_id = ? AND disposition = 'DUPLICATE'",
            (pipeline_id,),
        ).fetchone()["c"]
        quar_cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM quarantine_records WHERE pipeline_id = ? AND disposition = 'QUARANTINE'",
            (pipeline_id,),
        ).fetchone()["c"]
        collisions_resolved = conn.execute(
            "SELECT COUNT(*) AS c FROM silver_records WHERE pipeline_id = ? AND was_collision_resolved = 1",
            (pipeline_id,),
        ).fetchone()["c"]

        by_source = [
            dict(r)
            for r in conn.execute(
                "SELECT source_system, COUNT(*) AS rows FROM bronze_records WHERE pipeline_id = ? GROUP BY source_system ORDER BY source_system",
                (pipeline_id,),
            ).fetchall()
        ]
        by_category = [
            dict(r)
            for r in conn.execute(
                """
                SELECT
                    category,
                    COUNT(*) AS rows,
                    ROUND(COALESCE(SUM(CASE WHEN currency = 'USD' THEN amount ELSE 0 END), 0), 2) AS usd_amount,
                    ROUND(COALESCE(SUM(CASE WHEN currency = 'INR' THEN amount ELSE 0 END), 0), 2) AS inr_amount
                FROM gold_records
                WHERE pipeline_id = ?
                GROUP BY category
                ORDER BY rows DESC
                """,
                (pipeline_id,),
            ).fetchall()
        ]
        reason_breakdown = [
            dict(r)
            for r in conn.execute(
                "SELECT disposition, reason_code, COUNT(*) AS count FROM quarantine_records WHERE pipeline_id = ? GROUP BY disposition, reason_code ORDER BY count DESC",
                (pipeline_id,),
            ).fetchall()
        ]

        iterations = []
        if last_run:
            raw_iters = conn.execute(
                "SELECT * FROM brain_iterations WHERE run_id = ? ORDER BY iteration_num ASC",
                (last_run["run_id"],),
            ).fetchall()
            for it in raw_iters:
                d = dict(it)
                d["issues"] = parse_json(d.pop("issues_json"), [])
                d["actions"] = parse_json(d.pop("actions_json"), [])
                d["checks"] = parse_json(d.pop("checks_json"), [])
                d["stats"] = parse_json(d.pop("stats_json"), {})
                iterations.append(d)

        learned = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM learned_rules WHERE pipeline_id = ? ORDER BY id ASC",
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

        return {
            "pipeline": pipe,
            "counts": {
                "bronze": bronze_cnt,
                "silver": silver_cnt,
                "gold": gold_cnt,
                "duplicates": dup_cnt,
                "quarantine": quar_cnt,
                "collisions_resolved": collisions_resolved,
                "balanced": (bronze_cnt == gold_cnt + dup_cnt + quar_cnt) if bronze_cnt > 0 else True,
            },
            "last_run": last_run,
            "iterations": iterations,
            "learned_rules": learned,
            "watermarks": wms,
            "by_source": by_source,
            "by_category": by_category,
            "reason_breakdown": reason_breakdown,
            "cdm_fields": CDM_FIELDS,
        }
