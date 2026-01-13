from __future__ import annotations

from dataclasses import dataclass
from autobroker.policy.engine import PolicyEngine
from autobroker.policy.fsm import ConvState
from autobroker.types import LoadConstraints


@dataclass
class AgentAction:
    text: str
    proposed_rate_per_mile: float | None
    accept: bool = False
    walk_away: bool = False


class NegotiationAgent:
    """
    Minimal negotiation agent:
      - Anchors below max to create room.
      - Moves upward in controlled steps.
      - Uses FSM state to keep messages short and on-task.
    """

    def __init__(self, constraints: LoadConstraints, policy: PolicyEngine) -> None:
        self.c = constraints
        self.policy = policy

    def opening(self) -> AgentAction:
        anchor = round(self.c.max_rate_per_mile * 0.90, 2)
        return AgentAction(
            text=(
                f"Hi, looking to book {self.c.equipment} on {self.c.lane}. "
                f"Can you cover today? Our target is ${anchor:.2f}/mile."
            ),
            proposed_rate_per_mile=anchor,
        )

    def step(
        self,
        state: ConvState,
        last_carrier_rate: float | None,
        turn: int,
        max_turns: int,
    ) -> AgentAction:
        if last_carrier_rate is None:
            return AgentAction(
                text="Understood. What rate would you need to cover this load?",
                proposed_rate_per_mile=None,
            )

        wa = self.policy.should_walk_away(last_carrier_rate, turn=turn, max_turns=max_turns)
        if wa.allowed:
            return AgentAction(
                text="Thanks. We cannot proceed at that rate. We will pass for now.",
                proposed_rate_per_mile=None,
                walk_away=True,
            )

        accept_dec = self.policy.can_accept(last_carrier_rate)
        if accept_dec.allowed and state in (ConvState.NEGOTIATING, ConvState.CLOSING):
            return AgentAction(
                text=f"Accept. We can book at ${last_carrier_rate:.2f}/mile. Please confirm.",
                proposed_rate_per_mile=last_carrier_rate,
                accept=True,
            )

        start = self.c.max_rate_per_mile * 0.90
        end = self.c.max_rate_per_mile
        t = min(turn / max(1, max_turns - 1), 1.0)
        offer = start + (end - start) * t
        offer = round(min(offer, self.c.max_rate_per_mile), 2)

        if offer >= last_carrier_rate and self.policy.can_accept(last_carrier_rate).allowed:
            return AgentAction(
                text=f"We can do ${last_carrier_rate:.2f}/mile and book now. Confirm?",
                proposed_rate_per_mile=last_carrier_rate,
                accept=True,
            )

        return AgentAction(
            text=f"We cannot do that rate. Best we can do is ${offer:.2f}/mile. Can you make that work?",
            proposed_rate_per_mile=offer,
        )
