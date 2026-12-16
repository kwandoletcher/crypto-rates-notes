#!/usr/bin/env python3
"""wA666 market-policy windows: Post Fiat's market_policy.rs (postfiatl1v2 2449b304), ported to Python in
market_policy.py, applied to each 14-day window of the wA666/USDC Uniswap v4 trace through the Dec 14, 2026 close.

WHAT-IF ONLY. docs/examples/navcoin-market-ops-initial-parameters.json is an example file in mode "observe_only".
It does not govern the wA666 pool, A666 or any deployment; nothing upstream was changed.

  python3 wa666_policy_windows.py run     rebuild every row from pinned public files (keyless; default)
  python3 wa666_policy_windows.py fetch   re-pull the window-end block headers and StateView reads into
                                          reads_windows.jsonl from public Ethereum nodes (keyless)

Standard library only. `run` fetches five pinned files from raw.githubusercontent.com, checks each sha256,
reads reads_windows.jsonl from this folder and writes windows.csv and observations.csv here.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
from math import isqrt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I leaves the script's folder off sys.path
import market_policy as mp  # noqa: E402

# ---------------------------------------------------------------- pinned inputs
UPSTREAM_COMMIT = "2449b304bb087eac56c1e31291bc5eea5d4d7a68"
TRACE_COMMIT = "4da24d1f70ad3f4e7b25e285ab8cca416e0452bb"
UP = f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{UPSTREAM_COMMIT}/"
TR = f"https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/{TRACE_COMMIT}/2026-12-15-wa666-pool-discount/"
PINNED = {
    "rust": (UP + "crates/execution/src/market_policy.rs",
             "9103b3607f4582d59aca3c66da69ec183f71a0289646c32eca4989e4ed814b42"),
    "params": (UP + "docs/examples/navcoin-market-ops-initial-parameters.json",
               "ee9feb60c31fcbf16cad2d4bbda2ad183d7e105d61cade074505230384da264e"),
    "routes": (UP + "tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json",
               "435dab6ec4d60d8b29411b3024dc0085e9b698a22e7699fdb5982946aef05dba"),
    "reads": (TR + "reads_key.jsonl",
              "ba6a67342d8efdeb22065fa3b1c73bcd931c394df47b42149a26767be3e9e9b4"),
    "swaps": (TR + "swaps_2026-12-14.csv",
              "27adc52da64079f6f6c55fa450eafa61a6bd2f715105e01377276d44e660b482"),
}
WINDOW_READS = os.path.join(HERE, "reads_windows.jsonl")

# ---------------------------------------------------------------- chain constants
POOL_ID = "0xc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98"
STATEVIEW = "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"   # currency0
WA666 = "0xee4c92edb03efdd9b519339edc19ad70c69a9be5"  # currency1
SEL_SLOT0 = "0xc815641c"      # getSlot0(bytes32)
SEL_LIQ = "0xfa6793d5"        # getLiquidity(bytes32)
TOPIC_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
TOPIC_MODIFY = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
TOPIC_INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
Q96 = 1 << 96
MAX_FEE = 1_000_000
CLOSE = dt.datetime(2026, 12, 14, 21, 0, 0, tzinfo=dt.timezone.utc)  # 4:00 PM ET, the trace's close
N_WINDOWS = 10
RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://ethereum-rpc.publicnode.com",
            "https://eth-mainnet.public.blastapi.io"]
UA = {"User-Agent": "crypto-rates-notes/1.0", "Content-Type": "application/json"}

CHECKS = []


def check(name, ok, detail=""):
    line = f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else "")
    CHECKS.append((bool(ok), line))
    print("  " + line)


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def usd(e8, nd=2):
    return f"{e8 / 1e8:,.{nd}f}"


# ---------------------------------------------------------------- network (keyless)
def http(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def pinned(name):
    url, want = PINNED[name]
    for attempt in range(4):
        try:
            raw = http(url)
            break
        except Exception:  # transient raw.githubusercontent errors
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    got = hashlib.sha256(raw).hexdigest()
    check(f"pinned {name}: sha256 {got[:16]}..", got == want, url)
    return raw


def rpc(method, params):
    last = None
    for attempt in range(6):
        for url in RPC_URLS:
            body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
            try:
                r = json.loads(http(url, body))
                if r.get("result") is not None:
                    return url, body, r
                last = r.get("error")
            except Exception as e:  # free nodes rate-limit and time out: back off, try the next
                last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{method} failed on every node: {last}")


# ---------------------------------------------------------------- v4 math (Uniswap v4-core SqrtPriceMath/SwapMath)
def mul_div_up(a, b, d):
    q, r = divmod(a * b, d)
    return q + (1 if r else 0)


def div_up(a, d):
    q, r = divmod(a, d)
    return q + (1 if r else 0)


def amount0_delta_up(sa, sb, liq):
    """USDC (currency0) needed to move sqrtPrice between sa and sb, rounded up (SqrtPriceMath.getAmount0Delta)."""
    if sa > sb:
        sa, sb = sb, sa
    return div_up(mul_div_up(liq << 96, sb - sa, sb), sa)


def swap_fee_pips(protocol_fee_word, lp_fee):
    """Total swap fee for a zeroForOne swap (USDC in): ProtocolFeeLibrary.calculateSwapFee."""
    pf = protocol_fee_word & 0xFFF
    return pf + lp_fee - pf * lp_fee // MAX_FEE


def v4_cost_to_reach(sqrt_cur, sqrt_target, liq, fee_pips):
    """USDC atoms in (input before fee, fee) to push the price of wA666 up to sqrt_target in one full-range step.
    SwapMath.computeSwapStep with exact input large enough to reach the target: fee = ceil(in * fee / (1e6 - fee))."""
    a_in = amount0_delta_up(sqrt_target, sqrt_cur, liq)
    return a_in, mul_div_up(a_in, fee_pips, MAX_FEE - fee_pips)


def sqrt_for_price_e8(price_e8):
    """Largest sqrtPriceX96 at or under which wA666 costs at least price_e8 USD (1e-8) per token."""
    return isqrt(Q96 * Q96 * 100_000_000 // price_e8)


def signed(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


def words(h):
    h = h[2:] if h.startswith("0x") else h
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


# ---------------------------------------------------------------- fetch: window-end reads
def window_ends():
    close = int(CLOSE.timestamp())
    return [close - (N_WINDOWS - 1 - i) * 1_209_600 for i in range(N_WINDOWS)]


def fetch():
    out = []

    def rec(label, url, body, resp):
        out.append({"label": label, "url": url, "request": body, "response": resp,
                    "pulled_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})

    def header(b):
        url, body, r = rpc("eth_getBlockByNumber", [hex(b), False])
        res = r["result"]
        reduced = {"number": res["number"], "hash": res["hash"], "parentHash": res["parentHash"],
                   "timestamp": res["timestamp"]}
        return url, body, {"jsonrpc": r.get("jsonrpc"), "id": r.get("id"), "result": reduced}

    cache = {}

    def ts_of(b):
        if b not in cache:
            cache[b] = header(b)
        return int(cache[b][2]["result"]["timestamp"], 16)

    lo_anchor, hi_anchor = 25626970, 26631068  # wA666 Initialize block; the trace's close block
    for end in window_ends():
        lo, hi = lo_anchor, hi_anchor
        if ts_of(hi) <= end:
            b = hi
        else:  # last block with timestamp <= end
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if ts_of(mid) <= end:
                    lo = mid
                else:
                    hi = mid
            b = lo
        assert ts_of(b) <= end < ts_of(b + 1)
        for x in (b, b + 1):
            url, body, resp = cache[x]
            rec(f"block {x} header (window end {iso(end)})", url, body, resp)
        for sel, name in ((SEL_SLOT0, "getSlot0"), (SEL_LIQ, "getLiquidity")):
            url, body, resp = rpc("eth_call", [{"to": STATEVIEW, "data": sel + POOL_ID[2:]}, hex(b)])
            rec(f"StateView.{name} wA666 @{b} (window end {iso(end)})", url, body, resp)
        print(f"window end {iso(end)}: block {b}")
    with open(WINDOW_READS, "w", encoding="utf-8", newline="\n") as f:
        for r in out:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"wrote {len(out)} reads to reads_windows.jsonl")


# ---------------------------------------------------------------- run
def load_jsonl(raw):
    return [json.loads(x) for x in raw.decode("utf-8").splitlines()]


def find(lines, label):
    hits = [(i, r) for i, r in enumerate(lines, 1) if r.get("label") == label]
    assert len(hits) == 1, label
    return hits[0]


def run():
    print("wA666 market-policy windows (what-if: example parameters, observe_only)\n")
    print("== pinned inputs")
    pinned("rust")
    params = json.loads(pinned("params"))
    routes = json.loads(pinned("routes"))
    reads = load_jsonl(pinned("reads"))
    swaps_csv = [r for r in csv.DictReader(io.StringIO(pinned("swaps").decode("utf-8"))) if r["pool"] == "wA666"]
    with open(WINDOW_READS, "rb") as f:
        wraw = f.read()
    print(f"  reads_windows.jsonl sha256 {hashlib.sha256(wraw).hexdigest()}")
    wreads = load_jsonl(wraw)

    # -- example parameters (what-if)
    print("\n== example parameters (docs/examples/navcoin-market-ops-initial-parameters.json @2449b304)")
    mpp, ar, win, venue = params["market_policy"], params["alignment_reserve"], params["windows"], params["venue"]
    check("mode is observe_only", params["mode"] == "observe_only", params["mode"])
    window_seconds = win["minimum_observation_window_seconds"]
    check("observation window 1,209,600 s (14 days)", window_seconds == 1_209_600)
    weights = mp.bootstrap_discount_response_weights()
    check("JSON discount weights and cap equal the Rust bootstrap weights (25/15/150, 2,500 bps)",
          (mpp["discount_time_weight"], mpp["discount_volume_weight"], mpp["discount_severity_weight"],
           mpp["max_discount_response_bps"]) == (weights.time_weight, weights.volume_weight,
                                                 weights.severity_weight, weights.max_response_bps))
    funded = ar["initial_funding_usd_e8"]
    per_epoch = ar["initial_per_epoch_reserve_deploy_cap_usd_e8"]
    check("per-epoch cap = 1,000 bps of the funded reserve", per_epoch == funded * ar[
        "initial_per_epoch_reserve_deploy_cap_bps_of_funded_reserve"] // 10_000, usd(per_epoch))
    trig_d, trig_p, slip = mpp["discount_trigger_bps"], mpp["premium_trigger_bps"], mpp["slippage_limit_bps"]
    print(f"  discount trigger {trig_d} bps, premium trigger {trig_p} bps, slippage limit {slip} bps, "
          f"floor factor {mpp['floor_factor_bps']} bps; funded reserve ${usd(funded)}, per-epoch cap "
          f"${usd(per_epoch)}, cooldown {ar['cooldown_seconds']} s")
    print(f"  venue: kind {venue['kind']}, nav_guard_hook_required {venue['nav_guard_hook_required']}, "
          f"hook_code_hash_required {venue['hook_code_hash_required']}")

    # -- NAV cases from the routes fixture packets, through compute_nav_floor_with_unit_scale (node path)
    print("\n== NAV floor per published epoch (routes-live-20261110T1950Z.json, A666 packets)")
    route = routes["routes"][0]
    check("route 0 is A666", route["symbol"] == "A666", route["symbol"])
    unit_scale = 10 ** 6
    floors = {}
    for p in sorted(route["source"]["proof"]["packets"], key=lambda p: p["epoch"]):
        f = mp.compute_nav_floor_with_unit_scale(p["verified_net_assets"], p["circulating_supply"],
                                                 mpp["floor_factor_bps"], unit_scale).nav_floor_usd_e8
        floors[p["epoch"]] = (f, p)
        print(f"  epoch {p['epoch']}: verified_net_assets {p['verified_net_assets']}, circulating_supply "
              f"{p['circulating_supply']} -> nav_floor_usd_e8 {f} (published nav_per_unit {p['nav_per_unit']})")
    check("every recomputed floor equals the published nav_per_unit",
          all(f == p["nav_per_unit"] for f, p in floors.values()))
    low_epoch = min(floors, key=lambda e: (floors[e][0], e))
    latest_epoch = max(floors)
    cases = [("lowest", low_epoch, floors[low_epoch][0]), ("latest", latest_epoch, floors[latest_epoch][0])]
    for name, e, f in cases:
        print(f"  case {name}: epoch {e}, NAV floor {f} (USD {f / 1e8:.8f}); discount boundary "
              f"{mp.compute_discount_boundary(f, trig_d)}, premium boundary {mp.compute_premium_boundary(f, trig_p)}")

    # -- raw trace from the archive (reads_key.jsonl at 4da24d1)
    print("\n== raw trace (reads_key.jsonl @4da24d1)")
    li, init = find(reads, "blockscout Initialize logs wA666")
    lm, mod = find(reads, "blockscout ModifyLiquidity logs wA666")
    ls, sw = find(reads, "blockscout Swap logs wA666")
    ld, dec = find(reads, "wA666.decimals @close")
    check(f"wA666 decimals = 6 (L{ld})", int(dec["response"]["result"], 16) == 6)
    il = init["response"]["result"]
    check(f"one Initialize log, hooks 0x0, sqrtPrice 2^96 (L{li})", len(il) == 1 and
          words(il[0]["data"])[2] == 0 and words(il[0]["data"])[3] == Q96 and
          il[0]["topics"][2][-40:] == USDC[2:] and il[0]["topics"][3][-40:] == WA666[2:])
    t_init = int(il[0]["timeStamp"], 16)

    events = []  # (block, logIndex, ts, kind, payload)
    for x in mod["response"]["result"]:
        assert x["topics"][0] == TOPIC_MODIFY and x["topics"][1] == POOL_ID
        w = words(x["data"])
        events.append((int(x["blockNumber"], 16), int(x["logIndex"], 16), int(x["timeStamp"], 16), "modify",
                       {"lower": signed(w[0], 256), "upper": signed(w[1], 256), "delta": signed(w[2], 256),
                        "tx": x["transactionHash"]}))
    for x in sw["response"]["result"]:
        assert x["topics"][0] == TOPIC_SWAP and x["topics"][1] == POOL_ID
        w = words(x["data"])
        events.append((int(x["blockNumber"], 16), int(x["logIndex"], 16), int(x["timeStamp"], 16), "swap",
                       {"amount0": signed(w[0], 256), "amount1": signed(w[1], 256), "sqrtp": w[2], "liq": w[3],
                        "tick": signed(w[4], 256), "fee": w[5], "tx": x["transactionHash"]}))
    events.sort(key=lambda e: (e[0], e[1]))
    nswap = sum(1 for e in events if e[3] == "swap")
    check(f"90 Swap logs (L{ls}) and 3 ModifyLiquidity logs (L{lm})", nswap == 90 and len(events) == 93)
    trace_rows = [(int(r["block"]), int(r["log_index"]), r["tx"].lower(), int(r["sqrt_price_x96_after_event"]),
                   int(r["tick_event"])) for r in swaps_csv]
    log_rows = [(e[0], e[1], e[4]["tx"].lower(), e[4]["sqrtp"], e[4]["tick"]) for e in events if e[3] == "swap"]
    check("each Swap log matches its row in swaps_2026-12-14.csv (block, log index, tx, sqrtPriceX96, tick)",
          trace_rows == log_rows, f"{len(log_rows)} rows")

    # Pool state after each block: replay ModifyLiquidity per position; in-range liquidity at the block-end tick.
    positions = {}
    states = []  # one per block with a swap or liquidity change: (ts, block, sqrtp, L, volume_usdc_atoms, refs)
    sqrtp, tick = Q96, 0
    i = 0
    while i < len(events):
        blk = events[i][0]
        vol, refs = 0, []
        while i < len(events) and events[i][0] == blk:
            b, lx, ts, kind, p = events[i]
            if kind == "modify":
                positions[(p["lower"], p["upper"])] = positions.get((p["lower"], p["upper"]), 0) + p["delta"]
            else:
                sqrtp, tick = p["sqrtp"], p["tick"]
                vol += abs(p["amount0"])
                refs.append(f"{p['tx']}#{lx}")
            i += 1
        L = sum(v for (lo, hi), v in positions.items() if lo <= tick < hi)
        states.append((ts, blk, sqrtp, L, vol, refs))
    full_range = (-887270, 887270)
    check("liquidity after every block = the one full-range position (-887270..887270), 3,000,000,000",
          all(s[3] == 3_000_000_000 for s in states) and positions.get(full_range) == 3_000_000_000 and
          all(v == 0 for k, v in positions.items() if k != full_range))
    t_seed = states[0][0]
    print(f"  Initialize {iso(t_init)} (block {int(il[0]['blockNumber'], 16)}); first liquidity {iso(t_seed)} "
          f"(block {states[0][1]}); no liquidity for {t_seed - t_init} s in between, so the observations start "
          f"at the first liquidity")
    # one blocks-with-several-swaps note: those swaps are merged into one block-end state (sum of their volume)
    multi = [s for s in states if len(s[5]) > 1]
    print(f"  {len(states)} block-end states from {nswap} swaps and 1 seed ({len(multi)} blocks hold more than "
          f"one swap; each such block is one state with the summed USDC volume)")

    # -- window-end reads (reads_windows.jsonl)
    print("\n== window-end reads (reads_windows.jsonl)")
    ends = window_ends()
    wend = []
    for k, end in enumerate(ends, 1):
        hdr = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("block ") and
               r["label"].endswith(f"(window end {iso(end)})")]
        s0 = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("StateView.getSlot0") and
              r["label"].endswith(f"(window end {iso(end)})")]
        lq = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("StateView.getLiquidity") and
              r["label"].endswith(f"(window end {iso(end)})")]
        (n1, h1), (n2, h2) = hdr
        b = int(h1["response"]["result"]["number"], 16)
        t1, t2 = int(h1["response"]["result"]["timestamp"], 16), int(h2["response"]["result"]["timestamp"], 16)
        ok_block = int(h2["response"]["result"]["number"], 16) == b + 1 and t1 <= end < t2 and \
            h2["response"]["result"]["parentHash"] == h1["response"]["result"]["hash"]
        (ns, rs), (nl, rl) = s0[0], lq[0]
        sw0 = words(rs["response"]["result"])
        s_sqrt, s_tick, s_pf, s_lp = sw0[0], signed(sw0[1], 256), sw0[2], sw0[3]
        s_liq = int(rl["response"]["result"], 16)
        prior = [s for s in states if s[1] <= b]
        exp = prior[-1]
        ok_state = s_sqrt == exp[2] and s_liq == exp[3] and \
            rs["request"]["params"][1] == hex(b) and rl["request"]["params"][1] == hex(b)
        check(f"window {k} end {iso(end)}: block {b} ({iso(t1)}; next {iso(t2)}) is the last at or before the end, "
              f"and getSlot0/getLiquidity (L{ns}, L{nl}) equal the trace's state after block {exp[1]}",
              ok_block and ok_state)
        wend.append({"end": end, "block": b, "block_ts": t1, "sqrtp": s_sqrt, "tick": s_tick, "liq": s_liq,
                     "fee": swap_fee_pips(s_pf, s_lp), "lines": (n1, n2, ns, nl), "pf": s_pf, "lp": s_lp})

    # -- observations per window
    def obs_for(start, end):
        """(dt, price_e8, volume_e8, pool, ref, ts) for the state carried in plus each block-end state inside."""
        carried = [s for s in states if s[0] <= start]
        inside = [s for s in states if start < s[0] <= end]
        seq = ([(start, carried[-1], True)] if carried else []) + [(s[0], s, False) for s in inside]
        out = []
        for j, (t, s, is_carried) in enumerate(seq):
            t_next = seq[j + 1][0] if j + 1 < len(seq) else end
            L, sp = s[3], s[2]
            base = L * sp // Q96                    # wA666 atoms (virtual reserve of the full-range position)
            quote = (L * Q96 // sp) * 100           # USDC atoms -> USD e8 (1 USDC = 1 USD)
            pool = mp.ConstantProductPoolState(base_reserve_atoms=base, quote_reserve_usd_e8=quote,
                                               unit_scale=unit_scale, fee_bps=6)
            price = mp.constant_product_spot_price_usd_e8(pool)
            vol = 0 if is_carried else s[4] * 100
            ref = "carried in" if is_carried else ("seed " + str(s[1]) if not s[5] else ";".join(s[5]))
            out.append((t_next - t, price, vol, pool, ref, t, s[2], s[1]))
        return out

    print("\n== observations (our mapping; full table in observations.csv)")
    print("  one observation per block-end pool state: dt = seconds until the next state or the window end;")
    print("  price_usd_e8 = constant_product_spot_price_usd_e8 of the full-range position's virtual reserves")
    print("  (base = L*sqrtP/2^96 wA666 atoms, quote = L*2^96/sqrtP USDC atoms x 100); volume = USDC swapped in")
    print("  that block x 100; the state carried into a window counts with volume 0. USDC is taken at 1 USD.")
    windows, obs_rows, maxdiff = [], [], 0
    for k, end in enumerate(ends, 1):
        start = end - window_seconds
        obs = obs_for(start, end)
        for o in obs:
            exact = Q96 * Q96 * 100_000_000 // (o[6] * o[6])
            maxdiff = max(maxdiff, abs(exact - o[1]))
        total = sum(o[0] for o in obs)
        want = end - max(start, t_seed)
        check(f"window {k}: sum of dt = {total} s = end - max(start, first liquidity), <= {window_seconds}",
              total == want and total <= window_seconds)
        windows.append((k, start, end, obs))
    check("reserve-based price vs exact sqrtPrice price: largest gap over every observation (USD 1e-8 units)",
          maxdiff <= 1, str(maxdiff))

    # -- readings
    rows = []
    print("\n== per window and NAV case")
    for (k, start, end, obs), we in zip(windows, wend):
        nswaps = sum(len(o[4].split(";")) for o in obs if o[4].startswith("0x"))
        vobs = [mp.VenueObservation(dt_seconds=o[0], price_usd_e8=o[1], volume_usd_e8=o[2]) for o in obs]
        end_price = obs[-1][1]
        check(f"window {k}: last observation's price is the window-end read's price",
              obs[-1][6] == we["sqrtp"])
        for case, epoch, floor in cases:
            db = mp.compute_discount_boundary(floor, trig_d)
            pb = mp.compute_premium_boundary(floor, trig_p)
            # Reading A: the node's envelope recompute path, every observation, no slippage gate.
            m = mp.compute_discount_metrics(vobs, floor, trig_d, window_seconds)
            resp = mp.compute_discount_response_bps(m.response_curve_metrics())
            uncapped = (weights.time_weight * m.frequency_time_bps + weights.volume_weight * m.frequency_volume_bps
                        + weights.severity_weight * m.severity_bps) // mp.WEIGHT_DENOM
            if end_price < db:
                a_in, fee = v4_cost_to_reach(we["sqrtp"], sqrt_for_price_e8(db), we["liq"], we["fee"])
            else:
                a_in, fee = 0, 0
            depth = (a_in + fee) * 100
            limits = mp.ReserveDeployLimits(available_alignment_reserve_usd_e8=funded, venue_policy_cap_usd_e8=per_epoch,
                                            depth_limited_cap_usd_e8=depth, cooldown_limited_cap_usd_e8=funded)
            cap = mp.compute_reserve_deploy_cap(funded, resp, limits)
            order = [("available_alignment_reserve", funded), ("venue_policy_cap (per-epoch)", per_epoch),
                     ("response_cap", cap.response_cap_usd_e8), ("depth_limited_cap", depth),
                     ("cooldown_limited_cap", funded)]
            binding = next(n for n, v in order if v == cap.reserve_deploy_cap_usd_e8)
            # Rust's own depth function on the same window-end state, with the slippage limit lifted and no fee,
            # as a cross-check of the v4 figure before fee.
            last_pool = obs[-1][3]
            try:
                rust_pre = mp.quote_cost_to_reach_price_usd_e8(
                    mp.ConstantProductPoolState(base_reserve_atoms=last_pool.base_reserve_atoms,
                                                quote_reserve_usd_e8=last_pool.quote_reserve_usd_e8,
                                                unit_scale=unit_scale, fee_bps=0), db, 10_000) if end_price < db else 0
            except mp.MarketPolicyError as e:
                rust_pre = type(e).__name__
            try:
                rust_limit = mp.quote_cost_to_reach_price_usd_e8(last_pool, db, slip) if end_price < db else 0
            except mp.MarketPolicyError as e:
                rust_limit = type(e).__name__
            # Reading B: replay_evm_venue_evidence's L261-278 gate on each observation.
            elig, excl, latest_depth_b = [], {}, 0
            for o in obs:
                err = None
                if o[1] < db:
                    try:
                        mp.quote_cost_to_reach_price_usd_e8(o[3], db, slip)
                    except mp.MarketPolicyError as e:
                        err = type(e).__name__
                if err is None and o[1] > pb:
                    try:
                        mp.quote_cost_to_reach_price_usd_e8(o[3], pb, slip)
                    except mp.MarketPolicyError as e:
                        err = type(e).__name__
                if err:
                    excl[err] = excl.get(err, 0) + 1
                    continue
                latest_depth_b = mp.quote_cost_to_reach_price_usd_e8(o[3], db, slip) if o[1] < db else 0
                elig.append(mp.VenueObservation(dt_seconds=o[0], price_usd_e8=o[1], volume_usd_e8=o[2]))
            if elig:
                mb = mp.compute_discount_metrics(elig, floor, trig_d, window_seconds)
                rb = mp.compute_discount_response_bps(mb.response_curve_metrics())
                capb = mp.compute_reserve_deploy_cap(funded, rb, mp.ReserveDeployLimits(
                    available_alignment_reserve_usd_e8=funded, venue_policy_cap_usd_e8=per_epoch,
                    depth_limited_cap_usd_e8=latest_depth_b, cooldown_limited_cap_usd_e8=funded))
                b_text = f"eligible {len(elig)}/{len(obs)}; response {rb} bps; cap ${usd(capb.reserve_deploy_cap_usd_e8)}"
            else:
                b_text = f"eligible 0/{len(obs)}: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap"
            excl_text = ", ".join(f"{v} {n}" for n, v in sorted(excl.items())) or "none"
            breach_dt = m.breach_time_seconds
            rows.append({
                "window": k, "start_utc": iso(start), "end_utc": iso(end), "end_block": we["block"],
                "swaps": nswaps, "observations": len(obs), "nav_case": f"{case} (epoch {epoch})",
                "nav_floor_usd_e8": floor, "discount_boundary_usd_e8": db, "end_price_usd_e8": end_price,
                "breach_time_seconds": breach_dt, "frequency_time_bps": m.frequency_time_bps,
                "frequency_volume_bps": m.frequency_volume_bps, "severity_bps": m.severity_bps,
                "response_uncapped_bps": uncapped, "response_bps": resp,
                "response_cap_usd_e8": cap.response_cap_usd_e8, "per_epoch_cap_usd_e8": per_epoch,
                "depth_v4_usdc_atoms_before_fee": a_in, "depth_v4_fee_atoms": fee, "depth_limited_cap_usd_e8": depth,
                "rust_depth_no_fee_no_limit_usd_e8": rust_pre, "rust_depth_with_limit": rust_limit,
                "available_usd_e8": funded, "cooldown_cap_usd_e8": funded,
                "reserve_deploy_cap_usd_e8": cap.reserve_deploy_cap_usd_e8, "binding": binding,
                "readingB_eligible": len(elig), "readingB_excluded": excl_text, "readingB": b_text,
                "swap_fee_pips": we["fee"]})
            if isinstance(rust_pre, int) and end_price < db:
                gap = abs(rust_pre - a_in * 100)
                check(f"window {k} {case}: Rust depth formula (no fee, limit lifted) {rust_pre} vs v4 {a_in * 100} "
                      f"USD 1e-8 before fee: within one USDC atom (100)", gap <= 100)
        for o in obs:
            obs_rows.append({"window": k, "state_ts_utc": iso(o[5]), "block": o[7], "dt_seconds": o[0],
                             "sqrt_price_x96": o[6], "price_usd_e8": o[1], "volume_usd_e8": o[2],
                             "base_reserve_atoms": o[3].base_reserve_atoms,
                             "quote_reserve_usd_e8": o[3].quote_reserve_usd_e8, "source": o[4]})

    # -- print the window table
    print("\n== reading A (node envelope recompute path: every observation, no slippage gate)")
    print("win end (UTC)          swaps obs NAV case          end price  ft_bps fv_bps sev_bps uncapped resp   "
          "response cap  depth (v4+fee)  deploy cap  binding")
    for r in rows:
        print(f"{r['window']:>3} {r['end_utc']} {r['swaps']:>5} {r['observations']:>3} {r['nav_case']:<17} "
              f"{r['end_price_usd_e8'] / 1e8:>10.6f} {r['frequency_time_bps']:>6} {r['frequency_volume_bps']:>6} "
              f"{r['severity_bps']:>7} {r['response_uncapped_bps']:>8} {r['response_bps']:>5} "
              f"{usd(r['response_cap_usd_e8']):>12} {usd(r['depth_limited_cap_usd_e8']):>15} "
              f"{usd(r['reserve_deploy_cap_usd_e8']):>11}  {r['binding']}")
    print("\n== reading B (replay_evm_venue_evidence L261-278: an observation more than the slippage limit from a")
    print("   boundary is ineligible; any Err from quote_cost_to_reach_price_usd_e8 excludes it)")
    for r in rows:
        print(f"{r['window']:>3} {r['nav_case']:<17} {r['readingB']}; excluded: {r['readingB_excluded']}")
    print("\n== Rust depth function on each window-end state (fee 0, slippage limit lifted) vs v4 before fee")
    for r in rows:
        print(f"{r['window']:>3} {r['nav_case']:<17} rust {r['rust_depth_no_fee_no_limit_usd_e8']}  "
              f"v4 {r['depth_v4_usdc_atoms_before_fee'] * 100}  with the 100 bps limit: {r['rust_depth_with_limit']}")

    with open(os.path.join(HERE, "windows.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(HERE, "observations.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(obs_rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(obs_rows)
    print(f"\nwrote windows.csv ({len(rows)} rows) and observations.csv ({len(obs_rows)} rows)")
    print("\nChecks:")
    for _, line in CHECKS:
        print(f"- {line}")
    n_pass = sum(ok for ok, _ in CHECKS)
    print(f"{n_pass} PASS, {len(CHECKS) - n_pass} FAIL")
    return 0 if n_pass == len(CHECKS) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # LF output on every OS
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "fetch":
        fetch()
    elif cmd == "run":
        sys.exit(run())
    else:
        sys.exit(__doc__)
