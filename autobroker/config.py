from __future__ import annotations
from pydantic import BaseModel, Field


class DemoConfig(BaseModel):
    lane: str
    equipment: str = Field(default="dry_van")
    weight_lbs: int = Field(default=42000)
    temp_mode: str = Field(default="ambient")  # "ambient" | "refrigerated"
    max_rate_per_mile: float
    distance_miles: int

    num_carriers: int = Field(default=30, ge=1, le=500)
    timeout_s: float = Field(default=20.0, gt=0)
    seed: int = Field(default=7)
