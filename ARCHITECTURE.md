Python handles decimal reconciliation, policy lookup and local review storage. CAP exposes synthetic ERP records. Offline training publishes reports for the web client.

```mermaid
flowchart LR
  UI[Browser] --> API[FastAPI on loopback]
  API --> PDF[PDF text extraction]
  API -->|OData V4| CAP[SAP CAP]
  CAP --> ERP[(Synthetic SQLite)]
  API --> Rules[Decimal checks and policy map]
  API --> Review[(Local review log)]
  API -->|Optional| Adapter[Reloaded LoRA]
  Bench[Offline evaluation] --> Adapter
  Bench --> Report[Measured JSON report]
  Report --> UI
```

CAP loads CSV fixtures into memory on startup. Inspect the [service metadata](http://127.0.0.1:4104/procurement/$metadata) while running the demo. These entities are specific to this application. Connecting S/4HANA would require verified tenant schemas, user-scoped credentials and an authorized adapter.

The API stores an investigation snapshot before accepting a review. A SQLite write transaction checks the case and rejects a second decision. Reloading the sample creates a new investigation. Review notes are excluded from the training pipeline.
