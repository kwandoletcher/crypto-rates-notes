#!/usr/bin/env python3
"""Pro-forma BMNRC replay: long BMNR stock, short Hyperliquid xyz:BMNR (isolated), 1.5x / 2x / 3x,
every US close from 2026-09-04 to 2026-12-11, under the rules committed first in RULES.md and
replay_rules.json (commit f44f53ba51b43eccca97ccae98b094669c1b0ea5).

  python build_bmnrc_replay.py fetch   # refetch every input keyless, write inputs_*.json (raw bodies)
  python build_bmnrc_replay.py build   # rebuild every output from the archived inputs, print checks

Standard library only, no keys. Writes replay_closes_full.csv, replay_closes_post_launch.csv,
replay_summary.csv and prints the run output.
"""
import argparse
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
RULES_SHA256 = {  # LF-normalized bytes of the files in commit f44f53b
    "RULES.md": "3b0f9d7685005b360ba645a019b803ffdfe614b502dda8598594ec07a6ad9613",
    "replay_rules.json": "40f34a3d47c8553a0c3993886b7f33dce357fef71260080a497512867bd627c2",
}
UA = "Mozilla/5.0 (rates research script)"
NASDAQ_HIST = ("https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks"
               "&fromdate=2026-09-01&todate=2026-12-12&limit=200")
NASDAQ_DIV = "https://api.nasdaq.com/api/quote/BMNR/dividends?assetclass=stocks"
HL_INFO = "https://api.hyperliquid.xyz/info"
TREASURY = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            "daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates")
DOCS = ["https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margining.md",
        "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations.md",
        "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md"]
DEC11_ARCHIVE = os.path.join("..", "2026-12-11-bmnr-hedge-carry-depth", "bmnr_nasdaq_r1_2026-12-11.json")
COIN = "xyz:BMNR"
T_START = int(dt.datetime(2026, 9, 4, tzinfo=dt.timezone.utc).timestamp() * 1000)
T_END = int(dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc).timestamp() * 1000)
H = 3_600_000


# ---------------------------------------------------------------- fetch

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
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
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
    write_json("inputs_venue.json", {"fetched": [post_hl("xyz dex meta (live)", {"type": "meta", "dex": "xyz"})]
                                     + [get_url("hyperliquid docs " + u.rsplit("/", 1)[1], u) for u in DOCS]})
    write_json("inputs_treasury_bills.json", {"fetched": [get_url("treasury daily bill rates 2026", TREASURY)]})
    print("fetched; now run: python build_bmnrc_replay.py build")


# ---------------------------------------------------------------- load

def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)["fetched"]


def sha_lf(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def money(s):
    return float(s.replace("$", "").replace(",", ""))


def close_utc_ms(day, rules):
    early = rules["close_time_et"]["early_closes"]
    if day.isoformat() in early:
        hour_et = int(early[day.isoformat()].split(":")[0])
    else:
        hour_et = int(rules["close_time_et"]["default"].split(":")[0])
    offset = 4 if day < dt.date(2026, 11, 1) else 5  # EDT until 2026-11-01, then EST
    return int(dt.datetime(day.year, day.month, day.day, hour_et + offset, tzinfo=dt.timezone.utc).timestamp() * 1000)


def utc(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


class Inputs:
    def __init__(self, rules):
        self.rules = rules
        nas = load("inputs_nasdaq.json")
        hist = json.loads(nas[0]["body"])["data"]["tradesTable"]["rows"]
        self.nasdaq = {dt.datetime.strptime(r["date"], "%m/%d/%Y").date(): money(r["close"]) for r in hist}
        div = json.loads(nas[1]["body"])["data"]
        self.dividend_rows = ((div or {}).get("dividends") or {}).get("rows") or []
        self.nasdaq_meta = nas[0]
        cand = load("inputs_hl_candles.json")[0]
        self.candles = {int(c["t"]): c for c in json.loads(cand["body"])}
        self.candle_meta = cand
        self.funding, self.funding_dupes, self.funding_rows = {}, [], []
        self.funding_meta = load("inputs_hl_funding.json")
        for page in self.funding_meta:
            for r in json.loads(page["body"]):
                hour = (int(r["time"]) // H) * H
                if hour in self.funding:
                    self.funding_dupes.append(hour)
                self.funding[hour] = float(r["fundingRate"])
                self.funding_rows.append(r)
        venue = load("inputs_venue.json")
        self.meta = json.loads(venue[0]["body"])
        self.docs = {v["label"].rsplit(" ", 1)[1]: v["body"] for v in venue[1:]}
        tre = load("inputs_treasury_bills.json")[0]
        self.treasury_meta = tre
        self.bills = {}
        for row in csv.DictReader(io.StringIO(tre["body"])):
            self.bills[dt.datetime.strptime(row["Date"], "%m/%d/%Y").date()] = float(row["13 WEEKS COUPON EQUIVALENT"])
        with open(os.path.join(HERE, DEC11_ARCHIVE), encoding="utf-8") as fh:
            arch = json.load(fh)
        sec = json.loads(arch["info"]["BMNR"]["body"])["data"]["secondaryData"]
        self.dec11_archive = (money(sec["lastSalePrice"]), sec["lastTradeTimestamp"], arch["info"]["BMNR"]["server_date"])

    def bill_for(self, day):
        prior_only = day.isoformat() in self.rules["bill_prior_row_dates"]
        rows = [d for d in self.bills if (d < day if prior_only else d <= day)]
        d = max(rows)
        return d, self.bills[d]

    def perp_at(self, t_ms):
        c = self.candles.get(t_ms - H)
        return float(c["c"]) if c else None


# ---------------------------------------------------------------- replay

def solve_q(E, S, P, L, f, q_perp):
    """Q' with Q' x (S + P/L) = E - f x |Q' - q_perp| x P, on the self-consistent branch."""
    down = (E - f * q_perp * P) / (S + P / L - f * P)  # Q' <= q_perp
    if down <= q_perp:
        return down
    up = (E + f * q_perp * P) / (S + P / L + f * P)  # Q' > q_perp
    assert up > q_perp
    return up


def replay(inp, closes, L, mode):
    """closes: list of (date, close_ms). mode 'hourly' (primary) or 'close' (secondary liquidation test)."""
    r = inp.rules
    f, l, gate = r["venue"]["taker_fee"], r["venue"]["maintenance_fraction"], r["gate_min_liquidation_distance"]
    launch = dt.date.fromisoformat(r["window"]["post_launch_first_close"])
    close_at = {ms: d for d, ms in closes}
    t0, t_last = closes[0][1], closes[-1][1]
    S = inp.nasdaq[closes[0][0]]
    P = inp.perp_at(t0)
    Q = solve_q(r["nav_start"], S, P, L, f, 0.0)
    fee = f * Q * P
    qs = qp = Q
    M = Q * P / L
    p_last, s_last = P, S
    tot = {"funding": 0.0, "fees": fee, "mtm": 0.0, "liq_loss": 0.0}
    acc = {"funding": 0.0, "fees": fee, "mtm": 0.0, "liq_loss": 0.0, "liqs": 0}
    rows, liq_events, breaches = [], [], []
    reset_price, reset_dist = P, (M + qp * P) / (qp * (1 + l)) / P - 1
    reset_at = closes[0][0].isoformat()
    worst_rise = (0.0, reset_at, reset_dist, None)
    min_headroom = (9.0, None)
    missing_hours = []

    def emit(day, t, s_px, p_px, dist, breach, action):
        nav = qs * s_px + M
        bd, bill = inp.bill_for(day)
        rows.append({
            "date": day.isoformat(), "close_utc": utc(t), "label": "pre-launch" if day < launch else "post-launch",
            "stock_close": s_px, "perp_close": p_px, "basis_bp": (p_px / s_px - 1) * 1e4,
            "stock_shares": qs, "perp_shares": qp, "margin": M, "nav": nav,
            "funding": acc["funding"], "fees": acc["fees"], "price_mtm": acc["mtm"], "liq_loss": acc["liq_loss"],
            "liquidations": acc["liqs"], "distance": dist, "under_gate": breach, "action": action,
            "notional_to_nav": qp * p_px / nav, "bill_date": bd.isoformat(), "bill_cey": bill})
        for k in acc:
            acc[k] = 0 if k == "liqs" else 0.0

    emit(closes[0][0], t0, S, P, reset_dist, False, "open")
    t = t0
    while t < t_last:
        # test the candle starting at t (primary mode), using margin marked at the start of the hour
        c = inp.candles.get(t)
        if c is None:
            missing_hours.append(t)
        elif qp > 0:
            hi = float(c["h"])
            liq = (M + qp * p_last) / (qp * (1 + l))
            if mode == "hourly":
                if hi / reset_price - 1 > worst_rise[0]:
                    worst_rise = (hi / reset_price - 1, reset_at, reset_dist, utc(t))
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
        # mark the perp at the close of the candle ending at t, then credit funding stamped at t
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
                lost = M
                acc["liq_loss"] += lost; tot["liq_loss"] += lost
                acc["liqs"] += 1
                liq_events.append(utc(t))
                M, qp = 0.0, 0.0
            dist = (M + qp * p_t) / (qp * (1 + l)) / p_t - 1 if qp > 0 else None
            breach = dist is not None and dist < gate
            if breach:
                breaches.append(day.isoformat())
            action = ""
            if t != t_last and (qp == 0 or breach):
                E = qs * s_t + M
                Qn = solve_q(E, s_t, p_t, L, f, qp)
                fee = f * abs(Qn - qp) * p_t
                acc["fees"] += fee; tot["fees"] += fee
                action = "reopen" if qp == 0 else "reset"
                qs = qp = Qn
                M = Qn * p_t / L
                reset_price, reset_dist = p_t, (M + qp * p_t) / (qp * (1 + l)) / p_t - 1
                reset_at = day.isoformat()
            emit(day, t, s_t, p_t, dist, breach, action)
    close_fee = f * qp * p_last
    nav_end = rows[-1]["nav"]
    return {"rows": rows, "tot": tot, "close_fee": close_fee, "nav_end": nav_end, "nav_end_after": nav_end - close_fee,
            "liq_events": liq_events, "breaches": breaches, "worst_rise": worst_rise, "min_headroom": min_headroom,
            "missing_hours": missing_hours}


def summarize(inp, closes, L, prim, sec):
    days = (closes[-1][0] - closes[0][0]).days
    ann = 365.0 / days
    tot = prim["tot"]
    fees_all = tot["fees"] + prim["close_fee"]
    bills = [row["bill_cey"] / 100 for row in prim["rows"]]
    mean_bill = sum(bills) / len(bills)
    out = {
        "leverage": L, "first_close": closes[0][0].isoformat(), "last_close": closes[-1][0].isoformat(),
        "closes": len(closes), "days": days,
        "nav_end_before_close_fee": prim["nav_end"], "nav_end_after_close_fee": prim["nav_end_after"],
        "net_ann": (prim["nav_end_after"] - 1.0) * ann,
        "funding_ann": tot["funding"] * ann, "fees_ann": fees_all * ann,
        "funding_minus_fees_ann": (tot["funding"] - fees_all) * ann,
        "basis_mtm_ann": tot["mtm"] * ann, "liq_loss_ann": tot["liq_loss"] * ann,
        "mean_bill": mean_bill,
        "closes_under_gate": len(prim["breaches"]), "resets": sum(1 for r in prim["rows"] if r["action"] == "reset"),
        "liquidations_primary": len(prim["liq_events"]), "liquidations_secondary": len(sec["liq_events"]),
        "rise_from_reset_to_high": prim["worst_rise"][0], "rise_reset_at": prim["worst_rise"][1],
        "distance_at_that_reset": prim["worst_rise"][2], "rise_high_hour": prim["worst_rise"][3],
        "min_headroom": prim["min_headroom"][0], "min_headroom_hour": prim["min_headroom"][1],
        "mean_notional_to_nav": sum(r["notional_to_nav"] for r in prim["rows"]) / len(prim["rows"]),
    }
    out["net_minus_bill"] = out["net_ann"] - mean_bill
    out["fmf_minus_bill"] = out["funding_minus_fees_ann"] - mean_bill
    return out


def decide(summaries):
    ok = [s for s in summaries if s["liquidations_primary"] == 0]
    if not ok:
        return "none (every case had a primary liquidation)", None
    top = max(ok, key=lambda s: s["funding_minus_fees_ann"])
    a, b = top["funding_minus_fees_ann"] > top["mean_bill"], top["net_ann"] > top["mean_bill"]
    if a and b:
        return f"{top['leverage']:g}x", top
    if not a and not b:
        return "none (top case beats the bill on neither measure)", top
    return "not decided by this window", top


# ---------------------------------------------------------------- output

def fmt(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.10f}".rstrip("0").rstrip(".") if abs(v) < 1e6 else f"{v:.2f}"
    return str(v)


CLOSE_COLS = ["run", "leverage", "date", "close_utc", "label", "stock_close", "perp_close", "basis_bp", "stock_shares",
              "perp_shares", "margin", "nav", "funding", "fees", "price_mtm", "liq_loss", "liquidations", "distance",
              "under_gate", "action", "notional_to_nav", "bill_date", "bill_cey"]
SUM_COLS = ["run", "leverage", "first_close", "last_close", "closes", "days", "nav_end_before_close_fee",
            "nav_end_after_close_fee", "net_ann", "funding_ann", "fees_ann", "funding_minus_fees_ann", "basis_mtm_ann",
            "liq_loss_ann", "mean_bill", "net_minus_bill", "fmf_minus_bill", "closes_under_gate", "resets",
            "liquidations_primary", "liquidations_secondary", "rise_from_reset_to_high", "rise_reset_at",
            "distance_at_that_reset", "rise_high_hour", "min_headroom", "min_headroom_hour", "mean_notional_to_nav"]


def csv_text(cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([fmt(r.get(c)) for c in cols])
    return buf.getvalue()


def compute(rules):
    inp = Inputs(rules)
    w = rules["window"]
    first, last = dt.date.fromisoformat(w["first_close"]), dt.date.fromisoformat(w["last_close"])
    launch = dt.date.fromisoformat(w["post_launch_first_close"])
    days = sorted(d for d in inp.nasdaq if first <= d <= last)
    closes = [(d, close_utc_ms(d, rules)) for d in days]
    runs = {"full": closes, "post_launch": [c for c in closes if c[0] >= launch]}
    results, summaries, files = {}, {}, {}
    for run, cl in runs.items():
        rows, sums = [], []
        for L in rules["leverage_cases"]:
            prim, sec = replay(inp, cl, L, "hourly"), replay(inp, cl, L, "close")
            results[(run, L)] = prim
            s = summarize(inp, cl, L, prim, sec)
            s["run"] = run
            sums.append(s)
            rows += [dict(row, run=run, leverage=L) for row in prim["rows"]]
        summaries[run] = sums
        files[f"replay_closes_{run}.csv"] = csv_text(CLOSE_COLS, rows)
    files["replay_summary.csv"] = csv_text(SUM_COLS, summaries["full"] + summaries["post_launch"])
    return inp, closes, runs, results, summaries, files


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
    inp, closes, runs, results, summaries, files = compute(rules)

    p("BMNRC pro-forma replay: long BMNR, short Hyperliquid xyz:BMNR isolated; rules commit f44f53b")
    p(f"window {closes[0][0]} .. {closes[-1][0]} ({len(closes)} closes); post-launch from "
      f"{runs['post_launch'][0][0]} ({len(runs['post_launch'])} closes)")
    p(f"inputs: Nasdaq history fetched {inp.nasdaq_meta['fetched_utc']} (server {inp.nasdaq_meta['server_date']}); "
      f"candles {len(inp.candles)} fetched {inp.candle_meta['fetched_utc']}; funding rows {len(inp.funding_rows)} in "
      f"{len(inp.funding_meta)} pages; bills fetched {inp.treasury_meta['fetched_utc']}")
    p()
    p("Checks")
    shas = {n: sha_lf(os.path.join(HERE, n)) for n in RULES_SHA256}
    check("1 rules files match the rules commit (LF-normalized sha256)", shas == RULES_SHA256,
          ", ".join(f"{n} {v[:12]}" for n, v in shas.items()))
    miss = [d.isoformat() for d, ms in closes if d not in inp.nasdaq or inp.perp_at(ms) is None]
    check("2 every close has a Nasdaq close and a perp candle ending at the close time", not miss,
          f"{len(closes)} closes" + (f"; missing {miss}" if miss else ""))
    hours = sorted(inp.funding)
    span = [h for h in hours if closes[0][1] < h <= closes[-1][1]]
    gaps = [(utc(a), utc(b)) for a, b in zip(span, span[1:]) if b - a > H]
    expect = (closes[-1][1] - closes[0][1]) // H
    check("3 funding rows are hourly over the window", not gaps and not inp.funding_dupes and len(span) == expect,
          f"{len(span)} hourly rows for {expect} hours; gaps {gaps or 'none'}; duplicate hours {len(inp.funding_dupes)}")
    nobill = [d.isoformat() for d, _ in closes if not [b for b in inp.bills if b <= d]]
    prior = [f"{d} -> {inp.bill_for(dt.date.fromisoformat(d))[0]}" for d in rules["bill_prior_row_dates"]]
    check("4 every close has a bill row on or before its date", not nobill, "prior-row dates " + "; ".join(prior))
    l = rules["venue"]["maintenance_fraction"]
    q, Pp = 1.0, 100.0
    liq = (q * Pp / 2 + q * Pp) / (q * (1 + l))
    check("5 liquidation formula gives +42.857% for a fresh 2x short", abs(liq / Pp - 1 - 0.428571428571) < 1e-9,
          f"liq = (M + Q x P) / (Q x (1 + l)) = {liq / Pp - 1:.6%}")
    worst = 0.0
    for (run, L), res in results.items():
        nav = res["rows"][0]["nav"] + res["rows"][0]["fees"]  # 1.0 before the opening fee
        for row in res["rows"]:
            nav = nav + row["funding"] - row["fees"] + row["price_mtm"] - row["liq_loss"]
            worst = max(worst, abs(nav - row["nav"]))
    check("6 each case's NAV recomputes from its per-close rows (funding - fees + price_mtm - liq_loss)", worst < 1e-9,
          f"max error {worst:.2e}")
    s11, a11 = inp.nasdaq.get(dt.date(2026, 12, 11)), inp.dec11_archive
    last2 = results[("post_launch", 2.0)]["rows"][-1]
    dev = -last2["stock_shares"] * (s11 - a11[0]) * 365.0 / (closes[-1][0] - runs["post_launch"][0][0]).days
    check("7 the 2026-12-11 history close equals the archived quote record to the cent", s11 is not None and
          round(s11, 2) == float(f"{a11[0] + 1e-9:.2f}"),
          f"history row ${s11} vs archived ${a11[0]} '{a11[1]}' (server {a11[2]}), rounded half-up to the cent; "
          f"using ${a11[0]} would move the 2x post-launch net by {dev * 100:+.3f} points")
    again = compute(rules)[5]
    check("8 a second in-process rebuild from the archive is byte-identical", again == files,
          ", ".join(f"{n} {hashlib.sha256(v.encode()).hexdigest()[:12]}" for n, v in sorted(files.items())))
    fee_line = next(ln for ln in inp.docs["fees.md"].splitlines() if ln.startswith("| 0    |"))
    base_taker = float(fee_line.split("|")[3].strip().rstrip("%")) / 100
    meta = next(u for u in inp.meta["universe"] if u["name"] == COIN)
    dfs = float(meta["deployerFeeScale"])
    scale = 2 * dfs if dfs >= 1 else float("nan")  # feeRates(): deployerFeeScale * 2 when the scale is 1 or more
    check("venue: live meta and fees.md give the rules' taker fee and maintenance",
          abs(base_taker * scale - rules["venue"]["taker_fee"]) < 1e-12 and meta["maxLeverage"] == rules["venue"]["max_leverage"]
          and abs(1 / (2 * meta["maxLeverage"]) - l) < 1e-12 and meta.get("onlyIsolated") is True,
          f"tier-0 taker {base_taker:.4%} x scale {scale:g} = {base_taker * scale:.3%}; maxLeverage {meta['maxLeverage']}, "
          f"marginTableId {meta.get('marginTableId')}, onlyIsolated {meta.get('onlyIsolated')}; maintenance 1/(2x10) = {l:.0%}")
    check("docs carry the quoted margin rules",
          "half of the initial margin at max leverage" in inp.docs["margining.md"]
          and "margin_available (isolated) = isolated_margin - maintenance_margin_required" in inp.docs["liquidations.md"]
          and "the maintenance margin is not returned to the user" in inp.docs["liquidations.md"], "margining.md, liquidations.md")
    divs = [r for r in inp.dividend_rows]
    check("no BMNR dividend in the window (Nasdaq dividends endpoint)", not divs, f"{len(divs)} rows")
    derr = 0.0
    for run, sums in summaries.items():
        for s in sums:
            res = results[(run, s["leverage"])]
            parts = res["tot"]["funding"] - res["tot"]["fees"] - res["close_fee"] + res["tot"]["mtm"] - res["tot"]["liq_loss"]
            derr = max(derr, abs(parts - (s["nav_end_after_close_fee"] - 1.0)))
    check("NAV change = funding - fees + basis mark-to-market - liquidation losses, every case", derr < 1e-9,
          f"max error {derr:.2e}")
    missing = sorted({h for res in results.values() for h in res["missing_hours"]})
    check("hourly candles present for every hour tested", not missing, f"{len(missing)} missing")

    hi = max(((float(c["h"]) / float(c["o"]) - 1, t) for t, c in inp.candles.items() if closes[0][1] <= t < closes[-1][1]))
    hi_post = max(((float(c["h"]) / float(c["o"]) - 1, t) for t, c in inp.candles.items()
                   if runs["post_launch"][0][1] <= t < closes[-1][1]))
    bas = sorted(abs(r["basis_bp"]) for r in results[("full", 2.0)]["rows"])
    p()
    p("MARKET")
    p(f"  worst hourly rise (largest single-candle high / open - 1): full {hi[0]:.2%} (candle {utc(hi[1])}); "
      f"post-launch {hi_post[0]:.2%} (candle {utc(hi_post[1])})")
    p(f"  basis at the close (perp 1h candle close vs Nasdaq close), {len(bas)} closes: median {bas[len(bas) // 2]:.1f} bp, "
      f"max {bas[-1]:.1f} bp, over 15 bp at {sum(1 for b in bas if b > 15)} closes (trade prices; the 15 bp gate is not replayed)")
    full2, post2 = results[("full", 2.0)]["rows"], results[("post_launch", 2.0)]["rows"]
    peak = max(full2, key=lambda r: r["stock_close"])
    p(f"  BMNR close: {full2[0]['date']} ${full2[0]['stock_close']:.2f}; peak {peak['date']} ${peak['stock_close']:.2f}; "
      f"launch {post2[0]['date']} ${post2[0]['stock_close']:.2f}; end {post2[-1]['date']} ${post2[-1]['stock_close']:.2f} "
      f"({post2[-1]['stock_close'] / post2[0]['stock_close'] - 1:+.1%} since launch)")
    p(f"  2x post-launch: margin / NAV {post2[0]['margin'] / post2[0]['nav']:.3f} -> {post2[-1]['margin'] / post2[-1]['nav']:.3f} "
      f"(margin {post2[-1]['margin']:.3f} of NAV {post2[-1]['nav']:.3f}); notional / NAV {post2[0]['notional_to_nav']:.3f} -> "
      f"{post2[-1]['notional_to_nav']:.3f}")
    for L in rules["leverage_cases"]:
        d0 = (1 / L + 1) / (1 + l) - 1
        gate = rules["gate_min_liquidation_distance"]
        p(f"  {L:g}x fresh: liquidation distance {d0:.2%} ({(d0 - gate) * 100:.2f} points above the 25% gate); a rise of "
          f"{(1 + d0) / (1 + gate) - 1:.2%} takes it under 25% (before funding)")
    for run, sums in summaries.items():
        p()
        p(f"RUN {run}:{sums[0]['first_close']} .. {sums[0]['last_close']}, {sums[0]['closes']} closes, {sums[0]['days']} days")
        p("  lev   net/yr  fund/yr  fees/yr  fund-fees  basis/yr  liq/yr   bill  net-bill  under25 resets liqP liqS  "
          "rise-from-reset (dist at reset)  min headroom  notional/NAV")
        for s in sums:
            p(f"  {s['leverage']:>3g}x {s['net_ann']:>8.2%} {s['funding_ann']:>8.2%} {s['fees_ann']:>8.2%} "
              f"{s['funding_minus_fees_ann']:>9.2%} {s['basis_mtm_ann']:>9.2%} {s['liq_loss_ann']:>7.2%} {s['mean_bill']:>6.2%} "
              f"{s['net_minus_bill']:>8.2%} {s['closes_under_gate']:>8d} {s['resets']:>6d} {s['liquidations_primary']:>4d} "
              f"{s['liquidations_secondary']:>4d}  {s['rise_from_reset_to_high']:>6.2%} from {s['rise_reset_at']} "
              f"to {s['rise_high_hour']} ({s['distance_at_that_reset']:.2%})  {s['min_headroom']:>7.2%} {s['min_headroom_hour']}  "
              f"{s['mean_notional_to_nav']:.3f}")
        for s in sums:
            res = results[(run, s["leverage"])]
            p(f"  {s['leverage']:g}x NAV end {s['nav_end_before_close_fee']:.6f} -> {s['nav_end_after_close_fee']:.6f} after closing fee; "
              f"closes under 25%: {', '.join(res['breaches']) or 'none'}; liquidations: {', '.join(res['liq_events']) or 'none'}; "
              f"unmodelled costs (Felix, bridge, gas) that would erase the lead over the bill: {s['net_minus_bill']:.2%} of NAV a year")
    verdict, top = decide(summaries["post_launch"])
    p()
    p("DECISION (post-launch run, rule fixed in RULES.md)")
    if top:
        p(f"  top case by funding minus fees with no primary liquidation: {top['leverage']:g}x, funding-fees "
          f"{top['funding_minus_fees_ann']:.2%}, net {top['net_ann']:.2%}, mean bill {top['mean_bill']:.2%}")
    p(f"  recommendation: {verdict}")
    p()
    p(f"checks: {'all PASS' if not fails else 'FAIL: ' + '; '.join(fails)}")
    for name, text in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("\n".join(out))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=["fetch", "build"])
    a = ap.parse_args()
    if a.step == "fetch":
        fetch()
        return 0
    return build()


if __name__ == "__main__":
    sys.exit(main())
