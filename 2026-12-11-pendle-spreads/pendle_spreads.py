#!/usr/bin/env python3
"""Pendle dollar-stablecoin PT fixed-yield spreads over Treasury bills, by issuer, at one 4:00 PM ET Ethereum close.

At the last Ethereum block at or before the close, screens every active Pendle market on Ethereum for a dollar asset,
at least $2M of on-chain liquidity and more than 30 days to maturity. For each that passes it reads the implied rate
and reserves from the market, converts the PT's fixed yield to simple actual/365, subtracts the Treasury bill
interpolated to the same maturity (the issuer spread), splits the spread into the underlying's realized 30-day yield
over the bill (SY exchange rate at two close blocks) and an unexplained residual, gives the annual loss probability
the spread compensates at 0% and 50% recovery, and quotes the fixed yield after buying $250,000 of the PT from Pendle's
RouterStatic at the same block. See README.md.

  python pendle_spreads.py            replay the December 11, 2026 close from the archived reads (no network)
  python pendle_spreads.py --fetch    re-read every public source, keyless; rewrites the archives
Python 3.9+, standard library only. Exit code 1 if any check fails.
"""
import argparse
import csv
import datetime as dt
import io
import json
import math
import os
import sys
import time
import urllib.request

PENDLE_ACTIVE = "https://api-v2.pendle.finance/core/v1/1/markets/active"
PENDLE_HIST = ("https://api-v2.pendle.finance/core/v2/1/markets/{addr}/historical-data"
               "?time_frame=hour&timestamp_start={t}&timestamp_end={t}")
DEPLOYMENTS = ("https://raw.githubusercontent.com/pendle-finance/pendle-core-v2-public/"
               "82e69f0b2279c85f250a87cb0fe16a2b432ebb72/deployments/1-core.json")
TSY_BILLS = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
             "{y}/all?type=daily_treasury_bill_rates&field_tdr_date_value={y}&page&_format=csv")
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"
ETH_NODES = ["https://gateway.tenderly.co/public/mainnet", "https://ethereum-rpc.publicnode.com"]
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
MIN_LIQ = 2_000_000
MIN_DAYS = 30
TICKET = 250_000
WINDOWS = (30, 21, 14, 7)
LADDER = (250_000, 100_000, 50_000, 25_000)   # if the pool cannot fill $250,000, the largest size that fills
RECOVERY = (0.0, 0.5)
BILL_WEEKS = (4, 6, 8, 13, 17, 26, 52)
YEAR_D = 365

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


def words(hexdata):
    h = hexdata[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def addr_arg(a):
    return a.lower()[2:].rjust(64, "0")


def u256(v):
    return hex(v)[2:].rjust(64, "0")


def decode_string(hexdata):
    h = hexdata[2:]
    if len(h) == 64:                                     # bytes32-style symbol
        return bytes.fromhex(h).rstrip(b"\x00").decode("utf-8", "replace")
    n = int(h[64:128], 16)
    return bytes.fromhex(h[128:128 + 2 * n]).decode("utf-8", "replace")


# ---------------------------------------------------------------- pure finance
def close_utc(day):
    def nth_sunday(y, m, n):
        d = dt.date(y, m, 1)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    edt = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return int(dt.datetime(day.year, day.month, day.day, 20 if edt else 21, tzinfo=dt.timezone.utc).timestamp())


def annualize(r, days):
    return r * YEAR_D / days


def pt_price(ln_rate, days):
    """Pendle: lastLnImpliedRate is ln(1 + implied APY) a year, 1e18-scaled; PT price in asset = exp(-ln_rate * t)."""
    return math.exp(-ln_rate / 1e18 * days / YEAR_D)


def fixed_yield(price, days):
    """Simple actual/365 yield of buying the PT at `price` and redeeming 1 at maturity."""
    return (1 / price - 1) * YEAR_D / days


def bill_simple_yield(discount_pct, days):
    price = 1 - discount_pct / 100 * days / 360
    return (1 / price - 1) * YEAR_D / days


def interpolate(points, days):
    pts = sorted(points)
    if days <= pts[0][0]:
        return pts[0][1], days < pts[0][0]
    if days >= pts[-1][0]:
        return pts[-1][1], days > pts[-1][0]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= days <= d1:
            return v0 + (v1 - v0) * (days - d0) / (d1 - d0), False
    raise ValueError(days)


def loss_probability(spread, recovery):
    """Annual default probability a spread compensates at a given recovery (spread = p x (1 - R)); 0 if spread <= 0."""
    return max(spread, 0.0) / (1 - recovery)


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- archived public reads
class Source:
    def __init__(self, archive, fetch):
        self.fetch, self.archive = fetch, archive
        archive.setdefault("reads", [])
        self.index = {self.key(r["url"], r["body"]): r for r in archive["reads"]}
        self.used = []

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label, text=False, nodes=None, allow_error=False):
        k = self.key(url, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err, node, resp = None, None, None
        for attempt in range(8):
            node = nodes[attempt % len(nodes)] if nodes else url
            try:
                req = urllib.request.Request(node, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
                raw = urllib.request.urlopen(req, timeout=90).read()
                resp = raw.decode("utf-8").split("\n") if text else json.loads(raw)
                if isinstance(resp, dict) and resp.get("error") and not (allow_error and "revert" in json.dumps(resp["error"])):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep(3 + 5 * attempt)
        else:
            raise SystemExit(f"{label}: {node} failed: {err}")
        time.sleep(0.25)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        if nodes:
            rec["node"] = node
        if text:
            rec["format"] = "text response split on newline; join with newline to restore the bytes"
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def call(self, to, data, block, label, allow_error=False):
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to.lower(), "data": data}, hex(block)]}
        r = self.get("ethereum", body, label, nodes=ETH_NODES, allow_error=allow_error)
        return r.get("result")

    def rpc(self, method, params, label):
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return self.get("ethereum", body, label, nodes=ETH_NODES)["result"]


def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def eth_block_at_or_before(src, ts, label):
    h = src.get(LLAMA_BLOCK.format(ts=ts), None, f"{label}: DefiLlama block hint")["height"]
    t = lambda b: int(src.rpc("eth_getBlockByNumber", [hex(b), False], f"{label}: block {b}")["timestamp"], 16)
    for _ in range(40):
        tb, tn = t(h), t(h + 1)
        if tb <= ts < tn:
            return h, tb, tn
        h += 1 if tn <= ts else -1
    raise SystemExit(f"{label}: could not pin the block at {ts}")


# ---------------------------------------------------------------- the study
def market_state(src, m, block, tag):
    """On-chain reads for one market at `block`; None if it was not live there."""
    st = src.call(m, sel("_storage()"), block, f"{tag} market _storage", allow_error=True)
    if not st or st == "0x":
        return None
    w = words(st)
    toks = words(src.call(m, sel("readTokens()"), block, f"{tag} market readTokens"))
    expiry = words(src.call(m, sel("expiry()"), block, f"{tag} market expiry"))[0]
    sy, pt = "0x" + hex(toks[0])[2:].rjust(40, "0"), "0x" + hex(toks[1])[2:].rjust(40, "0")
    ai = words(src.call(sy, sel("assetInfo()"), block, f"{tag} SY assetInfo"))
    asset = "0x" + hex(ai[1])[2:].rjust(40, "0")
    return {"raw_storage": st, "total_pt": w[0], "total_sy": w[1], "ln_rate": w[2], "expiry": expiry, "sy": sy, "pt": pt,
            "asset": asset, "asset_dec": ai[2],
            "asset_symbol": decode_string(src.call(asset, sel("symbol()"), block, f"{tag} asset symbol")),
            "sy_dec": words(src.call(sy, sel("decimals()"), block, f"{tag} SY decimals"))[0],
            "pt_dec": words(src.call(pt, sel("decimals()"), block, f"{tag} PT decimals"))[0],
            "sy_rate_raw": src.call(sy, sel("exchangeRate()"), block, f"{tag} SY exchangeRate")}


def run(src, day):
    res = {"checks": [], "day": day.isoformat()}
    close = close_utc(day)
    res["close"] = close
    b1, t1, n1 = eth_block_at_or_before(src, close, "close")
    b0, t0, n0 = eth_block_at_or_before(src, close - 30 * 86400, "close - 30 d")
    for b, tb, tn, target, lab in ((b1, t1, n1, close, "close"), (b0, t0, n0, close - 30 * 86400, "close - 30 d")):
        check(res, f"Ethereum block {b} is the last block at or before the {lab} ({iso(tb)}; next {iso(tn)})", tb <= target < tn)
    res.update({"block": b1, "block_time": t1, "block0": b0, "block0_time": t0})
    dep = src.get(DEPLOYMENTS, None, "Pendle deployments 1-core.json (pinned commit)")
    router_static = dep["routerStatic"].lower()
    res["router_static"] = router_static
    check(res, f"RouterStatic {router_static} taken from Pendle's deployments file at commit 82e69f0 (2026-11-16)",
          router_static.startswith("0x") and len(router_static) == 42)

    # Treasury bills
    rows = "\n".join(src.get(TSY_BILLS.format(y=day.year), None, f"Treasury daily bill rates {day.year}", text=True))
    tsy = {r["Date"]: r for r in csv.DictReader(io.StringIO(rows))}
    brow = tsy.get(day.strftime("%m/%d/%Y"))
    check(res, f"Treasury bill row dated {day.strftime('%m/%d/%Y')} present", brow is not None)
    bill_pts, bill_tbl = [], []
    for w in BILL_WEEKS:
        dsc, cey = float(brow[f"{w} WEEKS BANK DISCOUNT"]), float(brow[f"{w} WEEKS COUPON EQUIVALENT"])
        y = bill_simple_yield(dsc, 7 * w)
        bill_pts.append((7 * w, y))
        bill_tbl.append((w, dsc, cey, y))
    res["bills"] = {"row": ",".join([brow["Date"]] + [brow[k] for k in list(brow)[1:]]), "table": bill_tbl}

    # Universe: every market Pendle lists as active on Ethereum, screened from on-chain state at the close block
    active = src.get(PENDLE_ACTIVE, None, "Pendle active markets (chain 1)")["markets"]
    res["universe"], res["rows"] = [], []
    win_blocks = {}
    for mk in sorted(active, key=lambda x: x["name"]):
        a = mk["address"].lower()
        s = market_state(src, a, b1, f"{mk['name']} {a[:10]}")
        if s is None:
            res["universe"].append({"name": mk["name"], "market": a, "reason": "not live at the close block"})
            continue
        days = (s["expiry"] - close) / 86400
        rate = int(s["sy_rate_raw"], 16)
        sy_assets = s["total_sy"] * rate / 10 ** 18 / 10 ** s["asset_dec"]
        price = pt_price(s["ln_rate"], days) if days > 0 else 1.0
        pt_assets = s["total_pt"] / 10 ** s["pt_dec"] * price
        liq = sy_assets + pt_assets
        dollar = "USD" in s["asset_symbol"].upper()
        fails = ([] if dollar else [f"asset symbol {s['asset_symbol']} has no USD"]) +                 ([f"{days:.1f} days to maturity, not more than {MIN_DAYS}"] if days <= MIN_DAYS else []) +                 ([f"on-chain liquidity {liq:,.0f} under {MIN_LIQ:,}"] if liq < MIN_LIQ else [])
        reason = "; ".join(fails)
        u = {"name": mk["name"], "market": a, "asset_symbol": s["asset_symbol"], "days": days, "liquidity": liq,
             "reason": reason or "passes"}
        res["universe"].append(u)
        if reason:
            continue
        # passes: price it
        fixed = fixed_yield(price, days)
        bill, extrap = interpolate(bill_pts, days)
        rate0, t_used = None, None
        for off in WINDOWS:              # 30 days, or the SY's life when it is younger (flagged)
            if off not in win_blocks:
                win_blocks[off] = (b0, t0) if off == 30 else eth_block_at_or_before(src, close - off * 86400, f"close - {off} d")[:2]
            bo, to = win_blocks[off]
            r0 = src.call(s["sy"], sel("exchangeRate()"), bo, f"{mk['name']} SY exchangeRate (close - {off} d)", allow_error=True)
            if r0 and r0 != "0x":
                rate0, t_used = int(r0, 16), to
                break
        window_d = (t1 - t_used) / 86400 if rate0 else None
        realized = annualize(rate / rate0 - 1, window_d) if rate0 else None
        quotes, filled = [], None
        for size in LADDER:
            syin_i = size * 10 ** s["asset_dec"] * 10 ** 18 // rate
            body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [
                {"to": router_static, "data": sel("swapExactSyForPtStatic(address,uint256)") + addr_arg(a) + u256(syin_i)},
                hex(b1)]}
            resp = src.get("ethereum", body, f"{mk['name']} RouterStatic swapExactSyForPtStatic ${size:,}", nodes=ETH_NODES,
                           allow_error=True)
            err = resp.get("error")
            quotes.append((size, syin_i, resp.get("result"), (err or {}).get("message")))
            if not err:
                filled = quotes[-1]
                break
        size, syin, q, _ = filled
        qw = words(q)
        pt_out = qw[0] / 10 ** s["pt_dec"]
        ticket_assets = syin * rate / 10 ** 18 / 10 ** s["asset_dec"]
        price_after = ticket_assets / pt_out
        fixed_after = fixed_yield(price_after, days)
        hist = src.get(PENDLE_HIST.format(addr=a, t=dt.datetime.fromtimestamp(close, dt.timezone.utc)
                                          .strftime("%Y-%m-%dT%H:%M:%S.000Z")), None, f"{mk['name']} Pendle API hourly record")
        api_apy = (hist.get("results") or [{}])[0].get("impliedApy")
        onchain_apy = math.exp(s["ln_rate"] / 1e18) - 1
        spread = fixed - bill
        row = {"name": mk["name"], "market": a, "asset_symbol": s["asset_symbol"], "expiry_utc": iso(s["expiry"]),
               "days": days, "liquidity": liq, "ln_rate": s["ln_rate"], "raw_storage": s["raw_storage"],
               "sy": s["sy"], "sy_rate": rate, "sy_rate0": rate0, "realized_window_d": window_d, "pt_price": price, "implied_apy": onchain_apy,
               "fixed": fixed, "bill": bill, "bill_extrap": extrap, "spread": spread, "realized": realized,
               "realized_minus_bill": (realized - bill) if realized is not None else None,
               "residual": (fixed - realized) if realized is not None else None,
               "p_loss_r0": loss_probability(spread, 0.0), "p_loss_r50": loss_probability(spread, 0.5),
               "syin": syin, "quote_raw": q, "pt_out": pt_out, "filled_size": size,
               "unfilled": "; ".join(f"${z:,}: {e}" for z, _, _, e in quotes if e), "ticket_assets": ticket_assets, "price_after": price_after,
               "fixed_after": fixed_after, "impact_bp": (fixed - fixed_after) * 1e4, "api_apy": api_apy}
        res["rows"].append(row)
        check(res, f"{mk['name']}: PT price {price:.6f} in (0, 1) and the $250K quote buys at a higher price "
                   f"({price_after:.6f}), so its yield is lower ({fixed_after * 100:.3f}% vs {fixed * 100:.3f}%)",
              0 < price < 1 and price_after >= price)
        check(res, f"{mk['name']}: the quote spends ${ticket_assets:,.2f} of {s['asset_symbol']} (target ${size:,}"
                   + ("" if size == TICKET else f"; $250,000 does not fill: {quotes[0][3]}") + ")",
              abs(ticket_assets - size) < 1)
        check(res, f"{mk['name']}: on-chain implied APY {onchain_apy * 100:.3f}% within 50 bp of Pendle's API hourly "
                   f"record at the close ({'missing' if api_apy is None else f'{api_apy * 100:.3f}%'})",
              api_apy is not None and abs(onchain_apy - api_apy) < 0.005)
        check(res, f"{mk['name']}: SY exchange rate read at the start of the realized window "
                   f"({'none of 30/21/14/7 days' if rate0 is None else f'{window_d:.1f} days'}"
                   f"{'' if rate0 is None or window_d > 29 else ', shorter than 30: SY younger, flagged'}; realized "
                   f"{'n/a' if realized is None else f'{realized * 100:.3f}%'})", rate0 is not None and rate >= rate0)
    res["by_spread"] = sorted(res["rows"], key=lambda r: -r["spread"])
    res["by_residual"] = sorted((r for r in res["rows"] if r["residual"] is not None), key=lambda r: -r["residual"])
    check(res, f"{len(res['rows'])} dollar PT markets pass the screen (at least 5)", len(res["rows"]) >= 5)
    check(res, "every spread recomputes as fixed - bill and every residual as fixed - realized (to 1e-12)",
          all(abs(r["spread"] - (r["fixed"] - r["bill"])) < 1e-12 and
              (r["residual"] is None or abs(r["residual"] - (r["fixed"] - r["realized"])) < 1e-12) for r in res["rows"]))
    return res


# ---------------------------------------------------------------- outputs
CSV_COLS = ["rank_spread", "rank_residual", "name", "market", "asset_symbol", "expiry_utc", "days", "liquidity", "ln_rate",
            "implied_apy", "pt_price", "fixed", "bill", "bill_extrap", "spread", "sy_rate", "sy_rate0", "realized_window_d", "realized",
            "realized_minus_bill", "residual", "p_loss_r0", "p_loss_r50", "syin", "pt_out", "price_after", "fixed_after",
            "impact_bp", "filled_size", "unfilled", "api_apy"]


def write_csv(path, res):
    rs = {r["name"]: i for i, r in enumerate(res["by_spread"], 1)}
    rr = {r["name"]: i for i, r in enumerate(res["by_residual"], 1)}
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(CSV_COLS)
        for r in res["by_spread"]:
            row = []
            for c in CSV_COLS:
                v = rs[r["name"]] if c == "rank_spread" else rr.get(r["name"], "") if c == "rank_residual" else r[c]
                row.append("" if v is None else (f"{v:.10f}" if isinstance(v, float) else v))
            w.writerow(row)


def pct(x, d=2):
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def bp(x):
    return "n/a" if x is None else f"{x * 1e4:+.0f} bp"


def report_md(res):
    L = [f"# Pendle dollar-stablecoin PT spreads over bills, by issuer, close of {res['day']} (Ethereum block {res['block']}, "
         f"{iso(res['block_time'])} UTC)", "",
         "Fixed yield = (1 / PT price - 1) x 365 / days, PT price = exp(-lastLnImpliedRate x days / 365). Spread = fixed - "
         "bill (Treasury bank discount converted to simple actual/365, interpolated by days). Realized = SY exchange-rate "
         "growth over the 30 days to the close, simple actual/365. Residual = fixed - realized: unexplained, not credit. "
         "Loss probability = spread / (1 - recovery).", "",
         "## Ranked by spread over the bill", "",
         "| Rank | PT market | Asset | Days | Liquidity | Fixed | Bill | **Spread** | Loss prob. R=0 / R=50% | Fixed after $250K |",
         "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for i, r in enumerate(res["by_spread"], 1):
        L.append(f"| {i} | {r['name']} ({r['expiry_utc'][:10]}) | {r['asset_symbol']} | {r['days']:.1f} | ${r['liquidity']:,.0f} | "
                 f"{pct(r['fixed'], 3)} | {pct(r['bill'], 3)} | **{bp(r['spread'])}** | {pct(r['p_loss_r0'])} / "
                 f"{pct(r['p_loss_r50'])} | " + (f"{pct(r['fixed_after'], 3)} ({r['impact_bp']:.0f} bp lower)" if r["filled_size"] == TICKET
                 else f"does not fill; ${r['filled_size']:,} fills at {pct(r['fixed_after'], 3)}") + " |")
    L += ["", "## Ranked by residual (fixed minus realized underlying yield; unexplained, not credit)", "",
          "| Rank | PT market | Fixed | Realized (window) | Realized - bill | **Residual** |", "|---:|---|---:|---:|---:|---:|"]
    for i, r in enumerate(res["by_residual"], 1):
        win = "" if r["realized_window_d"] is None else f" ({r['realized_window_d']:.1f} d{', SY younger than 30 d' if r['realized_window_d'] < 29 else ''})"
        L.append(f"| {i} | {r['name']} | {pct(r['fixed'], 3)} | {pct(r['realized'], 3)}{win} | {bp(r['realized_minus_bill'])} | "
                 f"**{bp(r['residual'])}** |")
    no_real = [r["name"] for r in res["rows"] if r["residual"] is None]
    if no_real:
        L += ["", f"No SY read 7 or more days before the close: {', '.join(no_real)}; residual not ranked."]
    L += ["", "## Raw reads behind each row", ""]
    for r in res["by_spread"]:
        L.append(f"- {r['name']} market {r['market']}: _storage {r['raw_storage'][:2 + 64 * 3]}... (totalPt, totalSy, "
                 f"lastLnImpliedRate = {r['ln_rate']}); SY {r['sy']} exchangeRate {r['sy_rate']} (close) and "
                 f"{r['sy_rate0']} ({r['realized_window_d']:.1f} d earlier); RouterStatic SY in {r['syin']} for ${r['filled_size']:,} -> PT out "
                 f"{r['pt_out']:.6f}; "
                 f"Pendle API implied APY at the close {pct(r['api_apy'], 3)} vs on-chain {pct(r['implied_apy'], 3)}.")
    L += ["", "## Universe and exclusions (on-chain at the close block)", "",
          "| Market | Address | Asset | Days | Liquidity | Result |", "|---|---|---|---:|---:|---|"]
    for u in res["universe"]:
        days_txt = "-" if "days" not in u else f"{u['days']:.1f}"
        liq_txt = "-" if "liquidity" not in u else f"${u['liquidity']:,.0f}"
        L.append(f"| {u['name']} | {u['market']} | {u.get('asset_symbol', '-')} | {days_txt} | {liq_txt} | {u['reason']} |")
    L += ["", "## Treasury bills (row " + res["bills"]["row"] + ")", "", "| Bill | Discount | Coupon equiv. | Simple act/365 |",
          "|---|---:|---:|---:|"]
    for w, dsc, cey, y in res["bills"]["table"]:
        L.append(f"| {w} weeks | {dsc:.2f}% | {cey:.2f}% | {y * 100:.4f}% |")
    L += ["", "## Checks", ""]
    for text, ok in res["checks"]:
        L.append(f"- {'PASS' if ok else 'FAIL'} {text}")
    return "\n".join(L) + "\n"


def write_archives(path, archive, used):
    keyed = {Source.key(r["url"], r["body"]): r for r in archive["reads"]}
    reads = [keyed[k] for k in used if k in keyed]
    big = [r for r in reads if r["url"] in (PENDLE_ACTIVE,) or r["url"].startswith("https://home.treasury")
           or (r["body"] or {}).get("method") == "eth_getBlockByNumber" or r["url"] == DEPLOYMENTS]
    small = [r for r in reads if r not in big]
    for target, rs in ((path, small), (os.path.splitext(path)[0] + "_bulk.json", big)):
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{"note": "Raw public responses, one per line, in read order.",\n"reads": [\n'
                     + ",\n".join(json.dumps(r, sort_keys=True) for r in rs) + "\n]}\n")


def read_archives(path):
    with open(path, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(os.path.splitext(path)[0] + "_bulk.json", encoding="utf-8") as fh:
        a["reads"] += json.load(fh)["reads"]
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", default="2026-12-11")
    ap.add_argument("--archive", default="reads_pendle_spreads.json")
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    archive = read_archives(a.archive) if not a.fetch else {}
    src = Source(archive, a.fetch)
    try:
        res = run(src, day)
    finally:
        if a.fetch:
            write_archives(a.archive, archive, src.used)
    write_csv(f"pendle_spreads_{day.isoformat()}.csv", res)
    md = report_md(res)
    with open(f"report_pendle_spreads_{day.isoformat()}.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for t, ok in res["checks"] if not ok]
    print(f"\n{len(res['checks']) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
