"""NAVCoin reserve checker: rerun each proof epoch against a postfiatl1v2 nav-reserve-proof Aave leg file and a profile.

For the leg's checkpoint block it reports, each with PASS or FLAG against the profile's thresholds:
  1. leverage leg: collateral, debt, health factor, ETH liquidation distance, USDC borrow cost vs the 3-month bill,
     and a reconciliation of the published gross_assets / total_liabilities against a fresh chain read (to the unit);
  2. composition gate (Post Fiat white paper sec. 1.2): V_liq / V_NAV against rho_min, the instant cash cap r_max,
     the in-kind cap, and the cash sleeve's yearly drag against the bill;
  3. facility timing option (reserve-redemption spec sec. 11/13): the free option a pinned settlement price gives a
     user at the profile's price age and reservation window, in bp per order, against the redeem spread.

Run:
  python navcoin_reserve_check.py --profile profiles/a666_example.json --archive reads_epoch-8.json
      (replays the archived chain reads, candles, bill row and a byte copy of the leg file; no network)
  python navcoin_reserve_check.py --profile profiles/a666_example.json --archive reads_epoch-8.json --fetch \
      --leg <path or URL of a nav-reserve-proof aave-arbitrum.json>
      (reads everything again from keyless public sources and rewrites the archive)
Needs: Python 3.9+, standard library only, no API keys. Tests: python -m unittest test_navcoin_reserve_check -v
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import sys
import time
import urllib.request

ARB_NODES = ["https://arbitrum-one.public.blastapi.io"]   # keyless Arbitrum archive node
COINBASE = "https://api.exchange.coinbase.com/products/{p}/candles?granularity=300&start={s}&end={e}"
TSY_BILLS_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                 "{year}/all?type=daily_treasury_bill_rates&field_tdr_date_value={year}&page&_format=csv")
DEFAULT_LEG = ("https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/"
               "tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json")
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
USDC_ARB = "0xaf88d065e77c8cc2239327c5edb3a432268e5831"
YEAR_S = 365 * 86400
BPS = 10_000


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


# ---------------------------------------------------------------- formulas (pure; unit-tested)
def apy(apr):
    """Per-second compounding of an annual rate (Aave's ray rates are APRs)."""
    return (1 + apr / YEAR_S) ** YEAR_S - 1


def bill_apy(cey, days=91):
    return (1 + cey * days / 365) ** (365 / days) - 1


def health_factor(collateral, liq_threshold_bps, debt):
    return float("inf") if debt == 0 else collateral * liq_threshold_bps / BPS / debt


def liquidation(eth_price, hf):
    """ETH price at HF = 1 and the fall that gets there, for WETH-only collateral against stable debt."""
    return eth_price / hf, 1 - 1 / hf


def aave_rate(u, optimal, base, slope1, slope2):
    """Aave v3 variable borrow APR at utilization u (kinked model)."""
    if not 0 <= u <= 1:
        raise ValueError("utilization must be in [0, 1]")
    if u <= optimal:
        return base + slope1 * u / optimal
    return base + slope1 + slope2 * (u - optimal) / (1 - optimal)


def composition(noncash, cash, liabilities, h_core, rho_min, h_cash=1.0):
    """White paper sec. 1.2: V_NAV, V_liq, ratio, instant cash cap r_max and in-kind cap at haircut h_core."""
    if not h_core < rho_min < h_cash:
        raise ValueError("the paper requires h_core < rho_min < 1 (cash)")
    v_nav = noncash + cash - liabilities
    v_liq = h_core * noncash + h_cash * cash - liabilities
    r_max = (v_liq - rho_min * v_nav) / (h_cash - rho_min)
    in_kind_max = (v_liq - rho_min * v_nav) / (rho_min - h_core)
    return {"v_nav": v_nav, "v_liq": v_liq, "ratio": v_liq / v_nav, "r_max": r_max, "in_kind_max": in_kind_max}


def option_values(closes, age_bars, window_bars, issue_mult, redeem_mult):
    """Mean free-option value per order (fraction of order value) of a pinned settlement price.

    Redeem payoff max(Br*R - 1, 0) and issue payoff max(1 - Ai*R, 0), R = live price / pinned price, with the pinned
    price `age_bars` old. With a window, the floor decides at the window's end and the upper bound takes the best
    close in the window (hindsight). Returns (redeem_floor, redeem_upper, issue_floor, issue_upper, orders)."""
    n = len(closes)
    rf = ru = i_f = iu = 0.0
    orders = 0
    for k in range(n - age_bars - window_bars):
        p0 = closes[k]
        path = closes[k + age_bars:k + age_bars + window_bars + 1]
        end = path[-1]
        rf += max(redeem_mult * end / p0 - 1, 0.0)
        ru += max(redeem_mult * max(path) / p0 - 1, 0.0)
        i_f += max(1 - issue_mult * end / p0, 0.0)
        iu += max(1 - issue_mult * min(path) / p0, 0.0)
        orders += 1
    if orders == 0:
        raise ValueError("not enough closes for this age and window")
    return rf / orders, ru / orders, i_f / orders, iu / orders, orders


def judge(value, limit, kind):
    """PASS/FLAG with the boundary counted as PASS. kind 'min': value must be >= limit; 'max': value <= limit."""
    if kind == "min":
        return "PASS" if value >= limit else "FLAG"
    if kind == "max":
        return "PASS" if value <= limit else "FLAG"
    raise ValueError(kind)


# ---------------------------------------------------------------- inputs
def load_leg(source):
    if source.startswith("http"):
        raw = urllib.request.urlopen(urllib.request.Request(source, headers=HEADERS), timeout=60).read()
    else:
        with open(source, "rb") as fh:
            raw = fh.read()
    leg = json.loads(raw)
    try:
        proof = leg["quantity_evidence"]["proof"]
        cp = proof["checkpoint_certificate"]["checkpoint"]
        pol = proof["policy"]
        out = {"source": source, "sha256": hashlib.sha256(raw).hexdigest(), "source_id": leg["source_id"],
               "gross_assets": int(leg["gross_assets"]), "total_liabilities": int(leg["total_liabilities"]),
               "owner": proof["owner"].lower(), "pool": pol["pool_address"].lower(), "oracle": pol["oracle_address"].lower(),
               "chain_id": pol["ethereum_chain_id"], "block": int(cp["source_height"]),
               "block_hash": cp["source_block_hash"].lower(), "timestamp_ms": int(cp["source_timestamp_ms"]),
               "positions": [(p["position_id"], p["kind"], p["underlying_asset"].lower()) for p in pol["positions"]]}
    except (KeyError, TypeError) as e:
        raise ValueError(f"not a nav-reserve-proof aave_v3 leg file: missing {e}")
    if leg["quantity_evidence"].get("kind") != "aave_v3" or out["chain_id"] != 42161:
        raise ValueError("only aave_v3 legs on Arbitrum (chain 42161) are supported")
    kinds = {k for _, k, _ in out["positions"]}
    if kinds != {"collateral", "variable_debt"}:
        raise ValueError(f"expected one collateral and one variable_debt position, got {sorted(kinds)}")
    return out


def load_profile(path):
    with open(path, encoding="utf-8") as fh:
        prof = json.load(fh)
    for key in ("leverage", "composition", "facility"):
        if key not in prof:
            raise ValueError(f"profile missing '{key}'")
    c = prof["composition"]
    if not c["h_core"] < c["rho_min"] < 1:
        raise ValueError("profile composition needs h_core < rho_min < 1")
    if not 0 <= c["sleeve_usd"] <= c["cash_usd"]:
        raise ValueError("profile sleeve_usd must be between 0 and cash_usd (the sleeve is part of cash)")
    f = prof["facility"]
    if not (f["issue_multiplier_bps"] >= BPS and 0 < f["redeem_multiplier_bps"] <= BPS):
        raise ValueError("facility multipliers need issue >= 10000 and 0 < redeem <= 10000 bps (spec sec. 11.1)")
    return prof


class Source:
    """Archive replay by default; --fetch reads live and records every read for the archive."""
    def __init__(self, archive, fetch):
        self.fetch = fetch
        self.archive = archive if not fetch else {"reads": [], "pulled_utc": None}
        self.idx = {(r["block"], r["contract"], r["calldata"]): r["raw"] for r in self.archive.get("reads", [])}

    def rpc(self, method, params):
        last = None
        for attempt in range(6):
            for node in ARB_NODES:
                try:
                    req = urllib.request.Request(node, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                                                                   "params": params}).encode(), HEADERS)
                    r = json.loads(urllib.request.urlopen(req, timeout=40).read())
                    if "result" in r:
                        return r["result"]
                    last = r.get("error")
                except Exception as e:
                    last = str(e)
            time.sleep(1 + 2 * attempt)
        raise RuntimeError(f"{method} failed: {last}")

    def call(self, label, to, sig, args, block):
        data = sel(sig) + args
        if self.fetch:
            raw = self.rpc("eth_call", [{"to": to, "data": data}, hex(block)])
            self.archive["reads"].append({"label": label, "block": block, "contract": to, "function": sig,
                                          "calldata": data, "raw": raw})
            return raw
        return self.idx[(block, to, data)]

    def block(self, number):
        if self.fetch:
            b = self.rpc("eth_getBlockByNumber", [hex(number), False])
            self.archive["block"] = {"number": number, "hash": b["hash"].lower(), "timestamp": int(b["timestamp"], 16)}
        return self.archive["block"]


def file_sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def arg(a):
    return a.lower().replace("0x", "").rjust(64, "0")


def http_text(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60).read().decode("utf-8")


def fetch_closes(product, start, end):
    out = {}
    t = start - 300
    while t < end:
        e = min(t + 299 * 300, end - 300)
        iso = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = json.loads(http_text(COINBASE.format(p=product, s=iso(t), e=iso(e))))
        for row in rows:
            if start - 300 <= row[0] <= end - 300:
                out[int(row[0]) + 300] = repr(float(row[4]))
        t = e + 300
        time.sleep(0.12)
    return out


# ---------------------------------------------------------------- the check
def run(leg, prof, src, candle_file):
    res = {"leg": {k: leg[k] for k in ("source", "sha256", "owner", "pool", "block", "block_hash", "timestamp_ms",
                                         "gross_assets", "total_liabilities")}, "checks": []}
    b = src.block(leg["block"])
    res["block"] = b
    res["checks"].append(("block hash at source_height equals the leg's source_block_hash", b["hash"] == leg["block_hash"]))
    res["checks"].append(("block time equals the leg's source_timestamp_ms", b["timestamp"] * 1000 == leg["timestamp_ms"]))
    blk = leg["block"]

    # 1. leverage leg
    u = words(src.call("Pool getUserAccountData(owner)", leg["pool"], "getUserAccountData(address)", arg(leg["owner"]), blk))
    coll_atoms, debt_atoms, lt_bps, hf_raw = u[0], u[1], u[3], u[5]
    collateral, debt, hf = coll_atoms / 1e8, debt_atoms / 1e8, hf_raw / 1e18
    weth = next(a for _, k, a in leg["positions"] if k == "collateral")
    eth = words(src.call("Oracle getAssetPrice(collateral)", leg["oracle"], "getAssetPrice(address)", arg(weth), blk))[0] / 1e8
    liq_price, drop = liquidation(eth, hf)
    prov = "0x" + src.call("Pool ADDRESSES_PROVIDER", leg["pool"], "ADDRESSES_PROVIDER()", "", blk)[-40:]
    dprov = "0x" + src.call("Provider getPoolDataProvider", prov, "getPoolDataProvider()", "", blk)[-40:]
    debt_asset = next(a for _, k, a in leg["positions"] if k == "variable_debt")
    rd = words(src.call("DataProvider getReserveData(debt asset)", dprov, "getReserveData(address)", arg(debt_asset), blk))
    borrow_apy, supply_apy = apy(rd[6] / 1e27), apy(rd[5] / 1e27)
    utilization = rd[4] / rd[2]
    day = dt.datetime.fromtimestamp(leg["timestamp_ms"] // 1000, dt.timezone.utc).date()
    if src.fetch:
        rows = list(csv.DictReader(io.StringIO(http_text(TSY_BILLS_CSV.format(year=day.year)))))
        prior = max((r for r in rows if dt.datetime.strptime(r["Date"], "%m/%d/%Y").date() < day),
                    key=lambda r: dt.datetime.strptime(r["Date"], "%m/%d/%Y"))
        src.archive["bill_row"] = {"Date": prior["Date"], "13 WEEKS COUPON EQUIVALENT": prior["13 WEEKS COUPON EQUIVALENT"],
                                   "source": TSY_BILLS_CSV.format(year=day.year)}
    bill_row = src.archive["bill_row"]
    bill = bill_apy(float(bill_row["13 WEEKS COUPON EQUIVALENT"]) / 100)
    spread_bp = (borrow_apy - bill) * 1e4
    t = prof["leverage"]
    res["leverage"] = {"collateral_usd": collateral, "debt_usd": debt, "liq_threshold_bps": lt_bps, "health_factor": hf,
                       "eth_usd": eth, "eth_liquidation_price": liq_price, "eth_drop_to_liquidation": drop,
                       "borrow_apy": borrow_apy, "supply_apy": supply_apy, "utilization": utilization,
                       "bill_row": bill_row["Date"], "bill_apy": bill, "borrow_spread_bp": spread_bp,
                       "reconcile_assets_diff": coll_atoms - leg["gross_assets"],
                       "reconcile_liabilities_diff": debt_atoms - leg["total_liabilities"],
                       "hf_result": judge(hf, t["min_health_factor"], "min"),
                       "liq_result": judge(drop, t["min_eth_drop_to_liquidation"], "min"),
                       "spread_result": judge(spread_bp, t["max_borrow_spread_bp"], "max")}
    res["checks"].append((f"reconciliation: chain collateral {coll_atoms} = published gross_assets {leg['gross_assets']}",
                          coll_atoms == leg["gross_assets"]))
    res["checks"].append((f"reconciliation: chain debt {debt_atoms} = published total_liabilities {leg['total_liabilities']}",
                          debt_atoms == leg["total_liabilities"]))
    res["checks"].append(("health factor recomputes from collateral x liquidation threshold / debt (within 1e-4)",
                          abs(health_factor(collateral, lt_bps, debt) - hf) < 1e-4))

    # 2. composition gate
    c = prof["composition"]
    comp = composition(c["noncash_usd"], c["cash_usd"], c["liabilities_usd"], c["h_core"], c["rho_min"])
    sleeve_yield = supply_apy if c.get("sleeve_yield") == "aave_supply" else 0.0
    # Drag is on the on-chain instant-redemption sleeve only (the paper's pfUSDC sleeve), not on all cash in V_liq.
    sleeve_share = c["sleeve_usd"] / comp["v_nav"]
    drag_bp = sleeve_share * (bill - sleeve_yield) * 1e4
    r_max_share = comp["r_max"] / comp["v_nav"]
    res["composition"] = dict(comp, sleeve_yield=sleeve_yield, sleeve_share=sleeve_share, drag_bp=drag_bp,
                              r_max_share=r_max_share,
                              gate_result=judge(comp["ratio"], c["rho_min"], "min"),
                              r_max_result=judge(r_max_share, c["min_r_max_share"], "min"),
                              sleeve_cover_result=judge(c["sleeve_usd"], comp["r_max"], "min"),
                              drag_result=judge(drag_bp, c["max_sleeve_drag_bp"], "max"))

    # 3. facility timing option
    f = prof["facility"]
    end = leg["timestamp_ms"] // 1000 // 300 * 300
    start = end - f["lookback_days"] * 86400
    if src.fetch:
        closes = fetch_closes(f["settlement_product"], start, end)
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["bar_end_unix", "close"])
        for ts in sorted(closes):
            w.writerow([ts, closes[ts]])
        with open(candle_file, "wb") as fh:
            with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
                gz.write(buf.getvalue().encode())
    with gzip.open(candle_file, "rt", newline="") as fh:
        series = {int(r["bar_end_unix"]): float(r["close"]) for r in csv.DictReader(fh)}
    grid = list(range(start, end + 1, 300))
    gaps = sum(1 for g in grid if g not in series)
    closes = [series[g] for g in grid if g in series]
    age, win = f["price_age_minutes"] // 5, f["reservation_window_minutes"] // 5
    rf, ru, i_f, iu, orders = option_values(closes, age, win, f["issue_multiplier_bps"] / BPS, f["redeem_multiplier_bps"] / BPS)
    redeem_spread_bp = (BPS - f["redeem_multiplier_bps"]) / BPS * 1e4
    option_limit_bp = f.get("max_option_bp")
    option_limit_bp = redeem_spread_bp if option_limit_bp is None else option_limit_bp
    res["facility"] = {"product": f["settlement_product"], "candles": len(closes), "gaps": gaps, "orders": orders,
                       "candle_file": candle_file,
                       "candle_sha256": file_sha256(candle_file),
                       "redeem_floor_bp": rf * 1e4, "redeem_upper_bp": ru * 1e4, "issue_floor_bp": i_f * 1e4,
                       "issue_upper_bp": iu * 1e4, "redeem_spread_bp": redeem_spread_bp, "option_limit_bp": option_limit_bp,
                       "option_result": judge(ru * 1e4, option_limit_bp, "max")}
    res["checks"].append((f"{f['settlement_product']} candles: {len(closes)} of {len(grid)} 5-minute closes, {gaps} gaps",
                          gaps / len(grid) < 0.01))
    return res


def report_md(res, prof):
    lv, cp, fa, lg = res["leverage"], res["composition"], res["facility"], res["leg"]
    ts = dt.datetime.fromtimestamp(lg["timestamp_ms"] / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    t, c, f = prof["leverage"], prof["composition"], prof["facility"]
    lines = [
        f"# NAVCoin reserve check: {prof['name']}",
        "",
        f"Leg file: `{lg['source']}` (sha256 `{lg['sha256'][:16]}...`). Owner `{lg['owner']}`, Aave pool `{lg['pool']}`.",
        f"Checkpoint: Arbitrum block {lg['block']} ({ts}), hash `{lg['block_hash']}`.",
        "",
        "## Reconciliation with the published proof (to the unit)",
        "",
        "| Item | Published | Chain read | Difference |",
        "|---|---|---|---|",
        f"| gross_assets (1e8 USD) | {lg['gross_assets']} | {lg['gross_assets'] + lv['reconcile_assets_diff']} | {lv['reconcile_assets_diff']} |",
        f"| total_liabilities (1e8 USD) | {lg['total_liabilities']} | {lg['total_liabilities'] + lv['reconcile_liabilities_diff']} | {lv['reconcile_liabilities_diff']} |",
        "",
        "## Metrics and thresholds",
        "",
        "| Metric | Value | Threshold | Result |",
        "|---|---|---|---|",
        f"| Collateral / debt | ${lv['collateral_usd']:,.2f} / ${lv['debt_usd']:,.2f} | - | - |",
        f"| Health factor | {lv['health_factor']:.4f} | >= {t['min_health_factor']} | {lv['hf_result']} |",
        f"| ETH liquidation price (drop) | ${lv['eth_liquidation_price']:,.2f} ({lv['eth_drop_to_liquidation'] * 100:.2f}%) at ETH ${lv['eth_usd']:,.2f} | drop >= {t['min_eth_drop_to_liquidation'] * 100:.0f}% | {lv['liq_result']} |",
        f"| USDC borrow APY vs 3-month bill ({lv['bill_row']} row) | {lv['borrow_apy'] * 100:.4f}% vs {lv['bill_apy'] * 100:.4f}% = {lv['borrow_spread_bp']:+.1f} bp | <= {t['max_borrow_spread_bp']} bp | {lv['spread_result']} |",
        f"| USDC utilization | {lv['utilization'] * 100:.2f}% | - | - |",
        f"| V_liq / V_NAV (white paper gate) | {cp['ratio'] * 100:.2f}% | >= rho_min {c['rho_min'] * 100:.2f}% | {cp['gate_result']} |",
        f"| Instant cash cap r_max (share of V_NAV) | ${cp['r_max']:,.2f} ({cp['r_max_share'] * 100:.2f}%) | >= {c['min_r_max_share'] * 100:.2f}% | {cp['r_max_result']} |",
        f"| On-chain sleeve covers r_max | ${c['sleeve_usd']:,.2f} vs ${cp['r_max']:,.2f} | sleeve >= r_max | {cp['sleeve_cover_result']} |",
        f"| In-kind subscription cap | ${cp['in_kind_max']:,.2f} | reported | - |",
        f"| Sleeve drag ({cp['sleeve_share'] * 100:.2f}% of NAV in the on-chain sleeve, yield {cp['sleeve_yield'] * 100:.4f}%) | {cp['drag_bp']:.1f} bp/yr | <= {c['max_sleeve_drag_bp']} bp | {cp['drag_result']} |",
        f"| Timing option, {fa['product']}, {f['price_age_minutes']} min age, {f['reservation_window_minutes']} min window: redeem floor / upper | {fa['redeem_floor_bp']:.2f} / {fa['redeem_upper_bp']:.2f} bp | upper <= {fa['option_limit_bp']:.1f} bp (redeem spread {fa['redeem_spread_bp']:.1f} bp) | {fa['option_result']} |",
        f"| Timing option: issue floor / upper | {fa['issue_floor_bp']:.2f} / {fa['issue_upper_bp']:.2f} bp | - | - |",
        "",
        f"Candles: {fa['candles']} Coinbase 5-minute closes over {f['lookback_days']} days to the checkpoint, {fa['gaps']} gaps, "
        f"{fa['orders']} orders; archive `{fa['candle_file']}` sha256 `{fa['candle_sha256'][:16]}...`.",
        "",
        "## Checks",
        "",
    ] + [f"- {'PASS' if ok else 'FAIL'} {name}" for name, ok in res["checks"]] + [
        "",
        f"Profile notes: {prof.get('notes', '')}",
    ]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--profile", required=True)
    ap.add_argument("--archive", required=True, help="JSON of archived reads (replayed unless --fetch)")
    ap.add_argument("--leg", default=None, help="leg file path or URL (default: the archive's recorded source)")
    ap.add_argument("--fetch", action="store_true", help="re-read chain, bill and candles from public sources")
    ap.add_argument("--report", default=None, help="write the Markdown report here")
    a = ap.parse_args()
    prof = load_profile(a.profile)
    archive = {}
    if not a.fetch:
        with open(a.archive, encoding="utf-8") as fh:
            archive = json.load(fh)
    leg_src = a.leg or archive.get("leg_local") or archive.get("leg_source") or DEFAULT_LEG
    leg = load_leg(leg_src)
    if not a.fetch and archive.get("leg_sha256") and archive["leg_sha256"] != leg["sha256"]:
        raise SystemExit("leg file differs from the one the archive was built from")
    candle_file = a.archive.replace(".json", "") + f"_{prof['facility']['settlement_product']}.csv.gz"
    src = Source(archive, a.fetch)
    res = run(leg, prof, src, candle_file)
    if a.fetch:
        leg_local = a.archive.replace(".json", "") + "_leg.json"   # a byte copy, so replays need no network
        if leg_src.startswith("http"):
            raw = urllib.request.urlopen(urllib.request.Request(leg_src, headers=HEADERS), timeout=60).read()
        else:
            with open(leg_src, "rb") as fh:
                raw = fh.read()
        if hashlib.sha256(raw).hexdigest() != leg["sha256"]:
            raise SystemExit("leg file changed during the run")
        with open(leg_local, "wb") as fh:
            fh.write(raw)
        src.archive.update({"leg_source": leg_src, "leg_local": leg_local, "leg_sha256": leg["sha256"], "node": ARB_NODES[0],
                            "pulled_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "candle_file": candle_file})
        with open(a.archive, "w", newline="\n") as fh:
            json.dump(src.archive, fh, indent=1)
    md = report_md(res, prof)
    if a.report:
        with open(a.report, "w", newline="\n", encoding="utf-8") as fh:
            fh.write(md)
    sys.stdout.write(md)
    if not all(ok for _, ok in res["checks"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
