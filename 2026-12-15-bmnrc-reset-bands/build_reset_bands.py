#!/usr/bin/env python3
"""BMNRC two-sided margin reset bands vs the one-sided gate, 2026-09-04 to the 2026-12-14 close. Rules: RULES.md (commit 9a0c491).

  python build_reset_bands.py fetch    re-pull every input keyless into inputs_*.json
  python build_reset_bands.py          rebuild every number from the archived inputs; exit 1 if any check fails
Extends ../2026-12-11-bmnrc-replay (rules f44f53b, script dd12fbe); that folder's CSVs and inputs are read for checks 2 and 4.
Python 3.9+, standard library only.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, "..", "2026-12-11-bmnrc-replay")
RULES_SHA256 = {"RULES.md": "e4babd059a2ca370866b310a609a74b7d2367deaf90f90fd279cc30310690da8",       # commit 9a0c491
                "replay_rules.json": "40f34a3d47c8553a0c3993886b7f33dce357fef71260080a497512867bd627c2"}  # commit f44f53b
LAST_CLOSE = dt.date(2026, 12, 14)          # RULES.md overrides replay_rules.json's 2026-12-11
PUB_LAST_CLOSE = dt.date(2026, 12, 11)
L = 2.0
BANDS = (0.10, 0.20, 0.40)
COSTS = (0.0, 0.0010, 0.0025)
HURDLE = 0.01
DECIDE_COST, ROBUST_COST = 0.0010, 0.0025
UA = "Mozilla/5.0 (rates research script)"
NASDAQ_HIST = ("https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks"
               "&fromdate=2026-09-01&todate=2026-12-15&limit=200")
NASDAQ_DIV = "https://api.nasdaq.com/api/quote/BMNR/dividends?assetclass=stocks"
HL_INFO = "https://api.hyperliquid.xyz/info"
TREASURY = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            "daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates")
COIN = "xyz:BMNR"
T_START = int(dt.datetime(2026, 9, 4, tzinfo=dt.timezone.utc).timestamp() * 1000)
T_END = int(dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc).timestamp() * 1000)
PUB_END = int(dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc).timestamp() * 1000)
H = 3_600_000


# ---------------------------------------------------------------- fetch (same record format as the published replay)
def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def record(label, url, body_bytes, status, server_date, request_body=None):
    return {"label": label, "url": url, "request_body": request_body, "fetched_utc": now_utc(),
            "http_status": status, "server_date": server_date,
            "sha256": hashlib.sha256(body_bytes).hexdigest(), "bytes": len(body_bytes),
            "body": body_bytes.decode("utf-8", "replace")}


def get_curl(label, url):
    r = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-D", "-", url], capture_output=True, timeout=90)
    head, _, body = r.stdout.partition(b"\r\n\r\n")
    head = head.decode("latin-1")
    status = int(head.split(" ")[1]) if head.startswith("HTTP/") else None
    date = next((ln.split(":", 1)[1].strip() for ln in head.split("\r\n") if ln.lower().startswith("date:")), None)
    return record(label, url, body, status, date)


def get_url(label, url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as resp:
        return record(label, url, resp.read(), resp.status, resp.headers.get("Date"))


def post_hl(label, body):
    data = json.dumps(body, separators=(",", ":")).encode()
    req = urllib.request.Request(HL_INFO, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return record(label, HL_INFO, resp.read(), resp.status, resp.headers.get("Date"), request_body=body)


def write_json(name, obj):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def fetch():
    write_json("inputs_nasdaq.json", {"fetched": [get_curl("nasdaq BMNR history", NASDAQ_HIST),
                                                  get_curl("nasdaq BMNR dividends", NASDAQ_DIV)]})
    write_json("inputs_hl_candles.json", {"fetched": [post_hl("xyz:BMNR 1h candles", {
        "type": "candleSnapshot", "req": {"coin": COIN, "interval": "1h", "startTime": T_START, "endTime": T_END}})]})
    pages, start = [], T_START
    while True:
        rec = post_hl(f"xyz:BMNR funding page {len(pages) + 1}",
                      {"type": "fundingHistory", "coin": COIN, "startTime": start, "endTime": T_END})
        pages.append(rec)
        rows = json.loads(rec["body"])
        if len(rows) < 500:
            break
        start = rows[-1]["time"] + 1
    write_json("inputs_hl_funding.json", {"fetched": pages})
    write_json("inputs_treasury_bills.json", {"fetched": [get_url("treasury daily bill rates 2026", TREASURY)]})
    print("fetched")


# ---------------------------------------------------------------- load
def load(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as fh:
        return json.load(fh)["fetched"]


def raw_rows(folder):
    nas = json.loads(load(folder, "inputs_nasdaq.json")[0]["body"])["data"]["tradesTable"]["rows"]
    candles = {int(c["t"]): c for c in json.loads(load(folder, "inputs_hl_candles.json")[0]["body"])}
    funding = {}
    for page in load(folder, "inputs_hl_funding.json"):
        for r in json.loads(page["body"]):
            funding[int(r["time"])] = r
    bills = {row["Date"]: row for row in csv.DictReader(io.StringIO(load(folder, "inputs_treasury_bills.json")[0]["body"]))}
    return {r["date"]: r for r in nas}, candles, funding, bills


def sha_lf(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def money(s):
    return float(s.replace("$", "").replace(",", ""))


def close_utc_ms(day, rules):
    early = rules["close_time_et"]["early_closes"]
    hour_et = int((early[day.isoformat()] if day.isoformat() in early else rules["close_time_et"]["default"]).split(":")[0])
    offset = 4 if day < dt.date(2026, 11, 1) else 5  # EDT until 2026-11-01, then EST
    return int(dt.datetime(day.year, day.month, day.day, hour_et + offset, tzinfo=dt.timezone.utc).timestamp() * 1000)


def utc(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


class Inputs:
    def __init__(self, rules):
        self.rules = rules
        nas = load(HERE, "inputs_nasdaq.json")
        hist = json.loads(nas[0]["body"])["data"]["tradesTable"]["rows"]
        self.nasdaq = {dt.datetime.strptime(r["date"], "%m/%d/%Y").date(): money(r["close"]) for r in hist}
        self.nasdaq_meta = nas[0]
        div = json.loads(nas[1]["body"])["data"]
        self.dividend_rows = ((div or {}).get("dividends") or {}).get("rows") or []
        cand = load(HERE, "inputs_hl_candles.json")[0]
        self.candles = {int(c["t"]): c for c in json.loads(cand["body"])}
        self.candle_meta = cand
        self.funding, self.funding_dupes, self.funding_rows = {}, [], []
        self.funding_meta = load(HERE, "inputs_hl_funding.json")
        for page in self.funding_meta:
            for r in json.loads(page["body"]):
                hour = (int(r["time"]) // H) * H
                if hour in self.funding:
                    self.funding_dupes.append(hour)
                self.funding[hour] = float(r["fundingRate"])
                self.funding_rows.append(r)
        tre = load(HERE, "inputs_treasury_bills.json")[0]
        self.treasury_meta = tre
        self.bills = {dt.datetime.strptime(row["Date"], "%m/%d/%Y").date(): float(row["13 WEEKS COUPON EQUIVALENT"])
                      for row in csv.DictReader(io.StringIO(tre["body"]))}

    def bill_for(self, day):
        prior_only = day.isoformat() in self.rules["bill_prior_row_dates"]
        d = max(b for b in self.bills if (b < day if prior_only else b <= day))
        return d, self.bills[d]

    def perp_at(self, t_ms):
        c = self.candles.get(t_ms - H)
        return float(c["c"]) if c else None


# ---------------------------------------------------------------- replay
def solve_q(E, S, P, f, c, q_perp, q_stock):
    """Q' with Q' x (S + P/L) + f x |Q' - q_perp| x P + c x |Q' - q_stock| x S = E (strictly increasing; one root)."""
    g = lambda q: q * (S + P / L) + f * abs(q - q_perp) * P + c * abs(q - q_stock) * S - E
    lo = max(x for x in sorted({0.0, q_perp, q_stock}) if g(x) <= 0)
    slope = (S + P / L) + (f * P if lo >= q_perp else -f * P) + (c * S if lo >= q_stock else -c * S)
    q = lo - g(lo) / slope
    assert abs(g(q)) < 1e-12, g(q)
    return q


def replay(inp, closes, mode, band, c):
    """band None = one-sided (published rule); c = stock-leg cost per unit of stock notional traded."""
    r = inp.rules
    f, l, gate = r["venue"]["taker_fee"], r["venue"]["maintenance_fraction"], r["gate_min_liquidation_distance"]
    launch = dt.date.fromisoformat(r["window"]["post_launch_first_close"])
    close_at = {ms: d for d, ms in closes}
    t0, t_last = closes[0][1], closes[-1][1]
    S, P = inp.nasdaq[closes[0][0]], inp.perp_at(t0)
    Q = solve_q(r["nav_start"], S, P, f, c, 0.0, 0.0)
    qs = qp = Q
    M = Q * P / L
    p_last, s_last = P, S
    acc = {"funding": 0.0, "fees": f * Q * P, "stock_cost": c * Q * S, "mtm": 0.0, "liq_loss": 0.0, "liqs": 0}
    tot = {k: v for k, v in acc.items() if k != "liqs"}
    rows, liq_events, breaches, resets = [], [], [], []
    min_headroom = (9.0, None)
    missing_hours = []

    def emit(day, t, s_px, p_px, dist, breach, kind, r_pre, rstar):
        nav = qs * s_px + M
        bd, bill = inp.bill_for(day)
        rows.append({
            "date": day.isoformat(), "close_utc": utc(t), "label": "pre-launch" if day < launch else "post-launch",
            "stock_close": s_px, "perp_close": p_px, "basis_bp": (p_px / s_px - 1) * 1e4,
            "stock_shares": qs, "perp_shares": qp, "margin": M, "nav": nav,
            "funding": acc["funding"], "fees": acc["fees"], "stock_cost": acc["stock_cost"], "price_mtm": acc["mtm"],
            "liq_loss": acc["liq_loss"], "liquidations": acc["liqs"], "distance": dist, "under_gate": breach,
            "action": kind, "notional_to_nav": qp * p_px / nav, "r_before": r_pre, "r_star": rstar,
            "margin_util": (r_pre / rstar) if (r_pre is not None and rstar) else None,
            "bill_date": bd.isoformat(), "bill_cey": bill})
        for k in acc:
            acc[k] = 0 if k == "liqs" else 0.0

    rstar0 = P / (S + P / L)
    emit(closes[0][0], t0, S, P, (M + qp * P) / (qp * (1 + l)) / P - 1, False, "open", qp * P / (qs * S + M), rstar0)
    t = t0
    while t < t_last:
        cnd = inp.candles.get(t)
        if cnd is None:
            missing_hours.append(t)
        elif qp > 0 and mode == "hourly":
            hi = float(cnd["h"])
            liq = (M + qp * p_last) / (qp * (1 + l))
            if liq / hi - 1 < min_headroom[0]:
                min_headroom = (liq / hi - 1, utc(t))
            if hi >= liq:
                mtm = qp * (p_last - liq)
                acc["mtm"] += mtm; tot["mtm"] += mtm
                lost = M + mtm
                acc["liq_loss"] += lost; tot["liq_loss"] += lost
                acc["liqs"] += 1
                liq_events.append(utc(t))
                M, qp = 0.0, 0.0
        t += H
        p_t = inp.perp_at(t)
        if p_t is None:
            p_t = p_last
        if qp > 0:
            mtm = qp * (p_last - p_t)
            M += mtm
            acc["mtm"] += mtm; tot["mtm"] += mtm
        p_last = p_t
        rate = inp.funding.get(t)
        if rate is not None and qp > 0:
            pay = qp * p_t * rate
            M += pay
            acc["funding"] += pay; tot["funding"] += pay
        if t in close_at:
            day = close_at[t]
            s_t = inp.nasdaq[day]
            mtm = qs * (s_t - s_last)
            acc["mtm"] += mtm; tot["mtm"] += mtm
            s_last = s_t
            if mode == "close" and qp > 0 and p_t >= (M + qp * p_t) / (qp * (1 + l)):
                acc["liq_loss"] += M; tot["liq_loss"] += M
                acc["liqs"] += 1
                liq_events.append(utc(t))
                M, qp = 0.0, 0.0
            dist = (M + qp * p_t) / (qp * (1 + l)) / p_t - 1 if qp > 0 else None
            breach = dist is not None and dist < gate
            if breach:
                breaches.append(day.isoformat())
            rstar = p_t / (s_t + p_t / L)
            r_pre = qp * p_t / (qs * s_t + M)
            kind = ""
            if t != t_last:
                if qp == 0:
                    kind = "reopen"
                elif breach:
                    kind = "topup"
                elif band is not None and (r_pre < rstar * (1 - band) or r_pre > rstar * (1 + band)):
                    kind = "band"
            if kind:
                E = qs * s_t + M
                Qn = solve_q(E, s_t, p_t, f, c, qp, qs)
                fee, sc = f * abs(Qn - qp) * p_t, c * abs(Qn - qs) * s_t
                acc["fees"] += fee; tot["fees"] += fee
                acc["stock_cost"] += sc; tot["stock_cost"] += sc
                resets.append({"date": day.isoformat(), "kind": kind, "r_before": r_pre, "r_star": rstar, "distance_before": dist,
                               "shares_before": qp, "stock_shares_before": qs, "shares_after": Qn, "stock_close": s_t,
                               "perp_close": p_t, "margin_before": M, "margin_after": Qn * p_t / L})
                qs = qp = Qn
                M = Qn * p_t / L
            emit(day, t, s_t, p_t, dist, breach, kind, r_pre, rstar)
    close_fee, close_stock = f * qp * p_last, c * qs * s_last
    nav_end = rows[-1]["nav"]
    return {"rows": rows, "tot": tot, "close_fee": close_fee, "close_stock": close_stock, "nav_end": nav_end,
            "nav_end_after": nav_end - close_fee - close_stock, "liq_events": liq_events, "breaches": breaches,
            "resets": resets, "min_headroom": min_headroom, "missing_hours": missing_hours}


def case_name(band):
    return "one-sided" if band is None else f"band {band:.0%}"


def summarize(closes, band, c, prim, sec):
    days = (closes[-1][0] - closes[0][0]).days
    ann = 365.0 / days
    tot = prim["tot"]
    fees = tot["fees"] + prim["close_fee"]
    stock = tot["stock_cost"] + prim["close_stock"]
    rows = prim["rows"]
    mean_bill = sum(r["bill_cey"] / 100 for r in rows) / len(rows)
    first_band = next((x["date"] for x in prim["resets"] if x["kind"] == "band"), None)
    after = [x for x in prim["resets"] if first_band and x["date"] > first_band and x["kind"] == "topup"]
    under_after = [d for d in prim["breaches"] if first_band and d > first_band]
    util = [r["margin_util"] for r in rows if r["margin_util"] is not None]
    s = {"case": case_name(band), "band": "" if band is None else band, "stock_cost_bp": round(c * 1e4, 1),
         "first_close": closes[0][0].isoformat(), "last_close": closes[-1][0].isoformat(), "closes": len(closes), "days": days,
         "nav_end_before_closing_costs": prim["nav_end"], "nav_end_after_closing_costs": prim["nav_end_after"],
         "net_ann": (prim["nav_end_after"] - 1.0) * ann, "funding_ann": tot["funding"] * ann, "perp_fees_ann": fees * ann,
         "stock_costs_ann": stock * ann, "fmf_ann": (tot["funding"] - fees - stock) * ann,
         "basis_mtm_ann": tot["mtm"] * ann, "liq_loss_ann": tot["liq_loss"] * ann, "mean_bill": mean_bill,
         "band_resets": sum(1 for x in prim["resets"] if x["kind"] == "band"),
         "topups": sum(1 for x in prim["resets"] if x["kind"] == "topup"),
         "reopens": sum(1 for x in prim["resets"] if x["kind"] == "reopen"),
         "closes_under_gate": len(prim["breaches"]), "liquidations_primary": len(prim["liq_events"]),
         "liquidations_secondary": len(sec["liq_events"]), "min_headroom": prim["min_headroom"][0],
         "min_headroom_hour": prim["min_headroom"][1], "first_band_reset": first_band or "",
         "rebound_topups": len(after), "rebound_topup_dates": " ".join(x["date"] for x in after),
         "rebound_closes_under_gate": len(under_after), "rebound_under_gate_dates": " ".join(under_after),
         "margin_util_mean": sum(util) / len(util), "margin_util_min": min(util),
         "mean_notional_to_nav": sum(r["notional_to_nav"] for r in rows) / len(rows),
         "mean_margin_to_nav": sum(r["margin"] / r["nav"] for r in rows) / len(rows)}
    s["net_minus_bill"] = s["net_ann"] - mean_bill
    return s


def decide(sums):
    """Post-launch run, rule fixed in RULES.md."""
    by = {(s["case"], s["stock_cost_bp"]): s for s in sums}
    dec, rob = round(DECIDE_COST * 1e4, 1), round(ROBUST_COST * 1e4, 1)
    bands = [s for s in sums if s["band"] != "" and s["stock_cost_bp"] == dec and s["liquidations_primary"] == 0]
    if not bands:
        return "not decided by this window (every band case had a primary liquidation)", None, []
    top = max(bands, key=lambda s: s["fmf_ann"])
    tests = []
    for cb in (dec, rob):
        b, o = by[(top["case"], cb)], by[("one-sided", cb)]
        tests.append((cb, b["fmf_ann"] - o["fmf_ann"], b["net_minus_bill"] - o["net_minus_bill"],
                      b["fmf_ann"] - o["fmf_ann"] > HURDLE and b["net_minus_bill"] > o["net_minus_bill"]))
    return (f"{top['case']}" if all(t[3] for t in tests) else "not decided by this window"), top, tests


# ---------------------------------------------------------------- output
def fmt(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.10f}".rstrip("0").rstrip(".") if abs(v) < 1e6 else f"{v:.2f}"
    return str(v)


CLOSE_COLS = ["run", "case", "stock_cost_bp", "date", "close_utc", "label", "stock_close", "perp_close", "basis_bp",
              "stock_shares", "perp_shares", "margin", "nav", "funding", "fees", "stock_cost", "price_mtm", "liq_loss",
              "liquidations", "distance", "under_gate", "action", "notional_to_nav", "r_before", "r_star", "margin_util",
              "bill_date", "bill_cey"]
SUM_COLS = ["run", "case", "band", "stock_cost_bp", "first_close", "last_close", "closes", "days",
            "nav_end_before_closing_costs", "nav_end_after_closing_costs", "net_ann", "funding_ann", "perp_fees_ann",
            "stock_costs_ann", "fmf_ann", "basis_mtm_ann", "liq_loss_ann", "mean_bill", "net_minus_bill", "band_resets",
            "topups", "reopens", "closes_under_gate", "liquidations_primary", "liquidations_secondary", "min_headroom",
            "min_headroom_hour", "first_band_reset", "rebound_topups", "rebound_topup_dates", "rebound_closes_under_gate",
            "rebound_under_gate_dates", "margin_util_mean", "margin_util_min", "mean_notional_to_nav", "mean_margin_to_nav"]
RESET_COLS = ["run", "case", "stock_cost_bp", "date", "kind", "stock_close", "perp_close", "r_before", "r_star",
              "distance_before", "shares_before", "stock_shares_before", "shares_after", "margin_before", "margin_after"]


def csv_text(cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([fmt(r.get(c)) for c in cols])
    return buf.getvalue()


def windows(inp, rules, last):
    first = dt.date.fromisoformat(rules["window"]["first_close"])
    launch = dt.date.fromisoformat(rules["window"]["post_launch_first_close"])
    closes = [(d, close_utc_ms(d, rules)) for d in sorted(d for d in inp.nasdaq if first <= d <= last)]
    return {"full": closes, "post_launch": [x for x in closes if x[0] >= launch]}


def compute(rules):
    inp = Inputs(rules)
    runs = windows(inp, rules, LAST_CLOSE)
    results, summaries, files = {}, {}, {}
    close_rows, reset_rows, sum_rows = [], [], []
    for run, cl in runs.items():
        summaries[run] = []
        for band in (None,) + BANDS:
            for c in COSTS:
                prim, sec = replay(inp, cl, "hourly", band, c), replay(inp, cl, "close", band, c)
                results[(run, band, c)] = prim
                s = dict(summarize(cl, band, c, prim, sec), run=run)
                summaries[run].append(s)
                sum_rows.append(s)
                tag = {"run": run, "case": case_name(band), "stock_cost_bp": round(c * 1e4, 1)}
                close_rows += [dict(row, **tag) for row in prim["rows"]]
                reset_rows += [dict(x, **tag) for x in prim["resets"]]
    files["reset_bands_closes.csv"] = csv_text(CLOSE_COLS, close_rows)
    files["reset_bands_resets.csv"] = csv_text(RESET_COLS, reset_rows)
    files["reset_bands_summary.csv"] = csv_text(SUM_COLS, sum_rows)
    return inp, runs, results, summaries, files


def build():
    out, fails = [], []

    def p(s=""):
        out.append(s)

    def check(name, ok, detail=""):
        p(f"  {'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
        if not ok:
            fails.append(name)

    with open(os.path.join(HERE, "replay_rules.json"), encoding="utf-8") as fh:
        rules = json.load(fh)
    inp, runs, results, summaries, files = compute(rules)
    closes = runs["full"]
    p("BMNRC two-sided margin reset bands vs the one-sided gate: long BMNR, short Hyperliquid xyz:BMNR isolated at 2x; "
      "rules commit 9a0c491")
    p(f"window {closes[0][0]} .. {closes[-1][0]} ({len(closes)} closes); post-launch from {runs['post_launch'][0][0]} "
      f"({len(runs['post_launch'])} closes); bands {', '.join(f'{b:.0%}' for b in BANDS)}; stock costs "
      f"{', '.join(f'{c * 1e4:g} bp' for c in COSTS)}")
    p(f"inputs: Nasdaq history fetched {inp.nasdaq_meta['fetched_utc']} (server {inp.nasdaq_meta['server_date']}); "
      f"candles {len(inp.candles)} fetched {inp.candle_meta['fetched_utc']}; funding rows {len(inp.funding_rows)} in "
      f"{len(inp.funding_meta)} pages; bills fetched {inp.treasury_meta['fetched_utc']}")
    p()
    p("Checks")
    shas = {n: sha_lf(os.path.join(HERE, n)) for n in RULES_SHA256}
    check("1 RULES.md matches commit 9a0c491 and replay_rules.json matches f44f53b (LF-normalized sha256)",
          shas == RULES_SHA256, ", ".join(f"{n} {v[:12]}" for n, v in shas.items()))
    # 2: the one-sided case at c = 0 to 2026-12-11 reproduces the published 2x rows
    pub_runs = windows(inp, rules, PUB_LAST_CLOSE)
    num = ["stock_close", "perp_close", "basis_bp", "stock_shares", "perp_shares", "margin", "nav", "funding", "fees",
           "price_mtm", "liq_loss", "liquidations", "distance", "notional_to_nav", "bill_cey"]
    worst, nrows = 0.0, 0
    for run in ("full", "post_launch"):
        mine = replay(inp, pub_runs[run], "hourly", None, 0.0)["rows"]
        with open(os.path.join(PUB, f"replay_closes_{run}.csv"), encoding="utf-8") as fh:
            pub = [r for r in csv.DictReader(fh) if float(r["leverage"]) == L]
        if len(mine) != len(pub):
            worst = float("inf")
        for a, b in zip(mine, pub):
            nrows += 1
            if a["date"] != b["date"]:
                worst = float("inf")
            for col in num:
                worst = max(worst, abs(float(a[col]) - float(b[col])) if b[col] != "" else 0.0)
    check("2 the one-sided case at c = 0 to 2026-12-11 reproduces the published 2x rows (both runs)", worst < 1e-9,
          f"{nrows} rows x {len(num)} numeric columns, max abs difference {worst:.2e}")
    miss = [d.isoformat() for d, ms in closes if d not in inp.nasdaq or inp.perp_at(ms) is None]
    span = [h for h in sorted(inp.funding) if closes[0][1] < h <= closes[-1][1]]
    gaps = [(utc(a), utc(b)) for a, b in zip(span, span[1:]) if b - a > H]
    expect = (closes[-1][1] - closes[0][1]) // H
    check("3 every close to 2026-12-14 has a Nasdaq close and a perp candle; funding is hourly",
          not miss and not gaps and not inp.funding_dupes and len(span) == expect,
          f"{len(closes)} closes{'; missing ' + str(miss) if miss else ''}; {len(span)} hourly funding rows for {expect} "
          f"hours; gaps {gaps or 'none'}; duplicate hours {len(inp.funding_dupes)}")
    new, old = raw_rows(HERE), raw_rows(PUB)
    detail, bad = [], 0
    for name, n, o in zip(("Nasdaq", "candles", "funding", "bills"), new, old):
        keys = [k for k in o if (k < PUB_END if isinstance(k, int) else True)]
        diff = [k for k in keys if n.get(k) != o[k]]
        bad += len(diff)
        detail.append(f"{name} {len(keys) - len(diff)}/{len(keys)}")
    check("4 rows overlapping the published archive are identical to it", bad == 0, ", ".join(detail))
    nobill = [d.isoformat() for d, _ in closes if not [b for b in inp.bills if b <= d]]
    check("5 every close has a bill row on or before its date", not nobill,
          "prior-row dates " + "; ".join(f"{d} -> {inp.bill_for(dt.date.fromisoformat(d))[0]}" for d in rules["bill_prior_row_dates"]))
    same = True
    for run, cl in runs.items():
        a, b = replay(inp, cl, "hourly", 10.0, 0.0)["rows"], results[(run, None, 0.0)]["rows"]
        same = same and [{k: v for k, v in x.items() if k != "action"} for x in a] == \
            [{k: v for k, v in x.items() if k != "action"} for x in b]
    check("6 with c = 0 and a 1,000% band the two-sided case equals the one-sided case (both runs)", same)
    worst = 0.0
    for res in results.values():
        nav = res["rows"][0]["nav"] + res["rows"][0]["fees"] + res["rows"][0]["stock_cost"]
        for row in res["rows"]:
            nav = nav + row["funding"] - row["fees"] - row["stock_cost"] + row["price_mtm"] - row["liq_loss"]
            worst = max(worst, abs(nav - row["nav"]))
    check("7 each case's NAV recomputes from its per-close rows", worst < 1e-9,
          f"{len(results)} cases, max error {worst:.2e}")
    again = compute(rules)[4]
    check("8 a second in-process rebuild from the archive is byte-identical", again == files,
          ", ".join(f"{n} {hashlib.sha256(v.encode()).hexdigest()[:12]}" for n, v in sorted(files.items())))
    l = rules["venue"]["maintenance_fraction"]
    d_fresh = 1.5 / 1.05 - 1
    worst, n = 0.0, 0
    for res in results.values():
        for row in res["rows"]:
            if row["action"] in ("topup", "band", "reopen", "open"):
                n += 1
                r_after = row["perp_shares"] * row["perp_close"] / row["nav"]
                rstar = row["perp_close"] / (row["stock_close"] + row["perp_close"] / L)
                dist = (row["margin"] + row["perp_shares"] * row["perp_close"]) / (row["perp_shares"] * (1 + l)) / row["perp_close"] - 1
                worst = max(worst, abs(r_after - rstar), abs(dist - d_fresh))
    check("9 after every reset r = r* and distance = 1.5 / 1.05 - 1 (42.857%), each to 1e-12", worst < 1e-12,
          f"{n} opens and resets, max error {worst:.2e}")
    check("no BMNR dividend in the window (Nasdaq dividends endpoint)", not inp.dividend_rows, f"{len(inp.dividend_rows)} rows")

    for run, sums in summaries.items():
        p()
        p(f"RUN {run}: {sums[0]['first_close']} .. {sums[0]['last_close']}, {sums[0]['closes']} closes, {sums[0]['days']} days")
        p("  case        cost   net/yr  fund/yr  perpfee  stockc   f-f-s    bill  net-bill  band  topup  under25  liqP liqS  "
          "util(mean/min)  notional/NAV  margin/NAV")
        for s in sums:
            p(f"  {s['case']:<10} {s['stock_cost_bp']:>4g}bp {s['net_ann']:>7.2%} {s['funding_ann']:>8.2%} "
              f"{s['perp_fees_ann']:>7.2%} {s['stock_costs_ann']:>7.2%} {s['fmf_ann']:>7.2%} {s['mean_bill']:>6.2%} "
              f"{s['net_minus_bill']:>8.2%} {s['band_resets']:>5d} {s['topups']:>6d} {s['closes_under_gate']:>8d} "
              f"{s['liquidations_primary']:>5d} {s['liquidations_secondary']:>4d}  {s['margin_util_mean']:.3f}/"
              f"{s['margin_util_min']:.3f}  {s['mean_notional_to_nav']:>12.3f}  {s['mean_margin_to_nav']:>10.3f}")
        for s in sums:
            if s["stock_cost_bp"] == 10.0:
                p(f"  {s['case']} at 10 bp: NAV end {s['nav_end_before_closing_costs']:.6f} -> {s['nav_end_after_closing_costs']:.6f}; "
                  f"first band reset {s['first_band_reset'] or 'none'}; rebound top-ups {s['rebound_topups']} "
                  f"({s['rebound_topup_dates'] or 'none'}); rebound closes under 25% {s['rebound_closes_under_gate']} "
                  f"({s['rebound_under_gate_dates'] or 'none'}); min hourly headroom {s['min_headroom']:.2%} at {s['min_headroom_hour']}")
        for band in BANDS:
            first = next((x for x in results[(run, band, DECIDE_COST)]["resets"] if x["kind"] == "band"), None)
            if first:
                p(f"  first {case_name(band)} reset (10 bp): {first['date']}  S {first['stock_close']} P {first['perp_close']}  "
                  f"r {first['r_before']:.6f} vs r* {first['r_star']:.6f} (ratio {first['r_before'] / first['r_star']:.4f})  "
                  f"distance {first['distance_before']:.4%}  shares {first['shares_before']:.10f} -> {first['shares_after']:.10f}  "
                  f"margin {first['margin_before']:.6f} -> {first['margin_after']:.6f}")
    verdict, top, tests = decide(summaries["post_launch"])
    p()
    p("DECISION (post-launch run, rule fixed in RULES.md)")
    if top:
        p(f"  top band by funding - perp fees - stock costs at 10 bp, no primary liquidation: {top['case']} ({top['fmf_ann']:.2%})")
        for cb, dfmf, dnet, ok in tests:
            p(f"  at {cb:g} bp: beats one-sided on funding-fees-costs by {dfmf * 1e4:+.1f} bp/yr (hurdle +100) and on "
              f"net minus bill by {dnet * 1e4:+.1f} bp/yr -> {'passes' if ok else 'fails'}")
    p(f"  recommendation: {verdict}")
    p()
    n_checks = sum(1 for line in out if line.startswith("  PASS ") or line.startswith("  FAIL "))
    p(f"checks: {'all PASS' if not fails else 'FAIL: ' + '; '.join(fails)}")
    p(f"{n_checks - len(fails)} PASS, {len(fails)} FAIL")
    for name, text in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("\n".join(out))
    return 0 if not fails else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "fetch":
        fetch()
        sys.exit(0)
    sys.exit(build())
