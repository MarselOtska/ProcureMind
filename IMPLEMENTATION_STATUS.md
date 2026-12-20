# Local research prototype

Verified locally with a German single-page fixture, a CAP order and receipt, decimal reconciliation, policy selection, a decision log, optional LoRA inference and seven measured classifier variants. The interface uses browser-native HTML, JS and CSS. Run screenshots.py with the demo running and Chrome installed for a browser smoke test that adds synthetic audit entries and updates the screenshots.

The PDF view reconstructs text. It does not render the original layout. Uploads assume one supplier, one line and the sample field names. Negative variances alone are treated as partial deliveries. The policy lookup is a fixed map. The model lab compares a constrained classifier and a tiny lexical retrieval index.

Outstanding work includes OCR and XML, duplicate and historical anomaly detection, multilabel training, broader multilingual evaluation, hybrid policy retrieval, MCP, MLflow, production authorization, SAPUI5, CI, deployment packaging, BTP and AI Core integration, a marketing site and the recorded demo. No production service was contacted.
