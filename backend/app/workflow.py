"""Role-gated state machine. Writes occur under the caller's SQLite transaction."""
import json
import secrets
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from . import certificates
from .domain import eligible, required_documents, working_days
from .storage import all_rows, one, query

EDITABLE = ("Draft", "Correction Required")
PRE_REVIEW = ("Draft", "Payment Pending")
TRANSITIONS = {
    "begin_payment": ("applicant", ("Draft",), "Payment Pending"),
    "start": ("talathi", ("Submitted",), "Under Verification"),
    "correct": ("talathi", ("Under Verification",), "Correction Required"),
    "resubmit": ("applicant", ("Correction Required",), "Submitted"),
    "verify": ("talathi", ("Under Verification",), "Verified"),
    "recommend_reject": ("talathi", ("Under Verification",), "Pending Approval"),
    "forward": ("talathi", ("Verified",), "Pending Approval"),
    "approve": ("tehsildar", ("Pending Approval",), "Approved"),
    "reject": ("tehsildar", ("Pending Approval",), "Rejected"),
    "issue": ("tehsildar", ("Approved", "Signature Pending"), "Issued")
}

def now():
    return datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds")

def reference(prefix):
    return prefix + "-" + secrets.token_hex(8).upper()

def record(db, ref, actor_id, action, state=None, note=None):
    query(db, "INSERT INTO audit(ref,actor,action,state,stamp,note) VALUES(?,?,?,?,?,?)",
          ref, actor_id, action, state, now(), note)

def owned(db, ref, actor):
    row = one(db, "SELECT * FROM applications WHERE ref=?", ref)
    if not row:
        raise HTTPException(404, "Application not found")
    role = actor["role"]
    visible = (row["owner"] == actor["id"] or
               (role == "talathi" and row["assigned"] == actor["id"]) or
               (role == "tehsildar" and row["state"] in ("Pending Approval", "Approved", "Signature Pending", "Issued", "Rejected")) or
               role == "admin")
    if not visible:
        raise HTTPException(404, "Application not found")
    row["details"] = json.loads(row["details"])
    return row

def complete(db, row):
    details = row["details"]
    kind = details["kind"]
    if not details["declaration"] or (kind == "domicile" and details["residence"] is None) or (kind == "income" and details["income"] is None):
        raise HTTPException(422, "Complete the certificate fields and declaration")
    kinds = {d["kind"] for d in all_rows(db, "SELECT kind FROM documents WHERE ref=?", row["ref"])}
    missing = set(required_documents(details)) - kinds
    if missing:
        raise HTTPException(422, {"code": "missing_documents", "items": sorted(missing)})

def assigned_officer(db):
    officer = one(db, """SELECT u.id FROM users u LEFT JOIN applications a
                       ON a.assigned=u.id AND a.state IN ('Submitted','Under Verification','Correction Required','Verified')
                       WHERE u.role='talathi' AND u.active=1 GROUP BY u.id
                       ORDER BY COUNT(a.ref),u.id LIMIT 1""")
    if not officer:
        raise HTTPException(409, "No talathi is available")
    return officer["id"]

def change_state(db, ref, actor, action, state, note=None):
    query(db, "UPDATE applications SET state=?,updated=?,comment=COALESCE(?,comment) WHERE ref=?",
          state, now(), note, ref)
    record(db, ref, actor["id"], action, state, note)

def transition(db, row, actor, action, note, checked):
    ref = row["ref"]
    role, starts, target = TRANSITIONS[action]
    if ((role == "applicant" and row["owner"] != actor["id"]) or
        (role != "applicant" and role != actor["role"])):
        raise HTTPException(403, "Action is unavailable for this role")
    if row["state"] not in starts:
        raise HTTPException(409, "Action is unavailable in this state")
    if action in ("begin_payment", "resubmit"):
        complete(db, row)
    if action in ("correct", "recommend_reject", "reject") and not note:
        raise HTTPException(422, "Enter a reason")
    if action in ("verify", "recommend_reject") and not checked:
        raise HTTPException(422, "Confirm review of documents and details")
    if action == "verify":
        complete(db, row)
        if not eligible(row["details"]):
            raise HTTPException(422, "Demonstration eligibility check failed")
        query(db, "UPDATE applications SET recommendation='eligible' WHERE ref=?", ref)
    if action == "recommend_reject":
        query(db, "UPDATE applications SET recommendation='ineligible' WHERE ref=?", ref)
    if action == "approve" and row["recommendation"] != "eligible":
        raise HTTPException(422, "Only verified eligible applications can be approved")
    if action == "issue":
        number, issued = reference("CSCERT"), now()
        try:
            pdf, signature = certificates.issue(number, ref, row["details"], issued)
        except (OSError, ValueError, subprocess.SubprocessError):
            change_state(db, ref, actor, "signature_failed", "Signature Pending", "Signature failed. Retry issuance.")
            return "Signature Pending"
        query(db, "INSERT INTO certificates VALUES(?,?,?,?,?)", number, ref, issued, pdf, signature)
        query(db, "UPDATE applications SET issued_days=? WHERE ref=?", working_days(row["submitted"], issued), ref)
    change_state(db, ref, actor, action, target, note)
    return target

