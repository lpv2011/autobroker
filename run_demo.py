from __future__ import annotations

import argparse
import json
from autobroker.config import DemoConfig
from autobroker.orchestration.orchestrator import Orchestrator
from autobroker.utils.logging import get_logger


def parse_args() -> DemoConfig:
    p = argparse.ArgumentParser(description="AutoBroker demo: parallel freight negotiation agent")
    p.add_argument("--lane", type=str, required=True)
    p.add_argument("--equipment", type=str, default="dry_van", choices=["dry_van", "reefer"])
    p.add_argument("--weight_lbs", type=int, default=42000)
    p.add_argument("--temp_mode", type=str, default="ambient", choices=["ambient", "refrigerated"])
    p.add_argument("--max_rate_per_mile", type=float, required=True)
    p.add_argument("--distance_miles", type=int, required=True)

    p.add_argument("--num_carriers", type=int, default=30)
    p.add_argument("--timeout_s", type=float, default=20.0)
    p.add_argument("--seed", type=int, default=7)

    args = p.parse_args()
    return DemoConfig(
        lane=args.lane,
        equipment=args.equipment,
        weight_lbs=args.weight_lbs,
        temp_mode=args.temp_mode,
        max_rate_per_mile=args.max_rate_per_mile,
        distance_miles=args.distance_miles,
        num_carriers=args.num_carriers,
        timeout_s=args.timeout_s,
        seed=args.seed,
    )


def main() -> int:
    logger = get_logger("autobroker.demo")
    cfg = parse_args()
    logger.info("Starting AutoBroker demo run", extra={"config": cfg.model_dump()})

    orch = Orchestrator(cfg, logger=logger)
    report = orch.run()

    with open("booking_report.json", "w", encoding="utf-8") as f:
        json.dump(report.model_dump(), f, indent=2)

    logger.info("Saved booking_report.json")

    print("\n=== AutoBroker Summary ===")
    print(f"Lane: {cfg.lane}")
    print(f"Constraints: equipment={cfg.equipment}, temp_mode={cfg.temp_mode}, weight_lbs={cfg.weight_lbs}")
    print(f"Policy max rate: ${cfg.max_rate_per_mile:.2f}/mile  |  Distance: {cfg.distance_miles} miles")
    print(f"Carriers negotiated: {cfg.num_carriers}")
    print(f"Booked: {report.summary.booked_count}  |  Failed: {report.summary.failed_count}")
    print(f"Elapsed: {report.summary.elapsed_s:.2f}s")

    if report.best_booking is None:
        print("\nResult: NO BOOKING (no carrier met policy/constraints).")
        return 2

    b = report.best_booking
    print("\nResult: BOOKED")
    print(f"Carrier: {b.carrier_id}")
    print(f"Final rate: ${b.final_rate_per_mile:.2f}/mile  (total=${b.total_cost:.2f})")
    print(f"Turns: {b.turns}  |  Time-to-book: {b.time_to_book_s:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
