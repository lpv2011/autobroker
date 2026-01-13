from __future__ import annotations

from dataclasses import dataclass
from autobroker.types import LoadConstraints


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str | None = None


class PolicyEngine:
    """
    Deterministic enforcement layer. This is the authority.
    The agent may propose actions, but policy decides what is allowed.
    """

    def __init__(self, constraints: LoadConstraints) -> None:
        self.c = constraints

    def can_accept(self, rate_per_mile: float) -> PolicyDecision:
        if rate_per_mile <= self.c.max_rate_per_mile:
            return PolicyDecision(True, None)
        return PolicyDecision(False, f"rate_above_policy_max ({rate_per_mile:.2f} > {self.c.max_rate_per_mile:.2f})")

    def can_counter(self, proposed_rate_per_mile: float) -> PolicyDecision:
        return PolicyDecision(True, None)

    def should_walk_away(self, carrier_rate_per_mile: float, turn: int, max_turns: int) -> PolicyDecision:
        if turn >= max_turns and carrier_rate_per_mile > self.c.max_rate_per_mile:
            return PolicyDecision(True, "max_turns_exceeded_without_policy_compliant_rate")
        if carrier_rate_per_mile > self.c.max_rate_per_mile * 1.20:
            return PolicyDecision(True, "carrier_rate_excessive")
        return PolicyDecision(False, None)
