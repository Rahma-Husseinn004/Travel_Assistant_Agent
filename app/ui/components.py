"""Reusable HTML pieces of the Rehla design (rendered with st.markdown)."""
from __future__ import annotations

import html
import re

import streamlit as st

from .illustrations import ill, scene_for_place
from .theme import BAD, NILE, OK, WARN

ICONS = {
    "check": '<path d="m5 12.5 4.5 4.5L19 7"/>',
    "alert": '<path d="M12 3 2.5 20h19z"/><path d="M12 10v4M12 17.5v.1"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "car": '<path d="M5 16V11l2-5h10l2 5v5z"/><circle cx="8" cy="16.5" r="1.8"/><circle cx="16" cy="16.5" r="1.8"/>',
    "plane": '<path d="M2.5 13.5 21 6l-4 13-4.5-5-5 2.5z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}

EYE = ('<svg width="40" height="40" viewBox="0 0 120 120"><circle cx="60" cy="60" r="58" fill="#24525C"/>'
       '<path d="M18 58 Q60 28 102 58 Q60 82 18 58 Z" fill="none" stroke="#C49A48" stroke-width="6"/>'
       '<circle cx="60" cy="56" r="10" fill="#C49A48"/><path d="M22 42 Q60 14 100 36" fill="none" stroke="#C49A48" stroke-width="6"/>'
       '<path d="M52 72 L47 98" stroke="#C49A48" stroke-width="6"/><path d="M68 72 Q80 92 92 94 Q100 90 95 83" fill="none" stroke="#C49A48" stroke-width="6"/></svg>')
ANKH = ('<svg width="34" height="34" viewBox="0 0 120 120"><ellipse cx="60" cy="32" rx="18" ry="24" fill="none" stroke="#173B43" stroke-width="8"/>'
        '<path d="M60 56 L60 114" stroke="#173B43" stroke-width="10"/><path d="M28 66 L92 66" stroke="#C49A48" stroke-width="10"/></svg>')

ROUTE_LABELS = {"guide_qa": "Answered from travel guides", "facts_lookup": "Looked up site facts",
                "trip_plan": "Trip planning", "general_chat": "Conversation", "out_of_scope": "Outside Egypt travel"}

STEP_LABELS = {
    "router": "Chose a path", "general_chat": "Replied", "out_of_scope": "Declined politely",
    "facts_lookup": "Looked up the site catalog", "retrieve": "Searched the travel guides",
    "grade_documents": "Checked the sources", "rewrite_query": "Rewrote the search", "generate_answer": "Wrote an answer",
    "grade_answer": "Fact-checked the answer", "extract_requirements": "Read the trip needs",
    "prepare_clarification": "Prepared a question", "ask_clarification": "Waited for your reply",
    "plan_itinerary": "Drafted the itinerary", "validate_itinerary": "Checked time, distance and budget",
    "render_itinerary": "Wrote up the plan", "human_review": "Waited for your review", "finalize": "Delivered",
}


def esc(x) -> str:
    return html.escape(str(x))


def H(markup: str):
    """Render compact HTML (newlines removed, so Markdown never turns indentation into code blocks)."""
    st.markdown(re.sub(r"\n\s*", "", markup), unsafe_allow_html=True)


def icon(name, size=18, color="currentColor", sw=2.0):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};'
            f'stroke-linecap:round;stroke-linejoin:round;flex:none">{ICONS[name]}</svg>')


def chip(text, kind=""):
    return f'<span class="nb-chip {kind}">{esc(text)}</span>'


def header(title, sub, waiting: str | None = None):
    status = (f'<div class="nb-status wait"><i></i>{esc(waiting)}</div>' if waiting
              else '<div class="nb-status"><i></i>Ready</div>')
    H(f'<div class="nb-top"><div><div class="nb-title">{esc(title)}</div><div class="nb-sub">{esc(sub)}</div></div>{status}</div>')


def steps(active: int, waiting: bool = False):
    names = ["Your preferences", "Draft the plan", "Check it", "Your review"]
    out = ""
    for i, n in enumerate(names, 1):
        cls = "on" if i == active else ("done" if i < active else "")
        if i == active and waiting:
            cls += " wait"
        mark = icon("check", 14, NILE, 2.6) if i < active else str(i)
        out += f'<div class="nb-step {cls}"><b>{mark}</b>{n}</div>' + ('<div class="nb-stepline"></div>' if i < 4 else "")
    H(f'<div class="nb-steps">{out}</div>')


# ---------------------------------------------------------------- trace ("Nile route")
def stop_kind(e: dict, seen: dict) -> str:
    n = e["node"]
    seen[n] = seen.get(n, 0) + 1
    detail = str(e.get("detail", ""))
    if n in ("ask_clarification", "human_review"):
        return "pause"
    if n == "router":
        return "route"
    if n == "rewrite_query" or (n == "plan_itinerary" and detail.startswith("revision")) or (n == "generate_answer" and seen[n] > 1):
        return "loop"
    if n == "validate_itinerary":
        return "bad" if e.get("errors") else "ok"
    return ""


def trace_html(events: list[dict]) -> str:
    seen: dict = {}
    rows = ""
    for e in events:
        if e["node"] == "user":
            continue
        k = stop_kind(e, seen)
        label = STEP_LABELS.get(e["node"], e["node"]) + (" (retry)" if k == "loop" else "")
        ms = e.get("ms", 0)
        ms_txt = f"{ms / 1000:.1f} s" if ms >= 1000 else f"{ms} ms"
        rows += (f'<div class="nb-stop {k}"><div class="dot"></div><div class="w"><b>{esc(label)}</b> '
                 f'<span class="n">{esc(e["node"])}</span><div class="n">{esc(str(e.get("detail", ""))[:180])}</div></div>'
                 f'<div class="ms">{ms_txt}</div></div>')
    return f'<div class="nb-nile"><div class="line"></div>{rows}</div>'


def run_meta(state: dict, events: list[dict], latency: float) -> str:
    intent = state.get("intent")
    names = [e["node"] for e in events]
    chips = [chip(ROUTE_LABELS.get(intent, intent or "?"), "route")]
    sources = sorted({d.metadata.get("source") for d in state.get("documents") or [] if hasattr(d, "metadata")})
    chips += [chip(s, "mist") for s in sources[:3]] + ([chip(f"+{len(sources) - 3}", "mist")] if len(sources) > 3 else [])
    rew = names.count("rewrite_query")
    regen = max(0, names.count("generate_answer") - 1)
    rep = sum(1 for e in events if e["node"] == "plan_itinerary" and str(e.get("detail", "")).startswith("revision"))
    for n, word in [(rew, "search rewritten"), (regen, "answer rewritten"), (rep, "plan repaired")]:
        if n:
            chips.append(chip(f"{word} {n}×", "warn"))
    steps_n = len([e for e in events if e["node"] != "user"])
    return "".join(chips) + f'<span class="nb-muted"> {steps_n} steps in {latency:.1f} s</span>'


# ---------------------------------------------------------------- itinerary pieces
def day_rail_html(days: list[dict], places: dict, max_hours: float) -> str:
    out = ""
    scale = max_hours * 1.4
    for d in days:
        hrs = float(d.get("estimated_hours") or 0)
        over = hrs > max_hours
        bar = (f'<div class="nb-bar"><div class="f{" over" if over else ""}" style="width:{min(hrs / scale, 1) * 100:.0f}%"></div>'
               f'<div class="lim" style="left:{max_hours / scale * 100:.1f}%"></div></div>')
        hrs_txt = f'<span style="color:{BAD};font-weight:700">{hrs:.1f} h, too long</span>' if over else f"{hrs:.1f} h of {max_hours:.0f} h"
        move = ""
        if d.get("transfer"):
            mode = "plane" if "->" in d["transfer"] and any(c in d["transfer"] for c in ("Aswan", "Luxor", "Hurghada", "Sharm")) and "Cairo" in d["transfer"] else "car"
            move = f'<div class="nb-move">{icon(mode, 16)}{esc(d["transfer"].replace("->", "to"))}</div>'
        acts = ""
        for pid in d.get("place_ids") or []:
            p = places.get(pid)
            if not p:
                continue
            price = "Free" if not p["price_egp"] else f'{p["price_egp"]:,} EGP'
            acts += (f'<div class="nb-act"><div class="th">{ill(scene_for_place(p), 50, 8)}</div><div style="flex:1">'
                     f'<div class="nm">{esc(p["name"])}</div><div class="nb-muted">about {p["visit_hours"]:g} h, {esc(p["open"])}</div></div>'
                     f'<div class="pr nb-tab">{price}</div></div>')
        if not acts and not move:
            acts = '<div class="nb-muted" style="margin-top:8px">Free day</div>'
        note = f'<div class="nb-muted" style="margin-top:8px">{esc(d["notes"])}</div>' if d.get("notes") else ""
        out += (f'<div class="nb-day"><div class="nb-dayhead"><div class="nb-dayname">Day {d.get("day")}, {esc(d.get("base_city", ""))}</div>'
                f'{bar}<div class="nb-hrs">{hrs_txt}</div></div>{move}{acts}{note}</div>')
    return out


def check_html(kind, title, detail):
    ic = {"ok": ("check", OK), "warn": ("alert", WARN), "bad": ("x", BAD)}[kind]
    return (f'<div class="nb-check {kind}">{icon(ic[0], 18, ic[1], 2.4)}<div><div class="t">{esc(title)}</div>'
            f'<div class="d">{esc(detail)}</div></div></div>')


def checks_html(issues: list[dict], cost: dict, budget, first_draft_issues: list[str]) -> str:
    groups = {"Time": {"overloaded", "day_count"}, "Distance": {"far_apart", "wrong_city", "missing_transfer", "teleport"},
              "Budget": {"over_budget"}}
    ok_text = {"Time": "Every day fits in the daily limit.", "Distance": "Each day's sights are close together.",
               "Budget": (f"About {budget - cost.get('total_usd', 0):,.0f} USD to spare." if budget else "No budget was given.")}
    out = ""
    for g, types in groups.items():
        hits = [i for i in issues if i["type"] in types]
        if not hits:
            out += check_html("ok", f"{g} passed", ok_text[g])
        for i in hits:
            out += check_html("bad" if i["severity"] == "error" else "warn",
                              f"{g} {'problem' if i['severity'] == 'error' else 'warning'}", i["message"])
    for i in issues:
        if not any(i["type"] in t for t in groups.values()):
            out += check_html("bad" if i["severity"] == "error" else "warn", "Note", i["message"])
    if first_draft_issues:
        fixed = "; ".join(m.rstrip(".") for m in first_draft_issues[:2])
        more = f" and {len(first_draft_issues) - 2} more" if len(first_draft_issues) > 2 else ""
        out += check_html("warn", "Fixed before you saw it", f"{fixed}{more}.")
    return out


def cost_html(cost: dict, budget) -> str:
    total = cost.get("total_usd", 0)
    pct = min(total / budget, 1) * 100 if budget else 0
    over = budget and total > budget * 1.05
    bar = (f'<div style="height:8px;background:#EFE5D4;border-radius:4px;margin:8px 0"><div style="width:{pct:.0f}%;height:8px;'
           f'border-radius:4px;background:{BAD if over else NILE}"></div></div>' if budget else "")
    of = f'<span class="nb-muted">of {budget:,.0f} USD</span>' if budget else ""
    return (f'<div class="nb-h">Estimated cost per person</div><div style="display:flex;align-items:baseline;gap:8px">'
            f'<div style="font-size:32px;font-weight:700;color:{BAD if over else NILE}" class="nb-tab">{total:,} USD</div>{of}</div>{bar}'
            f'<div class="nb-tab" style="display:grid;grid-template-columns:1fr auto;gap:5px 10px;font-size:13px">'
            f'<span class="nb-muted">Site tickets</span><b>{cost.get("tickets_usd", 0):,} USD</b>'
            f'<span class="nb-muted">Transfers</span><b>{cost.get("transfers_usd", 0):,} USD</b>'
            f'<span class="nb-muted">Hotels, food, local transport ({esc(cost.get("style", "mid"))})</span><b>{cost.get("daily_usd", 0):,} USD</b></div>')


def place_card_html(p: dict) -> str:
    price = "Free" if not p["price_egp"] else f'{p["price_egp"]:,} EGP'
    tags = "".join(chip(t) for t in p["tags"][:2])
    return (f'{ill(scene_for_place(p), 118, 10)}<div class="nb-place-name">{esc(p["name"])}</div>'
            f'<div class="nb-muted">{esc(p["city"])}</div><div style="margin:6px 0 2px">{tags}</div>'
            f'<div style="font-size:13px" class="nb-tab"><b>{price}</b><span class="nb-muted">, about {p["visit_hours"]:g} h</span></div>')
