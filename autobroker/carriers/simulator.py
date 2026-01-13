from __future__ import annotations

import random
import time
from dataclasses import dataclass
from autobroker.types import LoadConstraints


@dataclass
class CarrierProfile:
    carrier_id: str
    available: bool
    min_acceptable_rate: float
    initial_ask_rate: float
    speed_factor: float


class CarrierSimulator:
    """
    Simulates carrier behavior.
    """

    def __init__(self, profile: CarrierProfile, constraints: LoadConstraints, rng: random.Random) -> None:
        self.profile = profile
        self.c = constraints
        self.rng = rng
        self._done = False

    def _sleep(self) -> None:
        time.sleep(0.02 * self.profile.speed_factor)

    def opening_response(self) -> str:
        self._sleep()
        if not self.profile.available:
            self._done = True
            return "No availability on that lane today."
        temp = "refrigerated" if self.c.temp_mode == "refrigerated" else "ambient"
        return (
            f"Yes, we can potentially cover. Equipment {self.c.equipment}, temp {temp}. "
            f"Our starting rate is ${self.profile.initial_ask_rate:.2f}/mile."
        )

    def respond_to_agent(self, agent_text: str, agent_rate: float | None) -> tuple[str, float | None, bool]:
        self._sleep()
        if self._done:
            return ("We are done.", None, False)

        if not self.profile.available:
            self._done = True
            return ("No availability.", None, False)

        if agent_rate is not None:
            if agent_rate >= self.profile.min_acceptable_rate:
                if self.rng.random() < 0.85:
                    self._done = True
                    return (f"Accept. We can book at ${agent_rate:.2f}/mile. Send the confirmation.", agent_rate, True)
                counter = min(agent_rate + self.rng.uniform(0.02, 0.08), self.profile.initial_ask_rate)
                return (f"Close, but we need ${counter:.2f}/mile to do it.", counter, False)

            counter = max(self.profile.min_acceptable_rate, agent_rate + self.rng.uniform(0.10, 0.25))
            counter = min(counter, self.profile.initial_ask_rate)
            return (f"That is too low. Best we can do is ${counter:.2f}/mile.", counter, False)

        return (f"Our rate is ${self.profile.initial_ask_rate:.2f}/mile.", self.profile.initial_ask_rate, False)


def make_carrier_fleet(constraints: LoadConstraints, num_carriers: int, seed: int) -> list[CarrierProfile]:
    rng = random.Random(seed)
    fleet: list[CarrierProfile] = []
    base = constraints.max_rate_per_mile

    for i in range(num_carriers):
        cid = f"Carrier_{i:03d}"
        available = rng.random() > 0.12
        min_acc = base * rng.uniform(0.88, 1.12)
        initial_ask = min_acc * rng.uniform(1.03, 1.18)
        speed = rng.uniform(0.7, 1.8)

        fleet.append(
            CarrierProfile(
                carrier_id=cid,
                available=available,
                min_acceptable_rate=round(min_acc, 2),
                initial_ask_rate=round(initial_ask, 2),
                speed_factor=speed,
            )
        )
    return fleet
