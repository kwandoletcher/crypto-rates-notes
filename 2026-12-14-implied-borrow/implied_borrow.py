#!/usr/bin/env python3
"""Implied stock borrow from listed-option parity vs Hyperliquid xyz perp funding, BMNR MSTR COIN HOOD CRCL,
December 14, 2026 4:00 PM ET close. Rules: RULES.md (committed before any result). Memo: README.md.

  python implied_borrow.py          rebuild every number from the archive (no network); exit 1 if any check fails
  python implied_borrow.py fetch    read, keyless, only the sources missing from reads_raw.jsonl; appends them to it
  python implied_borrow.py sums     write SHA256SUMS for the archived inputs
  python implied_borrow.py proof    print one worked strike per name (the RAW_PROOF.md table)
Python 3.9+, standard library only.
"""
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(HERE, "archive")
RAW = os.path.join(HERE, "reads_raw.jsonl")
TICKERS = ("BMNR", "MSTR", "COIN", "HOOD", "CRCL")
DAY = dt.date(2026, 12, 14)
CLOSE = int(dt.datetime(2026, 12, 14, 21, 0, tzinfo=dt.timezone.utc).timestamp())   # 4:00 PM EST
CLOSE_MS = CLOSE * 1000
HOUR_MS = 3_600_000
WINDOW_H = 720
D_MIN, D_MAX = 25, 95
MONEYNESS = 0.10
SPOT_SHOCK = 0.001
NOTIONAL = 1_000_000.0
CARRY_DAYS = 30
FLOOR_RATE = 0.00000625
CAPACITY_CUT = 0.01
MARGIN_2X = 500_000.0
BILL_TENORS = ((28, "4 WEEKS COUPON EQUIVALENT"), (42, "6 WEEKS COUPON EQUIVALENT"), (56, "8 WEEKS COUPON EQUIVALENT"),
               (91, "13 WEEKS COUPON EQUIVALENT"), (119, "17 WEEKS COUPON EQUIVALENT"))
BILL_ROW = "12/11/2026"          # latest Treasury row published before the close
BILL_CHECK_ROW = "12/14/2026"    # published after the close: a check only

UA = "Mozilla/5.0 (rates research script)"
HL = "https://api.hyperliquid.xyz/info"
NASDAQ_HIST = "https://api.nasdaq.com/api/quote/{t}/historical?assetclass=stocks&fromdate=2026-12-10&todate=2026-12-15&limit=10"
TSY = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all"
       "?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv")
YAHOO_DIV = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=10y&interval=1mo&events=div"
SOFR = "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2026-12-01&endDate=2026-12-14"
WAYBACK = "https://web.archive.org/web/{ts}id_/{url}"
WAYBACK_TS = {"BMNR": "20261214231934", "MSTR": "20261214232010", "COIN": "20261214232041", "HOOD": "20261214232113",
              "CRCL": "20261214232143"}
WINDOW_EXPIRIES = {dt.date(2027, 1, 8), dt.date(2027, 1, 15), dt.date(2027, 1, 22), dt.date(2027, 1, 29), dt.date(2027, 2, 19),
                   dt.date(2027, 3, 19)}   # every expiry with 25 <= d <= 95 listed for any of the five names
EDGAR_DIV = "edgar_000149315226054131_ex99-1.htm"
EDGAR_DIV_TEXT = "holders of record of the Common Stock as of the close of business on December 8, 2026"


# ---------------------------------------------------------------- archive I/O
def arch(name):
    return os.path.join(ARCH, name)


def load_json(name):
    with open(arch(name), "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def load_raw():
    out = {}
    if os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    out[r["key"]] = r
    return out


def curl(url):
    """Nasdaq's API answers curl but refuses Python's urllib (403) with the same user agent."""
    r = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-D", "-", url], capture_output=True, timeout=90)
    head, _, body = r.stdout.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    status = int(lines[0].split(" ")[1]) if lines[0].startswith("HTTP/") else None
    date = next((ln.split(":", 1)[1].strip() for ln in lines if ln.lower().startswith("date:")), None)
    if status != 200:
        raise SystemExit(f"{url}: HTTP {status}")
    return status, date, body


def http(url, body=None):
    if "api.nasdaq.com" in url:
        return curl(url)
    data = None if body is None else json.dumps(body).encode()
    hdr = {"User-Agent": UA}
    if body is not None:
        hdr["Content-Type"] = "application/json"
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr), timeout=90) as r:
                return r.status, r.headers.get("Date"), r.read()
        except Exception as e:
            err = e
            time.sleep(2 + 4 * attempt)
    raise SystemExit(f"{url}: {err}")


def record(raw, key, url, body, label):
    if key in raw:
        return raw[key]
    status, date, payload = http(url, body)
    if payload[:2] == b"\x1f\x8b":
        payload = gzip.decompress(payload)
    rec = {"key": key, "label": label, "url": url, "body": body, "http_status": status, "server_date": date,
           "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": payload.decode("utf-8")}
    with open(RAW, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    raw[key] = rec
    time.sleep(0.5)
    return rec


def fetch():
    raw = load_raw()
    record(raw, "treasury_bills_2026", TSY, None, "Treasury Daily Treasury Bill Rates, 2026")
    record(raw, "sofr", SOFR, None, "NY Fed SOFR, Dec 1-14 2026")
    for t in TICKERS:
        record(raw, f"nasdaq_hist_{t}", NASDAQ_HIST.format(t=t), None, f"Nasdaq daily history {t}")
        record(raw, f"yahoo_div_{t}", YAHOO_DIV.format(t=t), None, f"Yahoo dividend events {t}, 10 years")
        src = load_json(f"chain_{t}.meta.json")["url"]
        record(raw, f"wayback_chain_{t}", WAYBACK.format(ts=WAYBACK_TS[t], url=src), None, f"Wayback copy of the {t} chain")
        body = {"type": "candleSnapshot", "req": {"coin": f"xyz:{t}", "interval": "1h",
                                                   "startTime": CLOSE_MS - HOUR_MS, "endTime": CLOSE_MS - 1}}
        record(raw, f"candle_{t}", HL, body, f"xyz:{t} 1h candle ending at the close")
        start, page = CLOSE_MS - WINDOW_H * HOUR_MS + 1, 0
        while True:
            body = {"type": "fundingHistory", "coin": f"xyz:{t}", "startTime": start, "endTime": CLOSE_MS + 59 * 60_000}
            rows = json.loads(record(raw, f"funding_{t}_{page}", HL, body, f"xyz:{t} fundingHistory page {page}")["response"])
            if len(rows) < 500:
                break
            start, page = rows[-1]["time"] + 1, page + 1
    print("fetch complete")


def sums():
    names = sorted(os.listdir(ARCH))
    lines = [f"{hashlib.sha256(open(arch(n), 'rb').read()).hexdigest()}  archive/{n}" for n in names]
    lines.append(f"{hashlib.sha256(open(RAW, 'rb').read()).hexdigest()}  reads_raw.jsonl")
    with open(os.path.join(HERE, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"SHA256SUMS: {len(lines)} files")


# ---------------------------------------------------------------- parsing
def num(s):
    if s is None:
        return None
    s = str(s).replace("$", "").replace(",", "").strip()
    return None if s in ("", "--", "N/A") else float(s)


def chain_rows(body):
    data = json.loads(body)["data"]
    rows, group = [], None
    for i, r in enumerate(data["table"]["rows"]):
        if r["expirygroup"]:
            group = dt.datetime.strptime(r["expirygroup"], "%B %d, %Y").date()
            continue
        rows.append({"row": i, "expiry": group, "d": (group - DAY).days, "k": num(r["strike"]),
                     "c_bid": num(r["c_Bid"]), "c_ask": num(r["c_Ask"]), "p_bid": num(r["p_Bid"]), "p_ask": num(r["p_Ask"])})
    return data, rows


def two_sided(bid, ask):
    return bid is not None and ask is not None and bid > 0 and ask > bid


def treasury_rows(text):
    lines = text.split("\n") if isinstance(text, str) else text
    rdr = csv.DictReader([ln for ln in lines if ln.strip()])
    return {row["Date"]: row for row in rdr}


def bill_curve(row):
    return [(d, float(row[col]) / 100) for d, col in BILL_TENORS if row.get(col) not in (None, "", "N/A")]


def bill_at(curve, d):
    if d <= curve[0][0]:
        return curve[0][1], "flat 4-week" if d < curve[0][0] else "4-week"
    for (d0, y0), (d1, y1) in zip(curve, curve[1:]):
        if d0 <= d <= d1:
            return y0 + (y1 - y0) * (d - d0) / (d1 - d0), f"{d0}-{d1}d interp"
    return curve[-1][1], "flat 17-week"


def cont(y, d):
    return math.log(1 + y * d / 365) / (d / 365)


# ---------------------------------------------------------------- the study
def strike_band(s, k, c_bid, c_ask, p_bid, p_ask, rc, t):
    x_lo, x_hi = c_bid - p_ask, c_ask - p_bid
    f_low = math.log((k + x_lo * math.exp(rc * t)) / s) / t
    f_high = math.log((k + x_hi * math.exp(rc * t)) / s) / t
    return {"x_lo": x_lo, "x_hi": x_hi, "f_low": f_low, "f_high": f_high, "b_low": rc - f_high, "b_high": rc - f_low,
            "floor": -math.log((k + x_hi) / s) / t}


def pick_strikes(elig, s):
    if not elig:
        return []
    by = sorted(elig, key=lambda r: (abs(r["k"] - s), r["k"]))
    atm = by[0]
    below = [r for r in elig if r["k"] < atm["k"]]
    above = [r for r in elig if r["k"] > atm["k"]]
    out = ([max(below, key=lambda r: r["k"])] if below else []) + [atm] + ([min(above, key=lambda r: r["k"])] if above else [])
    return out


def expiry_bands(rows, s, curve):
    out = []
    for exp in sorted({r["expiry"] for r in rows}):
        er = [r for r in rows if r["expiry"] == exp]
        d = er[0]["d"]
        if not (D_MIN <= d <= D_MAX):
            continue
        elig = [r for r in er if two_sided(r["c_bid"], r["c_ask"]) and two_sided(r["p_bid"], r["p_ask"])
                and abs(r["k"] / s - 1) <= MONEYNESS]
        used = pick_strikes(elig, s)
        y, how = bill_at(curve, d)
        rc, t = cont(y, d), d / 365
        strikes = [dict(r, **strike_band(s, r["k"], r["c_bid"], r["c_ask"], r["p_bid"], r["p_ask"], rc, t)) for r in used]
        e = {"expiry": exp, "d": d, "bill": y, "bill_how": how, "rc": rc, "n_eligible": len(elig), "strikes": strikes}
        if len(strikes) >= 2:
            e["b_low"] = statistics.median(x["b_low"] for x in strikes)
            e["b_high"] = statistics.median(x["b_high"] for x in strikes)
            e["floor"] = statistics.median(x["floor"] for x in strikes)
            e["overlap_gap"] = max(x["b_low"] for x in strikes) - min(x["b_high"] for x in strikes)
            e["flag_call_ee"] = e["b_high"] > rc
        out.append(e)
    return out


def band_30(bands):
    ok = {e["d"]: e for e in bands if "b_low" in e}
    if 25 in ok and 32 in ok:
        w = (CARRY_DAYS - 25) / (32 - 25)
        a, b = ok[25], ok[32]
        lo = a["b_low"] + (b["b_low"] - a["b_low"]) * w
        hi = a["b_high"] + (b["b_high"] - a["b_high"]) * w
        rc = a["rc"] + (b["rc"] - a["rc"]) * w
        return {"b_low": lo, "b_high": hi, "rc": rc, "how": "Jan 8 and Jan 15 bands, interpolated to 30 days"}
    if not ok:
        return None
    d = min(ok, key=lambda x: (abs(x - CARRY_DAYS), x))
    e = ok[d]
    return {"b_low": e["b_low"], "b_high": e["b_high"], "rc": e["rc"], "how": f"nearest eligible expiry, {e['expiry']} (d = {d})"}


def stock_carry(sofr, b):
    return NOTIONAL * (sofr * CARRY_DAYS / 360 - (math.exp(b * CARRY_DAYS / 365) - 1))


def build():
    raw = load_raw()
    checks, out = [], {"close_utc": "2026-12-14T21:00:00Z", "names": {}}

    def check(text, ok):
        checks.append((text, bool(ok)))

    # sums
    sums_path = os.path.join(HERE, "SHA256SUMS")
    if os.path.exists(sums_path):
        bad = []
        for line in open(sums_path, encoding="ascii"):
            h, name = line.rstrip("\n").split("  ", 1)
            if hashlib.sha256(open(os.path.join(HERE, name), "rb").read()).hexdigest() != h:
                bad.append(name)
        check(f"SHA256SUMS: every archived input matches ({'mismatch: ' + ', '.join(bad) if bad else 'all match'})", not bad)
    else:
        check("SHA256SUMS present", False)

    # rates
    tsy = treasury_rows(raw["treasury_bills_2026"]["response"])
    curve = bill_curve(tsy[BILL_ROW])
    check_curve = bill_curve(tsy[BILL_CHECK_ROW]) if BILL_CHECK_ROW in tsy else None
    out["bills"] = {"row": BILL_ROW, "curve": curve, "check_row": BILL_CHECK_ROW if check_curve else None,
                    "check_curve": check_curve}
    sofr_rows = json.loads(raw["sofr"]["response"])["refRates"]
    prior = sorted((r for r in sofr_rows if r["effectiveDate"] < DAY.isoformat()), key=lambda r: r["effectiveDate"])
    sofr = prior[-1]["percentRate"] / 100
    out["sofr"] = {"effective": prior[-1]["effectiveDate"], "rate": sofr}

    # dividend source
    div_text = open(arch(EDGAR_DIV), "rb").read().decode("utf-8", "replace")
    check("BMNR 8-K 0001493152-26-054131 EX-99.1 states record date December 8, 2026 for the $0.01 common dividend",
          EDGAR_DIV_TEXT in " ".join(div_text.split()))
    for t in TICKERS:
        rec = raw[f"yahoo_div_{t}"]
        res = json.loads(rec["response"])["chart"]["result"][0]
        divs = sorted((int(v["date"]), v["amount"]) for v in res.get("events", {}).get("dividends", {}).values())
        listed = "; ".join(f"ex {dt.datetime.fromtimestamp(d, dt.timezone.utc).date()} ${a}" for d, a in divs) or "none"
        after = [d for d, _ in divs if d >= CLOSE]
        check(f"{t}: Yahoo dividend events, 10 years (pulled {rec['pulled_utc']}), list {listed}; none on or after the close",
              not after)
        if t == "BMNR":
            check("BMNR: Yahoo's latest ex-date 2026-12-08 ($0.01) matches the 8-K record date December 8, 2026",
                  divs and dt.datetime.fromtimestamp(divs[-1][0], dt.timezone.utc).date() == dt.date(2026, 12, 8)
                  and divs[-1][1] == 0.01)

    meta = load_json("xyz_meta_ctxs.json")
    uni = [u["name"] for u in meta[0]["universe"]]
    ctxs = dict(zip(uni, meta[1]))

    for t in TICKERS:
        n = {}
        body = open(arch(f"chain_{t}.json"), "rb").read().decode("utf-8")
        data, rows = chain_rows(body)
        # quote stability and independent copy
        _, rerows = chain_rows(open(arch(f"repull_chain_{t}.json"), "rb").read().decode("utf-8"))
        check(f"{t}: chain re-pulled at 01:07 UTC has rows identical to the 23:18 UTC pull", rerows == rows)
        _, wbrows = chain_rows(raw[f"wayback_chain_{t}"]["response"])
        check(f"{t}: Wayback copy {WAYBACK_TS[t]} has rows identical to the archived chain", wbrows == rows)

        # spot
        hist = json.loads(raw[f"nasdaq_hist_{t}"]["response"])["data"]
        hrows = (hist.get("tradesTable") or {}).get("rows") or []
        official = next((num(r["close"]) for r in hrows if r["date"] == "12/14/2026"), None)
        ymeta = load_json(f"yahoo_{t}.json")["chart"]["result"][0]["meta"]
        y_ok = 0 <= ymeta["regularMarketTime"] - CLOSE <= 5
        chart = load_json(f"chart_{t}.json")["data"]["chart"]
        pts = {p["z"]["dateTime"]: float(p["z"]["value"]) for p in chart}
        n["nasdaq_chart"] = {k: pts.get(k) for k in ("3:58 PM ET", "3:59 PM ET", "4:00 PM ET", "4:01 PM ET")}
        lt = num(data["lastTrade"].split("$")[1].split(" ")[0])
        check(f"{t}: Nasdaq lastTrade {lt} equals the 3:59 PM ET point of the archived Nasdaq chart "
              f"({n['nasdaq_chart']['3:59 PM ET']}), so it is the last pre-close print, not an after-hours trade",
              n["nasdaq_chart"]["3:59 PM ET"] is not None and abs(n["nasdaq_chart"]["3:59 PM ET"] - lt) < 1e-9)
        n["spot_nasdaq_official"] = official
        n["spot_yahoo_1600"] = ymeta["regularMarketPrice"] if y_ok else None
        n["nasdaq_lasttrade_field"] = data["lastTrade"]
        if official is not None:
            s, n["spot_level"] = official, "1: Nasdaq official close"
        elif y_ok:
            s, n["spot_level"] = ymeta["regularMarketPrice"], "2: Yahoo regular-session print stamped 16:00:0x ET (self-attested archive)"
        else:
            raise SystemExit(f"{t}: no spot under the rules")
        n["spot"] = s

        bands = expiry_bands(rows, s, curve)
        listed = {e["expiry"] for e in bands}
        n["missing_expiries"] = sorted(x.isoformat() for x in WINDOW_EXPIRIES - listed)
        for e in bands:
            check(f"{t} {e['expiry']}: days to expiry {e['d']} = calendar days from Dec 14", e["d"] == (e["expiry"] - DAY).days)
            for x in e["strikes"]:
                check(f"{t} {e['expiry']} K={x['k']:g}: b_high >= 0 (American upper parity bound)", x["b_high"] >= 0)
            if "b_low" in e:
                check(f"{t} {e['expiry']}: strike bands overlap (gap {e['overlap_gap'] * 1e4:+.1f} bp)", e["overlap_gap"] <= 0)
        n["bands"] = bands
        n["band30"] = band_30(bands)
        for shock in (-SPOT_SHOCK, SPOT_SHOCK):
            shocked = expiry_bands(rows, s * (1 + shock), curve)
            n[f"band30_spot{shock:+.3%}"] = band_30(shocked)
            n[f"strikes_spot{shock:+.3%}"] = {e["d"]: [x["k"] for x in e["strikes"]] for e in shocked if e["d"] in (25, 32)}

        # funding
        frs, page = [], 0
        while f"funding_{t}_{page}" in raw:
            frs += json.loads(raw[f"funding_{t}_{page}"]["response"])
            page += 1
        hours = {}
        dup = 0
        for r in frs:
            h = r["time"] // HOUR_MS * HOUR_MS
            if CLOSE_MS - (WINDOW_H - 1) * HOUR_MS <= h <= CLOSE_MS:
                dup += h in hours
                hours[h] = float(r["fundingRate"])
        rates = [hours[h] for h in sorted(hours)]
        check(f"{t}: {len(rates)} funding hours of {WINDOW_H}, one row per hour (duplicates {dup})",
              len(rates) == WINDOW_H and dup == 0)
        mode = statistics.mode(rates) if rates else None
        n["funding_extra"] = {"negative_hours": sum(x < 0 for x in rates), "sum_rates": sum(rates)}
        n["funding"] = {"hours": len(rates), "first_hour": rates and min(hours), "mean_hourly": statistics.fmean(rates),
                        "annualized": statistics.fmean(rates) * 24 * 365,
                        "floor_hours": sum(abs(x - FLOOR_RATE) <= 1e-12 for x in rates), "modal_rate": mode,
                        "modal_hours": sum(abs(x - mode) <= 1e-12 for x in rates), "min": min(rates), "max": max(rates),
                        "realized_carry": sum(rates) * NOTIONAL}
        ctx = ctxs[f"xyz:{t}"]
        oi_ntl = float(ctx["openInterest"]) * float(ctx["markPx"])
        n["perp_read_2324"] = {"funding": float(ctx["funding"]), "forward_carry": float(ctx["funding"]) * WINDOW_H * NOTIONAL,
                               "open_interest": float(ctx["openInterest"]), "mark": float(ctx["markPx"]),
                               "oi_notional": oi_ntl, "capacity_share": NOTIONAL / oi_ntl,
                               "thin": NOTIONAL / oi_ntl > CAPACITY_CUT}
        candles = json.loads(raw[f"candle_{t}"]["response"])
        c = next((x for x in candles if x["t"] == CLOSE_MS - HOUR_MS), None)
        check(f"{t}: xyz hourly candle opening 20:00 UTC found", c is not None)
        n["perp_last_trade_close"] = float(c["c"]) if c else None
        n["perp_gap_to_spot"] = float(c["c"]) / s - 1 if c else None

        # carry
        b30 = n["band30"]
        if b30:
            n["carry"] = {"stock_at_b_low": stock_carry(sofr, b30["b_low"]), "stock_at_b_high": stock_carry(sofr, b30["b_high"]),
                          "flag_call_ee": b30["b_high"] > b30["rc"],
                          "perp_realized": n["funding"]["realized_carry"], "perp_forward": n["perp_read_2324"]["forward_carry"],
                          "perp_margin_forgone_sofr": MARGIN_2X * sofr * CARRY_DAYS / 360}
        out["names"][t] = n
    return out, checks


# ---------------------------------------------------------------- output
def pctf(x, nd=2):
    return "n/a" if x is None else f"{x * 100:.{nd}f}%"


def render(out):
    """The three output files as bytes, so a second build can be compared byte for byte."""
    import io
    files = {}
    for name, rows in output_rows(out):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        files[name] = buf.getvalue().encode("utf-8")
    files["results_2026-12-14.json"] = (json.dumps(out, indent=1, sort_keys=True, default=str) + "\n").encode("utf-8")
    return files


def write_outputs(out, checks):
    for name, data in render(out).items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(data)


def verify_outputs(out, checks):
    """RULES.md checks 7 and 8: every CSV value recomputes, and a second build is byte-identical."""
    def check(text, ok):
        checks.append((text, bool(ok)))

    def rd(name):
        with open(os.path.join(HERE, name), encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))

    srows, crows = rd("borrow_strikes_2026-12-14.csv"), rd("borrow_carry_2026-12-14.csv")
    sofr = out["sofr"]["rate"]
    for t in TICKERS:
        rows = [r for r in srows if r["ticker"] == t]
        chain = load_json(f"chain_{t}.json")["data"]["table"]["rows"]
        bad_q, bad_m = [], []
        for r in rows:
            q = chain[int(r["chain_row"])]
            if [float(q[f]) for f in ("strike", "c_Bid", "c_Ask", "p_Bid", "p_Ask")] != \
                    [float(r[f]) for f in ("strike", "c_bid", "c_ask", "p_bid", "p_ask")]:
                bad_q.append(r["chain_row"])
            d, s, k = int(r["d"]), float(r["spot"]), float(r["strike"])
            tt, rc = d / 365, cont(float(r["bill_ce"]), d)
            f_lo = math.log((k + (float(r["c_bid"]) - float(r["p_ask"])) * math.exp(rc * tt)) / s) / tt
            f_hi = math.log((k + (float(r["c_ask"]) - float(r["p_bid"])) * math.exp(rc * tt)) / s) / tt
            got = [float(r[f]) for f in ("r_c", "f_low", "f_high", "b_low", "b_high")]
            if max(abs(a - b) for a, b in zip(got, [rc, f_lo, f_hi, rc - f_hi, rc - f_lo])) > 2e-6:
                bad_m.append(f"{r['expiry']} K={r['strike']}")
        check(f"{t}: each of the {len(rows)} strike rows in borrow_strikes CSV quotes archive/chain_{t}.json at its chain_row "
              f"({'mismatch rows ' + ', '.join(bad_q) if bad_q else 'all match'})", rows and not bad_q)
        check(f"{t}: r_c, f_low, f_high, b_low, b_high of each strike row recompute from the row's quotes, spot and bill "
              f"to 2e-6 ({'off: ' + ', '.join(bad_m) if bad_m else 'all within'})", rows and not bad_m)
        c = next(r for r in crows if r["ticker"] == t)
        med = {}
        for d in (25, 32):
            sub = [r for r in rows if int(r["d"]) == d]
            med[d] = (statistics.median(float(r["b_low"]) for r in sub), statistics.median(float(r["b_high"]) for r in sub))
        w = (CARRY_DAYS - 25) / (32 - 25)
        lo, hi = (med[25][i] + (med[32][i] - med[25][i]) * w for i in (0, 1))
        carry = [NOTIONAL * (sofr * CARRY_DAYS / 360 - (math.exp(float(c[f]) * CARRY_DAYS / 365) - 1))
                 for f in ("borrow30_low", "borrow30_high")]
        oi = float(c["oi_notional_2324utc"])
        diffs = [abs(lo - float(c["borrow30_low"])) < 2e-6, abs(hi - float(c["borrow30_high"])) < 2e-6,
                 abs(carry[0] - float(c["stock_carry_30d_at_low"])) < 0.05,
                 abs(carry[1] - float(c["stock_carry_30d_at_high"])) < 0.05,
                 abs(float(c["funding_mean_hourly"]) * int(c["funding_hours"]) * NOTIONAL - float(c["perp_carry_30d_realized"])) < 0.01,
                 abs(NOTIONAL / oi - float(c["capacity_share"])) < 1e-6,
                 (c["capacity_thin"] == "True") == (NOTIONAL / oi > CAPACITY_CUT)]
        check(f"{t}: borrow_carry CSV recomputes from the strikes CSV and its own columns (30-day band = strike medians "
              f"interpolated 5/7, to 2e-6; stock carry at both edges, to $0.05 since the CSV rounds borrow to 6 decimals; realized funding = mean x hours x $1M, capacity share and thin flag; "
              f"{sum(diffs)} of {len(diffs)} agree)", all(diffs))
    again = render(build()[0])
    same = [n for n, data in again.items() if open(os.path.join(HERE, n), "rb").read() == data]
    check(f"a second build from the archive gives byte-identical outputs ({len(same)} of {len(again)} files: {', '.join(sorted(same))})",
          len(same) == len(again))


def output_rows(out):
    srows, crows = [], []
    for t, n in out["names"].items():
        for e in n["bands"]:
            for x in e["strikes"]:
                srows.append({"ticker": t, "expiry": e["expiry"].isoformat(), "d": e["d"], "chain_row": x["row"], "strike": x["k"],
                              "c_bid": x["c_bid"], "c_ask": x["c_ask"], "p_bid": x["p_bid"], "p_ask": x["p_ask"],
                              "spot": n["spot"], "bill_ce": round(e["bill"], 6), "r_c": round(e["rc"], 6),
                              "f_low": round(x["f_low"], 6), "f_high": round(x["f_high"], 6),
                              "b_low": round(x["b_low"], 6), "b_high": round(x["b_high"], 6), "floor": round(x["floor"], 6)})
        b = n["band30"] or {}
        c = n.get("carry", {})
        f, p = n["funding"], n["perp_read_2324"]
        crows.append({"ticker": t, "spot": n["spot"], "spot_level": n["spot_level"][0],
                      "borrow30_low": round(b.get("b_low", float("nan")), 6), "borrow30_high": round(b.get("b_high", float("nan")), 6),
                      "borrow30_how": b.get("how"), "flag_call_early_exercise": c.get("flag_call_ee"),
                      "stock_carry_30d_at_low": round(c.get("stock_at_b_low", float("nan")), 2),
                      "stock_carry_30d_at_high": round(c.get("stock_at_b_high", float("nan")), 2),
                      "funding_hours": f["hours"], "funding_mean_hourly": f["mean_hourly"], "funding_annualized": round(f["annualized"], 6),
                      "floor_hours": f["floor_hours"], "perp_carry_30d_realized": round(f["realized_carry"], 2),
                      "perp_carry_30d_forward": round(p["forward_carry"], 2),
                      "perp_margin_forgone_sofr": round(c.get("perp_margin_forgone_sofr", float("nan")), 2),
                      "oi_notional_2324utc": round(p["oi_notional"], 2), "capacity_share": round(p["capacity_share"], 6),
                      "capacity_thin": p["thin"], "perp_gap_to_spot": round(n["perp_gap_to_spot"], 6)})
    return (("borrow_strikes_2026-12-14.csv", srows), ("borrow_carry_2026-12-14.csv", crows))


def report(out, checks):
    print(f"Close: {out['close_utc']}  SOFR {out['sofr']['rate'] * 100:.2f}% (effective {out['sofr']['effective']})  "
          f"bills from the {out['bills']['row']} row")
    for t, n in out["names"].items():
        b = n["band30"]
        nc = n["nasdaq_chart"]
        print(f"\n{t}  spot {n['spot']} (level {n['spot_level']})  Nasdaq official close: {n['spot_nasdaq_official']}  "
              f"Yahoo 16:00:0x print: {n['spot_yahoo_1600']}")
        print(f"  Nasdaq lastTrade field: {n['nasdaq_lasttrade_field']}; Nasdaq chart 3:58 {nc['3:58 PM ET']}, 3:59 "
              f"{nc['3:59 PM ET']}, 4:00 {nc['4:00 PM ET']}, 4:01 {nc['4:01 PM ET']} (ET)")
        if n["missing_expiries"]:
            print(f"  expiries in the 25-95 day window not listed for {t}: {', '.join(n['missing_expiries'])} (not interpolated)")
        for e in n["bands"]:
            if "b_low" in e:
                print(f"  {e['expiry']} d={e['d']:>2} bill {e['bill'] * 100:.3f}% ({e['bill_how']}) borrow band "
                      f"{pctf(e['b_low'])} to {pctf(e['b_high'])}  floor {pctf(e['floor'])}  strikes "
                      f"{[x['k'] for x in e['strikes']]}{'  FLAG call early exercise possible' if e['flag_call_ee'] else ''}")
            else:
                print(f"  {e['expiry']} d={e['d']:>2} not enough quotes ({e['n_eligible']} eligible strikes)")
        if b:
            print(f"  30-day band {pctf(b['b_low'])} to {pctf(b['b_high'])}, r_c {pctf(b['rc'], 3)}"
                  f"{' FLAG call early exercise possible: b_high is not an upper bound' if b['b_high'] > b['rc'] else ': b_high is an upper bound'}"
                  f" ({b['how']}); spot -0.1%: "
                  f"{pctf(n['band30_spot-0.100%']['b_low'])} to {pctf(n['band30_spot-0.100%']['b_high'])}; spot +0.1%: "
                  f"{pctf(n['band30_spot+0.100%']['b_low'])} to {pctf(n['band30_spot+0.100%']['b_high'])}")
            for sh in ("-0.100%", "+0.100%"):
                ks = n[f"strikes_spot{sh}"]
                print(f"    strikes used at spot {sh[0]}0.1% ({n['spot'] * (1 + float(sh[:-1]) / 100):.4f}): "
                      f"Jan 8 {', '.join(f'{k:g}' for k in ks.get(25, []))}; Jan 15 {', '.join(f'{k:g}' for k in ks.get(32, []))}")
        bd = {e["d"]: e for e in n["bands"] if "b_low" in e}
        if 25 in bd and 32 in bd:
            print(f"  30-day upper edge = Jan 8 median {pctf(bd[25]['b_high'])} (strikes "
                  f"{', '.join(pctf(x['b_high']) for x in bd[25]['strikes'])}) + (Jan 15 median {pctf(bd[32]['b_high'])} (strikes "
                  f"{', '.join(pctf(x['b_high']) for x in bd[32]['strikes'])}) - Jan 8) x 5/7 = {pctf(b['b_high'])}")
        f, p, c = n["funding"], n["perp_read_2324"], n.get("carry", {})
        fx = n["funding_extra"]
        print(f"  funding {f['hours']} h, mean {f['mean_hourly']:.10f}/h = {pctf(f['annualized'])}/yr, hours at 0.00000625 "
              f"{f['floor_hours']}, modal {f['modal_rate']} ({f['modal_hours']} h), negative hours {fx['negative_hours']}, "
              f"sum of rates {fx['sum_rates']:.8f}")
        print(f"  1% of OI notional at 23:24 UTC: ${p['oi_notional'] * CAPACITY_CUT:,.0f}")
        print(f"  $1M short, 30 days: stock {c.get('stock_at_b_high', float('nan')):,.0f} to {c.get('stock_at_b_low', float('nan')):,.0f}; "
              f"perp realized {f['realized_carry']:,.0f}, forward {p['forward_carry']:,.0f}; margin forgone "
              f"{c.get('perp_margin_forgone_sofr', float('nan')):,.0f}")
        print(f"  OI notional at 23:24 UTC ${p['oi_notional']:,.0f}; $1M = {p['capacity_share'] * 100:.2f}%"
              f"{' THIN' if p['thin'] else ''}; perp last trade at close {n['perp_last_trade_close']} "
              f"({pctf(n['perp_gap_to_spot'], 3)} vs spot)")
    print("\nChecks:")
    for text, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {text}")
    fails = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - fails} PASS, {fails} FAIL")
    return fails


def proof():
    """Print one worked strike per name (the January 15 strike nearest spot) and the 30-day upper edge."""
    out, _ = build()
    for t, n in out["names"].items():
        e = next(x for x in n["bands"] if x["d"] == 32)
        k = min(e["strikes"], key=lambda x: (abs(x["k"] - n["spot"]), x["k"]))
        print(f"{t}: chain_{t}.json data.table.rows[{k['row']}] Jan 15 2027 K={k['k']:g} c_bid={k['c_bid']} c_ask={k['c_ask']} "
              f"p_bid={k['p_bid']} p_ask={k['p_ask']} | S={n['spot']} bill={e['bill'] * 100:.4f}% r_c={e['rc']:.6f} T=32/365 | "
              f"F_low=K+(c_bid-p_ask)e^(r_c T)={k['k'] + (k['c_bid'] - k['p_ask']) * math.exp(e['rc'] * 32 / 365):.6f} "
              f"f_low=ln(F_low/S)/T={k['f_low']:.6f} b_high=r_c-f_low={k['b_high'] * 100:.4f}% | expiry band "
              f"{e['b_low'] * 100:.2f}% to {e['b_high'] * 100:.2f}% | 30-day upper edge {n['band30']['b_high'] * 100:.2f}%")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "fetch":
        fetch()
    elif mode == "sums":
        sums()
    elif mode == "proof":
        proof()
    else:
        result, chk = build()
        write_outputs(result, chk)
        verify_outputs(result, chk)
        sys.exit(1 if report(result, chk) else 0)
