# MedallionAI — Self-Healing Recursive Data Reliability Studio

**MedallionAI** turns messy multi-source data into **verified, AI-ready Gold datasets** using a **Bronze → Silver → Gold** Medallion architecture powered by a **Recursive Self-Healing Brain**.

Instead of stopping on the first data error, the Brain diagnoses issues, applies a targeted fix, saves the rule to memory, **re-runs the pipeline automatically**, and keeps looping until every fixable check passes—while safely isolating unrecoverable source rows in **Quarantine** so nothing is ever lost or guessed.

> **100% Synthetic Demo Data:** All bundled hospital and SaaS datasets are completely fake. No real company or patient data is used anywhere.

## What It Demonstrates
- **Medallion Architecture (`Bronze → Silver → Gold`):** Immutable raw ingestion, standardized Common Data Model (CDM) Silver layer, and AI-ready Gold layer formatted for RAG, chatbots, and fine-tuning.
- **Recursive Self-Healing Brain:**
  1. **Round 1:** Detects unmapped messy columns (`pat_id`, `mrn`, `dob_str`, `bill_amt`) → runs fuzzy CDM schema auto-mapping.
  2. **Round 2:** Detects overlapping business keys across hospitals (`HOSP_A #101` vs `HOSP_B #101`) → upgrades primary keys to composite surrogate keys (`SOURCE:ID`).
  3. **Round 3:** Detects mixed dates (`14/05/1991`, `2026.12.03`), dirty currencies (`$1,250.50`, `INR 4,500`, `₹ 2,200`), and sloppy casing/emails → activates multi-format parsers and text hygiene rules.
  4. **Round 4:** Detects duplicate rows & watermark ties → runs real **SQL `ROW_NUMBER()` window-function deduplication** and Delta-style `MERGE` upsert.
  5. **Round 5:** Confirms **100% score** and exact reconciliation balance: `Bronze = Gold + Duplicates + Quarantined`.
- **Brain Memory + Incremental Watermarks:** When **Batch 2 (Delta)** arrives, the Brain remembers every rule it learned and passes on **Round 1** while updating changed rows without creating duplicates.
- **Real Uploads & Exports:** Upload any `.csv` or `.xlsx` file, inspect rows across all 4 layers, ask the plain-English **AI Data Doctor**, and export **Gold AI JSONL**, **Gold Clean CSV**, **Audit Proof JSON**, or dynamically generated **PySpark + Delta Lake `MERGE`** and **Reconciliation SQL** code.

## Quick Start (Windows PowerShell)

```powershell
cd C:\Users\Siddhant\.gemini\antigravity\scratch\medallion-ai
.\start.ps1
```

Then open **http://localhost:5173** (API docs at **http://127.0.0.1:8000/docs**).

### Manual Start
**Backend:**
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```powershell
cd frontend
npm run dev
```

## Tech Stack
- **Backend:** Python, FastAPI, SQLite (real CTEs, `ROW_NUMBER()` window functions, `ON CONFLICT` Delta-style `MERGE` upserts), OpenPyXL
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
