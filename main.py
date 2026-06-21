from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

import db
import qr_decoder
import report

IMAGES_DIR = Path(__file__).parent / "data" / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

db.init_db()


@app.get("/", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse(request=request, name="upload.html")


@app.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    results = []
    for f in files:
        data = await f.read()
        (IMAGES_DIR / f.filename).write_bytes(data)

        raw = qr_decoder.decode_qr(data)
        if raw is None:
            results.append({"file": f.filename, "status": "failed", "reason": "No QR code found in image"})
            continue

        txn = qr_decoder.process_image(data)
        if txn is None:
            results.append({"file": f.filename, "status": "failed", "reason": "Could not extract amount from image"})
            continue

        inserted = db.insert(txn.ref, txn.amount, txn.payee, txn.date, txn.raw, txn.raw_hash)
        results.append({
            "file": f.filename,
            "status": "added" if inserted else "duplicate",
            "amount": txn.amount,
            "payee": txn.payee,
            "date": txn.date,
            "ref": txn.ref,
        })

    return results


@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request, month: str | None = None):
    if month:
        try:
            year, m = map(int, month.split("-"))
        except ValueError:
            year, m = date.today().year, date.today().month
    else:
        year, m = date.today().year, date.today().month

    summary = report.monthly_summary(year, m)
    return templates.TemplateResponse(request=request, name="report.html", context={"summary": summary})


@app.delete("/transaction/{txn_id}")
async def delete_transaction(txn_id: int):
    ok = db.delete_by_id(txn_id)
    return {"deleted": ok}


if __name__ == "__main__":
    import socket
    import uvicorn

    import subprocess
    result = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True)
    hostname = result.stdout.strip() if result.returncode == 0 else socket.gethostname().split(".")[0]
    print(f"\n  Open on iPhone: http://{hostname}.local:8000\n")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
