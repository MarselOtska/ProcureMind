import json,time
from knowledge import retrieve,date
from pathlib import Path
prompts=[
('Quantity','More units were billed than ordered'),('Quantity','Zu viel Menge berechnet'),
('Receipt missing','The delivery note is missing'),('Receipt missing','Kein Wareneingang gebucht'),
('Price','Supplier raised unit price'),('Price','Einzelpreis stimmt nicht'),
('Currency','Invoice uses a different currency'),('Currency','Fremdwährung auf der Rechnung'),
('Duplicate','Repeated invoice number'),('Duplicate','Rechnung doppelt eingereicht'),
('Arithmetic','Incorrect net calculation'),('Arithmetic','Rechenfehler beim Nettobetrag'),
('Terms','Which payment terms apply?'),('Terms','Zahlungsziel prüfen'),
('Matched','Everything matched, no discrepancy'),('Matched','Alles stimmt überein')]
if __name__=='__main__':
    rows=[]
    for expected,q in prompts:
        start=time.perf_counter()
        hits=retrieve(q,date(2026,12,14))
        topics=[h['topic'] for h in hits]
        rows.append(dict(query=q,expected=expected,topics=topics,rank=topics.index(expected)+1 if expected in topics else 0,ms=round(1000*(time.perf_counter()-start),2)))
    result=dict(method=hits[0]['method'],recall3=sum(r['rank']>0 for r in rows)/len(rows),mrr3=sum(1/r['rank'] for r in rows if r['rank'])/len(rows),cases=rows)
    print(result['method'],result['recall3'],result['mrr3'])
    Path('web/retrieval.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
