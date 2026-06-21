from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from io import BytesIO
import re

from PIL import Image
import pytesseract
import zxingcpp


@dataclass
class Transaction:
    ref: str | None
    amount: float
    payee: str
    date: str
    raw: str
    raw_hash: str


def decode_qr(image_bytes: bytes) -> str | None:
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    results = zxingcpp.read_barcodes(img)
    if not results:
        return None
    return results[0].text


def parse_slip_qr(raw: str) -> dict:
    """
    Thai bank slip QR format (SCB and others):
      Top-level TLV tag 00 contains nested TLV:
        sub-tag 02 value = YYYYMMDD + seq(1) + ref(16)  →  25 chars total
    Returns dict with 'date' and 'ref', or empty dict if unrecognised.
    """
    tag00 = _tlv_get(raw, "00")
    if not tag00:
        return {}
    ref_value = _tlv_get(tag00, "02")
    if not ref_value or len(ref_value) < 25:
        return {}

    date_str = ref_value[:8]  # YYYYMMDD
    try:
        txn_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        date.fromisoformat(txn_date)
    except ValueError:
        txn_date = date.today().isoformat()

    return {"date": txn_date, "ref": ref_value}


def extract_from_image(image_bytes: bytes) -> dict:
    """OCR the slip to extract amount and payee."""
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    text = pytesseract.image_to_string(img, lang="tha+eng")

    # Amount is always a decimal like 179.00 — only such pattern on the slip
    matches = re.findall(r'\b(\d{1,6}\.\d{2})\b', text)
    amount = float(matches[-1]) if matches else None

    # Payee: grab English merchant name or Thai name after ไปยัง
    payee = "Unknown"
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i, line in enumerate(lines):
        eng = re.search(r'Payment to (\S+)', line)
        if eng:
            payee = eng.group(1)
            break
        if 'ไปยัง' in line:
            # payee is the next non-empty line
            if i + 1 < len(lines):
                payee = lines[i + 1]
            break

    return {"amount": amount, "payee": payee}


def process_image(image_bytes: bytes) -> Transaction | None:
    raw = decode_qr(image_bytes)
    if not raw:
        return None

    qr_info = parse_slip_qr(raw)
    ocr_info = extract_from_image(image_bytes)

    if ocr_info["amount"] is None:
        return None

    return Transaction(
        ref=qr_info.get("ref"),
        amount=ocr_info["amount"],
        payee=ocr_info["payee"],
        date=qr_info.get("date", date.today().isoformat()),
        raw=raw,
        raw_hash=sha256(raw.encode()).hexdigest(),
    )


def _tlv_get(data: str, tag: str) -> str | None:
    """Return value for the first matching tag in a flat EMVCo TLV string."""
    idx = 0
    while idx + 4 <= len(data):
        t = data[idx:idx + 2]
        try:
            ln = int(data[idx + 2:idx + 4])
        except ValueError:
            break
        val = data[idx + 4:idx + 4 + ln]
        if t == tag:
            return val
        idx += 4 + ln
    return None
