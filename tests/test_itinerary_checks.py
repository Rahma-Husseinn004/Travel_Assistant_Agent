from egypt_travel.catalog import Catalog
from egypt_travel.tools.itinerary_checks import ItineraryChecker, haversine_km


def checker(settings):
    return ItineraryChecker(Catalog.load(settings.data_dir), settings)


def test_bad_plan_is_flagged(settings):
    bad = {"days": [
        {"day": 1, "base_city": "Cairo", "transfer": None, "place_ids": ["giza_pyramids", "gem", "khan_el_khalili", "citadel"]},
        {"day": 2, "base_city": "Aswan", "transfer": None, "place_ids": ["abu_simbel", "philae", "karnak"]}]}
    req = {"days": 3, "budget_usd": 150, "travel_style": "mid", "interests": ["diving"], "must_see_cities": None}
    issues, cost = checker(settings).validate(bad, req)
    types = {i["type"] for i in issues}
    assert {"day_count", "overloaded", "missing_transfer", "wrong_city", "far_apart", "over_budget"} <= types
    assert any(i["type"] == "interest_gap" and i["severity"] == "warning" for i in issues)
    assert cost["daily_usd"] == 3 * 110          # requested days, not the shorter plan


def test_good_plan_passes(settings):
    good = {"days": [
        {"day": 1, "base_city": "Cairo", "transfer": None, "place_ids": ["giza_pyramids", "gem"]},
        {"day": 2, "base_city": "Luxor", "transfer": "Cairo -> Luxor", "place_ids": ["luxor_temple"]},
        {"day": 3, "base_city": "Luxor", "transfer": None, "place_ids": ["valley_kings", "hatshepsut", "colossi_memnon"]}]}
    req = {"days": 3, "budget_usd": 800, "travel_style": "mid", "interests": ["history"],
           "must_see_cities": ["Giza", "Luxor"], "start_city": "Cairo"}
    issues, _ = checker(settings).validate(good, req)
    assert not [i for i in issues if i["severity"] == "error"], issues


def test_day_trip_and_none_fields(settings):
    plan = {"days": [{"day": 1, "base_city": "Aswan", "transfer": "Aswan -> Abu Simbel", "place_ids": ["abu_simbel"]}]}
    issues, _ = checker(settings).validate(plan, {"start_city": "Aswan", "interests": None, "must_see_cities": ["Abu Simbel"]})
    assert not [i for i in issues if i["severity"] == "error"], issues


def test_haversine_cairo_luxor():
    assert 480 < haversine_km({"lat": 30.04, "lon": 31.24}, {"lat": 25.69, "lon": 32.64}) < 520


def test_city_names_are_case_insensitive():
    """Regression: the LLM wrote 'cairo' and the checker reported a 6 h 'transfer' from cairo to Cairo."""
    from egypt_travel.catalog import Catalog
    from egypt_travel.config import Settings
    from egypt_travel.tools.itinerary_checks import ItineraryChecker
    s = Settings()
    c = Catalog.load(s.data_dir)
    ids = [p["id"] for p in c.places.values() if p["city"] == "Cairo"][:2]
    itin = {"days": [{"day": 1, "base_city": "cairo", "place_ids": ids[:1]}, {"day": 2, "base_city": "CAIRO", "place_ids": ids[1:]}]}
    req = {"days": 2, "budget_usd": 1200, "interests": [], "must_see_cities": ["cairo"], "start_city": "cairo"}
    issues, _ = ItineraryChecker(c, s).validate(itin, req)
    assert [i for i in issues if i["severity"] == "error"] == []
    assert itin["days"][0]["base_city"] == "Cairo"


def test_planner_cannot_wander_off_and_transfers_are_auto_added(settings):
    """Regression: a Cairo-only trip drafted a Luxor day; the missing transfer is added mechanically."""
    ch = checker(settings)
    plan = {"days": [{"day": 1, "base_city": "Cairo", "place_ids": ["khan_el_khalili"]},
                     {"day": 2, "base_city": "Luxor", "place_ids": ["luxor_temple"]}]}
    req = {"days": 2, "budget_usd": 1200, "interests": ["history"], "must_see_cities": ["Cairo"]}
    fixes = ch.auto_fix(plan, req)
    assert "removed Luxor Temple (Luxor, not chosen)" in fixes and "day 2 transfer Cairo -> Luxor" in fixes
    assert plan["days"][1]["place_ids"] == []
    issues, _ = ch.validate(plan, req)
    assert any(i["type"] == "outside_cities" for i in issues)          # the Luxor day itself is still flagged
    assert not any(i["type"] == "missing_transfer" for i in issues)
    assert {p.split(" | ")[2] for p in ch.c.catalog_text(cities=["Cairo"]).splitlines()} == {"Cairo"}


def test_budget_is_enforced(settings):
    """A low budget switches to a cheaper style and drops expensive tickets instead of failing."""
    ch = checker(settings)
    plan = {"days": [{"day": d, "base_city": "Luxor", "place_ids": ["valley_kings", "luxor_temple", "karnak"]}
                     for d in (1, 2, 3)]}
    req = {"days": 3, "budget_usd": 200, "travel_style": "mid", "interests": ["history"],
           "must_see_cities": ["Luxor"], "start_city": "Luxor"}
    fixes = ch.auto_fix(plan, req)
    assert plan["style"] == "budget" and any("switched to budget" in f for f in fixes)
    issues, cost = ch.validate(plan, req)
    assert cost["total_usd"] <= 200 * 1.05
    assert all(len(d["place_ids"]) >= 1 for d in plan["days"])
    assert not [i for i in issues if i["type"] in ("over_budget", "budget_impossible")]


def test_impossible_budget_says_what_to_change(settings):
    ch = checker(settings)
    plan = {"days": [{"day": d, "base_city": "Cairo", "place_ids": ["khan_el_khalili"]} for d in range(1, 8)]}
    req = {"days": 7, "budget_usd": 150, "travel_style": "mid", "must_see_cities": ["Cairo"], "start_city": "Cairo"}
    ch.auto_fix(plan, req)
    issues, _ = ch.validate(plan, req)
    msg = next(i["message"] for i in issues if i["type"] == "budget_impossible")
    assert "at least 280 USD" in msg and "shorten the trip to 3 days" in msg
