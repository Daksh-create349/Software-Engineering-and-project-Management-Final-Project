import csv
from io import StringIO
import json
import os
from pathlib import Path
import secrets
import subprocess
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field
from . import auth, certificates, domain, workflow as flow
from .auth import Actor
from .storage import all_rows, engine, lock, one, query, setup

@asynccontextmanager
async def lifespan(_):
    setup()
    if os.getenv("CERTISEVA_SEED", "1") == "1":
        auth.seed()
    yield

app = FastAPI(title="CertiSeva academic demonstration", lifespan=lifespan)
app.include_router(auth.router)

@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    else:
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"
    return response

@app.get("/api/policy")
def policy():
    return {"fee":domain.FEE,"minResidence":domain.MIN_RESIDENCE,"maxResidence":domain.MAX_RESIDENCE,
            "maxIncome":domain.MAX_INCOME,"maxUpload":domain.MAX_UPLOAD}

def applicant(user, details):
    if user["role"] not in ("citizen", "centre"):
        raise HTTPException(403, "Applicant or service centre account required")
    if user["role"] == "centre" and not details.consent:
        raise HTTPException(422, "Applicant consent is required")

@app.post("/api/applications", status_code=201)
def create(details: domain.Details, user: Actor):
    applicant(user, details)
    ref, key = flow.reference("CS"), secrets.token_urlsafe(18)
    with engine.begin() as db:
        query(db, "INSERT INTO applications(ref,owner,details,state,tracking,updated) VALUES(?,?,?,?,?,?)",
              ref, user["id"], details.model_dump_json(), "Draft", auth.digest(key), flow.now())
        flow.record(db, ref, user["id"], "create", "Draft")
    return {"ref": ref, "trackingCode": key}

@app.get("/api/applications")
def queue(user: Actor):
    with engine.connect() as db:
        sql = "SELECT ref,state,details,submitted,updated,comment,issued_days,assigned FROM applications"
        role = user["role"]
        if role == "talathi":
            rows = all_rows(db, sql + " WHERE assigned=? ORDER BY updated DESC", user["id"])
        elif role == "tehsildar":
            rows = all_rows(db, sql + " WHERE state IN ('Pending Approval','Approved','Signature Pending','Issued','Rejected') ORDER BY updated DESC")
        elif role == "admin":
            rows = all_rows(db, sql + " ORDER BY updated DESC")
        else:
            rows = all_rows(db, sql + " WHERE owner=? ORDER BY updated DESC", user["id"])
    for row in rows:
        details = json.loads(row.pop("details"))
        row.update(kind=details["kind"], name=details["name"])
        row["age"] = flow.working_days(row["submitted"], flow.now()) if row["submitted"] else None
    return rows

@app.get("/api/applications/{ref}")
def detail(ref: str, user: Actor):
    with engine.connect() as db:
        row = flow.owned(db, ref, user)
        row.pop("tracking")
        row["documents"] = all_rows(db, "SELECT kind,extension FROM documents WHERE ref=?", ref)
        row["required"] = domain.required_documents(row["details"])
        row["timeline"] = all_rows(db, "SELECT action,state,stamp,note FROM audit WHERE ref=? AND state IS NOT NULL ORDER BY id", ref)
        row["certificate"] = one(db, "SELECT number,issued FROM certificates WHERE ref=?", ref)
        row["receipt"] = one(db, "SELECT id,amount,created FROM payments WHERE ref=? AND outcome='success'", ref)
    return row

@app.put("/api/applications/{ref}")
def save(ref: str, details: domain.Details, user: Actor):
    applicant(user, details)
    with engine.begin() as db:
        lock(db)
        row = flow.owned(db, ref, user)
        if row["owner"] != user["id"] or row["state"] not in flow.EDITABLE:
            raise HTTPException(409, "Application is not editable")
        if details.kind != row["details"]["kind"]:
            raise HTTPException(422, "Certificate type is fixed after draft creation")
        query(db, "UPDATE applications SET details=?,updated=? WHERE ref=?",
              details.model_dump_json(), flow.now(), ref)
        flow.record(db, ref, user["id"], "save")
    return {"ok": True}

@app.put("/api/applications/{ref}/documents/{kind}")
def upload(ref: str, kind: str, user: Actor, file: UploadFile = File(...)):
    data = file.file.read(domain.MAX_UPLOAD + 1)
    if len(data) > domain.MAX_UPLOAD:
        raise HTTPException(413, "Document exceeds upload limit")
    detected = domain.upload_format(data)
    if not detected or file.content_type != detected[0]:
        raise HTTPException(415, "Upload a PDF, PNG or JPEG with matching file contents")
    with engine.begin() as db:
        lock(db)
        row = flow.owned(db, ref, user)
        if row["owner"] != user["id"] or row["state"] not in flow.EDITABLE:
            raise HTTPException(403, "Documents cannot be edited")
        if kind not in domain.required_documents(row["details"]):
            raise HTTPException(422, "Document category does not apply")
        query(db, """INSERT INTO documents VALUES(?,?,?,?,?) ON CONFLICT(ref,kind) DO UPDATE
                   SET content=excluded.content, media=excluded.media, extension=excluded.extension""",
              ref, kind, *detected, data)
        flow.record(db, ref, user["id"], "upload")
    return {"ok": True}

@app.get("/api/applications/{ref}/documents/{kind}")
def download_document(ref: str, kind: str, user: Actor):
    with engine.connect() as db:
        flow.owned(db, ref, user)
        doc = one(db, "SELECT * FROM documents WHERE ref=? AND kind=?", ref, kind)
    if not doc:
        raise HTTPException(404, "Document not found")
    return attachment(doc["content"], doc["media"], doc["kind"] + "." + doc["extension"])

def attachment(content, media, filename):
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})

class Action(BaseModel):
    action: Literal["begin_payment","start","correct","resubmit","verify","recommend_reject","forward","approve","reject","issue"]
    note: str = Field("", max_length=800)
    checked: bool = False

@app.post("/api/applications/{ref}/actions")
def actions(ref: str, data: Action, user: Actor):
    with engine.begin() as db:
        lock(db)
        row = flow.owned(db, ref, user)
        state = flow.transition(db, row, user, data.action, data.note.strip(), data.checked)
    return {"state": state}

class Payment(BaseModel):
    outcome: Literal["success", "failed", "pending"]
    key: str = Field(min_length=12, max_length=100)

@app.post("/api/applications/{ref}/payments")
def payment(ref: str, data: Payment, user: Actor):
    with engine.begin() as db:
        lock(db)
        row = flow.owned(db, ref, user)
        if row["owner"] != user["id"]:
            raise HTTPException(403, "Only the submitting account may pay")
        previous = one(db, "SELECT id,outcome,amount,created FROM payments WHERE ref=? AND idempotency=?", ref, data.key)
        if previous:
            if previous["outcome"] != data.outcome:
                raise HTTPException(409, "Payment attempt already has a different outcome")
            return previous
        if row["state"] != "Payment Pending":
            raise HTTPException(409, "Application is not awaiting payment")
        if data.outcome == "success":
            flow.complete(db, row)
            query(db, "UPDATE applications SET assigned=?,submitted=? WHERE ref=?",
                  flow.assigned_officer(db), flow.now(), ref)
        txn, created = flow.reference("CSPAY"), flow.now()
        query(db, "INSERT INTO payments VALUES(?,?,?,?,?,?)", txn, ref, data.key, data.outcome, domain.FEE, created)
        if data.outcome == "success":
            flow.change_state(db, ref, user, "paid_and_assigned", "Submitted")
        else:
            flow.record(db, ref, user["id"], "payment_" + data.outcome, "Payment Pending")
        return {"id":txn, "outcome":data.outcome, "amount":domain.FEE, "created":created}

@app.get("/api/applications/{ref}/receipt")
def receipt(ref: str, user: Actor):
    row = detail(ref, user)
    value = row["receipt"]
    if not value:
        raise HTTPException(404, "Receipt not found")
    return attachment(f"CertiSeva academic payment acknowledgement\nReference: {ref}\nTransaction: {value['id']}\nSubmitted: {row['submitted']}\nDemonstration fee: INR {value['amount']}\nActual money collected: INR 0\n",
                      "text/plain", ref + "-receipt.txt")

@app.get("/api/applications/{ref}/certificate")
def download_certificate(ref: str, user: Actor):
    with engine.connect() as db:
        row = flow.owned(db, ref, user)
        cert = one(db, "SELECT * FROM certificates WHERE ref=?", ref)
    if not cert or row["state"] != "Issued":
        raise HTTPException(404, "Certificate not found")
    return attachment(cert["pdf"], "application/pdf", cert["number"] + ".pdf")

class Tracking(BaseModel):
    ref: str = Field(max_length=40)
    code: str = Field(max_length=100)

@app.post("/api/track")
def track(data: Tracking):
    with engine.connect() as db:
        ref = data.ref.strip().upper()
        row = one(db, "SELECT state,submitted,updated,details FROM applications WHERE ref=? AND tracking=?",
                  ref, auth.digest(data.code.strip()))
        if not row or not row["submitted"]:
            raise HTTPException(404, "Application or tracking code invalid")
        timeline = all_rows(db, "SELECT state,stamp FROM audit WHERE ref=? AND stamp>=? AND state IS NOT NULL ORDER BY id",
                            ref, row["submitted"])
    return {"state": row["state"], "kind": json.loads(row["details"])["kind"],
            "submitted": row["submitted"], "updated": row["updated"], "timeline": timeline}

@app.post("/api/verify/{number}")
def verify(number: str, file: UploadFile | None = File(None)):
    if not number.upper().startswith("CSCERT-") or len(number) != 23:
        raise HTTPException(422, "Invalid certificate number format")
    with engine.connect() as db:
        row = one(db, "SELECT c.*,a.details FROM certificates c JOIN applications a ON c.ref=a.ref WHERE number=?", number.upper())
    if not row:
        raise HTTPException(404, "Certificate not found")
    pdf = file.file.read(domain.MAX_UPLOAD + 1) if file else row["pdf"]
    if len(pdf) > domain.MAX_UPLOAD:
        raise HTTPException(413, "Document exceeds upload limit")
    try:
        valid = certificates.verify(pdf, row["signature"])
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise HTTPException(503, "Signature verification is temporarily unavailable") from error
    return {"valid": valid, "issued": row["issued"], "kind": json.loads(row["details"])["kind"],
            "scope": "uploaded_pdf" if file else "stored_pdf"}

def admin_only(user):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator role required")

@app.get("/api/admin")
def admin(user: Actor):
    admin_only(user)
    with engine.connect() as db:
        statuses = all_rows(db, "SELECT state,COUNT(*) AS total FROM applications GROUP BY state")
        users = all_rows(db, "SELECT id,email,role,active FROM users ORDER BY id")
        audit = all_rows(db, "SELECT id,ref,actor,action,state,stamp FROM audit ORDER BY id DESC LIMIT 100")
    return {"statuses": statuses, "users": users, "audit": audit,
            "overdue": [row["ref"] for row in queue(user) if row["state"] != "Rejected" and
                        (row["issued_days"] if row["issued_days"] is not None else row["age"] or 0) > 7]}

class Staff(auth.Login):
    role: Literal["centre","talathi","tehsildar","admin"]

@app.post("/api/admin/users", status_code=201)
def add_staff(data: Staff, user: Actor):
    admin_only(user)
    with engine.begin() as db:
        lock(db)
        if one(db, "SELECT id FROM users WHERE email=?", data.email.lower()):
            raise HTTPException(409, "Account already exists")
        code = auth.add_user(db, data.email, data.password, data.role)
        flow.record(db, None, user["id"], "staff_created")
    return {"recovery": code}

class StaffUpdate(BaseModel):
    active: bool

@app.patch("/api/admin/users/{user_id}")
def update_user(user_id: int, data: StaffUpdate, user: Actor):
    admin_only(user)
    if user_id == user["id"]:
        raise HTTPException(409, "You cannot deactivate your own account")
    with engine.begin() as db:
        lock(db)
        if not one(db, "SELECT id FROM users WHERE id=?", user_id):
            raise HTTPException(404, "Account not found")
        if not data.active and one(db, """SELECT ref FROM applications WHERE assigned=?
                         AND state IN ('Submitted','Under Verification','Correction Required','Verified')""", user_id):
            raise HTTPException(409, "Officer still has active assignments")
        query(db, "UPDATE users SET active=? WHERE id=?", int(data.active), user_id)
        query(db, "DELETE FROM sessions WHERE user_id=?", user_id)
        flow.record(db, None, user["id"], "staff_status_updated")
    return {"ok": True}

@app.get("/api/admin/report")
def report(user: Actor):
    admin_only(user)
    output = StringIO()
    keys = ["ref", "kind", "state", "submitted", "updated", "age", "issued_days", "assigned"]
    writer = csv.DictWriter(output, keys, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(queue(user))
    return attachment(output.getvalue(), "text/csv", "certiseva-operations.csv")

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND / "index.html")

