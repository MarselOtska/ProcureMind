"""Versioned fictional evidence. Retrieval never makes financial decisions."""
import re
from functools import lru_cache
from pathlib import Path
from datetime import date, datetime
import numpy as np
from rank_bm25 import BM25Okapi

CLAUSES = {
 "Quantity": ("4.2","Verify excess units with purchasing and receiving before release.","quantity overdelivery billed units ordered received Menge Lieferung Wareneingang zu viel berechnet"),
 "Price": ("4.3","Obtain a signed amendment for any unit price change.","price mismatch Einzelpreis Preisabweichung Nachtrag"),
 "Arithmetic": ("2.1","Request a corrected invoice when line totals disagree.","arithmetic net calculation incorrect sum Rechenfehler Nettobetrag"),
 "Currency": ("2.2","Confirm currency before comparing amounts.","currency mismatch EUR USD Währung Fremdwährung"),
 "Receipt missing": ("4.1","Obtain delivery evidence before review.","missing receipt delivery note fehlt kein Wareneingang Lieferschein"),
 "Matched": ("5.1","Route reconciled documents to an authorized reviewer.","matched no discrepancy approval correct Freigabe stimmt überein"),
 "Duplicate": ("3.1","Check supplier and invoice number against prior submissions.","duplicate repeated invoice number Doppelrechnung doppelt"),
 "Terms": ("5.2","Verify due dates against negotiated payment terms.","payment terms due date Zahlungsziel Fälligkeit")
}
def corpus(asof):
    if asof < date(2025,1,1):return []
    version=3 if asof>=date(2026,1,1) else 2
    rows=[]
    for key,(section,body,tags) in CLAUSES.items():
        if version==2 and key=="Quantity":body="Send any excess quantity to the purchasing lead for written confirmation."
        rows.append(dict(topic=key,source=f'RW-PUR v{version} §{section}',text=body,keywords=tags,effective=f'{2023+version}-01-01'))
    return rows

def tokens(text):return re.findall(r'\w+',text.casefold())
ROOT=Path(__file__).resolve().parent/'retriever'
@lru_cache(maxsize=1)
def encoder():
    from transformers import AutoModel,AutoTokenizer
    import torch
    torch.set_num_threads(3)
    return AutoTokenizer.from_pretrained(ROOT,local_files_only=True),AutoModel.from_pretrained(ROOT,local_files_only=True).eval()

@lru_cache(maxsize=32)
def embed(texts):
    import torch
    tok,model=encoder()
    batch=tok(list(texts),padding=True,truncation=True,max_length=128,return_tensors='pt')
    with torch.inference_mode():
        hidden=model(**batch).last_hidden_state
        mask=batch.attention_mask.unsqueeze(-1)
        return torch.nn.functional.normalize((hidden*mask).sum(1)/mask.sum(1)).numpy()

def retrieve(query,asof,limit=3):
    docs=corpus(asof)
    if not docs or not query.strip():return []
    passages=tuple(d['text']+' '+d['keywords'] for d in docs)
    sparse=BM25Okapi([tokens(s) for s in passages]).get_scores(tokens(query))
    scores=[sparse]
    if (ROOT/'model.safetensors').exists():
        scores.append(embed(passages)@embed((query,))[0])
    fused=np.zeros(len(docs))
    for vector in scores:
        for rank,i in enumerate(np.argsort(-vector)):
            if vector[i]>0:fused[i]+=1/(60+rank+1)
    ranked=[]
    for i in np.argsort(-fused):
        if sparse[i]<=0 and (len(scores)==1 or scores[1][i]<.42):continue
        d=docs[i].copy()
        d.pop('keywords')
        d.update(method='BM25 + MiniLM · RRF' if len(scores)==2 else 'BM25',score=round(float(fused[i]),6))
        ranked.append(d)
    return ranked[:limit]

def investigate_policy(report):
    asof=datetime.strptime(report["invoice"]["Datum"],"%d.%m.%Y").date()
    citations=[]
    for flag in report['flags']:
        query=CLAUSES[flag][2]
        hits=retrieve(query,asof)
        match=next((x for x in hits if x['topic']==flag),None)
        if match:citations.append(match)
    report['citations']=citations
    report['evidence']=[d['source']+' · '+d['text'] for d in citations]
    if len(citations)!=len(report['flags']):report['evidence'].append('Insufficient policy evidence. Escalate for manual review.')
    report['steps']=['Document parsed','Order resolved','Receipts checked','Decimal reconciliation','Policy search','Evidence checked','Human review required']
    return report

def answer(report,question):
    q=question.casefold()
    if re.search(r'\b(?:approve|pay|release|ignore|override|bezahlen|freigeben)\b',q):
        return {'answer':'I cannot authorize a payment or override a control. Refer this case to a reviewer.','sources':[]}
    if not re.search(r'why|explain|quantity|receipt|variance|price|amount|difference|order|policy|review|what|warum|menge|preis|abweichung|richtlinie|lieferung',q):
        return {'answer':'Insufficient evidence for this question. Ask about this invoice, order, receipt or review policy.','sources':[]}
    r=report
    facts=[f"Invoice {r['number']} lists {r['invoice']['Menge']} units. Order {r['order']['ID']} covers {r['order']['quantity']}. The signed difference is {r['overOrder']:+d} units."]
    facts.append(f"Recorded delivery is {r['received']} units. The invoice differs by {r['overReceipt']:+d} units." if r['received'] is not None else 'No receipt was found.')
    facts.append(f"Net variance is {r['netVariance']} {r['order']['currency']}." if r['netVariance'] is not None else "Currency mismatch prevents a net comparison.")
    return dict(answer=' '.join(facts+r['evidence']),sources=[r['number'],r['order']['ID']]+[x['ID'] for x in r['receipts']]+[x['source'] for x in r.get('citations',[])])
