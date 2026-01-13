from __future__ import annotations

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class OutcomeStatus(str, Enum):
    BOOKED = "BOOKED"
    FAILED = "FAILED"


class LoadConstraints(BaseModel):
    lane: str
    equipment: str
    weight_lbs: int
    temp_mode: str
    max_rate_per_mile: float
    distance_miles: int


class ConversationTurn(BaseModel):
    speaker: str  # "agent" | "carrier"
    text: str
    proposed_rate_per_mile: float | None = None


class NegotiationOutcome(BaseModel):
    carrier_id: str
    status: OutcomeStatus
    final_rate_per_mile: Optional[float] = None
    turns: int
    elapsed_s: float
    failure_reason: Optional[str] = None
    transcript: List[ConversationTurn]


class BookingSummary(BaseModel):
    elapsed_s: float
    booked_count: int
    failed_count: int


class BestBooking(BaseModel):
    carrier_id: str
    final_rate_per_mile: float
    total_cost: float
    turns: int
    time_to_book_s: float


class RunReport(BaseModel):
    summary: BookingSummary
    outcomes: List[NegotiationOutcome]
    best_booking: Optional[BestBooking] = None
