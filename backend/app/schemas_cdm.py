"""Common Data Model (CDM) definitions and fuzzy column auto-mapper."""

from __future__ import annotations

import re
from typing import Any

# Canonical CDM targets supported across domains
CDM_FIELDS: dict[str, dict[str, Any]] = {
    "business_key": {
        "label": "Entity / Business Key",
        "required": True,
        "type": "string",
        "description": "Source ID (e.g., patient_id, mrn, ticket_id). Combined with source system when collisions occur.",
        "synonyms": [
            "id", "entity_id", "business_key", "record_id", "key",
            "patient_id", "pat_id", "mrn", "patient_no", "pid", "member_id",
            "ticket_id", "tkt_id", "case_id", "cust_id", "customer_id", "user_id",
            "account_id", "claim_id", "invoice_id", "order_id", "ref_no",
        ],
    },
    "full_name": {
        "label": "Full Name / Subject",
        "required": False,
        "type": "string",
        "description": "Person name, patient name, customer name, or ticket subject.",
        "synonyms": [
            "name", "full_name", "fullname", "patient_name", "pat_name", "pt_name",
            "customer_name", "cust_name", "client_name", "subject", "title", "summary",
            "user_name", "contact_name", "patient", "customer",
        ],
    },
    "email": {
        "label": "Contact Email",
        "required": False,
        "type": "email",
        "description": "Normalized lowercase email validated against basic email syntax.",
        "synonyms": [
            "email", "email_id", "mail", "contact_email", "clinic_email",
            "pat_email", "patient_email", "cust_email", "customer_email", "e_mail",
        ],
    },
    "event_date": {
        "label": "Event / Visit Date",
        "required": False,
        "type": "date",
        "description": "Standardized ISO date (YYYY-MM-DD) parsed from mixed source formats.",
        "synonyms": [
            "date", "event_date", "visit_date", "dob", "dob_str", "birth_date",
            "created_date", "created_at", "admit_date", "service_date", "tx_date",
            "opened_at", "ticket_date", "visit_dt", "enc_date", "encounter_date",
        ],
    },
    "amount": {
        "label": "Amount / Value",
        "required": False,
        "type": "number",
        "description": "Clean numeric amount stripped of currency symbols, commas, and whitespace.",
        "synonyms": [
            "amount", "amt", "bill_amt", "billing_amount", "charge", "cost", "price",
            "total", "claim_amount", "fee", "value", "revenue", "balance", "refund_amt",
            "net_amount", "gross_amount", "estimate",
        ],
    },
    "category": {
        "label": "Department / Category",
        "required": False,
        "type": "string",
        "description": "Normalized category, specialty, hospital department, or ticket queue.",
        "synonyms": [
            "category", "dept", "department", "specialty", "type", "group",
            "queue", "team", "topic", "issue_type", "plan", "tier", "ward",
        ],
    },
    "status_text": {
        "label": "Status",
        "required": False,
        "type": "string",
        "description": "Normalized workflow status (e.g., Completed, Open, Pending).",
        "synonyms": [
            "status", "state", "visit_status", "claim_status", "ticket_status",
            "stage", "outcome", "resolution_status",
        ],
    },
    "notes": {
        "label": "Notes / Context Text",
        "required": False,
        "type": "text",
        "description": "Unstructured clinical or support note cleaned for RAG/LLM consumption.",
        "synonyms": [
            "notes", "note", "description", "desc", "comment", "comments",
            "details", "clinical_note", "message", "body", "summary_note", "text",
            "diagnosis", "resolution", "remarks",
        ],
    },
    "updated_at": {
        "label": "Watermark Timestamp",
        "required": False,
        "type": "timestamp",
        "description": "Incremental watermark timestamp used for delta loads & dedup tie-breaking.",
        "synonyms": [
            "updated_at", "last_updated", "modified_at", "mod_ts", "update_ts",
            "watermark", "etl_ts", "synced_at", "timestamp", "changed_at", "last_mod",
        ],
    },
}

DOMAIN_META: dict[str, dict[str, str]] = {
    "healthcare": {
        "label": "Healthcare Multi-Hospital CDM",
        "entity_label": "Patient / Encounter",
        "primary_key_hint": "Hospital MRN / Patient ID",
        "description": "Standardizes multi-hospital patient & billing exports, resolves colliding MRNs across hospitals, and produces AI-ready records.",
    },
    "saas": {
        "label": "SaaS Customer Support CDM",
        "entity_label": "Support Ticket / Case",
        "primary_key_hint": "Ticket / Case ID",
        "description": "Unifies messy CRM & Helpdesk tickets, removes duplicate escalations, and exports clean RAG / fine-tuning datasets.",
    },
    "custom": {
        "label": "Custom AI Dataset CDM",
        "entity_label": "Entity Record",
        "primary_key_hint": "Record / Business Key",
        "description": "Auto-maps any uploaded CSV/Excel file into the canonical Common Data Model with full recursive self-healing.",
    },
}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def suggest_mapping(column_name: str) -> tuple[str, float, str]:
    """Return (target_field, confidence, transform_rule) for a source column."""
    nc = _norm(column_name)
    if not nc:
        return ("unmapped", 0.0, "ignore")

    # Exact canonical match
    if nc in CDM_FIELDS:
        rule = _default_transform(nc)
        return (nc, 1.0, rule)

    # Exact synonym match
    for target, meta in CDM_FIELDS.items():
        if nc in [_norm(s) for s in meta["synonyms"]]:
            return (target, 0.94, _default_transform(target))

    # Substring / token overlap scoring
    best_target = "unmapped"
    best_score = 0.0
    tokens = set(nc.split("_"))

    for target, meta in CDM_FIELDS.items():
        for syn in meta["synonyms"]:
            ns = _norm(syn)
            if ns and len(ns) >= 3 and (ns in nc or nc in ns):
                score = min(0.86, 0.65 + (min(len(ns), len(nc)) / max(len(ns), len(nc))) * 0.21)
                if score > best_score:
                    best_score = score
                    best_target = target
            syn_tokens = set(ns.split("_"))
            overlap = tokens & syn_tokens
            if overlap:
                score = 0.55 + 0.30 * (len(overlap) / max(len(tokens), len(syn_tokens)))
                if score > best_score:
                    best_score = score
                    best_target = target

    if best_score < 0.52:
        return ("unmapped", round(best_score, 2), "ignore")

    return (best_target, round(best_score, 2), _default_transform(best_target))


def _default_transform(target_field: str) -> str:
    return {
        "business_key": "composite_surrogate_key",
        "full_name": "trim_title_case",
        "email": "trim_lowercase_validate_email",
        "event_date": "parse_multi_format_date",
        "amount": "strip_currency_to_float",
        "category": "trim_title_case",
        "status_text": "trim_uppercase_enum",
        "notes": "collapse_whitespace",
        "updated_at": "parse_iso_watermark",
    }.get(target_field, "identity")


def build_naive_mapping(columns: list[str]) -> list[dict[str, Any]]:
    """Initial naive mapping (exact canonical names only) so Round 1 shows real self-healing."""
    mappings = []
    for col in columns:
        nc = _norm(col)
        if nc in CDM_FIELDS:
            mappings.append({
                "source_column": col,
                "target_field": nc,
                "confidence": 1.0,
                "transform_rule": "identity",
            })
        else:
            mappings.append({
                "source_column": col,
                "target_field": "unmapped",
                "confidence": 0.0,
                "transform_rule": "ignore",
            })
    return mappings


def build_smart_mappings(columns: list[str]) -> list[dict[str, Any]]:
    """Smart fuzzy mapping resolving messy column aliases into canonical CDM."""
    used_targets: dict[str, float] = {}
    proposals: list[dict[str, Any]] = []

    for col in columns:
        target, conf, rule = suggest_mapping(col)
        proposals.append({
            "source_column": col,
            "target_field": target,
            "confidence": conf,
            "transform_rule": rule,
        })

    # Avoid mapping two columns to the same target — keep highest confidence match
    proposals_sorted = sorted(proposals, key=lambda x: x["confidence"], reverse=True)
    for item in proposals_sorted:
        t = item["target_field"]
        if t == "unmapped":
            continue
        if t in used_targets:
            item["target_field"] = "unmapped"
            item["transform_rule"] = "ignore"
        else:
            used_targets[t] = item["confidence"]

    # Restore original column order
    by_col = {p["source_column"]: p for p in proposals_sorted}
    return [by_col[c] for c in columns]
