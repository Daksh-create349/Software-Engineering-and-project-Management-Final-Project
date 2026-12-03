
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import mkdtemp
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from statistics import median, quantiles
import json
import pytest

TEMP = Path(mkdtemp(prefix="certiseva-tests-"))
os.environ["CERTISEVA_DATA"] = str(TEMP)
os.environ["CERTISEVA_SEED"] = "1"
from fastapi.testclient import TestClient
from app.auth import DEMO_PASSWORD
from app.domain import Details, eligible, required_documents, working_days
from app.main import app
from app import certificates, storage
from pydantic import ValidationError

DEMO_PDF = b"%PDF-1.4\nsynthetic QA fixture\n%%EOF\n"
BASE = {"kind":"domicile","name":"QA Applicant","address":"Sample Address","village":"Test Ward",
        "residence":5,"income":None,"declaration":True}

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    storage.engine.dispose()
    shutil.rmtree(TEMP)

def login(c, role):
    response = c.post("/api/login", json={"email": role+"@certiseva.example", "password": DEMO_PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer "+response.json()["token"]}

def create(c, auth, **data):
    response = c.post("/api/applications", headers=auth, json=BASE|data)
    assert response.status_code == 201, response.text
    return response.json()

def upload(c, auth, ref, kind, bytes_=DEMO_PDF, media="application/pdf"):
    return c.put(f"/api/applications/{ref}/documents/{kind}", headers=auth, files={"file":("test.pdf",bytes_,media)})

def action(c, auth, ref, name, checked=False, note=""):
    return c.post(f"/api/applications/{ref}/actions", headers=auth, json={"action":name,"checked":checked,"note":note})

def pay(c, auth, ref, key="default-demo-key-01", outcome="success"):
    return c.post(f"/api/applications/{ref}/payments",headers=auth,json={"key":key,"outcome":outcome})

def ready(c, auth, **data):
    item=create(c,auth,**data)
    for kind in required_documents(BASE|data):
        assert upload(c,auth,item["ref"],kind).status_code == 200
    assert action(c,auth,item["ref"],"begin_payment").json()["state"] == "Payment Pending"
    return item

@pytest.mark.parametrize("value,accepted,eligibility", [(-1,False,None),(0,True,False),(1,True,False),
 (4,True,False),(5,True,True),(6,True,True),(119,True,True),(120,True,True),(121,False,None),
 (None,True,False),("",False,None),("5",False,None),(5.5,False,None)])
def test_T01_residence_bva(value,accepted,eligibility):
    if accepted:
        d = Details(**(BASE|{"residence":value}))
        assert eligible(d.model_dump()) is eligibility
    else:
        with pytest.raises(ValidationError):
            Details(**(BASE|{"residence":value}))

@pytest.mark.parametrize("value,accepted", [(-1,False),(0,True),(1,True),(999999998,True),
 (999999999,True),(1000000000,False),(None,True),("",False),("1000",False),(5.5,False)])
def test_T02_income_bva(value,accepted):
    d=BASE|{"kind":"income","income":value}
    if accepted:
        assert eligible(Details(**d).model_dump()) is (value is not None)
    else:
        with pytest.raises(ValidationError):
            Details(**d)

def test_T03_auth_recovery_is_one_time(client):
    data={"email":"recovery@certiseva.example","password":"SyntheticDemo123!"}
    response=client.post("/api/register",json=data)
    assert response.status_code==201
    token=client.post("/api/login",json=data).json()["token"]
    assert client.post("/api/login",json=data|{"password":"Wrong synthetic password"}).status_code==401
    reset=data|{"password":"NewSyntheticDemo321!","code":response.json()["recovery"]}
    assert client.post("/api/recover",json=reset).status_code==200
    assert client.post("/api/recover",json=reset).status_code==400
    assert client.get("/api/applications",headers={"Authorization":"Bearer "+token}).status_code==401
    assert client.post("/api/login",json=reset).status_code==200

def test_T04_draft_and_required_fields(client):
    citizen=login(client,"citizen")
    r=create(client,citizen,residence=None)
    ref=r["ref"]
    assert client.put(f"/api/applications/{ref}",headers=citizen,json=BASE|{"residence":6}).status_code==200
    assert client.get(f"/api/applications/{ref}",headers=citizen).json()["details"]["residence"]==6
    assert action(client,citizen,ref,"begin_payment").json()["detail"]["code"]=="missing_documents"
    assert client.post("/api/applications",headers=citizen,json=BASE|{"kind":"unknown"}).status_code==422

def test_T05_centre_consent_and_isolation(client):
    centre,citizen=login(client,"centre"),login(client,"citizen")
    assert client.post("/api/applications",headers=centre,json=BASE).status_code==422
    r=create(client,centre,consent=True)
    assert client.get("/api/applications/"+r["ref"],headers=citizen).status_code==404
    assert client.get("/api/applications/"+r["ref"],headers=centre).json()["details"]["consent"]

def test_T06_documents_condition_and_validation(client):
    citizen=login(client,"citizen")
    ref=create(client,citizen,kind="income",income=0,self_employed=True)["ref"]
    assert upload(client,citizen,ref,"identity",b"hello").status_code==415
    assert upload(client,citizen,ref,"identity",DEMO_PDF+b"x"*(5*1024*1024)).status_code==413
    assert upload(client,citizen,ref,"residence").status_code==422
    for kind in ("identity","address","income"):
        assert upload(client,citizen,ref,kind).status_code==200
    assert action(client,citizen,ref,"begin_payment").json()["detail"]["items"]==["declaration"]
    assert upload(client,citizen,ref,"declaration").status_code==200
    assert action(client,citizen,ref,"begin_payment").status_code==200
    assert upload(client,citizen,ref,"identity").status_code==403

def test_T07_payment_assignment_receipt_tracking(client):
    citizen,talathi,centre=login(client,"citizen"),login(client,"talathi"),login(client,"centre")
    r=ready(client,citizen)
    ref=r["ref"]
    assert pay(client,citizen,ref,"pending-attempt-01","pending").json()["outcome"]=="pending"
    assert pay(client,citizen,ref,"failure-attempt-01","failed").json()["outcome"]=="failed"
    assert client.post("/api/track",json={"ref":ref,"code":r["trackingCode"]}).status_code==404
    assert pay(client,centre,ref).status_code==404
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies=list(pool.map(lambda _:pay(client,citizen,ref),range(2)))
    assert all(x.status_code==200 for x in replies)
    assert replies[0].json()["id"]==replies[1].json()["id"]
    assert pay(client,citizen,ref,"another-attempt-01").status_code==409
    assert any(x["ref"]==ref for x in client.get("/api/applications",headers=talathi).json())
    receipt=client.get(f"/api/applications/{ref}/receipt",headers=citizen)
    assert receipt.status_code==200 and replies[0].json()["id"] in receipt.text
    track=client.post("/api/track",json={"ref":ref,"code":r["trackingCode"]})
    assert track.json()["state"]=="Submitted"
    assert set(track.json())=={"state","kind","submitted","updated","timeline"}
    assert client.post("/api/track",json={"ref":ref,"code":"wrong"}).status_code==404

def test_T08_correction_and_forward(client):
    citizen,talathi=login(client,"citizen"),login(client,"talathi")
    ref=ready(client,citizen)["ref"]
    assert pay(client,citizen,ref).status_code==200
    assert action(client,citizen,ref,"start").status_code==403
    assert action(client,talathi,ref,"start").json()["state"]=="Under Verification"
    assert action(client,talathi,ref,"correct").status_code==422
    assert action(client,talathi,ref,"correct",note="Provide clearer evidence").json()["state"]=="Correction Required"
    assert upload(client,citizen,ref,"identity").status_code==200
    assert action(client,citizen,ref,"resubmit").json()["state"]=="Submitted"
    assert action(client,talathi,ref,"start").status_code==200
    assert action(client,talathi,ref,"verify").status_code==422
    assert action(client,talathi,ref,"verify",checked=True).json()["state"]=="Verified"
    assert action(client,talathi,ref,"forward").json()["state"]=="Pending Approval"

def test_T09_ineligible_recommendation_and_rejection(client):
    citizen,talathi,officer=[login(client,r) for r in ("citizen","talathi","tehsildar")]
    ref=ready(client,citizen,residence=4)["ref"]
    assert pay(client,citizen,ref).status_code==200
    assert action(client,talathi,ref,"start").status_code==200
    assert action(client,talathi,ref,"verify",checked=True).status_code==422
    assert action(client,talathi,ref,"recommend_reject",True,"Below academic residence threshold").status_code==200
    assert action(client,officer,ref,"approve").status_code==422
    assert action(client,officer,ref,"reject").status_code==422
    assert action(client,officer,ref,"reject",note="Evidence below demo threshold").json()["state"]=="Rejected"

def test_T10_signature_retry_and_integrity(client,monkeypatch):
    citizen,talathi,officer=[login(client,r) for r in ("citizen","talathi","tehsildar")]
    ref=ready(client,citizen,kind="income",income=999999999)["ref"]
    assert pay(client,citizen,ref).status_code==200
    for step in ("start","verify","forward"):
        assert action(client,talathi,ref,step,checked=True).status_code==200
    assert action(client,officer,ref,"issue").status_code==409
    assert action(client,officer,ref,"approve").json()["state"]=="Approved"
    assert action(client,citizen,ref,"issue").status_code==403
    def fail(*_):
        raise subprocess.SubprocessError("injected dependency failure")
    with monkeypatch.context() as patch:
        patch.setattr(certificates,"issue",fail)
        assert action(client,officer,ref,"issue").json()["state"]=="Signature Pending"
        assert client.get(f"/api/applications/{ref}/certificate",headers=citizen).status_code==404
    assert action(client,officer,ref,"issue").json()["state"]=="Issued"
    assert action(client,officer,ref,"issue").status_code==409
    record=client.get("/api/applications/"+ref,headers=citizen).json()
    assert record["timeline"][-1]["state"]=="Issued"
    route="/api/verify/"+record["certificate"]["number"]
    pdf=client.get(f"/api/applications/{ref}/certificate",headers=citizen).content
    assert pdf.startswith(b"%PDF")
    assert client.post(route).json()["scope"]=="stored_pdf"
    for data,valid in ((pdf,True),(pdf+b"modified",False)):
        response=client.post(route,files={"file":("certificate.pdf",data,"application/pdf")})
        assert response.json()["valid"] is valid,response.text
        assert response.json()["scope"]=="uploaded_pdf"
    assert client.post("/api/verify/CSCERT-AABBCCDDEEFF0011").status_code==404
    assert client.post("/api/verify/invalid").status_code==422

def test_T11_admin_and_audit(client):
    citizen,admin=login(client,"citizen"),login(client,"admin")
    assert client.get("/api/admin",headers=citizen).status_code==403
    report=client.get("/api/admin",headers=admin).json()
    assert sum(x["total"] for x in report["statuses"])==len(client.get("/api/applications",headers=admin).json())
    assert any(a["action"]=="issue" for a in report["audit"])
    assert client.get("/api/admin/report",headers=admin).headers["Content-Type"].startswith("text/csv")
    staff=client.post("/api/admin/users",headers=admin,json={"email":"spare@certiseva.example","password":"SyntheticStaff123!","role":"talathi"})
    assert staff.status_code==201
    user=next(x for x in client.get("/api/admin",headers=admin).json()["users"] if x["email"]=="spare@certiseva.example")
    assert client.patch(f"/api/admin/users/{user['id']}",headers=admin,json={"active":False}).status_code==200

def test_T12_working_calendar(monkeypatch):
    monkeypatch.setenv("CERTISEVA_HOLIDAYS","2026-12-07")
    assert working_days("2026-12-04","2026-12-08")==1
    assert working_days("2026-12-04","2026-12-04")==0

def test_T13_controlled_read_load(client):
    def call(_):
        start=perf_counter()
        result=client.get("/api/policy")
        return perf_counter()-start,result.status_code
    start=perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes=list(pool.map(call,range(240)))
    duration=perf_counter()-start
    delays=[t for t,_ in outcomes]
    print("LOAD "+json.dumps({"requests":240,"workers":8,"duration_s":round(duration,3),"rps":round(240/duration,2),
      "median_ms":round(1000*median(delays),2),"p95_ms":round(1000*quantiles(delays,n=20)[18],2),
      "error_count":sum(status!=200 for _,status in outcomes)}))
    assert all(status==200 for _,status in outcomes)

