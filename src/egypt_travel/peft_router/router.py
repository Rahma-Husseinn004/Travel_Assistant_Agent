"""Inference wrapper for the LoRA intent router used by the hybrid routing mode."""
from __future__ import annotations

import json
from pathlib import Path

from ..config import Settings
from .dataset import LABELS


class LoRARouter:
    def __init__(self, adapter_dir: Path, base_model: str | None = None):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        adapter_dir = Path(adapter_dir)
        meta_file = adapter_dir / "training_meta.json"
        meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
        base_model = base_model or meta.get("base_model")
        self.labels = meta.get("labels", LABELS)
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(adapter_dir)
        base = AutoModelForSequenceClassification.from_pretrained(
            base_model, num_labels=len(self.labels), id2label=dict(enumerate(self.labels)),
            label2id={lab: i for i, lab in enumerate(self.labels)})
        self.model = PeftModel.from_pretrained(base, adapter_dir).merge_and_unload().to(self.device).eval()

    def predict(self, text: str) -> tuple[str, float]:
        with self.torch.no_grad():
            enc = self.tok(text, return_tensors="pt", truncation=True, max_length=64).to(self.device)
            probs = self.torch.softmax(self.model(**enc).logits, -1)[0]
        i = int(probs.argmax())
        return self.labels[i], float(probs[i])


def try_load_router(s: Settings):
    """Return a LoRARouter if an adapter exists and torch/peft are installed, else None (LLM routing)."""
    if not (Path(s.adapter_dir) / "adapter_config.json").exists():
        print(f"[router] no LoRA adapter at {s.adapter_dir} - using the LLM router. Train one with scripts/train_lora_router.py")
        return None
    try:
        return LoRARouter(s.adapter_dir, s.peft_base_model)
    except ImportError as e:
        print(f"[router] PEFT dependencies missing ({e}); install requirements-peft.txt. Using the LLM router.")
        return None
