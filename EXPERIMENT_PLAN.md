Freeze bilingual supplier-disjoint cases. Compare rules, TF-IDF and constrained next-token classification before and after LoRA. Score macro F1 and critical recall separately from policy retrieval.

## ProcureBench pilot 01

Seed 42 generates 192 training, 32 validation and 48 test rows, balanced across four classes and two languages. Each split uses a different supplier namespace, delimiter and field rotation. Supplier IDs are excluded from prompts. Scenario logic is shared across splits. All examples are synthetic, derived from integer units and whole-euro prices. The generators do not represent real error prevalence or natural language diversity. No independent human adjudication was conducted.

The model sees billed units and price, order quantity delta, unit price delta and receipt delta. Missing receipts appear as a question mark. The rules use the equivalent numeric deltas. Targets never enter the prompt except for four training examples in the few-shot variant. The retrieval condition appends the top character TF-IDF match from four short English hints. It does not evaluate grounded answer generation or hybrid search.

The classifier chooses among four next-token logits. Only query and value projections in the final six layers receive LoRA adapters. Rank 8, alpha 16, dropout 0.05, AdamW at 0.001, batch size 8, gradient clipping at 1.0. Three epochs took 12.43 seconds on MPS including validation and checkpoint writes. Epoch 2 achieved the highest validation macro F1 at 0.456. The saved adapter was reloaded before scoring. The random seed is fixed but accelerator kernels can vary.

Macro F1 weights the four classes equally. Critical recall averages quantity and missing-receipt recall. The matrix uses actual rows and predicted columns. Latencies time one local prediction at a time including tokenization and any retrieval, excluding model load and document extraction. Energy and financial costs were not measured.

The selected adapter mislabeled 10 of 12 quantity cases as price. The 0.004 macro F1 change with retrieval is too small to establish a benefit. Keep the financial checks authoritative. A future study should freeze independent scenario families, include partial deliveries and simultaneous exceptions, and measure retrieval separately with annotated policy evidence.
