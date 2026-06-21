from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from io import BytesIO

from PIL import Image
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
    """Decode first QR code found in image bytes. Returns raw string or None."""
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    results = zxingcpp.read_barcodes(img)
    if not results:
        return None
    return results[0].text


def parse_emvco(raw: str) -> Transaction | None:
    # EMVCo fields are TLV: 2-digit tag + 2-digit length + value
    amount = _extract_emvco_field(raw, "54")
    ref = _extract_emvco_field(raw, "62") or _extract_emvco_field(raw, "05")
    payee = _extract_emvco_field(raw, "59")

    # Amount is required — if missing this isn't a payment QR
    if not amount:
        return None

    try:
        amt = float(amount)
    except ValueError:
        return None

    # Use today if no date in QR (slips don't embed date in standard EMVCo)
    txn_date = date.today().isoformat()

    return Transaction(
        ref=ref,
        amount=amt,
        payee=payee or "Unknown",
        date=txn_date,
        raw=raw,
        raw_hash=sha256(raw.encode()).hexdigest(),
    )


def _extract_emvco_field(data: str, tag: str) -> str | None:
    """Extract value for a top-level EMVCo tag."""
    idx = 0
    while idx < len(data) - 4:
        t = data[idx:idx+2]
        try:
            ln = int(data[idx+2:idx+4])
        except ValueError:
            break
        val = data[idx+4:idx+4+ln]
        if t == tag:
            return val
        idx += 4 + ln
    return None


def process_image(image_bytes: bytes) -> Transaction | None:
    raw = decode_qr(image_bytes)
    if not raw:
        return None
    return parse_emvco(raw)
