"""Structured knowledge: places catalog, intercity transfers, day-trip areas and daily costs."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Catalog:
    places: dict[str, dict]
    transfers: dict[tuple[str, str], tuple[float, float, str]]
    day_trip_from: dict[str, str]
    daily_cost_usd: dict[str, float]

    @classmethod
    def load(cls, data_dir: Path) -> "Catalog":
        places = {p["id"]: p for p in json.loads((data_dir / "places.json").read_text(encoding="utf-8"))}
        t = json.loads((data_dir / "transfers.json").read_text(encoding="utf-8"))
        transfers = {(r["from"], r["to"]): (r["hours"], r["usd"], r["mode"]) for r in t["transfers"]}
        return cls(places, transfers, t["day_trip_from"], t["daily_cost_usd"])

    def area_of(self, cities) -> set[str]:
        """Cities you may sleep in for these destinations: the cities themselves, plus the base you need for a
        day-trip destination (choosing Abu Simbel means staying in Aswan). Sights stay limited to the chosen cities."""
        chosen = {c for c in cities or [] if c}
        return chosen | {self.day_trip_from[c] for c in chosen if c in self.day_trip_from}

    def catalog_text(self, with_details: bool = True, cities=None) -> str:
        only = set(cities) if cities else None          # strict: sights in the chosen cities only
        rows = [p for p in self.places.values() if only is None or p["city"] in only]
        if with_details:
            return "\n".join(f"{p['id']} | {p['name']} | {p['city']} | {p['visit_hours']}h | {p['price_egp']}"
                             for p in rows)
        return "\n".join(f"{p['id']} | {p['name']} | {p['city']}" for p in rows)

    def transfers_text(self) -> str:
        return "\n".join(f"{a} <-> {b}: {h} h, ~{usd} USD, {m}" for (a, b), (h, usd, m) in self.transfers.items())
