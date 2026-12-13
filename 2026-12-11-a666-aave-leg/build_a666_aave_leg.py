"""Financing cost and liquidation distance of the Aave v3 Arbitrum leg of Post Fiat's A666 NAVCoin reserve
(WETH collateral, USDC variable debt), at every 4:00 PM ET close from the first borrow to one close, against the
3-month bill; and the borrow rate the same leg would face at $1M, $10M and $50M of debt at that close.

Run:    python build_a666_aave_leg.py            (replays the archived raw reads in this folder; no network
                                                 except Treasury's bill CSV)
        python build_a666_aave_leg.py --fetch    (re-reads every value from a public Arbitrum archive node first)
        python build_a666_aave_leg.py --fetch --end 2027-01-15   (another end date)
Needs:  Python 3.9+; standard library only; no API keys.
Writes: a666_aave_reads_<end>.json (every on-chain read: label, block, contract, calldata, raw hex; node and pull time)
        a666_aave_closes_<end>.csv (per close: block, collateral, debt, health factor, ETH price, liquidation price,
                                    USDC borrow rate, utilization, bill, spread)
        a666_aave_size_curve_<end>.csv ($1M, $10M, $50M of debt at the end close: rate, carry, cap and liquidity)
and prints the tables and checks used in the memo.

The owner address comes from Post Fiat's own reserve-proof inputs: postfiatl1v2 (db159c4)
tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json,
field quantity_evidence.proof.owner, with positions collateral-weth and debt-usdc on pool 0x794a...14ad.
"""
import argparse
import csv
import datetime as dt
import io
import json
import time
import urllib.request

NODES = ["https://arbitrum-one.public.blastapi.io"]  # keyless archive node that served every read here
BLOCK_HINT = "https://coins.llama.fi/block/arbitrum/{ts}"
TSY_BILLS_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                 "{year}/all?type=daily_treasury_bill_rates&field_tdr_date_value={year}&page&_format=csv")
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
OWNER = "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0"
POOL = "0x794a61358d6845594f94dc1db02a252b5b4814ad"
USDC = "0xaf88d065e77c8cc2239327c5edb3a432268e5831"
WETH = "0x82af49447d8a07e3bd95bd0d56f35241523fbab1"
FIRST_DEBT_BLOCK, LAST_EMPTY_BLOCK = 472599492, 472599491   # from bisection on getUserAccountData debt (both archived)
START = dt.date(2026, 6, 12)
YEAR_S = 365 * 86400
SIZES_USD = (1_000_000, 10_000_000, 50_000_000)
NYSE_HOLIDAYS = {dt.date(2026, 6, 19), dt.date(2026, 7, 3), dt.date(2026, 9, 7), dt.date(2026, 11, 26),
                 dt.date(2026, 12, 25), dt.date(2027, 1, 1), dt.date(2027, 1, 18), dt.date(2027, 2, 15)}
EARLY_CLOSES = {dt.date(2026, 11, 27), dt.date(2026, 12, 24)}  # 1:00 PM ET
READS, FETCHED = [], []


# ---------------------------------------------------------------- keccak-256 (function selectors)
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def keccak256(data):
    rate = 136
    p = bytearray(data) + b"\x01"
    p += b"\x00" * ((-len(p)) % rate)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        for rc in _RC:
            c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
            a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
            a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            a[0][0] ^= rc
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def sel(signature):
    return "0x" + keccak256(signature.encode()).hex()[:8]


def http(url, body=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8")


def rpc(method, params):
    last = None
    for attempt in range(6):
        for node in NODES:
            try:
                r = json.loads(http(node, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))
                if "result" in r:
                    return r["result"]
                last = r.get("error")
            except Exception as e:
                last = str(e)
        time.sleep(1 + 2 * attempt)
    raise RuntimeError(f"{method} failed: {last}")


class Chain:
    """Live reads (--fetch) or replay from the archive. Every read is keyed by (block, contract, calldata)."""
    def __init__(self, archive):
        self.archive = archive
        self.idx = {(r["block"], r["contract"], r["calldata"]): r["raw"] for r in (archive or {}).get("reads", [])}
        self.blocks = {int(k): v for k, v in (archive or {}).get("block_times", {}).items()}

    def call(self, label, to, sig, args, block):
        data = sel(sig) + args
        if self.archive is not None:
            raw = self.idx[(block, to, data)]
        else:
            raw = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
            time.sleep(0.05)
        READS.append({"label": label, "block": block, "contract": to, "function": sig, "calldata": data, "raw": raw})
        return raw

    def block_ts(self, b):
        if b not in self.blocks:
            self.blocks[b] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
        return self.blocks[b]

    def block_at(self, ts):
        if self.archive is not None:
            return self.archive["close_blocks"][str(ts)]
        b = json.loads(http(BLOCK_HINT.format(ts=ts)))["height"]
        while self.block_ts(b) > ts:
            b -= 1
        while self.block_ts(b + 1) <= ts:
            b += 1
        return b


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def arg(a):
    return a.lower().replace("0x", "").rjust(64, "0")


def addr(raw):
    return "0x" + raw[-40:].lower()


def close_utc(day):
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    hour = (13 if day in EARLY_CLOSES else 16) + (4 if dst else 5)
    return dt.datetime(day.year, day.month, day.day, hour, tzinfo=dt.timezone.utc)


def trading_days(start, end):
    d = start
    while d <= end:
        if d.weekday() < 5 and d not in NYSE_HOLIDAYS:
            yield d
        d += dt.timedelta(days=1)


def apy(apr):
    return (1 + apr / YEAR_S) ** YEAR_S - 1


def rate_at(u, opt, base, s1, s2):
    """Aave v3 variable borrow rate (APR) at utilization u: base + slope1 below the kink, then slope2 above it."""
    if u <= opt:
        return base + s1 * u / opt
    return base + s1 + s2 * (u - opt) / (1 - opt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default="2026-12-11", help="last close, YYYY-MM-DD")
    ap.add_argument("--fetch", action="store_true", help="re-read every value from the archive node")
    a = ap.parse_args()
    end = dt.date.fromisoformat(a.end)
    tag = end.isoformat()
    arch_fn = f"a666_aave_reads_{tag}.json"
    archive = None if a.fetch else json.load(open(arch_fn))
    ch = Chain(archive)
    checks = [("in-script keccak-256 gives the known selector balanceOf(address) = 0x70a08231", sel("balanceOf(address)") == "0x70a08231")]

    # Addresses discovered on-chain at the end close.
    t_end = int(close_utc(end).timestamp())
    b_end = ch.block_at(t_end)
    prov = addr(ch.call("Pool ADDRESSES_PROVIDER", POOL, "ADDRESSES_PROVIDER()", "", b_end))
    dprov = addr(ch.call("Provider getPoolDataProvider", prov, "getPoolDataProvider()", "", b_end))
    oracle = addr(ch.call("Provider getPriceOracle", prov, "getPriceOracle()", "", b_end))
    rd_end = words(ch.call("Pool getReserveData(USDC) [end]", POOL, "getReserveData(address)", arg(USDC), b_end))
    a_token, debt_token, strategy = ("0x" + hex(rd_end[8])[2:].rjust(40, "0"), "0x" + hex(rd_end[10])[2:].rjust(40, "0"),
                                     "0x" + hex(rd_end[11])[2:].rjust(40, "0"))

    # The first borrow: the two blocks that bracket it.
    pre = words(ch.call("getUserAccountData(owner) [last empty block]", POOL, "getUserAccountData(address)", arg(OWNER), LAST_EMPTY_BLOCK))
    post = words(ch.call("getUserAccountData(owner) [first debt block]", POOL, "getUserAccountData(address)", arg(OWNER), FIRST_DEBT_BLOCK))
    t_first = ch.block_ts(FIRST_DEBT_BLOCK)
    checks.append((f"first borrow bracketed: debt 0 at block {LAST_EMPTY_BLOCK}, ${post[1] / 1e8:,.2f} at block {FIRST_DEBT_BLOCK} "
                   f"({dt.datetime.fromtimestamp(t_first, dt.timezone.utc):%Y-%m-%d %H:%M} UTC)", pre[1] == 0 and post[1] > 0))

    # Treasury 3-month bill, latest row published before each close.
    bills = {}
    for yr in sorted({d.year for d in trading_days(START, end)} | {START.year}):
        FETCHED.append(TSY_BILLS_CSV.format(year=yr))
        for r in csv.DictReader(io.StringIO(http(TSY_BILLS_CSV.format(year=yr)))):
            bills[dt.datetime.strptime(r["Date"], "%m/%d/%Y").date()] = float(r["13 WEEKS COUPON EQUIVALENT"]) / 100

    def bill_before(day):
        d = max(k for k in bills if k < day)
        cey = bills[d]
        return d, cey, (1 + cey * 91 / 365) ** (365 / 91) - 1

    rows = []
    close_blocks = {}
    for day in trading_days(START, end):
        ts = int(close_utc(day).timestamp())
        b = ch.block_at(ts)
        close_blocks[str(ts)] = b
        u = words(ch.call(f"[{day}] getUserAccountData(owner)", POOL, "getUserAccountData(address)", arg(OWNER), b))
        r = words(ch.call(f"[{day}] getReserveData(USDC)", dprov, "getReserveData(address)", arg(USDC), b))
        p_eth = words(ch.call(f"[{day}] oracle getAssetPrice(WETH)", oracle, "getAssetPrice(address)", arg(WETH), b))[0] / 1e8
        coll, debt, hf = u[0] / 1e8, u[1] / 1e8, u[5] / 1e18
        total_a, total_vd = r[2] / 1e6, r[4] / 1e6
        borrow_apr = r[6] / 1e27
        d_bill, cey, bill = bill_before(day)
        rows.append({"close": day.isoformat(), "close_utc": dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%H:%M"),
                     "block": b, "collateral_usd": round(coll, 2), "debt_usd": round(debt, 2),
                     "health_factor": round(hf, 4), "liq_threshold_bps": u[3], "eth_usd": round(p_eth, 2),
                     "eth_liquidation_price": round(p_eth / hf, 2) if debt > 0 else "",
                     "eth_drop_to_liquidation_pct": round((1 - 1 / hf) * 100, 2) if debt > 0 else "",
                     "usdc_borrow_apy_pct": round(apy(borrow_apr) * 100, 4),
                     "usdc_utilization_pct": round(total_vd / total_a * 100, 2),
                     "bill_row": d_bill.isoformat(), "bill_apy_pct": round(bill * 100, 4),
                     "spread_over_bill_bp": round((apy(borrow_apr) - bill) * 1e4, 1)})
    checks.append((f"{len(rows)} closes from {rows[0]['close']} to {rows[-1]['close']}: each read at the last Arbitrum block at or "
                   "before the close (block time <= close < next block's time, from the archived block times)",
                   all(ch.blocks[b] <= int(ts) < ch.blocks[b + 1] for ts, b in close_blocks.items())))
    checks.append(("the leg carried debt at every close", all(r["debt_usd"] > 0 for r in rows)))

    # Cost paid, close to close: debt x borrow rate x time, and the same at the bill.
    paid = bill_cost = 0.0
    for r0, r1 in zip(rows, rows[1:]):
        dt_y = (dt.date.fromisoformat(r1["close"]) - dt.date.fromisoformat(r0["close"])).days / 365
        paid += r0["debt_usd"] * r0["usdc_borrow_apy_pct"] / 100 * dt_y
        bill_cost += r0["debt_usd"] * r0["bill_apy_pct"] / 100 * dt_y
    span_y = (dt.date.fromisoformat(rows[-1]["close"]) - dt.date.fromisoformat(rows[0]["close"])).days / 365
    avg_debt = sum(r["debt_usd"] for r in rows) / len(rows)

    # Size curve at the end close.
    caps = words(ch.call("DataProvider getReserveCaps(USDC) [end]", dprov, "getReserveCaps(address)", arg(USDC), b_end))
    ird = words(ch.call("Strategy getInterestRateData(USDC) [end]", strategy, "getInterestRateData(address)", arg(USDC), b_end))
    cash = words(ch.call("USDC balanceOf(aToken) [end]", USDC, "balanceOf(address)", arg(a_token), b_end))[0] / 1e6
    opt, base, s1, s2 = (x / 1e27 for x in ird)
    last = rows[-1]
    r_end = words(ch.call("DataProvider getReserveData(USDC) [end, size curve]", dprov, "getReserveData(address)", arg(USDC), b_end))
    total_a, total_vd, live_apr = r_end[2] / 1e6, r_end[4] / 1e6, r_end[6] / 1e27
    u_now = total_vd / (total_vd + cash)
    model_now = rate_at(u_now, opt, base, s1, s2)
    checks.append((f"rate model reproduces the live borrow rate at the end close: {model_now * 100:.4f}% vs {live_apr * 100:.4f}% APR "
                   f"(utilization {u_now * 100:.2f}% = debt / (debt + cash))", abs(model_now - live_apr) < 2e-6))
    cap_room = caps[0] - total_vd
    curve = []
    for size in SIZES_USD:
        u_new = (total_vd + size) / (total_vd + cash)
        feasible_liq, feasible_cap = size <= cash, size <= cap_room
        apr = rate_at(min(u_new, 1.0), opt, base, s1, s2)
        curve.append({"debt_usd": size, "utilization_after_pct": round(u_new * 100, 2),
                      "borrow_apy_pct": round(apy(apr) * 100, 4) if feasible_liq else "",
                      "spread_over_bill_bp": round((apy(apr) - last["bill_apy_pct"] / 100) * 1e4, 1) if feasible_liq else "",
                      "yearly_cost_usd": round(size * apy(apr)) if feasible_liq else "",
                      "within_available_liquidity": feasible_liq, "within_borrow_cap": feasible_cap})
    checks.append(("caps read in whole USDC (getReserveCaps: borrow, supply) and below supply", caps[0] < caps[1]))

    # ---------------- write
    if a.fetch:
        archive = {"node": NODES[0], "pulled_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "owner_source": "postfiatl1v2 db159c4 tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/"
                                   "epoch-8/inputs/aave-arbitrum.json (quantity_evidence.proof.owner)",
                   "close_blocks": close_blocks, "block_times": {str(k): v for k, v in sorted(ch.blocks.items())},
                   "reads": READS}
        with open(arch_fn, "w", newline="\n") as fh:
            json.dump(archive, fh, indent=1)
    with open(f"a666_aave_closes_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(f"a666_aave_size_curve_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(curve[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(curve)

    # ---------------- print
    print(f"A666 Aave v3 Arbitrum leg: owner {OWNER} (Post Fiat reserve-proof inputs), pool {POOL}")
    print(f"Archive node {NODES[0]}; reads {'fetched now' if a.fetch else 'replayed from ' + arch_fn}; "
          f"pulled {(archive or {}).get('pulled_utc', 'now')}")
    print(f"USDC aToken {a_token}, variable debt token {debt_token}, rate strategy {strategy}, data provider {dprov}, oracle {oracle}")
    print(f"First borrow: block {FIRST_DEBT_BLOCK} ({dt.datetime.fromtimestamp(t_first, dt.timezone.utc):%Y-%m-%d %H:%M} UTC), "
          f"debt ${post[1] / 1e8:,.2f}; block {LAST_EMPTY_BLOCK} debt $0.00")
    print(f"\nPer close ({len(rows)} closes; full table in a666_aave_closes_{tag}.csv). First, monthly, last:\n")
    print("| Close | Block | Collateral | Debt | HF | ETH | ETH liq. price | ETH drop to liq. | USDC borrow APY | Utilization | Bill APY | Spread |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    shown = [rows[0]] + [r for r0, r in zip(rows, rows[1:]) if r["close"][:7] != r0["close"][:7]] + [rows[-1]]
    seen = set()
    for r in shown:
        if r["close"] in seen:
            continue
        seen.add(r["close"])
        print(f"| {r['close']} | {r['block']} | ${r['collateral_usd']:,.2f} | ${r['debt_usd']:,.2f} | {r['health_factor']} | "
              f"${r['eth_usd']:,.2f} | ${r['eth_liquidation_price']:,.2f} | {r['eth_drop_to_liquidation_pct']}% | "
              f"{r['usdc_borrow_apy_pct']:.4f}% | {r['usdc_utilization_pct']}% | {r['bill_apy_pct']:.4f}% | {r['spread_over_bill_bp']} bp |")
    hf_min = min(rows, key=lambda r: r["health_factor"])
    spreads = [r["spread_over_bill_bp"] for r in rows]
    print(f"\nWindow summary: average debt ${avg_debt:,.2f}; borrow interest accrued (close to close) ${paid:,.2f} vs ${bill_cost:,.2f} "
          f"at the bill over {span_y:.3f} years; spread over the bill: mean {sum(spreads) / len(spreads):.1f} bp, "
          f"min {min(spreads):.1f}, max {max(spreads):.1f}; closes above the bill {sum(s > 0 for s in spreads)} of {len(spreads)}.")
    print(f"Lowest health factor {hf_min['health_factor']} on {hf_min['close']} (ETH ${hf_min['eth_usd']:,.2f}, "
          f"{hf_min['eth_drop_to_liquidation_pct']}% ETH drop to liquidation).")
    print(f"\nSize curve at the {tag} close (block {b_end}): USDC reserve debt ${total_vd:,.0f}, cash ${cash:,.0f}, "
          f"utilization {u_now * 100:.2f}%, borrow cap {caps[0]:,} USDC (room ${cap_room:,.0f}), supply cap {caps[1]:,} USDC.")
    print(f"Rate model: optimal utilization {opt * 100:.0f}%, base {base * 100:.2f}%, slope1 {s1 * 100:.2f}%, slope2 {s2 * 100:.2f}%; "
          f"bill {last['bill_apy_pct']:.4f}% ({last['bill_row']} row).\n")
    print("| Added debt | Utilization after | Borrow APY | Spread over bill | Yearly cost | Within cash | Within borrow cap |")
    print("|---|---|---|---|---|---|---|")
    for c in curve:
        rate = f"{c['borrow_apy_pct']:.4f}%" if c["within_available_liquidity"] else "n/a (exceeds cash)"
        spr = f"{c['spread_over_bill_bp']} bp" if c["within_available_liquidity"] else "n/a"
        cost = f"${c['yearly_cost_usd']:,}" if c["within_available_liquidity"] else "n/a"
        print(f"| ${c['debt_usd']:,} | {c['utilization_after_pct']}% | {rate} | {spr} | {cost} | "
              f"{'yes' if c['within_available_liquidity'] else 'no'} | {'yes' if c['within_borrow_cap'] else 'no'} |")
    print("\nAssumptions: the collateral is WETH only and the debt USDC only (as in Post Fiat's reserve-proof policy); the "
          "liquidation price holds the debt fixed and moves ETH alone; the size curve holds supply fixed (no new deposits) "
          "and prices the whole added debt at the post-borrow utilization; interest accrued is close-to-close debt x rate.")
    print("\nChecks")
    for name, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'} {name}")


if __name__ == "__main__":
    main()
