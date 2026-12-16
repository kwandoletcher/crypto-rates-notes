#!/usr/bin/env python3
"""Window 1, reading B, limit by limit: why eligible observations still give a $0 deploy cap.

Offline: rebuilds window 1's 74 observations from the committed observations.csv (the same rows
wa666_policy_windows.py run wrote), applies replay_evm_venue_evidence's gate (market_policy.rs lines
261-278 at 2449b304) through the port, and prints every input of compute_reserve_deploy_cap.
It then checks its eligible count, response and cap against run_output_2026-12-14.txt lines 129-130.
Usage: python3 verify_window1_readingB.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I leaves the script's folder off sys.path
import market_policy as mp  # noqa: E402

# Example parameters (docs/examples/navcoin-market-ops-initial-parameters.json at 2449b304, what-if only).
FUNDED = 2_500_000_000_000          # alignment_reserve.initial_funding_usd_e8 = available and cooldown (our mapping)
PER_EPOCH = 250_000_000_000         # initial_per_epoch_reserve_deploy_cap_usd_e8 -> venue_policy_cap (our mapping)
TRIGGER_D, TRIGGER_P, SLIP, WINDOW = 300, 1000, 100, 1_209_600
# NAV floors as run_output_2026-12-14.txt lines 31-32 print them (recomputed there from the A666 packets).
CASES = [("lowest (epoch 2)", 90_103_113), ("latest (epoch 9)", 116_736_912)]
RUN_LINES = {"lowest (epoch 2)": 129, "latest (epoch 9)": 130}


def usd(e8):
    return f"${e8 / 1e8:,.2f}"


def main():
    sys.stdout.reconfigure(newline="\n")
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, "observations.csv"), encoding="utf-8"))
            if r["window"] == "1"]
    run = open(os.path.join(HERE, "run_output_2026-12-14.txt"), encoding="utf-8").read().splitlines()
    print(f"window 1: {len(rows)} observations from observations.csv")
    ok = True
    for name, floor in CASES:
        db = mp.compute_discount_boundary(floor, TRIGGER_D)
        pb = mp.compute_premium_boundary(floor, TRIGGER_P)
        print(f"\n== {name}: NAV floor {floor}, discount boundary {db}, premium boundary {pb}")
        print(f"run_output_2026-12-14.txt line {RUN_LINES[name]}: {run[RUN_LINES[name] - 1]}")
        elig, latest_depth, last = [], 0, None
        for r in rows:
            price = int(r["price_usd_e8"])
            pool = mp.ConstantProductPoolState(base_reserve_atoms=int(r["base_reserve_atoms"]),
                                               quote_reserve_usd_e8=int(r["quote_reserve_usd_e8"]),
                                               unit_scale=10 ** 6, fee_bps=6)
            excluded = False
            for side, target, breached in (("discount", db, price < db), ("premium", pb, price > pb)):
                if breached:
                    try:
                        mp.quote_cost_to_reach_price_usd_e8(pool, target, SLIP)
                    except mp.MarketPolicyError:
                        excluded = True
            if excluded:
                continue
            # lines 280-284: every eligible observation overwrites the depth; under the boundary it is the quote
            # cost to the boundary, otherwise 0.
            latest_depth = mp.quote_cost_to_reach_price_usd_e8(pool, db, SLIP) if price < db else 0
            where = ("under the discount boundary" if price < db else
                     "over the premium boundary" if price > pb else "between the boundaries")
            move = mp.slippage_limit_rule(price, db if price < db else (pb if price > pb else price), 10_000)
            elig.append(mp.VenueObservation(dt_seconds=int(r["dt_seconds"]), price_usd_e8=price,
                                            volume_usd_e8=int(r["volume_usd_e8"])))
            last = r
            print(f"  eligible: {r['state_ts_utc']} block {r['block']} price {price} dt {r['dt_seconds']} s, {where}"
                  + (f", {move} bps from it" if move else "") + f"; depth after this observation {latest_depth}")
        m = mp.compute_discount_metrics(elig, floor, TRIGGER_D, WINDOW)
        resp = mp.compute_discount_response_bps(m.response_curve_metrics())
        limits = mp.ReserveDeployLimits(available_alignment_reserve_usd_e8=FUNDED, venue_policy_cap_usd_e8=PER_EPOCH,
                                        depth_limited_cap_usd_e8=latest_depth, cooldown_limited_cap_usd_e8=FUNDED)
        cap = mp.compute_reserve_deploy_cap(FUNDED, resp, limits)
        order = [("available_alignment_reserve_usd_e8", FUNDED), ("venue_policy_cap_usd_e8 (per-epoch)", PER_EPOCH),
                 ("response_cap_usd_e8", cap.response_cap_usd_e8), ("depth_limited_cap_usd_e8", latest_depth),
                 ("cooldown_limited_cap_usd_e8", FUNDED)]
        print(f"  discount metrics on the eligible set: breach_time {m.breach_time_seconds} s, frequency_time "
              f"{m.frequency_time_bps} bps, frequency_volume {m.frequency_volume_bps} bps, severity {m.severity_bps} bps"
              f" -> response {resp} bps")
        for n, v in order:
            print(f"  {n:<38} {v:>16}  {usd(v)}")
        binding = next(n for n, v in order if v == cap.reserve_deploy_cap_usd_e8)
        print(f"  reserve_deploy_cap_usd_e8 = min(...) = {cap.reserve_deploy_cap_usd_e8} ({usd(cap.reserve_deploy_cap_usd_e8)});"
              f" first limit at the minimum, in Rust's min order: {binding}")
        same = (f"eligible {len(elig)}/{len(rows)}; response {resp} bps; cap {usd(cap.reserve_deploy_cap_usd_e8)}"
                in run[RUN_LINES[name] - 1])
        print(f"  {'PASS' if same else 'FAIL'}  matches run_output line {RUN_LINES[name]}")
        ok &= same
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
