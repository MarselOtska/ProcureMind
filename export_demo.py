"""Export only the immutable synthetic fixture, never a user's review database."""
import json, tempfile, shutil, os
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from knowledge import corpus,date

def export():
    root=Path('public-build')
    if root.exists():raise SystemExit('Move the existing public-build directory before exporting.')
    if os.getenv('PM_USERS') or os.getenv('PM_REQUIRE_AUTH'):raise SystemExit('Run in an isolated demo environment.')
    with tempfile.TemporaryDirectory() as tmp:
        connect=app.sqlite3.connect
        with patch.object(app.sqlite3,'connect',lambda *_:connect(Path(tmp)/'fixture.db')):
            c=TestClient(app.app)
            r=c.post('/investigate',content=Path('web/invoice.pdf').read_bytes()).raise_for_status().json()
            assert r['id']==1 and r['number']=='INV-2026-1042'
            a=c.post('/ask/1',json={'text':'Why does this invoice need review?'}).raise_for_status().json()
            p=c.get('/prediction/1').raise_for_status().json()
            c.post('/review/1',json={'action':'Route to procurement','note':'Verify the 30 units without receipt evidence.'}).raise_for_status()
            h=c.get('/history').raise_for_status().json()
            assert len(h)==2
    root.mkdir()
    for name in ['site.css','site.js','app.js','style.css','invoice.pdf','scan.pdf','index.html','workspace.html','results.json','retrieval.json']:
        shutil.copyfile(Path('web')/name,root/name)
    (root/'assets').mkdir()
    for name in ['scene.js','geist.woff2','Geist-LICENSE.txt','Three-LICENSE.txt']:
        shutil.copyfile(Path('web/assets')/name,root/'assets'/name)
    path=root/'workspace.html'
    path.write_text(path.read_text().replace('<html lang="en">','<html lang="en" data-replay>').replace('Local SAP CAP','Recorded CAP'))
    (root/'replay.json').write_text(json.dumps(dict(report=r,answer=a,prediction=p,history=h,old=corpus(date(2025,1,1)),current=corpus(date(2026,1,1)))))
    (root/'.nojekyll').touch()
    print('Exported',r['number'],r['citations'][0]['method'],p)
if __name__=='__main__':export()
