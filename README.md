# MedallionAI

**Self-Healing Recursive Data Reliability Studio (`Bronze → Silver → Gold`) for AI-Ready Datasets**

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![Tailwind](https://img.shields.io/badge/Tailwind-CSS-06B6D4?logo=tailwindcss&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-CTEs%20%7C%20Window%20Functions%20%7C%20MERGE-4F46E5)
![Data](https://img.shields.io/badge/Data-100%25%20Synthetic%20Demo-059669)

> Most AI failures aren't model failures—they're **data pipeline failures**: colliding IDs across source systems, mixed date formats, stripped currencies, silent duplicates, and un-reconciled loads.
>
> **MedallionAI** turns messy multi-source CSV/Excel files into **verified, balanced, AI-ready Gold datasets** using a **Recursive Self-Healing Brain** that detects issues, applies targeted fixes, saves what it learned to memory, and **keeps looping automatically until every fixable check passes**.

---

## Dashboard Overview

![MedallionAI Overview — Bronze to Silver to Gold Flow and Reconciliation Proof](docs/screenshots/overview.png)

## Recursive Self-Healing Brain (`0% → 16.7% → 33.3% → 83.3% → 100%`)

Instead of failing once and waiting for an engineer to debug logs, the Brain inspects all 6 reliability gates, applies a targeted repair rule, persists it to **Brain Memory**, and **re-runs recursively** until the pipeline converges to **100%**—while safely isolating unrecoverable rows in **Quarantine** so nothing is ever lost or guessed.

![MedallionAI Recursive Brain — 5-Round Self-Healing Loop and Convergence Chart](docs/screenshots/brain.png)

## How It Works

```mermaid
flowchart LR
    A["Messy Sources<br/>(Hospital A, B, C / CSV / XLSX)"] --> B["BRONZE<br/>Raw Immutable Layer<br/>+ Hash & Watermark"]
    B --> C["SILVER<br/>CDM Schema Mapping<br/>+ Composite Keys + Dedup"]
    C --> D{"6 Reliability Gates<br/>Pass?"}
    D -- "No (Auto-fixable)" --> E["BRAIN<br/>Diagnose Issue<br/>Save Rule to Memory"]
    E -->|"Recursive Re-run"| C
    D -- "Unrecoverable<br/>(Blank ID / Corrupt Row)" --> Q["QUARANTINE<br/>Isolated w/ Fix Hint"]
    D -- "Yes (100% Balanced)" --> G["GOLD<br/>AI-Ready JSONL / CSV<br/>+ PySpark Delta MERGE"]
```

---

## Multi-Hospital Key Collision Protection & Real Currency Hygiene

In real multi-hospital data, `Hospital A #101`, `Hospital B #101`, and `Hospital C #101` are **three different patients**. MedallionAI automatically detects colliding business keys across systems, upgrades them to composite surrogate keys (`HOSP_A:101`, `HOSP_B:101`, `HOSP_C:101`), preserves original currencies (**`USD $`**, **`INR ₹`**, **`EUR €`**, **`GBP £`**), resolves ambiguous `DD/MM` vs `MM/DD` dates per source + ISO watermark, and keeps clinical acronyms like **`ENT`** uppercase.

![MedallionAI Data Layers — Silver Layer with Safe Collision Badges and USD/INR Currencies](docs/screenshots/layers.png)

## AI Data Doctor & Production Code Export

Ask plain-English questions backed by live SQL metrics, export **Gold AI JSONL** (for RAG / fine-tuning), **Gold Clean CSV**, **Audit Proof JSON**, or copy dynamically generated **PySpark + Delta Lake `MERGE`** and **Reconciliation SQL** code.

![MedallionAI AI Doctor and Auto-Generated PySpark Delta MERGE Code](docs/screenshots/assistant.png)

---

## Verified End-to-End Test Results

Tested on **3 messy synthetic hospital sources** (`HOSP_A`, `HOSP_B`, and `sample_hospital_c_messy.csv`) plus a **SaaS Support AI** demo:

| Check | Result |
|---|---|
| **Healthcare Reconciliation Proof** | **`44` Bronze = `31` Gold + `8` Duplicates + `5` Quarantined** (`Balanced: True`) |
| **Overlapping Business Keys Protected** | **`12 / 12`** (`101` ×3, `102` ×3, `103` ×2, `104` ×2, `201` ×2) |
| **Single-Pass vs Recursive Brain** | Single-Pass stopped at **`0.0%`** → Recursive Brain healed to **`100.0%`** |
| **Currency Preservation (`USD` / `INR`)** | **`31 / 31`** exact match (including watermark sibling inheritance) |
| **Date Standardization (`DD/MM` vs `MM/DD`)** | **`31 / 31`** valid ISO `YYYY-MM-DD` (watermark tie-breaking enabled) |
| **Invalid Emails Flagged Safely** | `HOSP_A:106` & `HOSP_C:304` flagged `[INVALID]` (never silently passed) |
| **Idempotent Safe Re-run** | **`+0` inserts, `~0` updates, `0` new duplicates** |
| **Incremental Batch 2 (Brain Memory)** | Passed in **1 round** using saved rules |
| **SaaS Support AI Demo** | **`10` Bronze = `7` Gold + `2` Duplicates + `1` Quarantined** (`100.0%`) |

> **100% Synthetic Data:** All hospital, patient, and SaaS records are completely fake. No real company or patient data is used anywhere.

---

## Quick Start (Windows PowerShell)

```powershell
git clone https://github.com/Siddhant-khobragade/medallion-ai.git
cd medallion-ai
.\start.ps1
```

Then open **http://127.0.0.1:5173** *(API docs at **http://127.0.0.1:8000/docs**)*.

### Try It With the Included Messy Hospital CSV
1. Open **Recursive Brain** → click **Compare Single Pass** (`0%`) vs **Reset & Run Full Loop** (`100%`).
2. Click **Upload CSV/XLSX** → upload **`sample_hospital_c_messy.csv`** with source name **`HOSP_C`**.
3. Open **Data Layers → Silver** → search **`:101`** to inspect `HOSP_A:101`, `HOSP_B:101`, and `HOSP_C:101` safely separated with `safe` badges and `USD`/`INR` currencies.
4. Click **Safe Re-run** on Overview → verify **`+0 / ~0`** in **Audit & Watermarks**.
5. Open **AI Doctor & Export** → download **Gold AI JSONL**, **Gold Clean CSV**, or copy the **PySpark Delta `MERGE`** script.

### Manual Start (Mac / Linux / Windows)
**Backend:**
```bash
cd backend
python -m venv .venv
# Activate venv, then:
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## Why I Built This

As a data engineer working on healthcare **Medallion pipelines (`Bronze → Silver → Gold`)**, **Common Data Models (CDM)**, **watermark tracking**, **Delta Lake `MERGE`**, and **cross-layer reconciliation**, I noticed that AI teams spend huge amounts of time fighting dirty, duplicate, un-reconciled data—usually manually.

**MedallionAI** turns those core data-reliability patterns into a visual, autonomous, self-healing studio that anyone can run and inspect.

## Tech Stack
* **Backend:** Python, FastAPI, SQLite (real SQL CTEs, `ROW_NUMBER()` window functions, `ON CONFLICT` Delta-style `MERGE` upserts), OpenPyXL
* **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
* **Code Generation:** Dynamic PySpark + Delta Lake `MERGE` & SQL Reconciliation Proof

## Roadmap
* Native connectors for **PostgreSQL**, **Snowflake**, **S3/ADLS**, and **Databricks**
* Optional live LLM plug-in (`Gemini` / `OpenAI`) for exotic schema mappings & root-cause reasoning while keeping SQL verification deterministic
* Scale-out execution engine (**DuckDB** / **PySpark**) for 1M+ row datasets
* Scheduled runs, Slack/email quarantine alerts, and multi-tenant workspaces

---

Built by **Siddhant Khobragade** · [GitHub](https://github.com/Siddhant-khobragade)
