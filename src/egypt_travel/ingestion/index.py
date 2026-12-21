"""Ingestion: Markdown guides + places catalog -> chunks -> embeddings -> Chroma."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from ..catalog import Catalog
from ..config import Settings

COLLECTION = "egypt_travel"


def load_guide_chunks(data_dir: Path) -> list[Document]:
    """Split on Markdown headers first (coherent sections), then by size; prefix each chunk with its
    `title > section` path so it stays meaningful on its own (contextual chunk headers)."""
    index = json.loads((data_dir / "guides" / "_index.json").read_text(encoding="utf-8"))
    headers = MarkdownHeaderTextSplitter([("#", "title"), ("##", "section")])
    sizer = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
    chunks = []
    for path in sorted((data_dir / "guides").glob("*.md")):
        meta = index.get(path.stem, {"region": "Egypt", "topic": "general"})
        for sec in sizer.split_documents(headers.split_text(path.read_text(encoding="utf-8"))):
            title, section = sec.metadata.get("title", ""), sec.metadata.get("section", "")
            sec.page_content = f"[{title} > {section}]\n{sec.page_content}"
            sec.metadata.update(source=f"guides/{path.name}", region=meta["region"], topic=meta["topic"], kind="guide")
            chunks.append(sec)
    return chunks


def place_to_document(p: dict, egp_per_usd: float) -> Document:
    text = (f"{p['name']} ({p['city']}). Typical visit: {p['visit_hours']} h. "
            f"Approx. foreign ticket: {p['price_egp']} EGP (~{p['price_egp'] / egp_per_usd:.0f} USD). "
            f"Opening hours: {p['open']}. Tags: {', '.join(p['tags'])}.")
    return Document(page_content=text, metadata={"source": "places.json", "place_id": p["id"],
                                                 "region": p["city"], "topic": "place", "kind": "place"})


def build_documents(s: Settings, catalog: Catalog) -> list[Document]:
    return load_guide_chunks(s.data_dir) + [place_to_document(p, s.egp_per_usd) for p in catalog.places.values()]


def _memory_store(docs, embeddings):
    from langchain_core.vectorstores import InMemoryVectorStore
    return InMemoryVectorStore.from_documents(docs, embeddings)


def _chroma():
    """Import Chroma lazily; None if chromadb (or its opentelemetry dependency) is broken or missing."""
    try:
        from langchain_chroma import Chroma
        return Chroma
    except Exception as e:  # noqa: BLE001 - chromadb can fail with many different import errors
        print(f"[ingestion] Chroma unavailable ({type(e).__name__}: {e}); using the in-memory vector store")
        return None


def build_vectorstore(s: Settings, embeddings: Embeddings, catalog: Catalog, persist: bool = True):
    """(Re)build the index from scratch. Run once via `python scripts/ingest.py` (or after changing
    the embedding model - vectors from different models must never be mixed).
    VECTOR_STORE=memory skips Chroma entirely (rebuilt in seconds at start-up, nothing on disk)."""
    docs = build_documents(s, catalog)
    Chroma = _chroma() if s.vector_store == "chroma" else None
    if Chroma is None:
        return _memory_store(docs, embeddings)
    if persist:
        shutil.rmtree(s.chroma_dir, ignore_errors=True)   # only safe when no client is open (fresh process)
    return Chroma.from_documents(docs, embeddings, collection_name=COLLECTION,
                                 persist_directory=str(s.chroma_dir) if persist else None,
                                 collection_metadata={"hnsw:space": "cosine"})


def load_vectorstore(s: Settings, embeddings: Embeddings, catalog: Catalog):
    """Open the persisted index; build it automatically if it does not exist yet."""
    Chroma = _chroma() if s.vector_store == "chroma" else None
    if Chroma is None:
        return build_vectorstore(s, embeddings, catalog)
    if (s.chroma_dir / "chroma.sqlite3").exists():
        vs = Chroma(collection_name=COLLECTION, embedding_function=embeddings, persist_directory=str(s.chroma_dir))
        if vs._collection.count() > 0:
            return vs
    return build_vectorstore(s, embeddings, catalog)
