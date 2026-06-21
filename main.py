from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

import db
import qr_decoder
import report

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

db.init_db()


@app.get("/", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


@app.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    results = []
    for f in files:
        data = await f.read()
        txn = qr_decoder.process_image(data)

        if txn is None:
            results.append({"file": f.filename, "status": "failed", "reason": "QR not found or not a payment QR"})
            continue

        inserted = db.insert(txn.ref, txn.amount, txn.payee, txn.date, txn.raw)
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
    return templates.TemplateResponse("report.html", {"request": request, "summary": summary})


@app.delete("/transaction/{ref}")
async def delete_transaction(ref: str):
    ok = db.delete_by_ref(ref)
    return {"deleted": ok}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
