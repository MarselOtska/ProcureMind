# ProcureMind

**Understand every invoice. Explain every exception.**
Created by [Marsel Otska](https://github.com/MarselOtska) · Independent enterprise AI research prototype

![ProcureMind overview with the three-document match](docs/overview.png)

A supplier bills for **120 sensors**. Purchasing ordered **100**. The warehouse received **90**. Which number should accounts payable challenge?

Both differences matter. ProcureMind traces the **€2,000 order overrun** and the **30 units without receipt evidence** to their respective records. A reviewer can inspect the policy, draft a clarification and record a decision without sending money or touching a live ERP.

![ProcureMind investigation showing the source fields, three-way match and reviewer controls](docs/investigation.png)

[Sample German invoice](web/invoice.pdf) · [Measured predictions](web/results.json) · [Architecture](ARCHITECTURE.md) · [Security boundaries](SECURITY.md)

## Did fine-tuning earn a place in the workflow?

I trained 92,160 adapter parameters on SmolLM2-135M-Instruct, selected a checkpoint on validation data, reloaded it and compared seven approaches on the same 48 bilingual synthetic cases.

![Evaluation laboratory with seven measured experiments, a confusion matrix and individual predictions](docs/laboratory.png)

| Experiment | Macro F1 | Critical recall | Median ms | P95 ms |
|---|---:|---:|---:|---:|
| Business rules | 1.000 | 100.0% | 0.0002 | 0.000 |
| Logistic regression | 0.918 | 95.8% | 0.1409 | 0.162 |
| Base LLM | 0.100 | 0.0% | 20.5885 | 43.207 |
| Few-shot LLM | 0.205 | 12.5% | 44.8191 | 131.707 |
| RAG | 0.100 | 0.0% | 22.3417 | 72.606 |
| LoRA | 0.370 | 45.8% | 21.6383 | 37.539 |
| LoRA + RAG | 0.374 | 45.8% | 23.0702 | 32.917 |

**The simplest approach won.** LoRA improved macro F1 from 0.100 to 0.370. Character TF-IDF with logistic regression reached 0.918. The rules have a built-in advantage because the generator encodes those same rules. This small experiment measures classification from normalized differences, not general invoice understanding.

A useful failure surfaced in the live demo. The adapter called the sample a price issue even though both unit prices were €100. The review screen kept the quantity discrepancy and its supporting records intact. No model can approve a payment.

[Read the experiment design and limitations](EXPERIMENT_PLAN.md) · [Inspect the training code](bench.py)

## Run locally

For authorized use under the [rights notice](LICENSE). Tested on Apple Silicon with Python 3.12, uv, Node 24, npm and Make. No SAP account, paid API or GPU service required.

```sh
make setup
make verify
make demo
```

Open [the overview](http://127.0.0.1:8117/), [the investigation](http://127.0.0.1:8117/workspace.html) or [the model lab](http://127.0.0.1:8117/workspace.html#lab). On the overview, try 100 billed units to see why a matching order can still leave 10 units without receipt evidence. The investigation processes the bundled invoice. Select a field to highlight its source row on the rendered PDF. Filter the audit timeline by event type or search for an invoice, case or note. In the lab, choose an individual case to compare all seven stored predictions. Select a model name to inspect its confusion matrix, language scores and errors. Stop the demo before running verification again because both use port 4104.

```sh
make train-lora
```

This downloads a pinned [Apache-2.0 base checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), reruns the baselines and training, and replaces the local results. The optional invoice prediction works after training. Model files and review history stay local. The checked-in report supports inspection without a download. Hardware and library differences can change timings and predictions.

## Scope

Local SAP CAP 9 serves synthetic purchase orders and goods receipts through read-only OData V4. FastAPI extracts a single German text-PDF layout, uses decimal arithmetic and selects fictional policy clauses by rule. The experiment uses a separate minimal retrieval baseline. All records are fictional. No certification, SAP affiliation, live deployment or production readiness is implied.

[Design study](docs/design/REFERENCES.md) · [Roadmap](ROADMAP.md) · [Implementation status](IMPLEMENTATION_STATUS.md) · [Copyright and permissions](LICENSE)

**#SAPCAP #OData #FastAPI #PyTorch #LoRA #PEFT #RAG #MachineLearning #Procurement #ResponsibleAI**

© 2026 Marsel Otska. All rights reserved. Prior written permission is required for reuse, subject to applicable law and GitHub's terms.
