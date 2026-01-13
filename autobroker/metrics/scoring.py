from __future__ import annotations

from autobroker.types import NegotiationOutcome, OutcomeStatus


def score_outcome(o: NegotiationOutcome) -> float:
    if o.status != OutcomeStatus.BOOKED or o.final_rate_per_mile is None:
        return float("inf")
    return (o.final_rate_per_mile * 1000.0) + (o.elapsed_s * 10.0) + (o.turns * 1.0)
