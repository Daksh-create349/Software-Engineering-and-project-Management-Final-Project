"""Local Ed25519 detached signature and A4 certificate renderer."""
import json
import sys
from base64 import b64decode, b64encode
from io import BytesIO
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def font():
    import os
    candidates = [os.getenv("CERTISEVA_PDF_FONT", ""), "C:/Windows/Fonts/arial.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            pdfmetrics.registerFont(TTFont("Certi", candidate))
            return "Certi"
    return "Helvetica"

def make_pdf(payload):
    stream = BytesIO()
    page = canvas.Canvas(stream, pagesize=A4)
    page.setTitle("CertiSeva " + payload["title"])
    face = font()
    page.setStrokeColorRGB(.09,.21,.36)
    page.rect(37, 38, 521, 765)
    page.setFont(face, 21)
    page.drawString(65, 746, "CertiSeva | Tehsil Office")
    page.setFillColorRGB(.67,.12,.08)
    page.setFont(face, 13)
    page.drawString(65, 713, "ACADEMIC DEMONSTRATION — NOT LEGALLY VALID")
    page.setFillColorRGB(0,0,0)
    page.setFont(face, 17)
    page.drawString(65, 668, payload["title"])
    y = 625
    page.setFont(face, 11)
    for label, value in payload["fields"]:
        line = label + ": " + str(value).replace("\n", " ")
        while pdfmetrics.stringWidth(line, face, 11) > 450:
            limit = next(i for i in range(len(line), 0, -1) if pdfmetrics.stringWidth(line[:i], face, 11) <= 450)
            page.drawString(65, y, line[:limit])
            line = line[limit:]
            y -= 16
        page.drawString(65, y, line)
        y -= 27
    widget = QrCodeWidget(payload["url"])
    x1,y1,x2,y2 = widget.getBounds()
    q = Drawing(100,100,transform=[100/(x2-x1),0,0,100/(y2-y1),0,0])
    q.add(widget)
    renderPDF.draw(q, page, 65, 125)
    page.drawString(181, 181, "Scan the QR code or use Verify Certificate.")
    page.drawString(181, 162, "Upload the original PDF to check its detached signature.")
    page.drawString(181, 143, "Signature method: local Ed25519 demonstration key.")
    page.save()
    return stream.getvalue()

def execute(action, root, payload):
    private = root / "signing.key"
    public = root / "signing.pub"
    if action == "sign":
        if not private.exists() and not public.exists():
            key = Ed25519PrivateKey.generate()
            private.write_bytes(key.private_bytes_raw())
        key = Ed25519PrivateKey.from_private_bytes(private.read_bytes())
        if not public.exists():
            public.write_bytes(key.public_key().public_bytes_raw())
        data = make_pdf(payload)
        return [b64encode(value).decode() for value in (data, key.sign(data))]
    try:
        Ed25519PublicKey.from_public_bytes(public.read_bytes()).verify(
            b64decode(payload["signature"]), b64decode(payload["pdf"]))
        return True
    except InvalidSignature:
        return False

if __name__ == "__main__":
    print(json.dumps(execute(sys.argv[1], Path(sys.argv[2]), json.load(sys.stdin))))

