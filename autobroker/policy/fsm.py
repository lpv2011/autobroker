from __future__ import annotations
from enum import Enum


class ConvState(str, Enum):
    INIT = "INIT"
    DISCOVERY = "DISCOVERY"
    NEGOTIATING = "NEGOTIATING"
    CLOSING = "CLOSING"
    DONE = "DONE"


def next_state(current: ConvState, carrier_message: str) -> ConvState:
    msg = carrier_message.lower()

    if current == ConvState.INIT:
        return ConvState.DISCOVERY

    if current == ConvState.DISCOVERY:
        return ConvState.NEGOTIATING

    if current == ConvState.NEGOTIATING:
        if "accept" in msg or "deal" in msg or "book" in msg:
            return ConvState.CLOSING
        return ConvState.NEGOTIATING

    if current == ConvState.CLOSING:
        return ConvState.DONE

    return current
