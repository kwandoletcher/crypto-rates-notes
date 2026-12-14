#!/usr/bin/env python3
"""Deribit BTC and ETH dated-futures carry against Treasury bills by tenor, at one 4:00 PM ET close.

For every BTC and ETH dated future listed at the close with more than 7 days to expiry, takes the last trade at or before
the close from Deribit's public trade history and measures the basis against the index price in that same trade record.
Annualizes it (simple, actual/365), subtracts Deribit's published trading and delivery fees, and compares each tenor
with the Treasury bill yield interpolated to the same maturity on the same basis and with Aave v3 USDC's realized
30-day supply rate on Ethereum. For a $1M short, gives the rally that liquidates it at 10%, 25% and 50% posted margin
from Deribit's published Standard Margin formula. See README.md.

  python deribit_carry.py                     replay the December 11, 2026 close from the archived reads (no network)
  python deribit_carry.py --fetch             re-read every public source, keyless; rewrites the archives
  python deribit_carry.py --date 2026-12-10 --fetch --archive reads_2026-12-10.json   another close
Python 3.9+, standard library only. Exit code 1 if any check fails.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

DERIBIT = "https://www.deribit.com/api/v2/public/"
DERIBIT_HISTORY = "https://history.deribit.com/api/v2/public/"
HELP = "https://support.deribit.com/api/v2/help_center/en-us/articles/{id}.json"
ARTICLES = {"fees": 25944746248989, "margin": 25944811528477, "inverse_futures": 31424938981533}
COINBASE = "https://api.exchange.coinbase.com/products/{p}/candles?granularity={g}&start={s}&end={e}"
TSY_BILLS = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
             "{y}/all?type=daily_treasury_bill_rates&field_tdr_date_value={y}&page&_format=csv")
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"
ETH_NODES = ["https://gateway.tenderly.co/public/mainnet", "https://ethereum-rpc.publicnode.com"]
AAVE_POOL = "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2"     # Aave v3 Ethereum Pool
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
AUSDC = "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c"         # aEthUSDC
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
CURRENCIES = ("BTC", "ETH")
MIN_DAYS = 7
STALE_MIN = 60
SHORT_USD = 1_000_000
POSTED = (0.10, 0.25, 0.50)
BILL_WEEKS = (4, 6, 8, 13, 17, 26, 52)
YEAR_D = 365
DAY_MS = 86_400_000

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


# ---------------------------------------------------------------- pure finance
def close_utc(day):
    """4:00 PM America/New_York on `day`, as UTC milliseconds (US DST: second Sunday of March to first Sunday of Nov)."""
    def nth_sunday(y, m, n):
        d = dt.date(y, m, 1)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    edt = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    hour = 20 if edt else 21
    return int(dt.datetime(day.year, day.month, day.day, hour, tzinfo=dt.timezone.utc).timestamp()) * 1000


def annualize(r, days):
    """Simple actual/365."""
    return r * YEAR_D / days


def bill_simple_yield(discount_pct, days):
    """Simple actual/365 yield of a bill bought at the bank-discount rate: price = 1 - d * t / 360."""
    price = 1 - discount_pct / 100 * days / 360
    return (1 / price - 1) * YEAR_D / days


def interpolate(points, days):
    """Linear in days between (days, value) points; flat beyond the ends. Returns (value, extrapolated)."""
    pts = sorted(points)
    if days <= pts[0][0]:
        return pts[0][1], days < pts[0][0]
    if days >= pts[-1][0]:
        return pts[-1][1], days > pts[-1][0]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= days <= d1:
            return v0 + (v1 - v0) * (days - d0) / (d1 - d0), False
    raise ValueError(days)


def leverage_sm(n, n_max, c1, c2, c3, c4):
    """Deribit Standard Margin: L(N) = C1 * (C1/C2) ** -(max(0, (N/NMax - C3) / (1 - C3)) ** C4)."""
    x = max(0.0, (n / n_max - c3) / (1 - c3))
    return c1 * (c1 / c2) ** -(x ** c4)


def liquidation_rally(mm, posted):
    """Rally (as a fraction of the entry futures price) that takes a coin-margined inverse short to maintenance margin.

    The short is sized at Q*F USD against Q coins bought at spot, of which `posted` (a fraction) sits in the Deribit
    account. Account equity in coin = posted*Q + Q*F*(1/P - 1/F); maintenance = mm * Q*F/P. They meet at
    P/F = (1 - mm) / (1 - posted)."""
    if posted >= 1:
        return float("inf")
    return (1 - mm) / (1 - posted) - 1


def article_text(body_html):
    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", body_html)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))).strip()


def ms_iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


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

    def get(self, url, body, label, text=False, nodes=None):
        k = self.key(url, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err, node = None, None
        for attempt in range(8):
            node = nodes[attempt % len(nodes)] if nodes else url
            try:
                req = urllib.request.Request(node, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
                raw = urllib.request.urlopen(req, timeout=90).read()
                resp = raw.decode("utf-8").split("\n") if text else json.loads(raw)   # text: archived line by line
                if isinstance(resp, dict) and resp.get("error"):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep(3 + 5 * attempt)
        else:
            raise SystemExit(f"{label}: {node} failed: {err}")
        time.sleep(0.3)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        if nodes:
            rec["node"] = node
        if text:
            rec["format"] = "text response split on newline; join with newline to restore the bytes"
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def pulled(self, url, body=None):
        return self.index[self.key(url, body)]["pulled_utc"]

    def deribit(self, method, params, label, history=False):
        url = (DERIBIT_HISTORY if history else DERIBIT) + method + "?" + urllib.parse.urlencode(params)
        return self.get(url, None, label)["result"]

    def rpc(self, method, params, label):
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return self.get("ethereum", body, label, nodes=ETH_NODES)["result"]


def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def eth_block_at_or_before(src, ts, label):
    """Last Ethereum block with timestamp <= ts: DefiLlama's hint, confirmed (and walked) against the node."""
    h = src.get(LLAMA_BLOCK.format(ts=ts), None, f"{label}: DefiLlama block hint")["height"]
    t = lambda b: int(src.rpc("eth_getBlockByNumber", [hex(b), False], f"{label}: block {b}")["timestamp"], 16)
    for _ in range(40):
        tb, tn = t(h), t(h + 1)
        if tb <= ts < tn:
            return h, tb, tn
        h += 1 if tn <= ts else -1
    raise SystemExit(f"{label}: could not pin the block at {ts}")


def coinbase_candles(src, product, gran, start_s, end_s, label):
    """Coinbase Exchange candles [time, low, high, open, close, volume]; at most 300 per call. Keyed by start time (s)."""
    out, s = {}, start_s
    while s < end_s:
        e = min(end_s, s + 300 * gran)
        iso = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for row in src.get(COINBASE.format(p=product, g=gran, s=iso(s), e=iso(e)), None, f"{label} {iso(s)}"):
            out[int(row[0])] = row
        s = e
    return out


# ---------------------------------------------------------------- the study
def run(src, day):
    res = {"checks": [], "day": day.isoformat()}
    close = close_utc(day)
    res["close_ms"] = close
    close_s = close // 1000

    # 1. Deribit's published terms: fees, Standard Margin, inverse-future specs (help-centre JSON, archived raw)
    docs = {}
    for key, aid in ARTICLES.items():
        art = src.get(HELP.format(id=aid), None, f"Deribit help-centre article {aid} ({key})")["article"]
        docs[key] = {"id": aid, "title": art["title"], "updated_at": art["updated_at"], "url": art["html_url"],
                     "sha256": hashlib.sha256(art["body"].encode("utf-8")).hexdigest(), "text": article_text(art["body"]),
                     "pulled_utc": src.pulled(HELP.format(id=aid))}
        upd = int(dt.datetime.strptime(art["updated_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp())
        check(res, f"'{art['title']}' (article {aid}) last updated {art['updated_at']}, before the close", upd < close_s)
    ft = docs["fees"]["text"]
    m_fee = re.search(r"Standard None (\d+(?:\.\d+)?) / (\d+(?:\.\d+)?) (\d+(?:\.\d+)?) / (\d+(?:\.\d+)?) (\d+(?:\.\d+)?) "
                      r"(\d+(?:\.\d+)?) / (\d+(?:\.\d+)?) (\d+(?:\.\d+)?) / (\d+(?:\.\d+)?)", ft)
    m_del = re.search(r"BTC/ETH Weekly Futures (\d+(?:\.\d+)?)% BTC/ETH Futures (\d+(?:\.\d+)?)%", ft)
    fees = {"fut_maker": float(m_fee.group(1)) / 1e4, "fut_taker": float(m_fee.group(2)) / 1e4,
            "spot_maker": float(m_fee.group(8)) / 1e4, "spot_taker": float(m_fee.group(9)) / 1e4,
            "deliv_weekly": float(m_del.group(1)) / 100, "deliv_other": float(m_del.group(2)) / 100,
            "fee_row": m_fee.group(0), "deliv_row": m_del.group(0)}
    res["fees"] = fees
    mt = docs["margin"]["text"]
    m_tier = re.search(r"Tier 4 (\d+) (\d+) (\d+(?:\.\d+)?)% (\d+(?:\.\d+)?)", mt)
    m_ftier = re.search(r"Tiers Instruments \(Futures\) Tier 4 ([A-Z, ]+?) Tier", mt)
    m_mm = re.search(r"M M = 2 3 · I M", mt)
    c1, c2, c3, c4 = int(m_tier.group(1)), int(m_tier.group(2)), float(m_tier.group(3)) / 100, float(m_tier.group(4))
    m_nmax = re.search(r"Max Amount \(USD\) ([\d,]+) ([\d,]+)", docs["inverse_futures"]["text"])
    nmax = {"BTC": int(m_nmax.group(1).replace(",", "")), "ETH": int(m_nmax.group(2).replace(",", ""))}
    fut_tier4 = [s.strip() for s in m_ftier.group(1).split(",")]
    check(res, f"Standard Margin: MM = 2/3 x IM, and BTC and ETH dated futures are Tier 4 (C1 {c1}, C2 {c2}, C3 {c3:.0%}, "
               f"C4 {c4})", bool(m_mm) and "BTC" in fut_tier4 and "ETH" in fut_tier4)
    res["margin"] = {"c": (c1, c2, c3, c4), "tier_row": m_tier.group(0), "tier_list": m_ftier.group(0), "nmax": nmax,
                     "nmax_row": m_nmax.group(0)}
    res["docs"] = {k: {kk: v[kk] for kk in ("id", "title", "updated_at", "url", "sha256", "pulled_utc")} for k, v in docs.items()}

    # 2. Futures listed at the close, their specs, and the last trade at or before the close
    rows, spot_fee, perp = [], {}, {}
    for cur in CURRENCIES:
        listing = src.deribit("get_instruments", {"currency": cur, "kind": "future", "expired": "false"},
                              f"Deribit {cur} futures listing")
        pulled = src.pulled(DERIBIT + "get_instruments?" + urllib.parse.urlencode(
            {"currency": cur, "kind": "future", "expired": "false"}))
        pulled_ms = int(dt.datetime.strptime(pulled, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()) * 1000
        check(res, f"{cur} listing pulled {pulled}, under {MIN_DAYS} days after the close, so every future with more than "
                   f"{MIN_DAYS} days to expiry at the close is still listed", pulled_ms - close < MIN_DAYS * DAY_MS)
        spot = src.deribit("get_instrument", {"instrument_name": f"{cur}_USDC"}, f"Deribit {cur}_USDC spot spec")
        spot_fee[cur] = spot["taker_commission"]
        check(res, f"{cur}_USDC spot taker commission {spot['taker_commission']} equals the fee page's spot taker "
                   f"{fees['spot_taker']}", abs(spot["taker_commission"] - fees["spot_taker"]) < 1e-12)
        for ins in sorted(listing, key=lambda i: i["expiration_timestamp"]):
            name = ins["instrument_name"]
            if ins["settlement_period"] == "perpetual":
                tr = src.deribit("get_last_trades_by_instrument_and_time",
                                 {"instrument_name": name, "start_timestamp": close - 3_600_000, "end_timestamp": close,
                                  "count": 1, "sorting": "desc"}, f"Deribit {name} last trade at or before the close",
                                 history=True)["trades"]
                perp[cur] = tr[0]
                continue
            if ins["creation_timestamp"] > close or ins["expiration_timestamp"] - close <= MIN_DAYS * DAY_MS:
                continue
            spec = src.deribit("get_instrument", {"instrument_name": name}, f"Deribit {name} spec")
            trades = []
            for lookback in (1, 7):
                trades = src.deribit("get_last_trades_by_instrument_and_time",
                                     {"instrument_name": name, "start_timestamp": close - lookback * DAY_MS,
                                      "end_timestamp": close, "count": 1, "sorting": "desc"},
                                     f"Deribit {name} last trade at or before the close ({lookback} d window)",
                                     history=True)["trades"]
                if trades:
                    break
            if not trades:
                check(res, f"{name}: a trade within 7 days before the close", False)
                continue
            t = trades[0]
            rows.append({"currency": cur, "instrument": name, "period": ins["settlement_period"],
                         "expiry_ms": ins["expiration_timestamp"], "trade": t, "spec": spec})
            check(res, f"{name}: trade {t['trade_id']} decodes to this instrument, at or before the close, and the spec is "
                       f"an inverse {cur} future (future_type {spec['future_type']}, settles in {spec['settlement_currency']})",
                  t["instrument_name"] == name and t["timestamp"] <= close and spec["future_type"] == "reversed"
                  and spec["kind"] == "future" and spec["base_currency"] == cur and spec["settlement_currency"] == cur)
            check(res, f"{name}: trade price {t['price']} within 25 bp of Deribit's mark {t['mark_price']} in the same record "
                       f"({(t['price'] / t['mark_price'] - 1) * 1e4:+.1f} bp)", abs(t["price"] / t["mark_price"] - 1) < 0.0025)
            check(res, f"{name}: API taker commission {spec['taker_commission']} equals the fee page's futures taker "
                       f"{fees['fut_taker']}", abs(spec["taker_commission"] - fees["fut_taker"]) < 1e-12)
    res["perp"] = perp
    res["spot_fee"] = spot_fee

    # 3. Coinbase cross-checks of the Deribit index: the hourly close, and the minute of each trade
    res["coinbase"] = {}
    for cur in CURRENCIES:
        hourly = coinbase_candles(src, f"{cur}-USD", 3600, close_s - 3 * 3600, close_s, f"Coinbase {cur}-USD 1h")
        hc = hourly[close_s - 3600]
        first = min(r["trade"]["timestamp"] for r in rows if r["currency"] == cur) // 60000 * 60
        minutes = coinbase_candles(src, f"{cur}-USD", 60, min(first, close_s - 3600), close_s, f"Coinbase {cur}-USD 1m")
        res["coinbase"][cur] = {"hour_row": hc, "hour_close": float(hc[4])}
        p = perp[cur]
        diff = p["index_price"] / float(hc[4]) - 1
        res["coinbase"][cur]["perp_vs_hour_bp"] = diff * 1e4
        check(res, f"{cur}: Deribit index in the last perpetual trade before the close ({p['index_price']} at "
                   f"{ms_iso(p['timestamp'])}) within 25 bp of the Coinbase hourly close {hc[4]} ({diff * 1e4:+.1f} bp)",
              abs(diff) < 0.0025)
        for r in (r for r in rows if r["currency"] == cur):
            m = minutes.get(r["trade"]["timestamp"] // 60000 * 60)
            r["cb_minute"] = m
            r["cb_diff_bp"] = (r["trade"]["index_price"] / float(m[4]) - 1) * 1e4 if m else None
            shown = "missing" if m is None else f"close {m[4]}, {r['cb_diff_bp']:+.1f} bp"
            check(res, f"{r['instrument']}: trade index {r['trade']['index_price']} within 25 bp of Coinbase's 1-minute "
                       f"candle for that minute ({shown})", m is not None and abs(r["cb_diff_bp"]) < 25)

    # 4. Treasury bills: the row dated at the close, bank discount -> simple actual/365 yield
    bills_csv = "\n".join(src.get(TSY_BILLS.format(y=day.year), None, f"Treasury daily bill rates {day.year}", text=True))
    tsy = {r["Date"]: r for r in csv.DictReader(io.StringIO(bills_csv))}
    brow = tsy.get(day.strftime("%m/%d/%Y"))
    check(res, f"Treasury bill row dated {day.strftime('%m/%d/%Y')} present", brow is not None)
    bill_pts, bill_tbl = [], []
    for w in BILL_WEEKS:
        dsc, cey = float(brow[f"{w} WEEKS BANK DISCOUNT"]), float(brow[f"{w} WEEKS COUPON EQUIVALENT"])
        y = bill_simple_yield(dsc, 7 * w)
        bill_pts.append((7 * w, y))
        bill_tbl.append((w, dsc, cey, y))
    c13 = [b for b in bill_tbl if b[0] == 13][0]
    check(res, f"13-week bill: simple actual/365 yield from the {c13[1]:.2f}% discount ({c13[3] * 100:.4f}%) within 3 bp of "
               f"Treasury's coupon equivalent {c13[2]:.2f}%", abs(c13[3] * 100 - c13[2]) < 0.03)
    res["bills"] = {"row": brow, "table": bill_tbl}

    # 5. Aave v3 USDC on Ethereum: realized 30-day supply rate from the normalized income at two close blocks
    b1, t1, n1 = eth_block_at_or_before(src, close_s, "close")
    b0, t0, n0 = eth_block_at_or_before(src, close_s - 30 * 86400, "close - 30 d")
    for b, tb, tn, lab in ((b1, t1, n1, "close"), (b0, t0, n0, "30 days before")):
        check(res, f"Ethereum block {b} is the last block at or before the {lab} ({ms_iso(tb * 1000)}; next block "
                   f"{ms_iso(tn * 1000)})", tb <= (close_s if lab == "close" else close_s - 30 * 86400) < tn)
    s_inc = sel("getReserveNormalizedIncome(address)")
    s_res = sel("getReserveData(address)")
    arg = USDC[2:].rjust(64, "0")
    inc1 = src.rpc("eth_call", [{"to": AAVE_POOL, "data": s_inc + arg}, hex(b1)], "Aave v3 USDC getReserveNormalizedIncome (close)")
    inc0 = src.rpc("eth_call", [{"to": AAVE_POOL, "data": s_inc + arg}, hex(b0)], "Aave v3 USDC getReserveNormalizedIncome (30 d)")
    rd = src.rpc("eth_call", [{"to": AAVE_POOL, "data": s_res + arg}, hex(b1)], "Aave v3 USDC getReserveData (close)")
    w = [int(rd[2 + 64 * i:2 + 64 * (i + 1)], 16) for i in range((len(rd) - 2) // 64)]
    i1, i0 = int(inc1, 16), int(inc0, 16)
    aave_30d = annualize(i1 / i0 - 1, (t1 - t0) / 86400)
    check(res, f"Aave v3 getReserveData(USDC) decodes to the right market (aToken {hex(w[8])})", hex(w[8]) == AUSDC)
    check(res, f"Aave v3 USDC normalized income rose over the 30 days ({i0} -> {i1})", i1 > i0)
    res["aave"] = {"block": b1, "time": t1, "block0": b0, "time0": t0, "inc1": i1, "inc0": i0, "raw1": inc1, "raw0": inc0,
                   "rate_30d": aave_30d, "liq_rate_apr": w[2] / 1e27, "sel_inc": s_inc, "sel_res": s_res}

    # 6. Per-tenor carry
    out = []
    for r in rows:
        t = r["trade"]
        days = (r["expiry_ms"] - t["timestamp"]) / DAY_MS
        basis = t["price"] / t["index_price"] - 1
        deliv = fees["deliv_weekly"] if r["period"] == "week" else fees["deliv_other"]
        fee_taker = spot_fee[r["currency"]] + r["spec"]["taker_commission"] + deliv + spot_fee[r["currency"]]
        fee_maker = fees["spot_maker"] + r["spec"]["maker_commission"] + deliv + fees["spot_maker"]
        bill, extrap = interpolate(bill_pts, days)
        ann = annualize(basis, days)
        net_t = ann - annualize(fee_taker, days)
        net_m = ann - annualize(fee_maker, days)
        age = (res["close_ms"] - t["timestamp"]) / 60000
        out.append({"instrument": r["instrument"], "currency": r["currency"], "period": r["period"],
                    "expiry_utc": ms_iso(r["expiry_ms"]), "trade_id": t["trade_id"], "trade_utc": ms_iso(t["timestamp"]),
                    "trade_ms": t["timestamp"], "expiry_ms": r["expiry_ms"],
                    "age_min": age, "stale": age > STALE_MIN, "price": t["price"], "mark": t["mark_price"],
                    "index": t["index_price"], "amount_usd": t["amount"], "days": days, "basis": basis,
                    "basis_mark": t["mark_price"] / t["index_price"] - 1, "ann_basis": ann, "fee_taker": fee_taker,
                    "fee_maker": fee_maker, "deliv": deliv, "net_taker": net_t, "net_maker": net_m, "bill": bill,
                    "bill_extrap": extrap, "net_minus_bill": net_t - bill, "net_maker_minus_bill": net_m - bill,
                    "minus_aave": net_t - aave_30d, "cb_diff_bp": r["cb_diff_bp"],
                    "breakeven_basis": (bill + annualize(fee_taker, days)) * days / YEAR_D})
    fresh = sorted((o for o in out if not o["stale"]), key=lambda x: -x["net_minus_bill"])
    stale = sorted((o for o in out if o["stale"]), key=lambda x: -x["net_minus_bill"])
    for i, o in enumerate(fresh, 1):
        o["rank"] = i
    for o in stale:
        o["rank"] = "unranked (stale)"
    res["rows"] = fresh + stale
    res["bill_pts"] = bill_pts
    check(res, f"{len(out)} futures with more than {MIN_DAYS} days to expiry priced (BTC and ETH both present)",
          len(out) >= 8 and {o["currency"] for o in out} == set(CURRENCIES))
    ok = all(abs(round(o["ann_basis"], 6) - round(annualize(o["fee_taker"], o["days"]), 6) - round(o["bill"], 6)
                 - o["net_minus_bill"]) <= 3e-6 for o in out)
    check(res, "every row's net carry minus bill recomputes from its rounded parts (6 dp)", ok)

    # 7. Liquidation of a $1M short at 10/25/50% posted margin (coin-margined inverse; Deribit Standard Margin)
    res["liq"] = {}
    for cur in CURRENCIES:
        lev = leverage_sm(SHORT_USD, nmax[cur], c1, c2, c3, c4)
        im = 1 / lev
        mm = 2 / 3 * im
        res["liq"][cur] = {"lev": lev, "im": im, "mm": mm, "n_over_nmax": SHORT_USD / nmax[cur],
                           "rallies": [(m, liquidation_rally(mm, m)) for m in POSTED]}
        check(res, f"{cur}: every posted margin tested ({', '.join(f'{m:.0%}' for m in POSTED)}) is at or above the initial "
                   f"margin {im:.2%} needed to open the $1M short", min(POSTED) >= im)
    return res


# ---------------------------------------------------------------- outputs
CSV_COLS = ["rank", "instrument", "currency", "period", "expiry_utc", "trade_id", "trade_utc", "age_min", "stale", "price",
            "mark", "index", "days", "basis", "basis_mark", "ann_basis", "deliv", "fee_taker", "fee_maker", "net_taker",
            "net_maker", "bill", "bill_extrap", "net_minus_bill", "net_maker_minus_bill", "minus_aave", "cb_diff_bp",
            "breakeven_basis"]


def write_csv(path, res):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(CSV_COLS)
        for o in res["rows"]:
            w.writerow([f"{o[c]:.6f}" if isinstance(o[c], float) else o[c] for c in CSV_COLS])


def pct(x, d=2):
    return f"{x * 100:.{d}f}%"


def report_md(res):
    ap = res["aave"]
    L = [f"# Deribit BTC and ETH futures carry against Treasury bills, close of {res['day']} (4:00 PM ET = "
         f"{ms_iso(res['close_ms'])} UTC)", "",
         "Basis = last trade price / index price in the same trade record - 1. Annualized simple actual/365 to expiry. "
         f"Fees charged on notional, taker: buy spot on Deribit ({res['fees']['spot_taker'] * 1e4:g} bp), short the future "
         f"({res['fees']['fut_taker'] * 1e4:g} bp), delivery at expiry ({res['fees']['deliv_other'] * 1e4:g} bp; weeklies "
         f"{res['fees']['deliv_weekly'] * 1e4:g}), sell spot at expiry ({res['fees']['spot_taker'] * 1e4:g} bp). Maker column: "
         f"{res['fees']['spot_maker'] * 1e4:g} / {res['fees']['fut_maker'] * 1e4:g} / delivery / {res['fees']['spot_maker'] * 1e4:g} bp. "
         "Bills: Treasury bank discount converted to simple actual/365, interpolated by days. Ranked by net taker carry minus "
         f"the bill; trades older than {STALE_MIN} minutes are listed but unranked.", "",
         "## Net carry minus bills, by tenor", "",
         "| Rank | Future | Trade (UTC) | Age | Days | Basis | Annualized | Fees (taker) | Net (taker) | Bill | "
         "**Net - bill** | Net (maker) - bill |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for o in res["rows"]:
        L.append(f"| {o['rank']} | {o['instrument']} | {o['trade_utc'][5:16]} | {o['age_min']:.0f} min{' STALE' if o['stale'] else ''}"
                 f" | {o['days']:.2f} | {o['basis'] * 1e4:+.1f} bp | {pct(o['ann_basis'])} | {o['fee_taker'] * 1e4:.1f} bp "
                 f"({pct(annualize(o['fee_taker'], o['days']))}/yr) | {pct(o['net_taker'])} | {pct(o['bill'], 3)}"
                 f"{' (flat)' if o['bill_extrap'] else ''} | **{(o['net_minus_bill']) * 1e4:+.0f} bp** | "
                 f"{o['net_maker_minus_bill'] * 1e4:+.0f} bp |")
    ranked = [o for o in res["rows"] if not o["stale"]]
    best, worst = ranked[0], ranked[-1]
    pos = [o for o in res["rows"] if o["net_minus_bill"] > 0]
    pos_m = [o for o in res["rows"] if o["net_maker_minus_bill"] > 0]
    L += ["", f"Tenors with net taker carry above the bill: {len(pos)} of {len(ranked)} ranked ({len(pos)} of "
          f"{len(res['rows'])} with the stale trades); at maker fees {len(pos_m)} of {len(res['rows'])}. Best ranked: "
          f"{best['instrument']} at {best['net_minus_bill'] * 1e4:+.0f} bp to the bill ({pct(best['net_taker'])} net vs "
          f"{pct(best['bill'], 3)}). Worst: {worst['instrument']} at {worst['net_minus_bill'] * 1e4:+.0f} bp. Aave v3 USDC "
          f"realized 30-day supply {pct(res['aave']['rate_30d'], 3)}: best ranked net carry minus Aave "
          f"{best['minus_aave'] * 1e4:+.0f} bp.", "", "## Worked rows", ""]
    for o in (best, worst):
        (d0, y0), (d1, y1) = next(((a, b) for a, b in zip(res["bill_pts"], res["bill_pts"][1:]) if a[0] <= o["days"] <= b[0]),
                                  (res["bill_pts"][0], res["bill_pts"][0]))
        L += [f"- {o['instrument']}: basis = {o['price']} / {o['index']} - 1 = {o['basis']:.8f}; days = (expiry "
              f"{o['expiry_utc']} - trade {o['trade_utc']}) = {o['days']:.6f}; annualized = basis x 365 / days = "
              f"{o['ann_basis']:.8f}; fees = {o['fee_taker'] * 1e4:.1f} bp x 365 / days = {annualize(o['fee_taker'], o['days']):.8f}; "
              f"net = {o['net_taker']:.8f}; bill = " + (f"{y0:.8f} (flat below {d0} d)" if d0 == d1 else
              f"{y0:.8f} + ({y1:.8f} - {y0:.8f}) x ({o['days']:.6f} - {d0}) / ({d1} - {d0}) = {o['bill']:.8f}")
              + f"; net - bill = {o['net_minus_bill']:.8f} = {o['net_minus_bill'] * 1e4:+.1f} bp. Basis needed to match the "
              f"bill after taker fees: {o['breakeven_basis'] * 1e4:+.1f} bp (observed {o['basis'] * 1e4:+.1f} bp)."]
    L += ["", "## Trade records (raw fields)", "", "| Future | trade_id | timestamp (ms) | UTC | price | mark_price | index_price | "
          "amount (USD) | Coinbase 1m vs index |", "|---|---|---|---|---:|---:|---:|---:|---:|"]
    for o in sorted(res["rows"], key=lambda x: (x["currency"], x["expiry_utc"])):
        L.append(f"| {o['instrument']} | {o['trade_id']} | {o['trade_ms']} | {o['trade_utc'][11:]} | {o['price']} | {o['mark']} | {o['index']} | "
                 f"{o['amount_usd']:,.0f} | {o['cb_diff_bp']:+.1f} bp |")
    L += ["", "## Benchmarks", "", "| Bill | Bank discount | Coupon equiv. (Treasury) | Simple act/365 (used) |",
          "|---|---:|---:|---:|"]
    for w, dsc, cey, y in res["bills"]["table"]:
        L.append(f"| {w} weeks ({7 * w} d) | {dsc:.2f}% | {cey:.2f}% | {pct(y, 4)} |")
    L += ["", f"Aave v3 USDC (Ethereum) realized 30-day supply rate: {pct(ap['rate_30d'], 4)} simple act/365, from "
          f"getReserveNormalizedIncome {ap['inc0']} at block {ap['block0']} ({ms_iso(ap['time0'] * 1000)}) to {ap['inc1']} at "
          f"block {ap['block']} ({ms_iso(ap['time'] * 1000)}). Floating; the live liquidity rate at the close block was "
          f"{pct(ap['liq_rate_apr'], 4)} APR.", "",
          "## Fees and margin used (Deribit help centre, archived raw)", "",
          f"- Fee table, standard tier: `{res['fees']['fee_row']}` (futures maker/taker 1.5/3.5 bp; spot taker 5 bp).",
          f"- Delivery: `{res['fees']['deliv_row']}`.",
          f"- Standard Margin tier: `{res['margin']['tier_row']}`; futures tiers: `{res['margin']['tier_list']}`; MM = 2/3 x IM.",
          f"- Inverse futures: `{res['margin']['nmax_row']}`.", ""]
    for k, d in res["docs"].items():
        L.append(f"- Article {d['id']} '{d['title']}': updated {d['updated_at']}, pulled {d['pulled_utc']}, body sha256 "
                 f"{d['sha256']}.")
    L += ["", "## Liquidation of a $1M short (coin-margined inverse, Standard Margin)", "",
          "Rally (from the entry futures price) that takes the short to maintenance margin when a fraction of the "
          "coins bought sits in the Deribit account: P/F = (1 - MM) / (1 - posted).", "",
          "| Coin | N / NMax | L(N) | IM | MM | 10% posted | 25% posted | 50% posted |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for cur, q in res["liq"].items():
        L.append(f"| {cur} | {q['n_over_nmax'] * 100:.3f}% | {q['lev']:.2f}x | {pct(q['im'], 3)} | {pct(q['mm'], 3)} | "
                 + " | ".join(f"+{pct(r, 2)}" for _, r in q["rallies"]) + " |")
    L += ["", "## Index cross-checks", ""]
    for cur, c in res["coinbase"].items():
        p = res["perp"][cur]
        L.append(f"- {cur}: Coinbase {cur}-USD hourly candle {c['hour_row']} (close {c['hour_close']}); Deribit "
                 f"{p['instrument_name']} trade {p['trade_id']} at {ms_iso(p['timestamp'])}, index {p['index_price']} "
                 f"({c['perp_vs_hour_bp']:+.1f} bp).")
    L += ["", "## Checks", ""]
    for text, ok in res["checks"]:
        L.append(f"- {'PASS' if ok else 'FAIL'} {text}")
    return "\n".join(L) + "\n"


def bulk_path(path):
    return os.path.splitext(path)[0] + "_bulk.json"


def write_archives(path, archive, used):
    keyed = {Source.key(r["url"], r["body"]): r for r in archive["reads"]}
    reads = [keyed[k] for k in used if k in keyed]
    big = [r for r in reads if r["url"].startswith("https://support.deribit.com") or r["url"].startswith("https://home.treasury")
           or ("granularity=60&" in r["url"]) or "get_instruments?" in r["url"]
           or (r["body"] or {}).get("method") == "eth_getBlockByNumber"]
    small = [r for r in reads if r not in big]
    for target, rs in ((path, small), (bulk_path(path), big)):
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{"note": "Raw public responses, one per line, in read order.",\n"reads": [\n'
                     + ",\n".join(json.dumps(r, sort_keys=True) for r in rs) + "\n]}\n")


def read_archives(path):
    with open(path, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(bulk_path(path), encoding="utf-8") as fh:
        a["reads"] += json.load(fh)["reads"]
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", default="2026-12-11", help="regular US trading day, YYYY-MM-DD")
    ap.add_argument("--archive", default="reads_deribit_carry.json")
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
    tag = day.isoformat()
    write_csv(f"deribit_carry_{tag}.csv", res)
    md = report_md(res)
    with open(f"report_deribit_carry_{tag}.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for t, ok in res["checks"] if not ok]
    print(f"\n{len(res['checks']) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
