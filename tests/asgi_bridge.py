
"""Optional browser transport for hosts with blocked Chromium loopback."""
import base64
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as client:
    for line in sys.stdin:
        try:
            q = json.loads(line)
            response = client.request(q["method"], q["url"], headers=q["headers"],
                                      content=base64.b64decode(q["body"]))
            result = {"status": response.status_code, "headers": dict(response.headers),
                      "body": base64.b64encode(response.content).decode()}
        except Exception as exc:
            result = {"status": 500, "headers": {"content-type":"text/plain"},
                      "body": base64.b64encode(str(exc).encode()).decode()}
        print(json.dumps(result), flush=True)

