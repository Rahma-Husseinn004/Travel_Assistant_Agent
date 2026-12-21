import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from egypt_travel.config import Settings  # noqa: E402
from egypt_travel.graph.builder import build_graph, make_deps  # noqa: E402
from egypt_travel.mock_llm import reset_counts  # noqa: E402


@pytest.fixture()
def settings(tmp_path):
    return Settings(llm_provider="mock", embeddings_provider="hash", router_backend="llm",
                    chroma_dir=tmp_path / "chroma", checkpoint_db=tmp_path / "cp.sqlite")


@pytest.fixture()
def app(settings):
    reset_counts()
    deps = make_deps(settings, persist_index=False, load_lora=False)
    return build_graph(deps), deps
