import csv, subprocess, os
from access import principal, identify
from knowledge import investigate_policy, answer, retrieve, CLAUSES
from datetime import date
from starlette.concurrency import run_in_threadpool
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
    actor=await run_in_threadpool(identify,request.headers.get('authorization',''))
    if actor is None:return JSONResponse({'detail':'Authentication required'},401,headers={'WWW-Authenticate':'Basic realm="ProcureMind"'})
    token=principal.set(actor)
    try:
        response=await call_next(request)
    finally:
        principal.reset(token)
    response.headers['Cache-Control']='no-store'
    response.headers['Referrer-Policy']='no-referrer' 
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def db():
    org=principal.get()[1]
    c=sqlite3.connect('reviews.db' if not os.getenv('PM_USERS') and org=='demo' else f'reviews-{org}.db')
    c.execute("create table if not exists actors(event integer primary key, username text)")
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
        if not (
            100 <= page.width <= 1600
            and 100 <= page.height <= 2000
            and 0.5 <= page.height / page.width <= 2
        ):
            raise ValueError
        text=page.extract_text()
        words=page.extract_words()
        method='Native PDF'
        if not text.strip():
            method='Tesseract OCR'
            stream=io.BytesIO()
            page.to_image(width=1700,antialias=True).original.save(stream,format='PNG')
            result=subprocess.run(['tesseract','stdin','stdout','--psm','6','tsv'],input=stream.getvalue(),capture_output=True,timeout=12,check=True)
            lines={}
            for w in csv.DictReader(io.StringIO(result.stdout.decode()),delimiter='\t'):
                if w['level']!='5' or not w['text']:continue
                key=tuple(w[k] for k in ('block_num','par_num','line_num'))
                lines.setdefault(key,[]).append(w['text'])
                words.append({'text':w['text'],'top':float(w['top'])*page.width/1700})
            text='\n'.join(' '.join(row) for row in lines.values())
        rows=[l.split(' ',1) for l in text.splitlines() if ' ' in l]
        f=dict(rows)
        if len(f)!=len(rows) or not re.fullmatch(r'\d{10}',f['Bestellung']) or not re.fullmatch(r'[A-Za-z0-9-]{1,60}',f['Rechnungsnummer']):raise ValueError
        positions = {}
        for key in f:
            label = next((w for w in words if w["text"] == key), None)
            if label:
                positions[key] = round(
                    (label["top"] - page.bbox[1]) / page.height * 100, 3
                )
        buffer = io.BytesIO()
        page.to_image(width=1100, antialias=True).original.save(buffer, format="PNG")
        return f, positions, method, base64.b64encode(buffer.getvalue()).decode("ascii")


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
        evidence=[],
    )


@app.post("/investigate")
async def investigate(request: Request):
    raw = bytearray()
    async for b in request.stream():
        raw.extend(b)
        if len(raw) > 2000000:
            raise HTTPException(413, "Maximum size is 2 MB")
    try:
        f,y,method,preview=await run_in_threadpool(parse,bytes(raw))
    except FileNotFoundError:
        raise HTTPException(503,"Install Tesseract for scanned PDFs.")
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
        report.update(y=y,number=f["Rechnungsnummer"],method=method)
        await run_in_threadpool(investigate_policy,report)
    except (ValueError, KeyError):
        raise HTTPException(422, "Check supplier, quantity and German amounts")
    with db() as c:
        report["id"] = c.execute(
            "insert into events(report) values(?)", (json.dumps(report),)
        ).lastrowid
        c.execute('insert into actors values(?,?)',(report['id'],principal.get()[0]))
    report["preview"] = preview
    return report


class Review(BaseModel):
    action: Literal["Request clarification", "Route to procurement", "Escalate"]
    note: str = Field(min_length=3, max_length=500)


@app.post("/review/{case}")
def review(case: int, r: Review):
    if principal.get()[2]!='reviewer':raise HTTPException(403,'Reviewer role required')
    if len(r.note.strip())<3:raise HTTPException(422,'Provide a meaningful reason')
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
        c.execute('insert into actors values(last_insert_rowid(),?)',(principal.get()[0],))
    return {"saved": True}


@app.get("/history")
def history():
    return (
        db()
        .execute(
            'select at,coalesce(decision,id || "|Investigated " || json_extract(report,"$.number")),note,(select username from actors where event=events.id) from events order by id desc limit 50'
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


class Question(BaseModel):
    text:str=Field(min_length=2,max_length=250)

def snapshot(case:int):
    with db() as c:
        row=c.execute('select report from events where id=? and report is not null',(case,)).fetchone()
    if not row:raise HTTPException(404,'Unknown investigation')
    return json.loads(row[0])

@app.post('/ask/{case}')
def ask(case:int,q:Question):
    return answer(snapshot(case),q.text)

@app.get('/policies')
def policies(q:str,asof:date):
    if not 2<=len(q)<=250:raise HTTPException(422,'Enter 2–250 characters')
    return retrieve(q,asof)

@app.get('/session')
def session():
    user,org,role=principal.get()
    return dict(user=user,org=org,role=role)

@app.get('/facts/{case}')
def facts(case:int):
    r=snapshot(case)
    return {k:r.get(k) for k in ('number','overOrder','overReceipt','netVariance','flags','citations','steps')}

app.mount("/", StaticFiles(directory="web", html=True))
