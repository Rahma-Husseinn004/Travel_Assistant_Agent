"""Minimal terminal client: shows the trace and handles HITL pauses.  python scripts/chat_cli.py"""
import uuid

import _path  # noqa: F401

from egypt_travel.graph.builder import make_app
from egypt_travel.runner import run_turn

if __name__ == "__main__":
    graph, _ = make_app()
    thread, paused = f"cli-{uuid.uuid4().hex[:6]}", None
    print("Rehla, Egypt Travel Intelligence - type 'quit' to exit")
    while True:
        text = input("\nyou> " if not paused else "reviewer> ").strip()
        if text in {"quit", "exit"}:
            break
        show = lambda e: print(f"   · {e['node']:<22}{e.get('ms', 0):>6} ms  {e['detail'][:110]}")
        r = run_turn(graph, thread, resume=text, on_event=show) if paused else run_turn(graph, thread, text, on_event=show)
        paused = r.status == "paused"
        if paused:
            i = r.interrupt
            print("\n[PAUSED]", i["question"] if i["type"] == "clarification" else i["draft"])
            if i["type"] == "itinerary_review":
                print("\nReply 'approve', 'reject', or describe the changes you want.")
        else:
            print("\nassistant>", r.answer)
