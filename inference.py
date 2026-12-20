"""Optional local classification, isolated from authoritative checks."""

from functools import lru_cache


@lru_cache(maxsize=1)
def checkpoint():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from peft import PeftModel

    tok = AutoTokenizer.from_pretrained("model", local_files_only=True)
    base = AutoModelForCausalLM.from_pretrained(
        "model", attn_implementation="eager", local_files_only=True
    )
    return (
        torch,
        tok,
        PeftModel.from_pretrained(base, "adapter", local_files_only=True).eval(),
    )


def classify(report):
    if len(report["flags"]) != 1 or report["flags"][0] not in (
        "Quantity",
        "Price",
        "Matched",
        "Receipt missing",
    ):
        return "Outside the four-class experiment"
    torch, tok, model = checkpoint()
    f = report["invoice"]
    from decimal import Decimal

    p = Decimal(f["Einzelpreis"].replace(".", "").replace(",", "."))
    delta = p - Decimal(str(report["order"]["price"]))
    gap = report["overReceipt"]
    text = f"{f['Menge']} x EUR {p:g}. Menge vs Eingang: {gap if gap is not None else '?'} | Menge vs Bestellung: {report['overOrder']} | Preisdifferenz: {delta:g}"
    prompt = (
        "Classify: A match, B excess quantity, C wrong price, D missing receipt.\n"
        + text
        + "\nAnswer:"
    )
    ids = [tok.encode(" " + l, add_special_tokens=False)[0] for l in "ABCD"]
    with torch.no_grad():
        out = model(
            **tok(prompt, return_tensors="pt"), use_cache=False, logits_to_keep=1
        )
        return ["Matched", "Excess quantity", "Price", "Missing receipt"][
            out.logits[0, -1, ids].argmax().item()
        ]
