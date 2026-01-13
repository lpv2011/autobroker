from __future__ import annotations

import asyncio
import random
from typing import List, Optional

from autobroker.config import DemoConfig
from autobroker.types import (
    BestBooking,
    BookingSummary,
    ConversationTurn,
    LoadConstraints,
    NegotiationOutcome,
    OutcomeStatus,
    RunReport,
)
from autobroker.utils.time import Stopwatch
from autobroker.carriers.simulator import CarrierSimulator, make_carrier_fleet
from autobroker.policy.engine import PolicyEngine
from autobroker.policy.fsm import ConvState, next_state
from autobroker.agents.negotiation_agent import NegotiationAgent
from autobroker.metrics.scoring import score_outcome


class Orchestrator:
    def __init__(self, cfg: DemoConfig, logger) -> None:
        self.cfg = cfg
        self.logger = logger

        self.constraints = LoadConstraints(
            lane=cfg.lane,
            equipment=cfg.equipment,
            weight_lbs=cfg.weight_lbs,
            temp_mode=cfg.temp_mode,
            max_rate_per_mile=cfg.max_rate_per_mile,
            distance_miles=cfg.distance_miles,
        )

    async def _negotiate_one(self, carrier_id: str, sim: CarrierSimulator) -> NegotiationOutcome:
        sw = Stopwatch()
        transcript: List[ConversationTurn] = []

        policy = PolicyEngine(self.constraints)
        agent = NegotiationAgent(self.constraints, policy)

        state = ConvState.INIT
        max_turns = 8

        a0 = agent.opening()
        transcript.append(ConversationTurn(speaker="agent", text=a0.text, proposed_rate_per_mile=a0.proposed_rate_per_mile))

        opening = sim.opening_response()
        transcript.append(ConversationTurn(speaker="carrier", text=opening, proposed_rate_per_mile=None))
        state = next_state(state, opening)

        if "no availability" in opening.lower():
            return NegotiationOutcome(
                carrier_id=carrier_id,
                status=OutcomeStatus.FAILED,
                final_rate_per_mile=None,
                turns=len(transcript),
                elapsed_s=sw.elapsed(),
                failure_reason="no_availability",
                transcript=transcript,
            )

        last_carrier_rate: float | None = None

        for turn in range(1, max_turns + 1):
            action = agent.step(state=state, last_carrier_rate=last_carrier_rate, turn=turn, max_turns=max_turns)

            transcript.append(
                ConversationTurn(speaker="agent", text=action.text, proposed_rate_per_mile=action.proposed_rate_per_mile)
            )

            if action.walk_away:
                return NegotiationOutcome(
                    carrier_id=carrier_id,
                    status=OutcomeStatus.FAILED,
                    final_rate_per_mile=None,
                    turns=len(transcript),
                    elapsed_s=sw.elapsed(),
                    failure_reason="policy_walk_away",
                    transcript=transcript,
                )

            carrier_text, carrier_rate, is_accepting = sim.respond_to_agent(action.text, action.proposed_rate_per_mile)
            last_carrier_rate = carrier_rate

            transcript.append(ConversationTurn(speaker="carrier", text=carrier_text, proposed_rate_per_mile=carrier_rate))
            state = next_state(state, carrier_text)

            if is_accepting and carrier_rate is not None:
                dec = policy.can_accept(carrier_rate)
                if not dec.allowed:
                    return NegotiationOutcome(
                        carrier_id=carrier_id,
                        status=OutcomeStatus.FAILED,
                        final_rate_per_mile=None,
                        turns=len(transcript),
                        elapsed_s=sw.elapsed(),
                        failure_reason=dec.reason,
                        transcript=transcript,
                    )
                return NegotiationOutcome(
                    carrier_id=carrier_id,
                    status=OutcomeStatus.BOOKED,
                    final_rate_per_mile=carrier_rate,
                    turns=len(transcript),
                    elapsed_s=sw.elapsed(),
                    failure_reason=None,
                    transcript=transcript,
                )

            if action.accept and last_carrier_rate is not None and policy.can_accept(last_carrier_rate).allowed:
                return NegotiationOutcome(
                    carrier_id=carrier_id,
                    status=OutcomeStatus.BOOKED,
                    final_rate_per_mile=last_carrier_rate,
                    turns=len(transcript),
                    elapsed_s=sw.elapsed(),
                    failure_reason=None,
                    transcript=transcript,
                )

        return NegotiationOutcome(
            carrier_id=carrier_id,
            status=OutcomeStatus.FAILED,
            final_rate_per_mile=None,
            turns=len(transcript),
            elapsed_s=sw.elapsed(),
            failure_reason="max_turns_reached",
            transcript=transcript,
        )

    async def _run_async(self) -> RunReport:
        sw = Stopwatch()
        fleet = make_carrier_fleet(self.constraints, self.cfg.num_carriers, seed=self.cfg.seed)
        rng = random.Random(self.cfg.seed)

        tasks = []
        for prof in fleet:
            sim = CarrierSimulator(prof, self.constraints, rng=rng)
            tasks.append(self._negotiate_one(prof.carrier_id, sim))

        self.logger.info(f"Launching {len(tasks)} parallel negotiations")

        outcomes: List[NegotiationOutcome] = []
        try:
            outcomes = await asyncio.wait_for(asyncio.gather(*tasks), timeout=self.cfg.timeout_s)
        except asyncio.TimeoutError:
            self.logger.error("Run timed out")
            outcomes = []

        booked = [o for o in outcomes if o.status == OutcomeStatus.BOOKED and o.final_rate_per_mile is not None]
        failed = [o for o in outcomes if o.status == OutcomeStatus.FAILED]

        best: Optional[BestBooking] = None
        if booked:
            best_outcome = min(booked, key=score_outcome)
            total_cost = float(best_outcome.final_rate_per_mile) * float(self.cfg.distance_miles)
            best = BestBooking(
                carrier_id=best_outcome.carrier_id,
                final_rate_per_mile=float(best_outcome.final_rate_per_mile),
                total_cost=total_cost,
                turns=best_outcome.turns,
                time_to_book_s=best_outcome.elapsed_s,
            )

        summary = BookingSummary(
            elapsed_s=sw.elapsed(),
            booked_count=len(booked),
            failed_count=len(failed),
        )
        return RunReport(summary=summary, outcomes=outcomes, best_booking=best)

    def run(self) -> RunReport:
        return asyncio.run(self._run_async())
