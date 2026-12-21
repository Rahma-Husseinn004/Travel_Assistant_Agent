"""Central configuration. Every value can be overridden from the environment / `.env`."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=True)   # .env wins over stale variables in the session

ROOT = Path(__file__).resolve().parents[2]


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


@dataclass
class Settings:
    # ---- providers -------------------------------------------------------------
    llm_provider: str = field(default_factory=lambda: _env("LLM_PROVIDER", "groq").lower())  # openai | groq | mock
    embeddings_provider: str = field(default_factory=lambda: _env("EMBEDDINGS_PROVIDER", "").lower())  # openai | huggingface | hash
    openai_model: str = field(default_factory=lambda: _env("OPENAI_MODEL", "gpt-4o-mini"))
    openai_fast_model: str = field(default_factory=lambda: _env("OPENAI_FAST_MODEL", "gpt-4o-mini"))
    openai_embed_model: str = field(default_factory=lambda: _env("OPENAI_EMBED_MODEL", "text-embedding-3-small"))
    groq_model: str = field(default_factory=lambda: _env("GROQ_MODEL", "openai/gpt-oss-120b"))
    groq_fast_model: str = field(default_factory=lambda: _env("GROQ_FAST_MODEL", "openai/gpt-oss-20b"))
    hf_embed_model: str = field(default_factory=lambda: _env(
        "HF_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))

    # ---- paths -----------------------------------------------------------------
    data_dir: Path = field(default_factory=lambda: Path(_env("DATA_DIR", str(ROOT / "data"))))
    chroma_dir: Path = field(default_factory=lambda: Path(_env("CHROMA_DIR", str(ROOT / ".chroma"))))
    vector_store: str = field(default_factory=lambda: _env("VECTOR_STORE", "chroma").lower())  # chroma | memory
    saved_trips_db: Path = field(default_factory=lambda: Path(_env("SAVED_TRIPS_DB", str(ROOT / ".saved_trips.sqlite"))))
    checkpoint_db: Path = field(default_factory=lambda: Path(_env("CHECKPOINT_DB", str(ROOT / ".checkpoints.sqlite"))))
    adapter_dir: Path = field(default_factory=lambda: Path(_env("LORA_ADAPTER_DIR", str(ROOT / "artifacts" / "lora_intent_router"))))
    peft_base_model: str = field(default_factory=lambda: _env("PEFT_BASE_MODEL", "distilbert-base-uncased"))

    # ---- routing ---------------------------------------------------------------
    router_backend: str = field(default_factory=lambda: _env("ROUTER_BACKEND", "llm"))  # llm | hybrid
    lora_confidence: float = 0.80

    # ---- self-correction loops & HITL --------------------------------------------
    max_retrieval_retries: int = 2   # query rewrites before giving up
    min_relevant_docs: int = 2       # evaluator threshold for retrieved chunks
    max_answer_retries: int = 1      # regenerations when the answer is not grounded
    max_plan_revisions: int = 2      # automatic itinerary repairs
    max_clarifications: int = 2      # HITL clarification rounds before assuming defaults
    k_simple: int = 4
    k_complex: int = 8

    # ---- itinerary rules ---------------------------------------------------------
    max_day_hours: float = 10.0
    max_intra_day_km: float = 60.0
    egp_per_usd: float = field(default_factory=lambda: float(_env("EGP_PER_USD", "50")))

    def resolved_embeddings_provider(self) -> str:
        if self.embeddings_provider:
            return self.embeddings_provider
        return {"openai": "openai", "mock": "hash"}.get(self.llm_provider, "huggingface")


settings = Settings()
