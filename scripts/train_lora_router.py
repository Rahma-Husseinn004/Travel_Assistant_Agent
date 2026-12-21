"""Train the LoRA intent router (PEFT). Needs requirements-peft.txt; a GPU is optional.

    python scripts/train_lora_router.py --epochs 8
Then set ROUTER_BACKEND=hybrid in .env (or toggle it in the Streamlit sidebar).
"""
import argparse

import _path  # noqa: F401

from egypt_travel.config import settings
from egypt_travel.peft_router.train import train

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--rank", type=int, default=8)
    a = ap.parse_args()
    train(settings, epochs=a.epochs, lr=a.lr, rank=a.rank)
