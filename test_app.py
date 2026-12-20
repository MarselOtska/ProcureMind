from fastapi.testclient import TestClient
from app import app, Path, match, parse

raw = Path("web/invoice.pdf").read_bytes()


def test_flow(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    c = TestClient(app)
    assert c.post("/investigate", content=b"bad").status_code == 422
    r = c.post("/investigate", content=raw).json()
    assert (r["overOrder"], r["overReceipt"], r["netVariance"]) == (20, 30, "2000.00")
    print(r["evidence"])
    body = dict(action="Escalate", note="Check receipt")
    assert c.post("/review/1", json=body).is_success
    assert c.post("/review/1", json=body).status_code == 409
    assert len(c.get("/history").json()) == 2
    f = r["invoice"]
    assert match(f, r["order"], [])["overReceipt"] is None
    assert match(dict(f, Waehrung="USD"), r["order"], [])["netVariance"] is None


def test_snapshot():
    import hashlib, json
    from sklearn.metrics import f1_score, confusion_matrix

    report = json.loads(Path("web/results.json").read_text())
    assert (
        hashlib.sha256(Path("data/test.jsonl").read_bytes()).hexdigest()
        == report["sha256"]
    )
    splits = [
        [
            json.loads(line)
            for line in Path("data/" + name + ".jsonl").read_text().splitlines()
        ]
        for name in ["train", "validation", "test"]
    ]
    assert splits[2] == report["cases"]
    assert len({r["text"] for split in splits for r in split}) == sum(map(len, splits))
    assert not {r["supplier"] for r in splits[2]} & {
        r["supplier"] for r in splits[0] + splits[1]
    }
    target = [r["target"] for r in report["cases"]]
    assert len(report["runs"]) == 7
    for run in report["runs"]:
        assert abs(f1_score(target, run["pred"], average="macro") - run["f1"]) < 1e-8
        assert confusion_matrix(target, run["pred"]).tolist() == run["matrix"]


def test_origin_and_limits():
    c = TestClient(app)
    assert (
        c.post(
            "/investigate", headers={"Origin": "https://example.com"}, content=raw
        ).status_code
        == 403
    )
    assert c.post("/investigate", content=b"x" * 2000001).status_code == 413
    assert (
        c.post("/review/1", json={"action": "Pay", "note": "forbidden"}).status_code
        == 422
    )
