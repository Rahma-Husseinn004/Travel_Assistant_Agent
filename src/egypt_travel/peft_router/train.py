"""LoRA fine-tuning of a DistilBERT encoder as an intent classifier (PEFT).

Only the low-rank adapters on the attention query/value projections and the new classification
head are trained (~1% of DistilBERT's parameters); the saved adapter is a few MB.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..config import Settings
from .dataset import LABELS, make_dataset

# LoRA target modules per encoder family
TARGETS = {"distilbert": (["q_lin", "v_lin"], ["pre_classifier", "classifier"]),
           "bert": (["query", "value"], ["classifier"]),
           "xlm-roberta": (["query", "value"], ["classifier"])}


def _targets(model_type: str):
    for key, val in TARGETS.items():
        if key in model_type:
            return val
    return ["query", "value"], ["classifier"]


def train(s: Settings, epochs: int = 8, lr: float = 1e-3, rank: int = 8, seed: int = 7) -> dict:
    import numpy as np
    import torch
    from peft import LoraConfig, TaskType, get_peft_model
    from sklearn.metrics import classification_report, f1_score
    from torch.utils.data import DataLoader
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.manual_seed(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = make_dataset(seed=seed)
    split = int(0.85 * len(rows))
    train_rows, val_rows = rows[:split], rows[split:]

    tok = AutoTokenizer.from_pretrained(s.peft_base_model)
    base = AutoModelForSequenceClassification.from_pretrained(
        s.peft_base_model, num_labels=len(LABELS), id2label=dict(enumerate(LABELS)),
        label2id={lab: i for i, lab in enumerate(LABELS)})
    target, save = _targets(base.config.model_type)
    model = get_peft_model(base, LoraConfig(task_type=TaskType.SEQ_CLS, r=rank, lora_alpha=2 * rank,
                                            lora_dropout=0.1, target_modules=target, modules_to_save=save)).to(device)
    trainable, total = model.get_nb_trainable_parameters()
    print(f"trainable params: {trainable:,} / {total:,} ({100 * trainable / total:.2f}%)")

    def collate(batch):
        enc = tok([t for t, _ in batch], padding=True, truncation=True, max_length=64, return_tensors="pt")
        enc["labels"] = torch.tensor([y for _, y in batch])
        return enc

    train_dl = DataLoader(train_rows, batch_size=16, shuffle=True, collate_fn=collate)
    val_dl = DataLoader(val_rows, batch_size=32, collate_fn=collate)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LinearLR(opt, 1.0, 0.1, total_iters=epochs * len(train_dl))

    def evaluate():
        model.eval()
        preds, gold = [], []
        with torch.no_grad():
            for b in val_dl:
                b = {k: v.to(device) for k, v in b.items()}
                preds += model(**b).logits.argmax(-1).tolist()
                gold += b["labels"].tolist()
        return np.array(preds), np.array(gold)

    history = []
    for ep in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for b in train_dl:
            b = {k: v.to(device) for k, v in b.items()}
            loss = model(**b).loss
            loss.backward()
            opt.step(); sched.step(); opt.zero_grad()
            total_loss += loss.item()
        p, g = evaluate()
        history.append({"epoch": ep, "loss": total_loss / len(train_dl), "val_acc": float((p == g).mean()),
                        "val_macro_f1": float(f1_score(g, p, average="macro"))})
        print(f"epoch {ep}: loss {history[-1]['loss']:.3f} | val acc {history[-1]['val_acc']:.3f} "
              f"| macro-F1 {history[-1]['val_macro_f1']:.3f}")

    p, g = evaluate()
    report = classification_report(g, p, labels=list(range(len(LABELS))), target_names=LABELS, zero_division=0)
    print(report)
    out = Path(s.adapter_dir)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    meta = {"base_model": s.peft_base_model, "labels": LABELS, "rank": rank, "epochs": epochs,
            "trainable_params": trainable, "total_params": total, "history": history}
    (out / "training_meta.json").write_text(json.dumps(meta, indent=1))
    size_kb = sum(f.stat().st_size for f in out.glob("adapter_model.*")) / 1024
    print(f"adapter saved to {out} ({size_kb:.0f} KB)")
    return meta
