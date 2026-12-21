"""Build (or rebuild) the Chroma index from data/. Run again after changing the embedding model."""
import _path  # noqa: F401

from egypt_travel.catalog import Catalog
from egypt_travel.config import settings
from egypt_travel.ingestion.index import build_vectorstore
from egypt_travel.llm import make_embeddings

if __name__ == "__main__":
    catalog = Catalog.load(settings.data_dir)
    emb = make_embeddings(settings)
    vs = build_vectorstore(settings, emb, catalog)
    n = vs._collection.count() if hasattr(vs, "_collection") else len(vs.store)
    print(f"Indexed {n} vectors into {settings.chroma_dir} "
          f"(embeddings: {settings.resolved_embeddings_provider()})")
    for d in vs.similarity_search("How many days do I need in Luxor?", k=3):
        print(" -", d.metadata["source"], "|", d.page_content[:80].replace("\n", " "))
