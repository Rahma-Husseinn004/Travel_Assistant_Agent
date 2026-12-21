"""Small façade used by the UI, CLI, notebook and evaluation: send a turn / resume a paused thread."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from langgraph.types import Command

from .graph.state import new_turn


@dataclass
class TurnResult:
    status: str                      # "done" | "paused"
    answer: str = ""
    interrupt: Optional[dict] = None
    latency_s: float = 0.0
    state: dict = field(default_factory=dict)

    @property
    def trace(self) -> list[dict]:
        return self.state.get("trace", [])


def run_turn(graph, thread_id: str, text: str | None = None, resume: Any = None,
             on_event: Callable[[dict], None] | None = None) -> TurnResult:
    """Stream one turn (or resume a paused one). `on_event` receives each trace event live."""
    cfg = {"configurable": {"thread_id": thread_id}}
    payload = Command(resume=resume) if resume is not None else new_turn(text or "")
    t0 = time.perf_counter()
    for chunk in graph.stream(payload, cfg, stream_mode="updates"):
        for node, update in chunk.items():
            if node == "__interrupt__" or not update or on_event is None:
                continue
            for ev in update.get("trace", []):
                on_event(ev)
    latency = time.perf_counter() - t0
    snap = graph.get_state(cfg)
    if snap.next:
        return TurnResult("paused", interrupt=snap.tasks[0].interrupts[0].value, latency_s=latency, state=snap.values)
    return TurnResult("done", answer=snap.values.get("answer", ""), latency_s=latency, state=snap.values)


def pending_interrupt(graph, thread_id: str) -> Optional[dict]:
    snap = graph.get_state({"configurable": {"thread_id": thread_id}})
    return snap.tasks[0].interrupts[0].value if snap.next and snap.tasks and snap.tasks[0].interrupts else None
