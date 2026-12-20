import base64
import io, json, sqlite3, re
from decimal import Decimal as D
from pathlib import Path
import httpx, pdfplumber
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST" and request.headers.get("origin") not in (
        None,
        str(request.base_url).rstrip("/"),
    ):
        return JSONResponse({"detail": "Cross-origin request denied"}, 403)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def db():
    c = sqlite3.connect("reviews.db")
    c.execute(
        "create table if not exists events(id integer primary key, at text default current_timestamp, report text, decision text, note text)"
    )
    return c


def money(s):
    if not re.fullmatch(r"(?:\d{1,9}|\d{1,3}(?:\.\d{3})+),\d{2}", s):
        raise ValueError
    return D(s.replace(".", "").replace(",", "."))


def parse(raw):
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        if len(pdf.pages) != 1:
            raise ValueError
        page = pdf.pages[0]
        rows = [l.split(" ", 1) for l in page.extract_text().splitlines() if " " in l]
        f = dict(rows)
        if len(f) != len(rows) or not re.fullmatch(r"\d{10}", f["Bestellung"]):
            raise ValueError
        if not (
            100 <= page.width <= 1600
            and 100 <= page.height <= 2000
            and 0.5 <= page.height / page.width <= 2
        ):
            raise ValueError
        words = page.extract_words()
        positions = {}
        for key in f:
            label = next((w for w in words if w["text"] == key), None)
            if label:
                positions[key] = round(
                    (label["top"] - page.bbox[1]) / page.height * 100, 3
                )
        buffer = io.BytesIO()
        page.to_image(width=1100, antialias=True).original.save(buffer, format="PNG")
        return f, positions, base64.b64encode(buffer.getvalue()).decode("ascii")


policies = {
    "Quantity": "§4.2 · Verify excess units with purchasing and receiving before release.",
    "Price": "§4.3 · Obtain a signed amendment for any unit price change.",
    "Arithmetic": "§2.1 · Request a corrected invoice when line totals disagree.",
    "Currency": "§2.2 · Confirm currency before comparing amounts.",
    "Receipt missing": "§4.1 · Obtain delivery evidence before review.",
    "Matched": "§5.1 · Route reconciled documents to an authorized reviewer.",
}


def match(f, o, rs):
    q = int(f["Menge"])
    if q <= 0 or q > 1000000 or o["supplier"] != f["Lieferant"]:
        raise ValueError
    p, n = money(f["Einzelpreis"]), money(f["Netto"])
    received = sum(r["quantity"] for r in rs) if rs else None
    diff = q - o["quantity"]
    gap = q - received if rs else None
    flags = []
    if diff > 0 or (gap is not None and gap > 0):
        flags.append("Quantity")
    if not rs:
        flags.append("Receipt missing")
    if q * p != n:
        flags.append("Arithmetic")
    delta = None
    if f["Waehrung"] != o["currency"]:
        flags.append("Currency")
    else:
        price = D(str(o["price"]))
        if price != p:
            flags.append("Price")
        delta = str(n - price * o["quantity"])
    flags = flags or ["Matched"]
    return dict(
        invoice=f,
        order=o,
        receipts=rs,
        received=received,
        overOrder=diff,
        overReceipt=gap,
        netVariance=delta,
        flags=flags,
        evidence=[policies[k] for k in flags],
    )


@app.post("/investigate")
async def investigate(request: Request):
    raw = bytearray()
    async for b in request.stream():
        raw.extend(b)
        if len(raw) > 2000000:
            raise HTTPException(413, "Maximum size is 2 MB")
    try:
        f, y, preview = parse(bytes(raw))
    except Exception:
        raise HTTPException(
            422, "Use a one-page German sample PDF with a valid order number."
        )
    try:
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:4104/procurement/", trust_env=False
        ) as client:
            oid = f["Bestellung"]
            orders = (
                (await client.get(f"Orders?$filter=ID%20eq%20'{oid}'"))
                .raise_for_status()
                .json()["value"]
            )
            rs = (
                (await client.get(f"Receipts?$filter=orderID%20eq%20'{oid}'"))
                .raise_for_status()
                .json()["value"]
            )
    except httpx.HTTPError:
        raise HTTPException(503, "Local CAP service unavailable")
    if not orders:
        raise HTTPException(422, "Unknown purchase order")
    try:
        report = match(f, orders[0], rs)
        report.update(y=y, number=f["Rechnungsnummer"])
    except (ValueError, KeyError):
        raise HTTPException(422, "Check supplier, quantity and German amounts")
    with db() as c:
        report["id"] = c.execute(
            "insert into events(report) values(?)", (json.dumps(report),)
        ).lastrowid
    report["preview"] = preview
    return report


class Review(BaseModel):
    action: Literal["Request clarification", "Route to procurement", "Escalate"]
    note: str = Field(min_length=3, max_length=500)


@app.post("/review/{case}")
def review(case: int, r: Review):
    with db() as c:
        c.execute("begin immediate")
        row = c.execute(
            "select report from events where id=? and report is not null", (case,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unknown investigation")
        if c.execute(
            "select 1 from events where report is null and decision like ?",
            (str(case) + "|%",),
        ).fetchone():
            raise HTTPException(409, "Already reviewed")
        c.execute(
            "insert into events(decision,note) values(?,?)",
            (f"{case}|{r.action}", r.note),
        )
    return {"saved": True}


@app.get("/history")
def history():
    return (
        db()
        .execute(
            'select at,coalesce(decision,id || "|Investigated " || json_extract(report,"$.number")),note from events order by id desc limit 50'
        )
        .fetchall()
    )


@app.get("/prediction/{case}")
def prediction(case: int):
    from inference import classify

    row = (
        db()
        .execute("select report from events where id=? and report is not null", (case,))
        .fetchone()
    )
    if not row:
        raise HTTPException(404, "Unknown investigation")
    if not Path("adapter/adapter_model.safetensors").exists():
        raise HTTPException(503, "Run make train-lora to create a local adapter.")
    try:
        return {"label": classify(json.loads(row[0]))}
    except Exception:
        raise HTTPException(503, "Model unavailable. Financial checks remain active.")


app.mount("/", StaticFiles(directory="web", html=True))
