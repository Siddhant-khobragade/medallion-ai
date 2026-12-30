"""End-to-end verification script for MedallionAI Recursive Brain."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.main import (
    DemoRequest,
    RunRequest,
    export_gold,
    get_layer_rows,
    reset_and_run_demo,
    run_incremental_batch,
    run_pipeline,
    startup_event,
)
from app.explainer import answer_question

startup_event()

# 1. Single-pass comparison mode (Auto-Heal OFF)
sp = reset_and_run_demo("healthcare-cdm", DemoRequest(dataset="healthcare", auto_heal=False))
sr = sp["result"]
print(f"SINGLE_PASS: status={sr['status']} rounds={sr['iterations_count']} score={sr['final_score']}% balanced={sr['reconciled']}")
assert sr["status"] == "NEEDS_ATTENTION"
assert sr["iterations_count"] == 1

# 2. Full Recursive Self-Healing Brain Loop (Auto-Heal ON)
healed = reset_and_run_demo("healthcare-cdm", DemoRequest(dataset="healthcare", auto_heal=True))
r = healed["result"]
print(
    f"HEALED: status={r['status']} rounds={r['iterations_count']} score={r['final_score']}% "
    f"balanced={r['reconciled']} | {r['bronze_count']} = {r['gold_count']}G + {r['duplicate_count']}D + {r['quarantine_count']}Q"
)
for it in r["iterations"]:
    print(f"   Round {it['iteration_num']}: {it['score_before']}% -> {it['score_after']}% | {it['phase_label']}")

assert r["iterations_count"] >= 4, f"Expected multi-round loop, got {r['iterations_count']}"
assert r["reconciled"] is True
assert r["final_score"] == 100.0

# 3. Verify BOTH colliding Hospital IDs (HOSP_A:101 and HOSP_B:101) exist safely in Gold!
gold_101 = get_layer_rows("healthcare-cdm", "gold", search=":101", source="", disposition="", limit=50)
keys_101 = {row["entity_key"] for row in gold_101["rows"]}
print(f"COLLISION_CHECK_101: keys={sorted(keys_101)}")
assert "HOSP_A:101" in keys_101 and "HOSP_B:101" in keys_101

# 4. Incremental Batch 2 Delta (should heal in 1 pass using Brain memory!)
inc = run_incremental_batch("healthcare-cdm")
ir = inc["result"]
print(
    f"BATCH2_INC: status={ir['status']} rounds={ir['iterations_count']} score={ir['final_score']}% "
    f"ins={ir['inserted_count']} upd={ir['updated_count']} balanced={ir['reconciled']} | "
    f"{ir['bronze_count']} = {ir['gold_count']}G + {ir['duplicate_count']}D + {ir['quarantine_count']}Q"
)
assert ir["reconciled"] is True
assert ir["iterations_count"] == 1, f"Expected Brain memory to pass Batch 2 in 1 pass, got {ir['iterations_count']}"
assert ir["inserted_count"] >= 3
assert ir["updated_count"] >= 2

# 5. Safe Idempotent Rerun (0 new inserts, 0 updates, 0 new duplicates!)
rr = run_pipeline("healthcare-cdm", RunRequest(auto_heal=True, mode="RERUN"))
print(f"SAFE_RERUN: status={rr['status']} rounds={rr['iterations_count']} ins={rr['inserted_count']} upd={rr['updated_count']} balanced={rr['reconciled']}")
assert rr["inserted_count"] == 0 and rr["updated_count"] == 0 and rr["reconciled"] is True

# 6. Verify exports & AI Doctor
j = export_gold("healthcare-cdm", "jsonl")
c = export_gold("healthcare-cdm", "csv")
p = export_gold("healthcare-cdm", "pyspark")
a = export_gold("healthcare-cdm", "audit")
doc = answer_question("healthcare-cdm", "How did the Brain fix the issues?")
assert len(j.body) > 100 and len(c.body) > 100 and len(p.body) > 100 and len(a.body) > 100
assert "round" in doc["answer"].lower()

print("EXPORTS_OK | AI_DOCTOR_OK | SAAS_CHECK:")
saas = reset_and_run_demo("saas-support-ai", DemoRequest(dataset="saas", auto_heal=True))
sr2 = saas["result"]
print(f"SAAS_HEALED: status={sr2['status']} rounds={sr2['iterations_count']} score={sr2['final_score']}% balanced={sr2['reconciled']}")
assert sr2["reconciled"] is True and sr2["final_score"] == 100.0

# Reset Healthcare back to clean Batch 1 healed showcase state for first user view!
reset_and_run_demo("healthcare-cdm", DemoRequest(dataset="healthcare", auto_heal=True))

print("ALL MEDALLION_AI VERIFICATION CHECKS PASSED!")
