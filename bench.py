import os, random, json, time, hashlib, platform
from pathlib import Path

os.environ["TOKENIZERS_PARALLELISM"] = "false"
import torch, numpy as np
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import get_peft_model, LoraConfig, PeftModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, confusion_matrix, recall_score
from sklearn.pipeline import make_pipeline

torch.manual_seed(42)
rng = random.Random(42)
device = "mps" if torch.backends.mps.is_available() else "cpu"
torch.set_num_threads(4)
labels = ["Matched", "Quantity", "Price", "Missing receipt"]


def rule(row):
    q, p, r = row["facts"]
    return 3 if r is None else 1 if q > 0 or r > 0 else 2 if p else 0


def generate(s, n):
    rows = []
    for i in range(n):
        k = i % 4
        lang = ["EN", "DE"][i // 4 % 2]
        order = rng.randrange(40, 400)
        price = rng.randrange(10, 300)
        q = order + (rng.randint(1, 35) if k == 1 else 0)
        rec = None if k == 3 else order - rng.randint(0, 8) if k == 1 else order
        p = price + (rng.randint(1, 20) if k == 2 else 0)
        gap = None if rec is None else q - rec
        facts = [q - order, p - price, gap]
        keys = (
            ["units vs order", "unit price delta", "units vs receipt"]
            if lang == "EN"
            else ["Menge vs Bestellung", "Preisdifferenz", "Menge vs Eingang"]
        )
        fields = [f"{a}: {b if b != None else '?'}" for a, b in zip(keys, facts)]
        text = ["; ", " / ", " | "][s].join(fields[s:] + fields[:s])
        rows.append(
            dict(
                supplier=f"S{s}-{i % 13}",
                lang=lang,
                text=f"{q} x EUR {p}. " + text,
                facts=facts,
                order=order,
                price=price,
                received=rec,
                target=k,
            )
        )
    rng.shuffle(rows)
    return rows


train, val, test = [generate(i, n) for i, n in enumerate([192, 32, 48])]
Path("data").mkdir(exist_ok=True)
for name, rows in zip(["train", "validation", "test"], [train, val, test]):
    path = Path(f"data/{name}.jsonl")
    contents = "".join(json.dumps(r) + "\n" for r in rows)
    if path.exists():
        assert path.read_text() == contents
    else:
        path.write_text(contents)
assert len({r["text"] for r in train + val + test}) == 272
report = dict(
    model="SmolLM2-135M-Instruct",
    revision=Path("revision").read_text().strip(),
    device=device,
    hardware=platform.machine(),
    seed=42,
    train=len(train),
    validation=len(val),
    test=len(test),
    sha256=hashlib.sha256(Path("data/test.jsonl").read_bytes()).hexdigest(),
    labels=labels,
    runs=[],
    cases=test,
    epochs=[],
)


def y(rows):
    return [r["target"] for r in rows]


def texts(rows):
    return [r["text"] for r in rows]


def score(name, pred):
    preds = []
    times = []
    for row in test:
        start = time.perf_counter()
        preds.append(int(pred(row)))
        times.append((time.perf_counter() - start) * 1000)
    a = np.array(y(test))
    b = np.array(preds)
    run = dict(
        name=name,
        f1=f1_score(a, b, average="macro"),
        critical=recall_score(a, b, labels=[1, 3], average="macro"),
        p50=np.median(times),
        p95=np.percentile(times, 95),
        matrix=confusion_matrix(a, b).tolist(),
        pred=preds,
    )
    for lang in ["EN", "DE"]:
        m = np.array([r["lang"] == lang for r in test])
        run[lang] = f1_score(a[m], b[m], average="macro")
    print(name, run["f1"], run["p50"], flush=True)
    report["runs"].append(run)
    Path("web/temp.json").write_text(json.dumps(report, indent=2))
    Path("web/temp.json").replace("web/results.json")


score("Business rules", rule)
clf = make_pipeline(
    TfidfVectorizer(analyzer="char", ngram_range=(2, 4)), LogisticRegression(C=10)
).fit(texts(train), y(train))
score("Logistic regression", lambda r: clf.predict([r["text"]])[0])
tok = AutoTokenizer.from_pretrained("model", padding_side="left")
tok.pad_token = tok.eos_token


def load():
    return AutoModelForCausalLM.from_pretrained(
        "model", attn_implementation="eager"
    ).to(device)


model = load().eval()
ids = [tok.encode(" " + l, add_special_tokens=False) for l in "ABCD"]
assert all(len(i) == 1 for i in ids)
indices = torch.tensor(ids, device=device).flatten()
docs = [
    "Zero differences and confirmed delivery indicate a match.",
    "Excess units vs order or receipt require quantity review.",
    "A unit price delta other than zero requires price review.",
    "A question mark for received units means missing receipt.",
]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
mat = vec.fit_transform(docs)


def prompt(r, mode=""):
    extra = ""
    if mode == "rag":
        extra = (
            docs[int((mat @ vec.transform([r["text"]]).T).toarray().argmax())] + "\n"
        )
    if mode == "few":
        extra = "".join(
            next(t["text"] for t in train if t["target"] == i) + " => " + l + "\n"
            for i, l in enumerate("ABCD")
        )
    return (
        "Classify: A match, B excess quantity, C wrong price, D missing receipt.\n"
        + extra
        + r["text"]
        + "\nAnswer:"
    )


def logits(rows, mode=""):
    batch = tok([prompt(r, mode) for r in rows], padding=True, return_tensors="pt").to(
        device
    )
    return (
        model(**batch, use_cache=False, logits_to_keep=1)
        .logits[:, -1, :]
        .index_select(1, indices)
    )


@torch.no_grad()
def predict(r, mode=""):
    return logits([r], mode).argmax().item()


predict(val[0])
score("Base LLM", predict)
score("Few-shot LLM", lambda r: predict(r, "few"))
score("RAG", lambda r: predict(r, "rag"))
config = LoraConfig(
    r=8,
    lora_alpha=16,
    lora_dropout=0.05,
    target_modules=["q_proj", "v_proj"],
    layers_to_transform=list(range(24, 30)),
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, config)
report["trainable"], report["parameters"] = model.get_nb_trainable_parameters()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=0.001)
start = time.monotonic()
best = -1
for epoch in range(3):
    model.train()
    rng.shuffle(train)
    losses = []
    for i in range(0, len(train), 8):
        rows = train[i : i + 8]
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(
            logits(rows), torch.tensor(y(rows), device=device)
        )
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        losses.append(loss.item())
    model.eval()
    with torch.no_grad():
        preds = sum(
            [logits(val[i : i + 8]).argmax(1).tolist() for i in range(0, len(val), 8)],
            [],
        )
    f = f1_score(y(val), preds, average="macro")
    report["epochs"].append(dict(epoch=epoch + 1, loss=np.mean(losses), validation=f))
    print(report["epochs"][-1], flush=True)
    if f > best:
        model.save_pretrained("adapter")
        best = f
        report["selected"] = epoch + 1
report["seconds"] = time.monotonic() - start
del opt, model
model = PeftModel.from_pretrained(load(), "adapter").eval()
score("LoRA", predict)
score("LoRA + RAG", lambda r: predict(r, "rag"))
