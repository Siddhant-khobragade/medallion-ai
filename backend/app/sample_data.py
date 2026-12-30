"""Deterministic synthetic datasets (100% fake data — zero real company/hospital data)."""

from __future__ import annotations

from typing import Any


def get_healthcare_batch_1() -> list[dict[str, Any]]:
    """Two fake hospital sources with messy schemas, overlapping MRNs, dirty dates, duplicates, and corrupt rows."""
    hosp_a = [
        {"pat_id": "101", "pat_name": "  aarav sharma ", "clinic_email": "AARAV.SHARMA@demohealth.org  ", "dob_str": "14/05/1991", "bill_amt": "$1,250.50", "dept": "cardiology", "visit_status": "completed", "clinical_note": "Routine ECG   follow-up.  Stable vitals.", "mod_ts": "2026-12-01T09:10:00Z"},
        {"pat_id": "102", "pat_name": "priya  nair", "clinic_email": "priya.nair@demohealth.org", "dob_str": "1988.08.22", "bill_amt": "INR 4,500", "dept": "neurology", "visit_status": "Completed", "clinical_note": "Migraine consultation, prescribed preventive plan.", "mod_ts": "2026-12-01T10:15:00Z"},
        {"pat_id": "103", "pat_name": "ROHAN VERMA", "clinic_email": "rohan.verma@demohealth.org", "dob_str": "03-11-1995", "bill_amt": "820.00", "dept": "orthopedics", "visit_status": "pending", "clinical_note": "Knee MRI scheduled for next Tuesday.", "mod_ts": "2026-12-02T08:30:00Z"},
        # Exact duplicate of 101 (older timestamp)
        {"pat_id": "101", "pat_name": "aarav sharma", "clinic_email": "aarav.sharma@demohealth.org", "dob_str": "14/05/1991", "bill_amt": "$1,250.50", "dept": "cardiology", "visit_status": "pending", "clinical_note": "Routine ECG follow-up.", "mod_ts": "2026-11-30T07:00:00Z"},
        # Watermark tie duplicate for 102 (same timestamp, richer note!)
        {"pat_id": "102", "pat_name": "Priya Nair", "clinic_email": "priya.nair@demohealth.org", "dob_str": "1988-08-22", "bill_amt": "4500", "dept": "neurology", "visit_status": "completed", "clinical_note": "Migraine consultation, prescribed preventive plan. Follow-up in 30 days.", "mod_ts": "2026-12-01T10:15:00Z"},
        {"pat_id": "104", "pat_name": "meera kulkarni", "clinic_email": "meera.k@demohealth.org", "dob_str": "2026-12-03", "bill_amt": "$2,100.00", "dept": "oncology", "visit_status": "completed", "clinical_note": "Annual screening lab work normal.", "mod_ts": "2026-12-03T11:45:00Z"},
        {"pat_id": "105", "pat_name": "kabir deshmukh", "clinic_email": "kabir.d@demohealth.org", "dob_str": "12/20/1990", "bill_amt": "Rs. 950", "dept": "pediatrics", "visit_status": "completed", "clinical_note": "Follow-up vaccination visit completed.", "mod_ts": "2026-12-03T14:20:00Z"},
        {"pat_id": "106", "pat_name": "ananya patil", "clinic_email": "bad-email-format", "dob_str": "1994-04-17", "bill_amt": "$490.25", "dept": "dermatology", "visit_status": "open", "clinical_note": "Allergy patch test pending review.", "mod_ts": "2026-12-04T09:00:00Z"},
        # Unrecoverable missing primary key → safely quarantined
        {"pat_id": "", "pat_name": "ghost record", "clinic_email": "ghost@demohealth.org", "dob_str": "1990-01-01", "bill_amt": "300", "dept": "general", "visit_status": "open", "clinical_note": "Export truncated MRN field at source.", "mod_ts": "2026-12-04T10:00:00Z"},
        {"pat_id": "107", "pat_name": "vikram joshi", "clinic_email": "vikram.joshi@demohealth.org", "dob_str": "07/09/1982", "bill_amt": "$3,480.75", "dept": "cardiology", "visit_status": "completed", "clinical_note": "Stress test completed, normal ejection fraction.", "mod_ts": "2026-12-04T16:10:00Z"},
        {"pat_id": "108", "pat_name": "sneha iyer", "clinic_email": "sneha.iyer@demohealth.org", "dob_str": "1997-02-28", "bill_amt": "640.50", "dept": "ent", "visit_status": "completed", "clinical_note": "Sinus consultation, saline therapy advised.", "mod_ts": "2026-12-05T08:40:00Z"},
        # Exact rerun duplicate of 107
        {"pat_id": "107", "pat_name": "vikram joshi", "clinic_email": "vikram.joshi@demohealth.org", "dob_str": "07/09/1982", "bill_amt": "$3,480.75", "dept": "cardiology", "visit_status": "completed", "clinical_note": "Stress test completed.", "mod_ts": "2026-12-04T16:10:00Z"},
        {"pat_id": "109", "pat_name": "devika rao", "clinic_email": "devika.rao@demohealth.org", "dob_str": "1985/12/09", "bill_amt": "$1,120.00", "dept": "endocrine", "visit_status": "completed", "clinical_note": "HbA1c improved to 6.1 percent.", "mod_ts": "2026-12-05T13:00:00Z"},
        {"pat_id": "110", "pat_name": "arjun mehta", "clinic_email": "arjun.mehta@demohealth.org", "dob_str": "21-06-1993", "bill_amt": "₹ 2,200", "dept": "orthopedics", "visit_status": "pending", "clinical_note": "Physical therapy session 2 of 6.", "mod_ts": "2026-12-05T15:30:00Z"},
    ]

    # Notice overlapping MRNs: 101, 102, 103, 104 EXIST IN BOTH HOSPITALS for DIFFERENT PEOPLE!
    hosp_b = [
        {"mrn": "101", "pt_name": "  neha  kale", "patient_email": "neha.kale@metrocare.test", "visit_dt": "2026-12-02", "billing_amount": "$980.00", "specialty": "cardiology", "claim_status": "completed", "remarks": "Different patient sharing ID 101 with Hospital A!", "last_updated": "2026-12-02T12:00:00Z"},
        {"mrn": "102", "pt_name": "SIDDHARTH B.", "patient_email": "sid.b@metrocare.test", "visit_dt": "03/12/2026", "billing_amount": "$1,410.20", "specialty": "neurology", "claim_status": "completed", "remarks": "Different patient sharing ID 102 with Hospital A!", "last_updated": "2026-12-03T09:20:00Z"},
        {"mrn": "103", "pt_name": "tanvi gupta", "patient_email": "tanvi.gupta@metrocare.test", "visit_dt": "2026.12.03", "billing_amount": "750", "specialty": "radiology", "claim_status": "open", "remarks": "Chest X-ray ordered, awaiting radiologist sign-off.", "last_updated": "2026-12-03T15:45:00Z"},
        {"mrn": "104", "pt_name": "omar farooq", "patient_email": "omar.f@metrocare.test", "visit_dt": "12/04/2026", "billing_amount": "$2,890.00", "specialty": "surgery", "claim_status": "completed", "remarks": "Outpatient procedure completed without complications.", "last_updated": "2026-12-04T11:00:00Z"},
        {"mrn": "201", "pt_name": "ritika sen", "patient_email": "ritika.sen@metrocare.test", "visit_dt": "2026-12-05", "billing_amount": "$540.00", "specialty": "general", "claim_status": "completed", "remarks": "Annual wellness physical checkup.", "last_updated": "2026-12-05T09:30:00Z"},
        {"mrn": "202", "pt_name": "kunal bhatia", "patient_email": "kunal.b@metrocare.test", "visit_dt": "05-12-2026", "billing_amount": "$1,760.40", "specialty": "pulmonology", "claim_status": "pending", "remarks": "Spirometry test results awaiting physician note.", "last_updated": "2026-12-05T12:15:00Z"},
        # Corrupt duplicate inside Hospital B
        {"mrn": "201", "pt_name": "ritika sen", "patient_email": "RITIKA.SEN@metrocare.test", "visit_dt": "2026-12-05", "billing_amount": "540.00", "specialty": "general", "claim_status": "open", "remarks": "Older export before completion.", "last_updated": "2026-12-05T08:00:00Z"},
        # Corrupt row: completely broken amount & missing email & invalid date
        {"mrn": "203", "pt_name": "invalid billing row", "patient_email": "not-an-email", "visit_dt": "99/99/2026", "billing_amount": "N/A", "specialty": "general", "claim_status": "error", "remarks": "Corrupted source line exported from legacy billing CSV.", "last_updated": "2026-12-05T14:00:00Z"},
        # Missing MRN → safely quarantined
        {"mrn": "   ", "pt_name": "missing id patient", "patient_email": "unknown@metrocare.test", "visit_dt": "2026-12-05", "billing_amount": "210", "specialty": "general", "claim_status": "open", "remarks": "Blank MRN in Hospital B SFTP drop.", "last_updated": "2026-12-05T16:00:00Z"},
        {"mrn": "204", "pt_name": "isha malhotra", "patient_email": "isha.m@metrocare.test", "visit_dt": "2026-12-06", "billing_amount": "$1,320.00", "specialty": "cardiology", "claim_status": "completed", "remarks": "Lipid panel reviewed, dietary coaching provided.", "last_updated": "2026-12-06T09:05:00Z"},
    ]

    return [
        {"source_system": "HOSP_A", "source_file": "hospital_a_patients_b1.csv", "rows": hosp_a},
        {"source_system": "HOSP_B", "source_file": "hospital_b_claims_b1.csv", "rows": hosp_b},
    ]


def get_healthcare_batch_2() -> list[dict[str, Any]]:
    """Incremental delta batch arriving after Batch 1 — demonstrates watermarks & MERGE updates!"""
    hosp_a_inc = [
        # Update to existing HOSP_A:103 (newer watermark! should MERGE/UPDATE, not duplicate)
        {"pat_id": "103", "pat_name": "ROHAN VERMA", "clinic_email": "rohan.verma@demohealth.org", "dob_str": "03-11-1995", "bill_amt": "$1,120.00", "dept": "orthopedics", "visit_status": "completed", "clinical_note": "Knee MRI completed and reviewed. Mild sprain only.", "mod_ts": "2026-12-08T10:00:00Z"},
        # Brand new patients
        {"pat_id": "111", "pat_name": "zoya khan", "clinic_email": "zoya.khan@demohealth.org", "dob_str": "18/07/1996", "bill_amt": "$690.00", "dept": "general", "visit_status": "completed", "clinical_note": "New intake completed via patient portal.", "mod_ts": "2026-12-08T11:30:00Z"},
        {"pat_id": "112", "pat_name": "harshvardhan r.", "clinic_email": "harsh.r@demohealth.org", "dob_str": "1989.11.04", "bill_amt": "$2,450.50", "dept": "cardiology", "visit_status": "completed", "clinical_note": "Echocardiogram follow-up scheduled in 6 months.", "mod_ts": "2026-12-09T09:15:00Z"},
        # Stale row older than watermark (should NOT overwrite newer 101!)
        {"pat_id": "101", "pat_name": "aarav sharma", "clinic_email": "aarav.sharma@demohealth.org", "dob_str": "14/05/1991", "bill_amt": "$999.00", "dept": "cardiology", "visit_status": "pending", "clinical_note": "Late-arriving stale record from retry queue.", "mod_ts": "2026-11-28T05:00:00Z"},
    ]
    hosp_b_inc = [
        # Update to existing HOSP_B:103
        {"mrn": "103", "pt_name": "tanvi gupta", "patient_email": "tanvi.gupta@metrocare.test", "visit_dt": "2026-12-08", "billing_amount": "$890.00", "specialty": "radiology", "claim_status": "completed", "remarks": "Chest X-ray signed off — lungs clear.", "last_updated": "2026-12-08T14:00:00Z"},
        # Brand new record
        {"mrn": "205", "pt_name": "manav kapoor", "patient_email": "manav.k@metrocare.test", "visit_dt": "09/12/2026", "billing_amount": "$1,540.00", "specialty": "neurology", "claim_status": "completed", "remarks": "EEG follow-up normal.", "last_updated": "2026-12-09T12:45:00Z"},
    ]
    return [
        {"source_system": "HOSP_A", "source_file": "hospital_a_patients_b2_delta.csv", "rows": hosp_a_inc},
        {"source_system": "HOSP_B", "source_file": "hospital_b_claims_b2_delta.csv", "rows": hosp_b_inc},
    ]


def get_saas_batch_1() -> list[dict[str, Any]]:
    """Messy SaaS CRM + Helpdesk ticket export with overlapping IDs, duplicates, and dirty fields."""
    crm = [
        {"cust_id": "501", "customer_name": "  acme robotics ", "cust_email": "OPS@ACMEROBOTICS.AI ", "created_date": "12/01/2026", "refund_amt": "$499.00", "team": "billing", "ticket_status": "open", "details": "Requested invoice breakdown for enterprise AI credits.", "update_ts": "2026-12-01T10:00:00Z"},
        {"cust_id": "502", "customer_name": "novaflow labs", "cust_email": "support@novaflow.io", "created_date": "2026.12.02", "refund_amt": "$1,200.00", "team": "api", "ticket_status": "completed", "details": "Rate limit bumped to 500 req/min after load test.", "update_ts": "2026-12-02T11:20:00Z"},
        {"cust_id": "501", "customer_name": "Acme Robotics", "cust_email": "ops@acmerobotics.ai", "created_date": "2026-12-01", "refund_amt": "499", "team": "billing", "ticket_status": "completed", "details": "Invoice breakdown sent and acknowledged by finance team.", "update_ts": "2026-12-03T09:00:00Z"},
        {"cust_id": "503", "customer_name": "vertex pulse", "cust_email": "hello@vertexpulse.com", "created_date": "04-12-2026", "refund_amt": "$250.50", "team": "onboarding", "ticket_status": "completed", "details": "Connected Postgres warehouse to RAG indexer.", "update_ts": "2026-12-04T15:10:00Z"},
        {"cust_id": "", "customer_name": "anonymous webhook", "cust_email": "broken", "created_date": "2026-12-04", "refund_amt": "100", "team": "api", "ticket_status": "error", "details": "Missing customer ID in webhook payload.", "update_ts": "2026-12-04T16:00:00Z"},
        {"cust_id": "504", "customer_name": "orbit cloud", "cust_email": "ai@orbitcloud.dev", "created_date": "2026-12-05", "refund_amt": "$2,400.00", "team": "enterprise", "ticket_status": "pending", "details": "Security review waiting on SOC2 reconciliation report.", "update_ts": "2026-12-05T13:30:00Z"},
    ]
    helpdesk = [
        {"ticket_id": "501", "subject": "Vector sync stalled", "email_id": "infra@kestrel.ai", "opened_at": "02/12/2026", "cost": "$320.00", "queue": "rag-ops", "state": "open", "message": "Different customer reusing ID 501 across Zendesk!", "changed_at": "2026-12-02T14:40:00Z"},
        {"ticket_id": "502", "subject": "Duplicate embeddings detected", "email_id": "ml@helio.co", "opened_at": "2026-12-03", "cost": "$880.00", "queue": "rag-ops", "state": "completed", "message": "Resolved by enabling composite surrogate keys.", "changed_at": "2026-12-03T16:00:00Z"},
        {"ticket_id": "601", "subject": "LLM timeout on large JSON", "email_id": "dev@beaconai.io", "opened_at": "2026-12-05", "cost": "$150.00", "queue": "api", "state": "pending", "message": "Chunking payload into 2k-token windows.", "changed_at": "2026-12-05T10:25:00Z"},
        {"ticket_id": "601", "subject": "LLM timeout on large JSON", "email_id": "dev@beaconai.io", "opened_at": "2026-12-05", "cost": "150", "queue": "api", "state": "open", "message": "Initial escalation before chunking fix.", "changed_at": "2026-12-05T09:10:00Z"},
    ]
    return [
        {"source_system": "CRM_EXPORT", "source_file": "crm_accounts_b1.csv", "rows": crm},
        {"source_system": "HELPDESK", "source_file": "helpdesk_tickets_b1.csv", "rows": helpdesk},
    ]


def get_saas_batch_2() -> list[dict[str, Any]]:
    return [
        {
            "source_system": "HELPDESK",
            "source_file": "helpdesk_tickets_b2_delta.csv",
            "rows": [
                {"ticket_id": "501", "subject": "Vector sync stalled", "email_id": "infra@kestrel.ai", "opened_at": "2026-12-08", "cost": "$320.00", "queue": "rag-ops", "state": "completed", "message": "Watermark replay restored 100% sync.", "changed_at": "2026-12-08T11:00:00Z"},
                {"ticket_id": "602", "subject": "Audit export requested", "email_id": "ciso@atlasai.com", "opened_at": "2026-12-09", "cost": "$640.00", "queue": "compliance", "state": "completed", "message": "Delivered signed Bronze-Silver-Gold reconciliation ledger.", "changed_at": "2026-12-09T09:30:00Z"},
            ],
        }
    ]
