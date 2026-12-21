"""Structured-output schemas. Every LLM decision is typed, so edges branch on fields, not free text.

Optional/nullable fields everywhere: providers such as Groq validate tool arguments strictly and
reject `null` for a non-nullable list. Nodes normalise None -> [] / defaults after parsing.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Intent = Literal["guide_qa", "facts_lookup", "trip_plan", "general_chat", "out_of_scope"]
INTENTS: list[str] = ["guide_qa", "facts_lookup", "trip_plan", "general_chat", "out_of_scope"]


class RouteDecision(BaseModel):
    """Router output: which path the graph should take."""
    intent: Intent = Field(description="guide_qa = Egypt travel question answered from travel guides; "
                           "facts_lookup = ticket price / opening hours / visit duration of specific named places; "
                           "trip_plan = the user wants an itinerary / trip plan or a plan reviewed; general_chat = "
                           "greetings, thanks, small talk, questions about the assistant; out_of_scope = anything "
                           "else (other countries, coding, medical, politics, finance...)")
    complexity: Literal["simple", "complex"] = Field(description="complex = multi-part, comparison or multi-city question")
    reason: str = Field(description="one short sentence explaining the decision")


class DocGrades(BaseModel):
    """Evaluator output for retrieved chunks."""
    relevant: Optional[list[bool]] = Field(None, description="one boolean per chunk, in order: useful for the question?")
    missing: Optional[str] = Field(None, description="what information is still missing ('' if nothing)")


class AnswerGrade(BaseModel):
    grounded: bool = Field(description="every factual claim is supported by the context")
    answers_question: bool = Field(description="the answer actually addresses the user's question")
    issue: Optional[str] = Field(None, description="short description of the problem, empty if none")


class RewrittenQuery(BaseModel):
    query: str = Field(description="improved search query in English")


class PlaceIds(BaseModel):
    ids: Optional[list[str]] = Field(None, description="place ids from the catalog, most relevant first")


class TripRequirements(BaseModel):
    days: Optional[int] = Field(None, description="trip length in days, null if not stated")
    budget_usd: Optional[float] = Field(None, description="total budget per person in USD, null if not stated")
    travel_style: Optional[Literal["budget", "mid", "luxury"]] = Field(None, description="null if unknown")
    interests: Optional[list[str]] = Field(None, description="English keywords, null if none given")
    must_see_cities: Optional[list[str]] = Field(None, description="cities the user explicitly wants, null if none")
    start_city: Optional[str] = Field(None, description="arrival city, null if not stated")
    travelers: Optional[int] = Field(None, description="number of travellers, null if not stated")
    month: Optional[str] = Field(None, description="travel month, null if not stated")


class DayPlan(BaseModel):
    day: int
    base_city: str = Field(description="city where the traveller sleeps / is based that day")
    transfer: Optional[str] = Field(None, description="intercity move made this day as 'FromCity -> ToCity', else null")
    place_ids: Optional[list[str]] = Field(None, description="ids from the PLACES catalog, in visiting order")
    notes: Optional[str] = Field(None, description="timing tips for the day")


class Itinerary(BaseModel):
    title: str
    days: list[DayPlan]
    summary: Optional[str] = Field(None, description="2-3 sentence overview")


# LLM-as-judge schemas used by the evaluation suite
class Faithfulness(BaseModel):
    total_claims: int = Field(description="number of factual claims in the answer")
    supported_claims: int = Field(description="claims directly supported by the context")


class Relevance(BaseModel):
    score: int = Field(description="1-5: how well the answer addresses the question")
