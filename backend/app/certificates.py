import base64
import json
import os
from pathlib import Path
import subprocess
import sys
from .storage import ROOT

def worker(action, payload):
    command = [os.environ.get("CERTISEVA_PDF_PYTHON", sys.executable),
               str(Path(__file__).with_name("signing_worker.py")), action, str(ROOT)]
    result = subprocess.run(command, input=json.dumps(payload), capture_output=True,
                            text=True, check=True, timeout=20)
    return json.loads(result.stdout)

def issue(number, ref, data, issued):
    title = data["kind"].capitalize() + " Certificate"
    detail = ("Completed residence years", data["residence"]) if data["kind"] == "domicile" else ("Annual income (INR)", data["income"])
    base = os.environ.get("CERTISEVA_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    payload = {"title": title, "url": f"{base}/?certificate={number}#verify",
               "fields": [("Certificate number", number), ("Application reference", ref),
                          ("Issued", issued[:10]), ("Applicant", data["name"]),
                          ("Address", data["address"]), ("Village or ward", data["village"]),
                          detail, ("Approving authority", "Tehsildar (demonstration)")] }
    return [base64.b64decode(v) for v in worker("sign", payload)]

def verify(pdf, signature):
    return worker("verify", {"pdf": base64.b64encode(pdf).decode(),
                             "signature": base64.b64encode(signature).decode()})

