"""Put-implied default hazard bounds for Coinbase (COIN) and Interactive Brokers (IBKR) at the 4:00 PM ET close of
Dec 10, 2026, netted against BTC and ETH, using the formulas in Post Fiat's NAVCoin counterparty-risk post
(postfiat.org/blog/navcoin-counterparty-risk/, section 5.2):

  put spread  U = [P(K2) - P(K1)] / (K2 - K1) for K1 < K2 <= B (the barrier); Q ~ U / DF(T); hazard = -ln(1 - Q) / T
  single put  Q ~ P(K) / (K * DF(T)) for K <= B   (the post's zero-recovery formula; used on COIN and IBKR here
                                                   only as a labelled extension, beside the spread)
  idiosyncratic hazard = max(hazard - beta * market hazard, 0), market hazard from BTC and ETH deep puts the same way
  constant 90-day tenor, interpolated from the listed expiries either side of 90 days.

Quotes are bids and asks, so every figure is an interval: the upper bound buys the spread (ask K2 minus bid K1, a
missing bid counted as zero), the lower bound sells it (bid K2 minus ask K1, floored at zero). Strikes pass the post's
open-interest and width gates or they don't; where none does, the table says which gate failed.

Two steps. Both read only archived files; nothing is refetched live.
  python build_vcs_hazard_bounds.py close [--date 2026-12-10]   fetch Nasdaq's daily price history for COIN and IBKR
                                                                 (the official close) through curl and archive it raw
  python build_vcs_hazard_bounds.py build [--date 2026-12-10]   read the archived quotes and close, fetch the Treasury
                                                                 bill, check everything, write the tables
Needs: Python 3.9+ (standard library only, no keys); curl for the close step (Nasdaq refuses Python's HTTP client).
Reads:  vcs_quotes_<date>.json  the close capture (capture_vcs_quotes.py): Deribit BTC/ETH books 2 s after the close,
                                Nasdaq COIN/IBKR quote records and put chains 20 and 40 minutes after it, raw
        vcs_close_<date>.json   the close step's archive
Writes: vcs_inputs_<date>.json      every row and response the figures use, verbatim, one entry per line
        vcs_bounds_<date>.csv       the bounds table: name, barrier, estimator, expiry or 90 days, gates, U, Q, hazard
        vcs_gate_grid_<date>.csv    strikes passing each open-interest x width gate, per name, barrier and expiry
        vcs_strikes_<date>.csv      every strike at or below 50% of the close at the expiries used, with its gates
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

UA = "Mozilla/5.0 (rates research script)"
NASDAQ_HISTORY = ("https://api.nasdaq.com/api/quote/{t}/historical?assetclass=stocks"
                  "&fromdate={d0}&todate={d1}&limit=10")
TSY_BILLS_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                 "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
                 "&field_tdr_date_value={year}&page&_format=csv")
POST_URL = "https://postfiat.org/blog/navcoin-counterparty-risk/"
# sha256 of the close capture, recorded when it was copied from the capture folder (2026-12-10 21:46 UTC)
ARCHIVE_SHA256 = {"2026-12-10": "c80e72997b327721a049772e5a3ebaac3fbb7dcba358077dec56ba48d31f8180"}

TICKERS = ("COIN", "IBKR")
COINS = ("BTC", "ETH")
BARRIERS_PCT = (30, 40, 50)         # barrier B as a percent of the close (the post registers a barrier; it gives no level)
TENOR_D = 90                        # the post's constant tenor
BETA = 1.0                          # the post's beta for netting; it gives no value
EQUITY_MULT = 100                   # shares per listed equity option; a Deribit option is on 1 coin
# Gates. The post names minimum open interest and depth, maximum bid-ask width and a strike at or below the barrier,
# with no thresholds. Open interest is measured as strike notional (contracts x multiplier x strike) so equity and
# Deribit gates compare. Width is (ask - bid) / mid; a strike with no bid has no width and fails. Depth can't be
# tested: neither source gives quote sizes.
OI_CUTS_USD = (1, 500_000, 2_500_000)   # 1 = any open interest
WIDTH_CUTS = (0.25, 0.50, 1.00)
MAIN_CELL = (500_000, 0.50)             # the centre of the grid; every cell is printed
PAIR_RULE = "the two highest listed strikes at or below the barrier, per expiry"
DIV_ALLOWANCE = 0.50                # USD a share allowed for dividends in the one-day parity bracket (none expected)


# ---------------------------------------------------------------- helpers
def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def num(s):
    """Nasdaq and Treasury strings to float; '--', '' and None are missing."""
    if s is None:
        return None
    s = str(s).replace("$", "").replace(",", "").strip()
    return None if s in ("", "--", "N/A") else float(s)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def pct(x, nd=2):
    return None if x is None else round(x * 100, nd)


def hazard(u, df, t_years):
    """The post's extraction: Q ~ U / DF(T), hazard = -ln(1 - Q) / T. Returns (Q, hazard)."""
    if u is None:
        return None, None
    q = u / df
    if q >= 1:
        return q, math.inf
    return q, 0.0 - math.log(1 - q) / t_years   # 0.0 - x: prints 0.00, not -0.00


def write_lines_json(path, obj):
    """JSON with one list entry per line, so an entry can be cited as rows[n] and found by line."""
    out = ["{"]
    keys = list(obj)
    for i, k in enumerate(keys):
        v = obj[k]
        tail = "," if i < len(keys) - 1 else ""
        if isinstance(v, list):
            out.append(f"  {json.dumps(k)}: [")
            for j, item in enumerate(v):
                out.append("    " + json.dumps(item, ensure_ascii=False) + ("," if j < len(v) - 1 else ""))
            out.append("  ]" + tail)
        else:
            out.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}{tail}")
    out.append("}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------- close step
def curl_get(url):
    t0 = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    r = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-D", "-", url], capture_output=True, timeout=90)
    raw = r.stdout.decode("utf-8", "replace")
    head, _, body = raw.partition("\r\n\r\n")
    status = int(head.split(" ")[1]) if head.startswith("HTTP/") else None
    date = next((ln.split(":", 1)[1].strip() for ln in head.split("\r\n") if ln.lower().startswith("date:")), None)
    return {"url": url, "status": status, "server_date": date, "fetched_utc": t0, "client": "curl", "body": body}


def close_step(day, out_dir):
    d0, d1 = (day - dt.timedelta(days=3)).isoformat(), day.isoformat()
    rec = {"date": day.isoformat(), "note": "Nasdaq daily history; Close/Last is the official close", "responses": {}}
    for t in TICKERS:
        resp = curl_get(NASDAQ_HISTORY.format(t=t, d0=d0, d1=d1))
        if resp["status"] != 200:
            sys.exit(f"{t}: HTTP {resp['status']} from {resp['url']}")
        rec["responses"][t] = resp
    path = os.path.join(out_dir, f"vcs_close_{day.isoformat()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(f"Archived {path}")


# ---------------------------------------------------------------- parsing the archive
def nasdaq_chain(resp, ticker, day):
    """Put rows from one archived Nasdaq chain response: expiry from the group header, ids from drillDownURL."""
    data = json.loads(resp["body"])["data"]
    rows, group = [], None
    for i, r in enumerate(data["table"]["rows"]):
        if r["expirygroup"]:
            group = r["expirygroup"]
            continue
        expiry = dt.datetime.strptime(group, "%B %d, %Y").date()
        # drillDownURL carries the CALL symbol, e.g. .../coin--270319c00035000: root, yymmdd, 'c', strike x 1000
        m = re.fullmatch(r"([a-z]+)-*(\d{6})c(\d{8})", r["drillDownURL"].rsplit("/", 1)[1])
        k = num(r["strike"])
        rows.append({
            "ticker": ticker, "index": i, "expiry": expiry, "k": k,
            "t_days": (close_utc(expiry) - close_utc(day)).total_seconds() / 86400,
            "bid": num(r["p_Bid"]), "ask": num(r["p_Ask"]), "last": num(r["p_Last"]), "oi": num(r["p_Openinterest"]),
            "c_bid": num(r["c_Bid"]), "c_ask": num(r["c_Ask"]),
            "id_ok": bool(m) and m.group(1) == ticker.lower() and m.group(2) == expiry.strftime("%y%m%d")
                     and int(m.group(3)) == round(k * 1000),
            "occ": f"{ticker:<6}{expiry.strftime('%y%m%d')}P{round(k * 1000):08d}",
            "mult": EQUITY_MULT, "usd": 1.0, "raw": r,
        })
    return data, rows


def deribit_chain(resp, index_usd, day):
    """Put rows from one archived Deribit book summary. Prices are in coin; USD value = price x index at the close."""
    rows = []
    for i, r in enumerate(json.loads(resp["body"])["result"]):
        coin, exp, k, cp = r["instrument_name"].split("-")
        if cp != "P":
            continue
        expiry_utc = dt.datetime.strptime(exp, "%d%b%y").replace(hour=8, tzinfo=dt.timezone.utc)  # Deribit: 08:00 UTC
        rows.append({
            "ticker": coin, "index": i, "expiry": expiry_utc.date(), "k": float(k),
            "t_days": (expiry_utc - close_utc(day)).total_seconds() / 86400,
            "bid": r["bid_price"] if r["bid_price"] else None, "ask": r["ask_price"] if r["ask_price"] else None,
            "last": r["last"], "oi": r["open_interest"], "id_ok": True, "occ": r["instrument_name"],
            "mult": 1, "usd": index_usd, "raw": r,
        })
    return rows


# ---------------------------------------------------------------- gates and estimators
def gate(row, oi_cut, w_cut):
    """(passes, reasons). Open interest as strike notional; width relative to mid; no bid fails width."""
    reasons = []
    oi = row["oi"] or 0
    notional = oi * row["mult"] * row["k"]
    if oi <= 0 or notional < oi_cut:
        reasons.append(f"OI {oi:g} = ${notional:,.0f} < ${oi_cut:,.0f}" if oi > 0 else "no open interest")
    if row["bid"] is None or row["ask"] is None:
        reasons.append("no bid" if row["ask"] is not None else "no quote")
    else:
        w = round((row["ask"] - row["bid"]) / ((row["ask"] + row["bid"]) / 2), 6)  # rounded: a quote at a cut passes
        if w > w_cut:
            reasons.append(f"width {w:.0%} > {w_cut:.0%}")
    return not reasons, reasons


def width(row):
    if row["bid"] is None or row["ask"] is None:
        return None
    return (row["ask"] - row["bid"]) / ((row["ask"] + row["bid"]) / 2)


def usd(row, side):
    v = row[side]
    return None if v is None else v * row["usd"]


def spread_u(r1, r2):
    """Interval on U = [P(K2) - P(K1)] / (K2 - K1). Upper: buy K2 at the ask, sell K1 at the bid (missing bid = 0).
    Lower: sell K2 at the bid, buy K1 at the ask, floored at zero. Mid: the post's mid-quote figure, two-sided only."""
    dk = r2["k"] - r1["k"]
    a2, b1, b2, a1 = usd(r2, "ask"), usd(r1, "bid"), usd(r2, "bid"), usd(r1, "ask")
    up = None if a2 is None else (a2 - (b1 or 0.0)) / dk
    lo = 0.0 if (b2 is None or a1 is None) else max((b2 - a1) / dk, 0.0)
    mid = None
    if None not in (a2, b1, b2, a1):
        mid = max(((a2 + b2) / 2 - (a1 + b1) / 2) / dk, 0.0)
    return lo, up, mid


def single_u(r):
    """Interval on U = P(K) / K: [bid / K, ask / K], a missing bid counted as zero."""
    b, a = usd(r, "bid"), usd(r, "ask")
    lo = 0.0 if b is None else b / r["k"]
    up = None if a is None else a / r["k"]
    mid = None if None in (a, b) else (a + b) / 2 / r["k"]
    return lo, up, mid


def cells_passing(legs):
    """In how many of the 9 open-interest x width cells every leg passes."""
    return sum(all(gate(r, oi, w)[0] for r in legs) for oi in OI_CUTS_USD for w in WIDTH_CUTS)


def bracket_expiries(rows):
    """The listed expiries either side of the 90-day tenor (one if an expiry sits exactly at 90 days)."""
    ts = sorted({(r["expiry"], r["t_days"]) for r in rows}, key=lambda x: x[1])
    below = [e for e in ts if e[1] <= TENOR_D]
    above = [e for e in ts if e[1] >= TENOR_D]
    return below[-1], above[0]


# ---------------------------------------------------------------- build step
def build(day, out_dir, archive, close_file):
    tag = day.isoformat()
    checks = []
    blob = open(archive, "rb").read().replace(b"\r\n", b"\n")  # a CRLF checkout (Windows autocrlf) hashes the same
    arch_sha = sha256(blob)
    cap = json.loads(blob)
    pinned = ARCHIVE_SHA256.get(tag)
    checks.append((f"Archive {os.path.basename(archive)} sha256 {arch_sha[:16]}... matches the hash recorded at capture",
                   pinned is None or arch_sha == pinned))
    cl = close_utc(day)
    checks.append((f"Capture pinned to the 4:00 PM ET close: close_utc {cap['close_utc']} = {cl:%Y-%m-%d %H:%M:%S}, "
                   f"not a rehearsal, no capture problems",
                   cap["close_utc"] == cl.strftime("%Y-%m-%d %H:%M:%S") and not cap["rehearsal"] and not cap["problems"]))

    # Every archived response: status, server Date window, body hash
    responses = []
    def note(label, resp, lo_s, hi_s):
        sd = dt.datetime.strptime(resp["server_date"], "%a, %d %b %Y %H:%M:%S GMT").replace(tzinfo=dt.timezone.utc)
        off = (sd - cl).total_seconds()
        responses.append({"label": label, "url": resp["url"], "status": resp["status"], "server_date": resp["server_date"],
                          "fetched_utc": resp["fetched_utc"], "seconds_after_close": off,
                          "body_bytes": len(resp["body"].encode("utf-8")), "body_sha256": sha256(resp["body"].encode("utf-8"))})
        return resp["status"] == 200 and lo_s <= off <= hi_s
    ok = all(note(f"deribit {k}", v, 0, 10) for k, v in cap["deribit"].items())
    checks.append(("Deribit: 4 responses, HTTP 200, server Date 0-10 s after the close", ok and len(cap["deribit"]) == 4))
    reads = list(cap["nasdaq"].items())
    ok = all(note(f"nasdaq {rk} {k}", v, 15 * 60, 45 * 60) for rk, snap in reads for k, v in snap.items())
    checks.append(("Nasdaq: 2 reads x 4 responses, HTTP 200, server Date 15-45 min after the close (15-minute delay)",
                   ok and len(reads) == 2 and all(len(s) == 4 for _, s in reads)))

    # Official close (Nasdaq daily history), and the capture's own quote records
    closef = json.load(open(close_file, encoding="utf-8"))
    close, prev_close, hist_rows, info = {}, {}, {}, {}
    for t in TICKERS:
        h = json.loads(closef["responses"][t]["body"])["data"]["tradesTable"]["rows"]
        hist_rows[t] = h
        by_date = {r["date"]: num(r["close"]) for r in h}
        close[t] = by_date[day.strftime("%m/%d/%Y")]
        prior = sorted((dt.datetime.strptime(d, "%m/%d/%Y").date() for d in by_date), reverse=True)
        prev_day = next(d for d in prior if d < day)
        prev_close[t] = by_date[prev_day.strftime("%m/%d/%Y")]
        info[t] = []
        for rk, snap in reads:
            rec = json.loads(snap[f"{t}_info"]["body"])["data"]
            sec = rec["secondaryData"]
            info[t].append({"read": rk, "lastSalePrice": sec["lastSalePrice"], "netChange": sec["netChange"],
                            "lastTradeTimestamp": sec["lastTradeTimestamp"],
                            "fiftyTwoWeekHighLow": rec["keyStats"]["fiftyTwoWeekHighLow"]["value"]})
    stamp = f"Closed at {day:%b} {day.day}, {day.year} 4:00 PM ET"
    checks.append((f"Quote records in both reads say '{stamp}' for COIN and IBKR",
                   all(i["lastTradeTimestamp"] == stamp for t in TICKERS for i in info[t])))

    # Chains: both reads, rows identical; header label and price
    chains, headers = {}, {}
    for t in TICKERS:
        bodies = [json.loads(snap[f"{t}_puts"]["body"])["data"] for _, snap in reads]
        checks.append((f"{t}: read 1 and read 2 chain rows identical ({len(bodies[0]['table']['rows'])} rows, "
                       f"{bodies[0]['totalRecord']} records)", bodies[0]["table"]["rows"] == bodies[1]["table"]["rows"]))
        headers[t] = [b["lastTrade"] for b in bodies]
        _, chains[t] = nasdaq_chain(reads[0][1][f"{t}_puts"], t, day)
        checks.append((f"{t}: every put id derives from its row's drillDownURL (call symbol, c -> P) with matching "
                       f"expiry and strike ({len(chains[t])} rows)", all(r["id_ok"] for r in chains[t])))

    # The "AS OF DEC 9" header: its price is the Dec 10 last sale, not the Dec 9 close
    for t in TICKERS:
        hp = [num(re.search(r"\$([\d.,]+)", h).group(1)) for h in headers[t]]
        sale = num(info[t][0]["lastSalePrice"])
        backed = round(sale - num(info[t][0]["netChange"]), 2)
        checks.append((f"{t}: chain headers {headers[t]} carry ${hp[0]:.2f} = the quote record's Dec 10 4:00 PM sale "
                       f"${sale:.2f}; sale - netChange {info[t][0]['netChange']} = ${backed:.2f} = Nasdaq's Dec 9 close "
                       f"${prev_close[t]:.2f}, so the header price is Dec 10's", hp[0] == hp[1] == sale and backed == prev_close[t]))

    # Treasury bill (DF), dated the close day
    bill_url = TSY_BILLS_CSV.format(year=day.year)
    req = urllib.request.Request(bill_url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        bill_csv = resp.read().decode("utf-8")
    bill_row = next(r for r in csv.DictReader(io.StringIO(bill_csv)) if r["Date"] == day.strftime("%m/%d/%Y"))
    bill_line = next(ln for ln in bill_csv.splitlines() if ln.startswith(bill_row["Date"]))
    cey = num(bill_row["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill_apy = (1 + cey * 91 / 365) ** (365 / 91) - 1
    df = lambda t_days: (1 + bill_apy) ** (-t_days / 365)

    # One-day put-call parity brackets the stock price the chain was quoted against (American, so
    # S - K <= C - P <= S - K*DF): S >= C_bid - P_ask + K*DF and S <= C_ask - P_bid + K (+ dividends)
    parity = {}
    for t in TICKERS:
        first = min(r["expiry"] for r in chains[t])
        lows, highs = [], []
        for r in chains[t]:
            if r["expiry"] != first:
                continue
            if r["c_bid"] is not None and r["ask"] is not None:
                lows.append((r["c_bid"] - r["ask"] + r["k"] * df(r["t_days"]), r))
            if r["c_ask"] is not None:
                highs.append((r["c_ask"] - (r["bid"] or 0.0) + r["k"], r))
        lo, rlo = max(lows, key=lambda x: x[0])
        hi, rhi = min(highs, key=lambda x: x[0])
        parity[t] = {"expiry": first.isoformat(), "low": lo, "high": hi, "low_row": rlo, "high_row": rhi}
        checks.append((f"{t}: {first:%b %d} put-call parity brackets the quoted stock at ${lo:.2f}-${hi:.2f} "
                       f"(+${DIV_ALLOWANCE:.2f} dividend allowance): holds the Dec 10 close ${close[t]:.2f}, "
                       f"excludes the Dec 9 close ${prev_close[t]:.2f}",
                       lo <= close[t] <= hi and not (lo <= prev_close[t] <= hi + DIV_ALLOWANCE)))

    # Deribit
    der = {}
    for c in COINS:
        idx = json.loads(cap["deribit"][f"{c}_index"]["body"])["result"]["index_price"]
        der[c] = {"index": idx, "rows": deribit_chain(cap["deribit"][f"{c}_options"], idx, day)}
        ts = [r["raw"]["creation_timestamp"] / 1000 - cl.timestamp() for r in der[c]["rows"]]
        checks.append((f"{c}: {len(der[c]['rows'])} Deribit put rows stamped {min(ts):.3f}-{max(ts):.3f} s after the close",
                       0 <= min(ts) and max(ts) <= 10))

    names = {t: {"spot": close[t], "rows": chains[t], "venue": "Nasdaq (OCC-cleared)"} for t in TICKERS}
    names.update({c: {"spot": der[c]["index"], "rows": der[c]["rows"], "venue": "Deribit"} for c in COINS})

    # The close the barriers use, and whether the 4:20 PM quote record's price would change any strike set
    for t in TICKERS:
        alt = num(info[t][0]["lastSalePrice"])
        e1, e2 = bracket_expiries(chains[t])
        same = all({r["k"] for r in chains[t] if r["expiry"] in (e1[0], e2[0]) and r["k"] <= p / 100 * close[t]} ==
                   {r["k"] for r in chains[t] if r["expiry"] in (e1[0], e2[0]) and r["k"] <= p / 100 * alt}
                   for p in BARRIERS_PCT)
        checks.append((f"{t}: barriers from the official close ${close[t]:.2f} and from the quote record's ${alt:.2f} "
                       f"select the same strikes at 30/40/50%", same))

    # ------------------------------------------------ the table
    bounds, grid, strikes_out, used = [], [], [], {}
    expiry_level = {}   # (name, pct, est, expiry) -> dict
    for name, nd in names.items():
        e1, e2 = bracket_expiries(nd["rows"])
        for (exp, t_days) in (e1, e2):
            listed = sorted((r for r in nd["rows"] if r["expiry"] == exp), key=lambda r: r["k"])
            for r in listed:
                if r["k"] <= 0.5 * nd["spot"]:
                    used[(name, exp, r["k"])] = r
                    ok_main, why = gate(r, *MAIN_CELL)
                    w = width(r)
                    strikes_out.append({
                        "name": name, "expiry": exp.isoformat(), "t_days": round(t_days, 3), "strike": r["k"],
                        "id": r["occ"], "bid": r["bid"], "ask": r["ask"], "oi": r["oi"] or 0,
                        "oi_notional_usd": round((r["oi"] or 0) * r["mult"] * r["k"]),
                        "width_pct": None if w is None else round(w * 100, 1),
                        "below_30pct": r["k"] <= 0.3 * nd["spot"], "below_40pct": r["k"] <= 0.4 * nd["spot"],
                        "passes_main_gate": ok_main, "main_gate_fails": "; ".join(why)})
            for p in BARRIERS_PCT:
                b = p / 100 * nd["spot"]
                le = [r for r in listed if r["k"] <= b]
                for oi_cut in OI_CUTS_USD:
                    for w_cut in WIDTH_CUTS:
                        passing = [r for r in le if gate(r, oi_cut, w_cut)[0]]
                        top2 = le[-2:]
                        grid.append({"name": name, "barrier_pct": p, "expiry": exp.isoformat(), "oi_min_usd": oi_cut,
                                     "width_max_pct": round(w_cut * 100), "strikes_at_or_below_B": len(le),
                                     "strikes_passing": len(passing),
                                     "spread_pair_passes": len(top2) == 2 and all(gate(r, oi_cut, w_cut)[0] for r in top2),
                                     "single_put_passes": bool(le) and gate(le[-1], oi_cut, w_cut)[0]})
                for est in ("spread", "single"):
                    rec = {"name": name, "pct": p, "B": b, "est": est, "expiry": exp, "t_days": t_days}
                    if est == "spread" and len(le) < 2:
                        rec["status"] = "no pair: " + ("no strike" if not le else "one strike") + " at or below B"
                    elif est == "single" and not le:
                        rec["status"] = "no strike at or below B"
                    else:
                        legs = le[-2:] if est == "spread" else le[-1:]
                        lo, up, mid = spread_u(*legs) if est == "spread" else single_u(legs[0])
                        fails = [f"K{r['k']:g}: " + ", ".join(gate(r, *MAIN_CELL)[1]) for r in legs if not gate(r, *MAIN_CELL)[0]]
                        rec.update({"legs": legs, "u_lo": lo, "u_up": up, "u_mid": mid, "df": df(t_days),
                                    "qualifies": not fails, "fails": fails,
                                    "cells": cells_passing(legs),
                                    "status": "qualifies" if not fails else "fails gates"})
                        rec["q_lo"], rec["h_lo"] = hazard(lo, rec["df"], t_days / 365)
                        rec["q_up"], rec["h_up"] = hazard(up, rec["df"], t_days / 365)
                        rec["q_mid"], rec["h_mid"] = hazard(mid, rec["df"], t_days / 365)
                    expiry_level[(name, p, est, exp)] = rec

    # 90 days: cumulative hazard H = hazard x T, linear in T between the two expiries
    tenor = {}
    for name, nd in names.items():
        (x1, t1), (x2, t2) = bracket_expiries(nd["rows"])
        w1 = (t2 - TENOR_D) / (t2 - t1) if t2 != t1 else 1.0
        w2 = 1 - w1
        for p in BARRIERS_PCT:
            for est in ("spread", "single"):
                a, b = expiry_level[(name, p, est, x1)], expiry_level[(name, p, est, x2)]
                rec = {"name": name, "pct": p, "B": a["B"], "est": est, "w1": w1, "w2": w2, "t1": t1, "t2": t2}
                if "h_up" not in a or "h_up" not in b or a["h_up"] is None or b["h_up"] is None:
                    miss = [f"{x['expiry']:%b %d}: {x['status'] if 'h_up' not in x else 'no ask'}" for x in (a, b)
                            if "h_up" not in x or x["h_up"] is None]
                    rec["status"] = "no 90-day figure (" + "; ".join(miss) + ")"
                else:
                    interp = lambda h1, h2: (w1 * h1 * t1 + w2 * h2 * t2) / TENOR_D
                    rec["h_lo"], rec["h_up"] = interp(a["h_lo"], b["h_lo"]), interp(a["h_up"], b["h_up"])
                    rec["h_mid"] = None if None in (a["h_mid"], b["h_mid"]) else interp(a["h_mid"], b["h_mid"])
                    rec["qualifies"] = a["qualifies"] and b["qualifies"]
                    rec["cells"] = cells_passing(a["legs"] + b["legs"])
                    # strikes and their distance from spot: netting pairs venue and market legs by barrier, not strike
                    rec["legs_desc"] = "; ".join(
                        f"{x['expiry']:%b %d} " + "/".join(f"{r['k']:g} ({r['k'] / nd['spot']:.0%})" for r in x["legs"])
                        for x in (a, b))
                    rec["status"] =("qualifies (both expiries pass the main gate)" if rec["qualifies"] else
                                     "quotes only: " + "; ".join(f"{x['expiry']:%b %d} {', '.join(x['fails'])}"
                                                                 for x in (a, b) if x["fails"]))
                tenor[(name, p, est)] = rec

    # Netting at 90 days, same barrier fraction and estimator: idio = max(h - beta * h_mkt, 0) on printed (2 dp) figures
    def r2(x):
        return None if x is None else round(x * 100, 2)
    netting = {}
    for t in TICKERS:
        for p in BARRIERS_PCT:
            for est in ("spread", "single"):
                v = tenor[(t, p, est)]
                for c in COINS:
                    m = tenor[(c, p, est)]
                    if "h_up" not in v:
                        netting[(t, p, est, c)] = "undefined: no 90-day venue figure"
                    elif "h_up" not in m:
                        netting[(t, p, est, c)] = f"undefined: no 90-day {c} {est} at {p}%"
                    else:
                        lo = max(r2(v["h_lo"]) - BETA * r2(m["h_up"]), 0.0)
                        up = max(r2(v["h_up"]) - BETA * r2(m["h_lo"]), 0.0)
                        netting[(t, p, est, c)] = (round(lo, 2), round(up, 2))

    def fmt_iv(lo, up):
        return f"{lo:.2f}-{up:.2f}"

    for name in (*TICKERS, *COINS):
        for p in BARRIERS_PCT:
            for est in ("spread", "single"):
                for exp in sorted({k[3] for k in expiry_level if k[0] == name}):
                    x = expiry_level[(name, p, est, exp)]
                    legs = x.get("legs", [])
                    bounds.append({
                        "name": name, "barrier_pct": p, "barrier_usd": round(x["B"], 4), "estimator": est,
                        "tenor": exp.isoformat(), "t_days": round(x["t_days"], 3),
                        "strikes": "/".join(f"{r['k']:g} ({r['k'] / names[name]['spot']:.0%})" for r in legs),
                        "main_gate": x["status"],
                        "gate_fails": "; ".join(x.get("fails", [])), "gate_cells_of_9": x.get("cells", 0),
                        "u_lo": None if "u_lo" not in x else round(x["u_lo"], 6),
                        "u_up": None if x.get("u_up") is None else round(x["u_up"], 6),
                        "q_lo": None if x.get("q_lo") is None else round(x["q_lo"], 6),
                        "q_up": None if x.get("q_up") is None else round(x["q_up"], 6),
                        "hazard_lo_pct": pct(x.get("h_lo")), "hazard_up_pct": pct(x.get("h_up")),
                        "hazard_mid_pct": pct(x.get("h_mid")),
                        "idio_vs_BTC_pct": "", "idio_vs_ETH_pct": ""})
                v = tenor[(name, p, est)]
                row = {"name": name, "barrier_pct": p, "barrier_usd": round(v["B"], 4), "estimator": est,
                       "tenor": f"{TENOR_D}d", "t_days": TENOR_D, "strikes": v.get("legs_desc", ""),
                       "main_gate": v["status"],
                       "gate_fails": "", "gate_cells_of_9": v.get("cells", 0), "u_lo": None, "u_up": None, "q_lo": None, "q_up": None,
                       "hazard_lo_pct": pct(v.get("h_lo")), "hazard_up_pct": pct(v.get("h_up")),
                       "hazard_mid_pct": pct(v.get("h_mid")), "idio_vs_BTC_pct": "", "idio_vs_ETH_pct": ""}
                if name in TICKERS:
                    for c in COINS:
                        n = netting[(name, p, est, c)]
                        row[f"idio_vs_{c}_pct"] = (n if isinstance(n, str) else
                                                   f"{fmt_iv(*n)} ({c} legs {tenor[(c, p, est)]['legs_desc']})")
                bounds.append(row)

    # Corridor consistency (information): under the post's corridor every pair at or below B prices the same U,
    # so the intersection over all pairs should be non-empty.
    corridor = []
    for t in TICKERS:
        for exp in sorted({k[3] for k in expiry_level if k[0] == t}):
            for p in BARRIERS_PCT:
                le = sorted((r for r in names[t]["rows"] if r["expiry"] == exp and r["k"] <= p / 100 * close[t]),
                            key=lambda r: r["k"])
                ivs = []
                for i in range(len(le)):
                    for j in range(i + 1, len(le)):
                        lo, up, _ = spread_u(le[i], le[j])
                        ivs.append((lo, up, f"{le[i]['k']:g}/{le[j]['k']:g}"))
                ivs = [x for x in ivs if x[1] is not None]
                if len(ivs) >= 2:
                    mx = max(ivs, key=lambda x: x[0])
                    mn = min(ivs, key=lambda x: x[1])
                    corridor.append((t, exp, p, len(ivs), mx, mn, mx[0] <= mn[1]))

    # Recompute checks
    ok = True
    for x in expiry_level.values():
        if "legs" not in x:
            continue
        legs = x["legs"]
        if x["est"] == "spread":
            dk = legs[1]["k"] - legs[0]["k"]
            up = None if legs[1]["ask"] is None else (legs[1]["ask"] - (legs[0]["bid"] or 0)) * legs[1]["usd"] / dk
        else:
            up = None if legs[0]["ask"] is None else legs[0]["ask"] * legs[0]["usd"] / legs[0]["k"]
        ok &= (up is None and x["u_up"] is None) or abs(up - x["u_up"]) < 1e-12
        ok &= x["u_up"] is None or x["u_lo"] <= x["u_up"] + 1e-15
        ok &= x["q_up"] is None or x["q_up"] < 1
    checks.append(("Every expiry-level upper bound recomputes from the verbatim quotes; lower <= upper; Q < 1", ok))
    ok = all(0 <= v["w1"] <= 1 for v in tenor.values()) and all(
        v["h_lo"] <= v["h_up"] + 1e-15 for v in tenor.values() if "h_up" in v)
    checks.append(("90-day interpolation weights in [0, 1]; 90-day lower <= upper", ok))
    ok = all(n[0] <= n[1] for n in netting.values() if not isinstance(n, str))
    ok &= all(
        netting[(t, p, e, c)] == (round(max(r2(tenor[(t, p, e)]["h_lo"]) - BETA * r2(tenor[(c, p, e)]["h_up"]), 0), 2),
                                  round(max(r2(tenor[(t, p, e)]["h_up"]) - BETA * r2(tenor[(c, p, e)]["h_lo"]), 0), 2))
        for (t, p, e, c), n in netting.items() if not isinstance(n, str))
    checks.append((f"Netting adds up on the printed figures: max(venue - {BETA:g} x market, 0), bounds paired", ok))
    checks.append(("Bill row dated the close day", bill_row["Date"] == day.strftime("%m/%d/%Y")))

    # ------------------------------------------------ inputs file: every row the figures use, verbatim
    rows_out = []
    def add_row(label, src, r):
        rows_out.append({"label": label, "source": src, "path": f"rows[{r['index']}]" if src.startswith("nasdaq")
                         else f"result[{r['index']}]", "id": r["occ"], "raw": r["raw"]})
    read1 = reads[0][0]
    for (name, exp, k), r in sorted(used.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
        src = f"nasdaq.{read1}.{name}_puts body data.table" if name in TICKERS else f"deribit.{name}_options body"
        add_row(f"{name} {exp:%Y-%m-%d} {k:g} put", src, r)
    for t in TICKERS:
        for side in ("low_row", "high_row"):
            r = parity[t][side]
            add_row(f"{t} {r['expiry']:%Y-%m-%d} {r['k']:g} parity {side.split('_')[0]}",
                    f"nasdaq.{read1}.{t}_puts body data.table", r)
    inputs = {
        "about": (f"Inputs for build_vcs_hazard_bounds.py, close of {tag}. Every quote row is verbatim from the archived "
                  f"capture {os.path.basename(archive)} (sha256 {arch_sha}); 'path' locates it in that response body."),
        "method": {"post": POST_URL, "barriers_pct": list(BARRIERS_PCT), "tenor_days": TENOR_D, "beta": BETA,
                   "pair_rule": PAIR_RULE, "oi_cuts_usd": list(OI_CUTS_USD), "width_cuts": list(WIDTH_CUTS),
                   "main_cell": list(MAIN_CELL)},
        "close": {"source": "Nasdaq daily history (vcs_close file)",
                  "rows": {t: hist_rows[t] for t in TICKERS}, "quote_records": info,
                  "chain_headers": headers, "close_usd": close, "prev_close_usd": prev_close},
        "bill": {"url": bill_url, "raw_line": bill_line, "cey_pct": cey * 100, "apy_pct": bill_apy * 100},
        "deribit_index": {c: der[c]["index"] for c in COINS},
        "parity": {t: {k: v for k, v in parity[t].items() if not k.endswith("_row")} for t in TICKERS},
        "responses": responses,
        "rows": rows_out,
    }
    write_lines_json(os.path.join(out_dir, f"vcs_inputs_{tag}.json"), inputs)
    write_raw_proof(out_dir, tag, {
        "arch_sha": arch_sha, "archive": os.path.basename(archive), "headers": headers, "info": info,
        "close": close, "prev_close": prev_close, "parity": parity, "bill_line": bill_line, "cey": cey,
        "bill_apy": bill_apy, "df": df, "expiry_level": expiry_level, "tenor": tenor, "netting": netting,
        "der": der, "names": names, "reads": reads, "n_checks": len(checks), "chains": chains})
    write_csv(os.path.join(out_dir, f"vcs_bounds_{tag}.csv"), bounds)
    write_csv(os.path.join(out_dir, f"vcs_gate_grid_{tag}.csv"), grid)
    write_csv(os.path.join(out_dir, f"vcs_strikes_{tag}.csv"), strikes_out)

    # ------------------------------------------------ report
    print(f"Close {tag} 4:00 PM ET ({cl:%H:%M} UTC). Archive {os.path.basename(archive)} sha256 {arch_sha}")
    print(f"Closes (Nasdaq daily history): " + ", ".join(f"{t} ${close[t]:.2f} (prior ${prev_close[t]:.2f})" for t in TICKERS))
    print(f"Deribit index at the close: " + ", ".join(f"{c} ${der[c]['index']:,.2f}" for c in COINS))
    for t in TICKERS:
        lo52, hi52 = (num(x) for x in info[t][0]["fiftyTwoWeekHighLow"].split(" - "))
        print(f"{t} 52-week range (quote record): ${lo52:.2f}-${hi52:.2f}; low is {1 - lo52 / hi52:.0%} under high; "
              f"barriers 30/40/50% of the close: " + ", ".join(f"${p / 100 * close[t]:.2f}" for p in BARRIERS_PCT))
    print(f"Bill: 13-week {cey * 100:.2f}% coupon-equivalent ({bill_row['Date']}) = {bill_apy * 100:.3f}% annual effective; "
          f"DF(90d) = {df(90):.6f}")
    print(f"Gates (main cell): OI >= ${MAIN_CELL[0]:,} strike notional, width <= {MAIN_CELL[1]:.0%} of mid; "
          f"pair rule: {PAIR_RULE}; beta {BETA:g}")
    print()
    print("| Name | Barrier | Estimator | Tenor | Strikes | Main gate | Cells of 9 | Hazard %/yr, low-high | Post mid | Idio vs BTC | Idio vs ETH |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for b in bounds:
        iv = ("" if b["hazard_lo_pct"] is None else
              f"{b['hazard_lo_pct']:.2f}-" + ("no ask" if b["hazard_up_pct"] is None else f"{b['hazard_up_pct']:.2f}"))
        gate_txt = b["main_gate"] + (f" ({b['gate_fails']})" if b["gate_fails"] else "")
        mid = "" if b["hazard_mid_pct"] is None else f"{b['hazard_mid_pct']:.2f}"
        print(f"| {b['name']} | {b['barrier_pct']}% (${b['barrier_usd']:,.2f}) | {b['estimator']} | {b['tenor']} | "
              f"{b['strikes']} | {gate_txt} | {b['gate_cells_of_9']} | {iv} | {mid} | {b['idio_vs_BTC_pct']} | "
              f"{b['idio_vs_ETH_pct']} |")
    print()
    print("Gate counts, main cell (strikes at or below B passing / at or below B), per expiry:")
    for g in grid:
        if (g["oi_min_usd"], g["width_max_pct"]) == (MAIN_CELL[0], round(MAIN_CELL[1] * 100)):
            print(f"  {g['name']} {g['barrier_pct']}% {g['expiry']}: {g['strikes_passing']}/{g['strikes_at_or_below_B']}"
                  f"; spread pair passes: {g['spread_pair_passes']}; single put passes: {g['single_put_passes']}")
    print()
    print("Spread pairs passing, all nine gate cells (name, barrier, expiry: cells passing / 9):")
    for name in names:
        for p in BARRIERS_PCT:
            for exp in sorted({g["expiry"] for g in grid if g["name"] == name}):
                cells = [g for g in grid if g["name"] == name and g["barrier_pct"] == p and g["expiry"] == exp]
                print(f"  {name} {p}% {exp}: spread {sum(g['spread_pair_passes'] for g in cells)}/9, "
                      f"single {sum(g['single_put_passes'] for g in cells)}/9")
    print()
    print("Corridor consistency (information): max lower vs min upper over every pair at or below B")
    for t, exp, p, n, mx, mn, ok_c in corridor:
        print(f"  {t} {exp} {p}%: {n} pairs; max lower {mx[0]:.5f} ({mx[2]}), min upper {mn[1]:.5f} ({mn[2]}): "
              + ("consistent" if ok_c else "EMPTY: the quotes contradict a common U"))
    print()
    print("Parity brackets: " + "; ".join(f"{t} {parity[t]['expiry']} ${parity[t]['low']:.2f}-${parity[t]['high']:.2f}"
                                          for t in TICKERS))
    print()
    print("Checks")
    for label, passed in checks:
        print(f"- {'PASS' if passed else 'FAIL'} {label}")
    n_pass = sum(p for _, p in checks)
    print(f"{n_pass}/{len(checks)} checks pass")
    return n_pass == len(checks)


RAW_PROOF_MAX = 5_600  # Task Node keeps the first 6,000 characters of the evidence; the summary puts links first


def write_raw_proof(out_dir, tag, c):
    """RAW_PROOF.md: the verbatim rows and arithmetic behind the headline figures, the date proof, and replays."""
    inp_name = f"vcs_inputs_{tag}.json"
    lines = open(os.path.join(out_dir, inp_name), encoding="utf-8").read().split("\n")
    def entry(label):
        for n, ln in enumerate(lines, 1):
            if ln.lstrip().startswith('{"label": ' + json.dumps(label)):
                return n, ln.strip().rstrip(",")
        raise KeyError(label)
    el, tn = c["expiry_level"], c["tenor"]
    coin_e = sorted({k[3] for k in el if k[0] == "COIN"})
    btc_e = sorted({k[3] for k in el if k[0] == "BTC"})
    f = lambda x: f"{x * 100:.2f}"
    out = [f"# Raw proof: COIN and IBKR put-implied hazard bounds, close of {tag}",
           f"Archive `{c['archive']}` sha256 `{c['arch_sha']}` (Deribit 21:00:02 UTC; Nasdaq 21:20 and 21:40 UTC, "
           f"15-min delay). `L<n>` = line n of `{inp_name}`: a Nasdaq `raw` is the archive "
           f"row verbatim at its `path`; Deribit lines quote its fields. Hazard = -ln(1 - Q)/(T/365), Q = U/DF, "
           f"U = put/K; DF = {1 + c['bill_apy']:.5f}^(-T/365) (bill `{c['bill_line']}`: 13-wk "
           f"{c['cey'] * 100:.2f}% -> {c['bill_apy'] * 100:.3f}%).",
           "", "## 1. Dec 10 closing quotes"]
    for t in TICKERS:
        i0 = c["info"][t][0]
        out.append(f"- {t}: headers `{c['headers'][t][0]}` / `{c['headers'][t][1]}`; quote record "
                   f"\"{i0['lastSalePrice']}\", netChange \"{i0['netChange']}\", \"{i0['lastTradeTimestamp']}\": "
                   f"{num(i0['lastSalePrice']):.2f} - ({i0['netChange']}) = {c['prev_close'][t]:.2f} = history's "
                   f"Dec 9 close; history Dec 10 ${c['close'][t]:.2f}.")
    for t in TICKERS:
        p = c["parity"][t]
        lr, hr = p["low_row"], p["high_row"]
        out.append(f"- {t} {p['expiry']} parity: K{lr['k']:g} {lr['c_bid']:.2f} - {lr['ask']:.2f} + {lr['k']:g}xDF = "
                   f"{p['low']:.2f} <= S <= K{hr['k']:g} {hr['c_ask']:.2f} - {hr['bid'] or 0:.2f} + {hr['k']:g} = "
                   f"{p['high']:.2f}: holds ${c['close'][t]:.2f}, excludes ${c['prev_close'][t]:.2f}.")
    out += ["", f"## 2. COIN 50% barrier, single put, 90 days: "
                f"{f(tn[('COIN', 50, 'single')]['h_lo'])}-{f(tn[('COIN', 50, 'single')]['h_up'])}%/yr (quotes only)"]
    for e in coin_e:
        x = el[("COIN", 50, "single", e)]
        r = x["legs"][0]
        n, ln = entry(f"COIN {e:%Y-%m-%d} {r['k']:g} put")
        out += [f"L{n}: `{ln}`",
                f"- T {x['t_days']:.3f} d, DF {x['df']:.5f}: U = [{r['bid']:.2f}, {r['ask']:.2f}]/{r['k']:g} = "
                f"[{x['u_lo']:.4f}, {x['u_up']:.4f}] -> {f(x['h_lo'])}-{f(x['h_up'])}%; main gate: "
                + ("; ".join(x["fails"]) if x["fails"] else "passes") + "."]
    def interp_line(name, est="single"):
        v = tn[(name, 50, est)]
        e = sorted({k[3] for k in el if k[0] == name})
        a, b = el[(name, 50, est, e[0])], el[(name, 50, est, e[1])]
        side = lambda k: (f"({v['w1']:.4f}x{f(a[k])}x{v['t1']:.3f} + {v['w2']:.4f}x{f(b[k])}x{v['t2']:.3f})/90 "
                          f"= {f(v[k])}")
        return (f"- 90 d (hazard x T linear): low {side('h_lo')}; high {side('h_up')}; "
                f"passes {v['cells']} of 9 gate cells.")
    v = tn[("COIN", 50, "single")]
    out.append(interp_line("COIN"))
    loose = (min(OI_CUTS_USD), max(WIDTH_CUTS))
    parts = []
    for p in BARRIERS_PCT:
        legs = [r for e in coin_e for r in el[("COIN", p, "spread", e)].get("legs", [])]
        bad = next((r for r in legs if not gate(r, *loose)[0]), None)
        why = f" ({bad['expiry']:%b %d} K{bad['k']:g}: {', '.join(gate(bad, *loose)[1])})" if bad else ""
        parts.append(f"{p}% {tn[('COIN', p, 'spread')].get('cells', 0)}/9{why}")
    out.append("- COIN 90-day spread, cells passed: " + "; ".join(parts) + "; that leg fails the loosest cell.")
    m = tn[("BTC", 50, "single")]
    out += ["", f"## 3. BTC 50% barrier, single put, 90 days: {f(m['h_lo'])}-{f(m['h_up'])}%/yr ({m['status'].split(' (')[0]})"]
    for e in btc_e:
        x = el[("BTC", 50, "single", e)]
        r = x["legs"][0]
        n, _ = entry(f"BTC {e:%Y-%m-%d} {r['k']:g} put")
        rw = r["raw"]
        out.append(f"- L{n} `{rw['instrument_name']}` bid_price {rw['bid_price']}, ask_price {rw['ask_price']}, "
                   f"open_interest {rw['open_interest']}; T {x['t_days']:.3f} d, DF {x['df']:.5f}: U = "
                   f"[{rw['bid_price']}, {rw['ask_price']}] x {c['der']['BTC']['index']:,.2f} / {r['k']:,.0f} -> "
                   f"{f(x['h_lo'])}-{f(x['h_up'])}%.")
    out.append(interp_line("BTC"))
    me = tn[("ETH", 50, "single")]
    eth_parts = []
    for e in sorted({k[3] for k in el if k[0] == "ETH"}):
        x = el[("ETH", 50, "single", e)]
        r = x["legs"][0]
        n, _ = entry(f"ETH {e:%Y-%m-%d} {r['k']:g} put")
        eth_parts.append(f"L{n} `{r['occ']}` {r['raw']['bid_price']}/{r['raw']['ask_price']} x "
                         f"{c['der']['ETH']['index']:,.2f}, T {x['t_days']:.3f} d -> {f(x['h_lo'])}-{f(x['h_up'])}%")
    out.append("- ETH 50% single: " + "; ".join(eth_parts) + f"; 90 d {f(me['h_lo'])}-{f(me['h_up'])}%.")
    lines_net = []
    for cn, mm in (("BTC", m), ("ETH", me)):
        nb = c["netting"][("COIN", 50, "single", cn)]
        lines_net.append(f"{cn} [max({f(v['h_lo'])} - {f(mm['h_up'])}, 0), max({f(v['h_up'])} - {f(mm['h_lo'])}, 0)] "
                         f"= [{nb[0]:.2f}, {nb[1]:.2f}]")
    out.append(f"- COIN net, beta 1, printed figures: " + "; ".join(lines_net) + " %/yr; at most these for beta >= 1. "
               f"Strikes: BTC {m['legs_desc'].split('(')[1].split(')')[0]} of spot, COIN "
               f"{v['legs_desc'].split('(')[1].split(')')[0]}; put/K falls with a deeper strike, so like-for-like "
               f"netting leaves less.")
    x = el[("IBKR", 50, "single", sorted({k[3] for k in el if k[0] == "IBKR"})[1])]
    r = x["legs"][0]
    n, ln = entry(f"IBKR {r['expiry']:%Y-%m-%d} {r['k']:g} put")
    out += ["", f"## 4. IBKR: one strike at or below any barrier", f"L{n}: `{ln}`",
            f"- U <= {r['ask']:.2f}/{r['k']:g} = {x['u_up']:.5f} -> at most {f(x['h_up'])}%/yr over {x['t_days']:.3f} d; "
            f"{'; '.join(x['fails'])}; passes {x['cells']} of 9 cells. No Feb strike: no 90-day figure.",
            "", "## Replay",
            f"`python build_vcs_hazard_bounds.py build` ({c['n_checks']} checks). Close: `curl -s -A '{UA}' "
            f"'{NASDAQ_HISTORY.format(t='COIN', d0='2026-12-07', d1=tag)}'`. Bill: `curl -s '{TSY_BILLS_CSV.format(year=tag[:4])}' "
            f"| grep {dt.date.fromisoformat(tag):%m/%d/%Y}`. Archive: `sha256sum {c['archive']}`."]
    text = "\n".join(out) + "\n"
    with open(os.path.join(out_dir, "RAW_PROOF.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(f"RAW_PROOF.md: {len(text):,} chars" + ("" if len(text) <= RAW_PROOF_MAX else f"  OVER {RAW_PROOF_MAX:,}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("close", "build"))
    ap.add_argument("--date", default="2026-12-10")
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)),
                    help="folder holding the archives and receiving the outputs (default: the script's folder)")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    if a.step == "close":
        close_step(day, a.dir)
        return
    archive = os.path.join(a.dir, f"vcs_quotes_{day.isoformat()}.json")
    close_file = os.path.join(a.dir, f"vcs_close_{day.isoformat()}.json")
    for f in (archive, close_file):
        if not os.path.exists(f):
            sys.exit(f"Missing {f}" + (" (run the close step first)" if f == close_file else ""))
    sys.exit(0 if build(day, a.dir, archive, close_file) else 1)


if __name__ == "__main__":
    main()
