"""LLM / embedding factories and a robust structured-output wrapper.

Free/open models (e.g. GPT-OSS on Groq) sometimes answer in plain text instead of calling the
schema tool, or send `null` for list fields. Groq rejects such generations with the error code
`tool_use_failed`; `RobustStructured` re-asks with a firm reminder instead of crashing the graph.
"""
from __future__ import annotations

import hashlib
import math
import re

from langchain_core.embeddings import Embeddings
from langchain_core.messages import HumanMessage

from .config import Settings


def make_llms(s: Settings):
    """Return (llm, creative_llm): a deterministic model for routing/grading/extraction and a
    slightly creative (and usually larger) model for answers and itineraries."""
    import os
    need = {"openai": "OPENAI_API_KEY", "groq": "GROQ_API_KEY"}.get(s.llm_provider)
    if need and not os.getenv(need):
        raise RuntimeError(f"LLM_PROVIDER={s.llm_provider} but {need} is not set. Add it to .env "
                           "(see .env.example) or use LLM_PROVIDER=mock for an offline demo.")
    if s.llm_provider == "openai":
        from langchain_openai import ChatOpenAI
        return (ChatOpenAI(model=s.openai_fast_model, temperature=0, max_retries=4),
                ChatOpenAI(model=s.openai_model, temperature=0.4, max_retries=4))
    if s.llm_provider == "groq":
        from langchain_groq import ChatGroq
        kw = {"max_retries": 6}
        if "gpt-oss" in s.groq_fast_model:
            kw["reasoning_effort"] = "low"
        fast = ChatGroq(model=s.groq_fast_model, temperature=0, **kw)
        kw = {"max_retries": 6, **({"reasoning_effort": "low"} if "gpt-oss" in s.groq_model else {})}
        return fast, ChatGroq(model=s.groq_model, temperature=0.4, **kw)
    if s.llm_provider == "mock":
        from .mock_llm import MockLLM
        return MockLLM(), MockLLM()
    raise ValueError(f"Unknown LLM_PROVIDER '{s.llm_provider}' (use openai | groq | mock)")


def make_embeddings(s: Settings) -> Embeddings:
    kind = s.resolved_embeddings_provider()
    if kind == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model=s.openai_embed_model)
    if kind == "huggingface":
        from langchain_huggingface import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(model_name=s.hf_embed_model, encode_kwargs={"normalize_embeddings": True})
    if kind == "hash":
        return HashEmbeddings()
    raise ValueError(f"Unknown EMBEDDINGS_PROVIDER '{kind}'")


class HashEmbeddings(Embeddings):
    """Dependency-free bag-of-words embeddings for tests/CI and offline demos (not for real use)."""
    dim = 384

    def _embed(self, text: str) -> list[float]:
        v = [0.0] * self.dim
        for w in re.findall(r"\w+", text.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]

    def embed_documents(self, texts):
        return [self._embed(t) for t in texts]

    def embed_query(self, text):
        return self._embed(text)


class RobustStructured:
    """`model.with_structured_output(schema)` + retries on malformed / missing tool calls."""

    def __init__(self, schema, model, retries: int = 2):
        self.schema, self.retries = schema, retries
        self.runnable = model.with_structured_output(schema, method="function_calling")

    def invoke(self, messages):
        msgs = list(messages)
        for attempt in range(self.retries + 1):
            try:
                out = self.runnable.invoke(msgs)
                if out is None:
                    raise ValueError("tool_use_failed: empty structured output")
                return out
            except Exception as e:  # noqa: BLE001 - provider SDKs raise different classes
                msg = str(e)
                retryable = "tool_use_failed" in msg or "validation" in msg.lower() or "did not call a tool" in msg
                if not retryable or attempt == self.retries:
                    raise
                msgs = msgs + [HumanMessage(
                    f"Do NOT answer in plain text. Respond ONLY by calling the `{self.schema.__name__}` tool "
                    "with valid arguments: use null for unknown values and [] for empty lists.")]


def structured(schema, model) -> RobustStructured:
    return RobustStructured(schema, model)
