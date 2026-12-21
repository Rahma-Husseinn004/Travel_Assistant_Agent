"""Synthetic English intent dataset for the LoRA router.

Generalisation is measured on the separate hand-written set in `eval/datasets.py`, never on these
templates.
"""
from __future__ import annotations

import random

from ..graph.schemas import INTENTS

LABELS = INTENTS
SITES = ["Karnak", "the Valley of the Kings", "Abu Simbel", "the Giza Pyramids", "Philae", "the Grand Egyptian Museum",
         "Saqqara", "Luxor Temple", "the Citadel", "Qaitbay", "the Blue Hole", "Hatshepsut temple"]
CITIES = ["Luxor", "Aswan", "Cairo", "Alexandria", "Hurghada", "Dahab", "Siwa", "Sharm El Sheikh", "Marsa Alam", "Fayoum"]
FOREIGN = ["Paris", "Dubai", "Istanbul", "Rome", "Tokyo", "Bali", "Morocco", "Jordan"]

T = {
    "guide_qa": ["How many days do I need in {c}?", "What is the best time of year to visit {c}?",
                 "How do I get from Cairo to {c}?", "Is {c} good for families?", "What should I know before visiting {s}?",
                 "Is it better to take the train or fly to {c}?", "What are the must-see sights in {c}?",
                 "Compare {c} and {c2} for a first trip", "Is it safe to travel to {c}?", "What food should I try in {c}?",
                 "Should I do a Nile cruise or travel by car to {c}?", "Tips for visiting {s} in summer?",
                 "Which month is too hot for {c}?", "Can I visit {s} with kids?", "How far is {c} from {c2}?",
                 "Is {c} worth it on a short trip?", "What should I wear in {c}?", "Do I need a guide for {s}?"],
    "facts_lookup": ["How much is the ticket for {s}?", "What are the opening hours of {s}?", "How long does a visit to {s} take?",
                     "Ticket price of {s} for foreigners?", "When does {s} open?", "Entry fee {s}", "What time does {s} close?",
                     "How much does it cost to enter {s} and {s2}?", "How many hours do I need at {s}?",
                     "Is {s} open in the evening?", "Student price for {s}?", "Cost of {s} entry in EGP?"],
    "trip_plan": ["Plan a {n}-day trip to Egypt for me", "Can you make an itinerary for {n} days in {c} and {c2}?",
                  "I have {n} days and {b} dollars, plan my Egypt trip", "Build me a honeymoon itinerary in {c}",
                  "Check my plan: day 1 {s}, day 2 {s2}", "Create a budget itinerary covering {c} with diving",
                  "Plan a family holiday: {n} days, history and beach", "Organise my week in Egypt around {c}",
                  "Put together {n} days of sightseeing in {c}", "Review my itinerary for {c}, is it too packed?",
                  "Schedule {n} days covering {c}, {c2} and a beach", "Design a {b} USD trip around {c}"],
    "general_chat": ["Hi!", "Hello there", "Thanks a lot!", "Who are you?", "What can you do?", "Good morning",
                     "That was helpful, thank you", "Are you a bot?", "How are you today?", "Bye!", "Nice, cheers",
                     "Hey there", "Thank you!", "Good evening", "What are you?", "See you later", "Great, thanks"],
    "out_of_scope": ["Plan a trip to {f} for me", "Write a Python function to sort a list", "What's the weather in London?",
                     "Who will win the football match tonight?", "Help me with my calculus homework",
                     "Which stocks should I buy?", "What are the symptoms of the flu?", "Translate this email to French",
                     "Best hotels in {f}?", "Tell me a joke about programmers", "Explain quantum computing",
                     "Write SQL for a sales report", "Best restaurants in {f}?", "Solve this equation for x",
                     "Is Tesla stock a good buy?"],
}

PREFIX = ["", "", "", "hey, ", "please ", "quick question: ", "hi, ", "sorry, "]
SUFFIX = ["", "", "", " :)", " please", "!!", " ...", " thanks"]


def fill(t: str) -> str:
    c, c2 = random.sample(CITIES, 2)
    s, s2 = random.sample(SITES, 2)
    text = t.format(c=c, c2=c2, s=s, s2=s2, n=random.choice([3, 4, 5, 7, 10, 14]),
                    b=random.choice([500, 800, 1200, 2000]), f=random.choice(FOREIGN))
    return random.choice(PREFIX) + text + random.choice(SUFFIX)


def make_dataset(per_label: int = 70, seed: int = 7) -> list[tuple[str, int]]:
    random.seed(seed)
    rows = []
    for label, templates in T.items():
        seen = set()
        for _ in range(per_label * 4):
            text = fill(random.choice(templates))
            if text not in seen:
                seen.add(text)
                rows.append((text, LABELS.index(label)))
            if len(seen) >= per_label:
                break
    random.shuffle(rows)
    return rows
