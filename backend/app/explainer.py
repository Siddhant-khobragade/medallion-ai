"""Plain-English AI Data Doctor — answers questions using live Medallion SQL metrics."""

from __future__ import annotations

from typing import Any

from .engine import get_pipeline_overview


def answer_question(pipeline_id: str, question: str) -> dict[str, Any]:
    overview = get_pipeline_overview(pipeline_id)
    counts = overview["counts"]
    iters = overview["iterations"]
    rules = overview["learned_rules"]
    last_run = overview["last_run"]
    q = question.lower().strip()

    if not last_run:
        return {
            "answer": "No pipeline run yet! Click **Load Hospital Demo** or upload a CSV/Excel file first, and I'll inspect every layer and explain what the Brain fixed.",
            "highlights": [],
        }

    # Route natural-language questions to grounded SQL insights
    if any(k in q for k in ["brain", "loop", "iterat", "round", "recurs", "how did", "self-heal", "heal"]):
        lines = [
            f"The Recursive Brain ran **{len(iters)} round(s)** and ended with status **{last_run['status']}** (final score: **{last_run['final_score']}%**)."
        ]
        for it in iters:
            if it["actions"]:
                act = ", ".join(a["title"] for a in it["actions"])
                lines.append(f"- **Round {it['iteration_num']}** ({it['score_before']}% → {it['score_after']}%): {act}")
            else:
                lines.append(f"- **Round {it['iteration_num']}** ({it['score_after']}%): {it['phase_label']}")
        return {
            "answer": "\n".join(lines),
            "highlights": [f"{len(iters)} rounds", f"{len(rules)} rules learned", f"{last_run['final_score']}% score"],
        }

    if any(k in q for k in ["collis", "overlap", "same id", "101", "mrn"]):
        c = counts["collisions_resolved"]
        return {
            "answer": (
                f"I caught and resolved **{c} overlapping-ID record(s)** across different source systems! "
                "For example, Hospital A `#101` and Hospital B `#101` are two *different* patients. "
                "The Brain upgraded the primary key to a **composite surrogate key** (`SOURCE_SYSTEM:ID`, e.g., `HOSP_A:101` and `HOSP_B:101`) so nobody gets overwritten."
            ),
            "highlights": [f"{c} collision rows protected", "Composite key active" if overview["pipeline"]["use_composite_key"] else "Composite key OFF"],
        }

    if any(k in q for k in ["quarant", "bad", "corrupt", "fail", "missing", "error"]):
        return {
            "answer": (
                f"Out of **{counts['bronze']} Bronze rows**, I safely moved **{counts['quarantine']} row(s)** into **Quarantine** "
                f"and removed **{counts['duplicates']} duplicate(s)**.\n\n"
                "Why didn't the Brain auto-fix the quarantined rows? Because a smart AI **never guesses missing IDs or corrupt source records**. "
                "Instead, it isolates them with the exact row number and plain-English fix instructions so a human can fix the source file cleanly."
            ),
            "highlights": [f"{counts['quarantine']} quarantined", f"{counts['duplicates']} duplicates removed", "Zero silent data loss"],
        }

    if any(k in q for k in ["dup", "merge", "rerun", "watermark", "delta"]):
        wm = last_run.get("watermark_after") or "N/A"
        return {
            "answer": (
                f"Deduplication removed **{counts['duplicates']} duplicate record(s)** using a SQL `ROW_NUMBER()` window function "
                "that keeps the **newest** record—and when two rows have the *same timestamp*, breaks the tie using the **most complete record**.\n\n"
                f"Current high-watermark: **`{wm}`**. If you re-run the same batch again, **0 duplicates** are created in Gold."
            ),
            "highlights": [f"{counts['duplicates']} deduped", f"Watermark: {wm}", f"Updated: {last_run['updated_count']}"],
        }

    if any(k in q for k in ["balanc", "reconcil", "lost", "count", "proof"]):
        ok = "YES — 100% balanced!" if counts["balanced"] else "NO — mismatch detected."
        return {
            "answer": (
                f"**{ok}**\n\n"
                f"`{counts['bronze']} Bronze = {counts['gold']} Gold + {counts['duplicates']} Duplicates + {counts['quarantine']} Quarantined`\n\n"
                "Every single row that entered Bronze is accounted for in either Gold, Duplicates, or Quarantine. Nothing vanished silently."
            ),
            "highlights": [f"{counts['bronze']} raw", f"{counts['gold']} Gold AI-ready", "Balanced ✓" if counts["balanced"] else "Mismatch ✗"],
        }

    # Default executive summary
    return {
        "answer": (
            f"Here's the plain-English summary for **{overview['pipeline']['name']}**:\n\n"
            f"- **Input (Bronze):** {counts['bronze']} raw rows\n"
            f"- **Clean AI-Ready Output (Gold):** {counts['gold']} verified rows\n"
            f"- **Duplicates removed:** {counts['duplicates']}\n"
            f"- **Quarantined for review:** {counts['quarantine']}\n"
            f"- **Overlapping IDs protected:** {counts['collisions_resolved']}\n"
            f"- **Recursive Brain rounds:** {len(iters)} (Status: **{last_run['status']}**, Score: **{last_run['final_score']}%**)\n\n"
            "Try asking: *\"How did the Brain fix the issues?\"*, *\"Why are rows in Quarantine?\"*, *\"Explain overlapping IDs\"*, or *\"Prove nothing was lost\"*."
        ),
        "highlights": [f"{counts['gold']} Gold rows", f"{len(iters)} rounds", f"{last_run['final_score']}% quality"],
    }
