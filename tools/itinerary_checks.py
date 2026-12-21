"""Deterministic itinerary evaluator: the objective half of the plan -> validate -> repair loop.

The LLM drafts itineraries; these pure-Python checks detect overloaded days, places that are far
apart, missing transfers, wrong cities, budget overruns and coverage gaps. They are reproducible
and cannot hallucinate.
"""
from __future__ import annotations

import math

from ..catalog import Catalog
from ..config import Settings


def haversine_km(a: dict, b: dict) -> float:
    r = 6371.0
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def road_hours(km: float) -> float:
    """Door-to-door estimate: slow city traffic for short hops, highway speed for long ones."""
    return km * 1.3 / (25 if km < 30 else 60)


class ItineraryChecker:
    def __init__(self, catalog: Catalog, settings: Settings):
        self.c, self.s = catalog, settings
        names = {p["city"] for p in catalog.places.values()} | {x for k in catalog.transfers for x in k}
        names |= set(catalog.day_trip_from) | set(catalog.day_trip_from.values())
        self._canon = {n.strip().lower(): n for n in names}

    def canon(self, city):
        """Map any spelling of a known city ('cairo', ' CAIRO ') to its catalog name ('Cairo')."""
        if not isinstance(city, str):
            return city
        return self._canon.get(city.strip().lower(), city.strip())

    def normalize(self, itin: dict, req: dict) -> dict:
        """Fix city capitalisation in place (itinerary) and return a normalised copy of the requirements."""
        for d in itin.get("days") or []:
            if d.get("base_city"):
                d["base_city"] = self.canon(d["base_city"])
            tr = self.parse_transfer(d.get("transfer"))
            if tr:
                d["transfer"] = f"{self.canon(tr[0])} -> {self.canon(tr[1])}"
        req = dict(req)
        if req.get("start_city"):
            req["start_city"] = self.canon(req["start_city"])
        req["must_see_cities"] = [self.canon(c) for c in req.get("must_see_cities") or []]
        return req

    # ---- helpers -------------------------------------------------------------------
    def transfer_info(self, a: str, b: str) -> tuple[float, float, str]:
        if a == b:
            return 0.0, 0, "none"
        t = self.c.transfers
        if (a, b) in t:
            return t[(a, b)]
        if (b, a) in t:
            return t[(b, a)]
        pa = [p for p in self.c.places.values() if p["city"] == a]
        pb = [p for p in self.c.places.values() if p["city"] == b]
        if pa and pb:
            km = haversine_km(pa[0], pb[0])
            return round(road_hours(km), 1), round(km * 0.05), "car (estimated)"
        return 6.0, 50, "unknown (estimated)"

    def same_area(self, a: str, b: str) -> bool:
        d = self.c.day_trip_from
        return a == b or d.get(a) == b or d.get(b) == a

    def auto_fix(self, itin: dict, req: dict) -> list[str]:
        """Add the transfer the planner forgot when the base city changes (a purely mechanical repair)."""
        req = self.normalize(itin, req)
        fixes, chosen = [], set(req.get("must_see_cities") or [])
        if chosen:                                    # sights outside the chosen destinations are dropped
            for d in itin.get("days") or []:
                keep = [pid for pid in d.get("place_ids") or [] if self.c.places.get(pid, {}).get("city", next(iter(chosen))) in chosen]
                for pid in set(d.get("place_ids") or []) - set(keep):
                    fixes.append(f"removed {self.c.places[pid]['name']} ({self.c.places[pid]['city']}, not chosen)")
                d["place_ids"] = keep
        prev = req.get("start_city") or (sorted(chosen)[0] if chosen else "Cairo")
        for d in itin.get("days") or []:
            base = d.get("base_city") or prev
            if not self.parse_transfer(d.get("transfer")) and not self.same_area(base, prev):
                d["transfer"] = f"{prev} -> {base}"
                fixes.append(f"day {d.get('day')} transfer {prev} -> {base}")
            prev = base
        return fixes + self.fit_budget(itin, req)

    STYLES = ["luxury", "mid", "budget"]

    def min_cost(self, itin: dict, req: dict) -> int:
        """Cheapest possible version: budget style, transfers kept, no paid tickets."""
        days = itin.get("days") or []
        n_days = max(len(days), req.get("days") or 0)
        transfers = sum(self.transfer_info(*tr)[1] for d in days if (tr := self.parse_transfer(d.get("transfer"))))
        return round(self.c.daily_cost_usd.get("budget", 40) * n_days + transfers)

    def fit_budget(self, itin: dict, req: dict) -> list[str]:
        """Make the plan fit the budget without an LLM call: first a cheaper travel style (hotels, food, local
        transport), then drop the most expensive tickets, always keeping at least one sight per day."""
        budget = req.get("budget_usd")
        if not budget:
            return []
        limit, fixes = budget * 1.05, []
        style = itin.get("style") or req.get("travel_style") or "mid"
        itin["style"] = style if style in self.STYLES else "mid"
        while self.estimate_cost(itin, req)["total_usd"] > limit and itin["style"] != "budget":
            itin["style"] = self.STYLES[self.STYLES.index(itin["style"]) + 1]
            fixes.append(f"switched to {itin['style']} style ({self.c.daily_cost_usd[itin['style']]} USD/day) to fit "
                         f"the {budget:.0f} USD budget")
        while self.estimate_cost(itin, req)["total_usd"] > limit:
            options = [(self.c.places[pid]["price_egp"], d, pid) for d in itin.get("days") or []
                       if len(d.get("place_ids") or []) > 1
                       for pid in d["place_ids"] if self.c.places.get(pid, {}).get("price_egp", 0) > 0]
            if not options:
                break
            price, d, pid = max(options, key=lambda o: o[0])
            d["place_ids"] = [x for x in d["place_ids"] if x != pid]
            fixes.append(f"dropped {self.c.places[pid]['name']} ({price} EGP) to stay in budget")
        return fixes

    @staticmethod
    def parse_transfer(t: str | None):
        if not t or "->" not in t:
            return None
        a, b = (x.strip() for x in t.split("->", 1))
        return a, b

    def estimate_cost(self, itin: dict, req: dict) -> dict:
        style = itin.get("style") or req.get("travel_style") or "mid"
        days = itin.get("days") or []
        n_days = max(len(days), req.get("days") or 0)
        tickets = sum(self.c.places[pid]["price_egp"] for d in days for pid in (d.get("place_ids") or [])
                      if pid in self.c.places)
        transfers = sum(self.transfer_info(*tr)[1] for d in days if (tr := self.parse_transfer(d.get("transfer"))))
        daily = self.c.daily_cost_usd.get(style, 110) * n_days
        total = tickets / self.s.egp_per_usd + transfers + daily
        return {"style": style, "tickets_usd": round(tickets / self.s.egp_per_usd), "transfers_usd": round(transfers),
                "daily_usd": round(daily), "total_usd": round(total)}

    # ---- main check ----------------------------------------------------------------
    def validate(self, itin: dict, req: dict) -> tuple[list[dict], dict]:  # noqa: C901
        """Return (issues, cost). Each issue: {severity: error|warning, day, type, message}."""
        issues: list[dict] = []
        req = self.normalize(itin, req)

        def add(sev, day, typ, msg):
            issues.append({"severity": sev, "day": day, "type": typ, "message": msg})

        P, s = self.c.places, self.s
        days = itin.get("days") or []
        if req.get("days") and len(days) != req["days"]:
            add("error", None, "day_count", f"Itinerary has {len(days)} days but the trip is {req['days']} days.")

        prev_city = req.get("start_city") or ((req.get("must_see_cities") or ["Cairo"])[0])
        visited, all_ids = [], []
        for d in days:
            n, base = d.get("day"), d.get("base_city") or prev_city
            hours, tr = 0.0, self.parse_transfer(d.get("transfer"))
            if tr:
                hours += self.transfer_info(*tr)[0]
                if not self.same_area(tr[0], prev_city):
                    add("error", n, "teleport", f"Day {n} transfer starts in {tr[0]} but the traveller is in {prev_city}.")
            elif not self.same_area(base, prev_city):
                t_h, _, mode = self.transfer_info(prev_city, base)
                add("error", n, "missing_transfer",
                    f"Day {n} moves from {prev_city} to {base} without a transfer (~{t_h:.1f} h by {mode}).")
                hours += t_h

            places = []
            for pid in d.get("place_ids") or []:
                if pid not in P:
                    add("error", n, "unknown_place", f"Day {n}: '{pid}' is not in the places catalog.")
                    continue
                if pid in all_ids:
                    add("warning", n, "duplicate", f"Day {n}: {P[pid]['name']} is already in the plan.")
                all_ids.append(pid)
                places.append(P[pid])
                hours += P[pid]["visit_hours"]
                if req.get("must_see_cities") and P[pid]["city"] not in req["must_see_cities"]:
                    add("error", n, "outside_cities", f"Day {n}: {P[pid]['name']} is in {P[pid]['city']}, not a chosen city.")
                allowed = [base] + (list(tr) if tr else [])
                if not any(self.same_area(P[pid]["city"], c) for c in allowed):
                    add("error", n, "wrong_city", f"Day {n}: {P[pid]['name']} is in {P[pid]['city']}, not {base}.")
            for a, b in zip(places, places[1:]):
                km = haversine_km(a, b)
                hours += road_hours(km)
                if km > s.max_intra_day_km and a["city"] != b["city"]:
                    add("error" if km > 150 else "warning", n, "far_apart",
                        f"Day {n}: {a['name']} -> {b['name']} is ~{km:.0f} km apart (~{road_hours(km):.1f} h).")
            if hours > s.max_day_hours:
                add("error", n, "overloaded",
                    f"Day {n} needs ~{hours:.1f} h (limit {s.max_day_hours:.0f} h). Move or drop something.")
            elif not places and not tr:
                add("warning", n, "empty_day", f"Day {n} has no activities (fine if it is a rest day).")
            d["estimated_hours"] = round(hours, 1)
            visited += [base] + [p["city"] for p in places] + (list(tr) if tr else [])
            prev_city = base

        tags = {t for pid in all_ids for t in P[pid]["tags"]}
        for interest in req.get("interests") or []:
            if not any(interest.lower() in t or t in interest.lower() for t in tags):
                add("warning", None, "interest_gap", f"No activity matches the interest '{interest}'.")
        chosen = req.get("must_see_cities") or []
        if chosen:
            area = self.c.area_of(chosen) | ({req["start_city"]} if req.get("start_city") else set())
            extra = sorted({d.get("base_city") for d in days if d.get("base_city") and d.get("base_city") not in area})
            if extra:
                add("error", None, "outside_cities",
                    f"The plan goes to {', '.join(extra)}, but the traveller chose only {', '.join(chosen)}. "
                    "Replace those days with places in the chosen cities.")
        for city in chosen:
            if not any(self.same_area(city, v) for v in visited):
                add("error", None, "missing_city", f"Requested city {city} is not in the itinerary.")

        cost = self.estimate_cost(itin, req)
        budget = req.get("budget_usd")
        if budget and cost["total_usd"] > budget * 1.05:
            floor = self.min_cost(itin, req)
            n_days = max(len(days), req.get("days") or 0)
            if floor > budget * 1.05:
                per_day = self.c.daily_cost_usd.get("budget", 40)
                fit_days = max(1, int((budget - (floor - per_day * n_days)) // per_day))
                add("error", None, "budget_impossible",
                    f"{n_days} days cost at least {floor} USD even in budget style ({per_day} USD/day for a basic hotel, "
                    f"food and local transport, plus transfers), but the budget is {budget:.0f} USD. Raise the budget to "
                    f"about {floor} USD or shorten the trip to {fit_days} day{'s' if fit_days > 1 else ''}.")
            else:
                add("error", None, "over_budget",
                    f"Estimated cost {cost['total_usd']} USD exceeds the budget of {budget:.0f} USD "
                    f"(tickets {cost['tickets_usd']}, transfers {cost['transfers_usd']}, daily {cost['daily_usd']}).")
        return issues, cost
