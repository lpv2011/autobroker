# AutoBroker

AutoBroker is a minimal, production-style demo of an autonomous freight negotiation agent that negotiates with multiple carriers in parallel, enforces deterministic pricing policies, reduces drift with a finite-state conversation controller, and selects a best carrier using outcome-based metrics (price, time-to-book, constraint satisfaction).

This repository is intentionally designed as a demo and not a product. It uses a built-in carrier simulator to avoid any external telephony or LLM dependencies while demonstrating the core architecture and evaluation loop.

## What this demo does

Given a lane and constraints (e.g., refrigerated, max rate), AutoBroker:

1. Spawns N carrier negotiations concurrently.
2. Runs a multi-turn negotiation loop per carrier:
   - Maintains conversation state (finite-state machine).
   - Generates offers and counters.
   - Enforces policy constraints (walk-away, max rate).
3. Concludes each negotiation as:
   - BOOKED (accepted at or below policy max), or
   - FAILED (no availability / policy walk-away / timeout).
4. Ranks outcomes using real outcome metrics:
   - Final rate
   - Time-to-book
   - Turns taken
   - Constraint satisfaction
5. Produces a booking report and summary metrics.

## Architecture overview

The demo is structured into the same components you would ship in a real system:

- Orchestrator: parallelizes negotiations across carriers, manages timeouts, aggregates outcomes.
- Policy engine: deterministic enforcement layer (max rate, walk-away rules) separate from response generation.
- Conversation FSM: keeps negotiations on-track and reduces drift in multi-turn discussions.
- Negotiation agent: chooses a negotiation action per turn (offer, counter, accept, walk away).
- Carrier simulator: deterministic but varied carrier behaviors (availability, counter strategies, minimum acceptable rate).
- Scoring and metrics: outcome-based selection of a best carrier.

This separation is intentional: the policy and FSM can be tested and audited independently from the agent logic.

## Requirements

- Python 3.10+

No external services are required.

## Quickstart

Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the demo:

```bash
python run_demo.py   --lane "Chicago-Texas"   --equipment "dry_van"   --weight_lbs 42000   --temp_mode "ambient"   --max_rate_per_mile 2.40   --distance_miles 1100   --num_carriers 30   --timeout_s 20
```

The run writes an artifact to `./booking_report.json` and prints a human-readable summary to stdout.

## Output: what it means

AutoBroker produces two kinds of output:

1. A console summary intended for a quick read.
2. A `booking_report.json` artifact intended for inspection, evaluation, and easy integration into other tooling.

### Console summary

The console output includes:

- Policy and constraints (lane, equipment, temperature mode, max rate, distance)
- Number of concurrent carrier negotiations
- Aggregate outcomes:
  - `Booked`: number of carriers that accepted at a policy-compliant rate
  - `Failed`: number of carriers that did not result in a booking
- Total elapsed time for the entire run
- If booked: the selected best carrier, final rate, total cost, turns, and time-to-book

Important notes:

- `Elapsed` in the console summary is the total wall-clock time to negotiate with all carriers concurrently.
- `Time-to-book` is the duration of the specific winning negotiation (one carrier), not the full run time.
- `Turns` counts total messages in the transcript (both agent and carrier messages).

### booking_report.json

The JSON file contains a full run report with:

- `summary`:
  - `elapsed_s`: total wall-clock seconds for the run
  - `booked_count`: number of BOOKED negotiations
  - `failed_count`: number of FAILED negotiations

- `outcomes`: a list of per-carrier outcomes. Each outcome includes:
  - `carrier_id`: unique identifier for the carrier
  - `status`: `BOOKED` or `FAILED`
  - `final_rate_per_mile`: set only when booked
  - `turns`: transcript turn count
  - `elapsed_s`: time spent negotiating with that carrier
  - `failure_reason`: set only when failed (examples: `no_availability`, `policy_walk_away`, `max_turns_reached`)
  - `transcript`: the full message sequence, including proposed rates per turn when applicable

- `best_booking`: present only when at least one carrier is booked:
  - `carrier_id`: winning carrier chosen by outcome scoring
  - `final_rate_per_mile`: final booked rate
  - `total_cost`: computed as `final_rate_per_mile * distance_miles`
  - `turns`: transcript length for the winning negotiation
  - `time_to_book_s`: elapsed time for the winning negotiation

### How selection works

AutoBroker selects the best carrier among BOOKED outcomes by minimizing a score that considers:

1. Lower final rate (primary)
2. Faster time-to-book (secondary)
3. Fewer turns taken (tertiary)

If no carriers are BOOKED, the run returns a report with `best_booking = null` and all outcomes marked FAILED with diagnostic `failure_reason` values.

## Demo parameters

- `--lane`: A string describing the lane (e.g., "Fresno-Chicago").
- `--equipment`: "dry_van" or "reefer" (demo uses this as a constraint signal).
- `--weight_lbs`: Load weight.
- `--temp_mode`: "ambient" or "refrigerated".
- `--max_rate_per_mile`: Policy maximum rate; agent will not book above this.
- `--distance_miles`: Used to compute total cost and normalize selection.
- `--num_carriers`: How many carriers to negotiate with concurrently.
- `--timeout_s`: Overall time limit for all negotiations.

## Project layout

- `autobroker/orchestration`: concurrency, timeouts, aggregation
- `autobroker/policy`: finite-state machine and deterministic enforcement rules
- `autobroker/agents`: negotiation decision logic
- `autobroker/carriers`: carrier simulator and behaviors
- `autobroker/metrics`: selection scoring
- `autobroker/utils`: logging/time utilities
- `run_demo.py`: CLI entrypoint

## Notes and extensions (not included in this demo)

In a production system, the carrier simulator would be replaced with:

- Telephony integration (SIP/Twilio)
- Speech pipeline (STT/TTS)
- Real-time monitoring dashboards
- A persistent event store (conversation traces, outcomes)
- Offline evaluation pipelines and regression testing

The interfaces in this demo are designed to allow those replacements without changing orchestration or policy logic.
