"""The free option a pinned settlement price gives users of Post Fiat's NAVCoin reserve-redemption facility,
priced on a year of Coinbase 5-minute candles ending at one 4:00 PM ET close.

Run:    python build_facility_option.py                    (365 days ending Dec 11, 2026, 4:00 PM ET)
        python build_facility_option.py --date 2027-01-15  (another close; early closes not handled)
        python build_facility_option.py --offline          (rebuild from the archived candles in this folder)
Needs:  Python 3.9+ and internet access (not with --offline); standard library only. No API keys.
Writes: candles_<asset>_<date>.csv.gz (every 5-minute close used, with the fetch URL list in the manifest)
        candles_manifest_<date>.json (row counts, gaps, sha256 of each archive)
        candles_fetch_log_<date>.txt (every URL fetched)
        option_values_<date>.csv  (asset x price age x reservation window: option value, exercise rate, covering factors)
        reference_vectors_<date>.csv (the spec's integer issue and redemption quotes, recomputed)
and prints the tables and checks used in the memo.

The facility (postfiatl1v2 docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md at db159c4)
quotes NAVCoin orders off a finalized settlement-asset price P (sec. 11). A reservation pins that price until
expires_at_height (sec. 13.2) and execution recomputes from the pinned packets (sec. 13.3); expiry just releases
capacity (sec. 13.4). No reservation fee or maximum window is stated. A user who can see the live price can
therefore reserve, and execute only when the pinned price favors them: a free option on P.
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import time
import urllib.request
from fractions import Fraction

COINBASE = "https://api.exchange.coinbase.com/products/{p}/candles?granularity=300&start={s}&end={e}"
SPEC_SHA = "db159c4e1ab2c84f4ade3bad07a0671ba6effac1"
SPEC_URL = (f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{SPEC_SHA}/docs/deferred-plans/"
            "NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md")
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)"}
ASSETS = ("BTC-USD", "ETH-USD", "XRP-USD", "USDT-USD")
STEP = 300                       # 5-minute bars
DAYS = 365
AGES = {"5 min": 1, "15 min": 3, "1 h": 12, "4 h": 48, "24 h": 288}           # price age at the order, in bars
WINDOWS = {"none": 0, "5 min": 1, "1 h": 12, "4 h": 48, "24 h": 288}         # reservation window, in bars
BPS = 10_000
SPEC_EXAMPLE = {"Ai": 10_050, "Br": 9_995, "Hi": 10_000, "Ho": 10_000}       # sec. 11.5 pfBTC example
COVER_Q = (0.99, 0.999)
ALT_REDEEM_SPREADS_BP = (10, 25)  # sensitivity only; the spec's example is 5 bp
FETCHED = []


def http_json(url):
    FETCHED.append(url)
    last = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # public rate limits: back off and retry
            last = e
            time.sleep(1 + 2 * attempt)
    raise RuntimeError(f"{url} failed: {last}")


def http_text(url):
    FETCHED.append(url)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8")


def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


FETCH_LOG = []  # (retrieved_utc, url, rows returned)


def fetch_closes(product, start, end):
    """5-minute closes keyed by bar END time (Coinbase stamps bars by their start). Returns the closes, the number
    of duplicate bars seen across pages (overlap) and the number of bars outside the requested boundaries."""
    out, dups, outside = {}, 0, 0
    t = start - STEP
    while t < end:
        e = min(t + 299 * STEP, end - STEP)
        url = COINBASE.format(p=product, s=iso(t), e=iso(e))
        rows = http_json(url)
        FETCH_LOG.append((dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), url, len(rows)))
        for row in rows:
            ts, close = int(row[0]), row[4]
            if start - STEP <= ts <= end - STEP:
                if ts + STEP in out:
                    dups += 1
                out[ts + STEP] = repr(float(close))
            else:
                outside += 1
        t = e + STEP
        time.sleep(0.12)
    return out, dups, outside


# ---------------------------------------------------------------- the spec's integer quotes (sec. 11.2, 11.3)
def ceil_div(a, b):
    return -(-a // b)


def issue_settlement_in(q, n, p, ai, hi, dnav, dset):
    nav_value = ceil_div(q * n, dnav)
    issue_value = ceil_div(nav_value * ai, BPS)
    incoming_price = (p * hi) // BPS
    return ceil_div(issue_value * dset, incoming_price)


def redeem_settlement_out(q, n, p, br, ho, dnav, dset):
    nav_value = (q * n) // dnav
    redeem_value = (nav_value * br) // BPS
    outgoing_price = ceil_div(p * ho, BPS)
    return (redeem_value * dset) // outgoing_price


# ---------------------------------------------------------------- sliding max / min (monotonic deque)
def window_extreme(vals, w, use_max):
    """ext[i] = max (or min) of vals[i .. i + w]; None if any value in the window is missing."""
    from collections import deque
    n = len(vals)
    out = [None] * n
    dq = deque()
    missing = deque()
    for j in range(n):
        v = vals[j]
        if v is None:
            missing.append(j)
        else:
            while dq and ((vals[dq[-1]] <= v) if use_max else (vals[dq[-1]] >= v)):
                dq.pop()
            dq.append(j)
        i = j - w
        if i < 0:
            continue
        while dq and dq[0] < i:
            dq.popleft()
        while missing and missing[0] < i:
            missing.popleft()
        out[i] = None if missing else vals[dq[0]]
    return out


def quantile(sorted_vals, q):
    return sorted_vals[min(len(sorted_vals) - 1, int(q * (len(sorted_vals) - 1)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-11", help="regular US trading day, YYYY-MM-DD")
    ap.add_argument("--offline", action="store_true", help="read the archived candles instead of fetching")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    tag = day.isoformat()
    end = int(close_utc(day).timestamp())
    start = end - DAYS * 86400
    checks = []

    # ---------------- candles
    series, overlap = {}, {}
    manifest = {"close_utc": iso(end), "start_utc": iso(start),
                "boundaries": "bars whose END time is in [start_utc, close_utc]; Coinbase stamps bars by start, so "
                              "bar_end = Coinbase time + 300 s", "bar": "5 min close", "assets": {}}
    for prod in ASSETS:
        fn = f"candles_{prod.split('-')[0].lower()}_{tag}.csv.gz"
        if a.offline:
            with gzip.open(fn, "rt", newline="") as fh:
                closes = {int(r["bar_end_unix"]): r["close"] for r in csv.DictReader(fh)}
        else:
            closes, dups, outside = fetch_closes(prod, start, end)
            overlap[prod] = (dups, outside)
            buf = io.StringIO()
            w = csv.writer(buf, lineterminator="\n")
            w.writerow(["bar_end_unix", "bar_end_utc", "close"])
            for ts in sorted(closes):
                w.writerow([ts, iso(ts), closes[ts]])
            with open(fn, "wb") as fh:  # fixed gzip header (mtime 0) so archives are byte-identical across runs
                with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
                    gz.write(buf.getvalue().encode())
            with gzip.open(fn, "rt", newline="") as fh:  # round trip: the archive holds exactly what was fetched
                back = {int(r["bar_end_unix"]): r["close"] for r in csv.DictReader(fh)}
            checks.append((f"{prod}: archive {fn} reads back identical to the fetched closes ({len(back)} rows); "
                           f"{dups} duplicate bars across overlapping pages, {outside} bars outside the UTC boundaries, dropped",
                           back == closes))
        grid = list(range(start, end + 1, STEP))
        vals = [float(closes[t]) if t in closes else None for t in grid]
        gaps = sum(v is None for v in vals)
        series[prod] = vals
        manifest["assets"][prod] = {"file": fn, "rows": len(closes), "grid_points": len(grid), "gaps": gaps,
                                    "first_close": closes.get(start), "last_close": closes.get(end),
                                    "sha256": hashlib.sha256(open(fn, "rb").read()).hexdigest()}
        checks.append((f"{prod}: last 5-minute bar ends at the close {iso(end)} (close {closes.get(end)})", end in closes))
        checks.append((f"{prod}: {gaps} of {len(grid)} 5-minute points missing ({gaps / len(grid) * 100:.2f}%), skipped, not filled",
                       gaps / len(grid) < 0.01))
    manifest["fetch_log"] = f"candles_fetch_log_{tag}.txt (retrieval time, URL and rows returned per request; differs per run)"
    manifest["source"] = COINBASE.replace("{p}", "<PRODUCT>")

    # ---------------- the spec: example and formulas present at the pinned commit
    if not a.offline:
        spec = http_text(SPEC_URL)
        checks.append(("pinned spec has the sec. 11.2-11.3 quote rules, the sec. 11.5 pfBTC example and the sec. 13.2 "
                       "reservation fields used here",
                       all(s in spec for s in ("floor(P * Hi / BPS)", "ceil(P * Ho / BPS)", "issue multiplier  = 1.005",
                                               "redeem multiplier = 0.9995", "asset factors     = 1.0000 / 1.0000",
                                               "settlement price epoch and packet hash", "expires_at_height"))))
    else:
        spec = http_text(SPEC_URL)  # --offline skips the candle fetch only; the spec check still runs
        checks.append(("pinned spec has the sec. 11.2-11.3 quote rules, the sec. 11.5 pfBTC example and the sec. 13.2 "
                       "reservation fields used here",
                       all(s in spec for s in ("floor(P * Hi / BPS)", "ceil(P * Ho / BPS)", "issue multiplier  = 1.005",
                                               "redeem multiplier = 0.9995", "asset factors     = 1.0000 / 1.0000",
                                               "settlement price epoch and packet hash", "expires_at_height"))))
    # sec. 11.5: NAV $1.00, pfBTC $100,000; issue 100,000 NAVCoin -> 1.00500000 pfBTC; redeem -> 0.99950000 pfBTC
    q, n, p = 100_000 * 10 ** 6, 1 * 10 ** 8, 100_000 * 10 ** 8   # NAVCoin 6 dp (assumed), USD_1E8 prices, BTC 8 dp
    si = issue_settlement_in(q, n, p, SPEC_EXAMPLE["Ai"], SPEC_EXAMPLE["Hi"], 10 ** 6, 10 ** 8)
    so = redeem_settlement_out(q, n, p, SPEC_EXAMPLE["Br"], SPEC_EXAMPLE["Ho"], 10 ** 6, 10 ** 8)
    checks.append((f"spec sec. 11.5 example reproduces with the integer rules: issue pays {si / 1e8:.8f} pfBTC, "
                   f"redeem receives {so / 1e8:.8f} pfBTC", si == 100_500_000 and so == 99_950_000))
    vectors = []
    for (pq, pn, pp, ai, br, hi, ho) in [(100_000, 1.00, 100_000, 10_050, 9_995, 10_000, 10_000),
                                         (100_000, 1.00, 101_000, 10_050, 9_995, 10_000, 10_000),
                                         (100_000, 1.00, 99_000, 10_050, 9_995, 10_000, 10_000),
                                         (250_000, 1.0123, 46_699.5, 10_050, 9_995, 9_900, 10_100),
                                         (1, 1.00, 100_000, 10_050, 9_995, 10_000, 10_000)]:
        qa, na, pa = int(pq * 10 ** 6), round(pn * 10 ** 8), round(pp * 10 ** 8)
        s_in = issue_settlement_in(qa, na, pa, ai, hi, 10 ** 6, 10 ** 8)
        s_out = redeem_settlement_out(qa, na, pa, br, ho, 10 ** 6, 10 ** 8)
        # Exact rational values (no rounding) for the rounding-direction check.
        x_in = Fraction(qa * na, 10 ** 6) * ai / BPS * 10 ** 8 / (Fraction(pa * hi, BPS))
        x_out = Fraction(qa * na, 10 ** 6) * br / BPS * 10 ** 8 / (Fraction(pa * ho, BPS))
        vectors.append({"nav_qty": pq, "nav_usd": pn, "btc_usd": pp, "Ai": ai, "Br": br, "Hi": hi, "Ho": ho,
                        "issue_settlement_in_sats": s_in, "issue_exact_sats": f"{float(x_in):.6f}",
                        "redeem_settlement_out_sats": s_out, "redeem_exact_sats": f"{float(x_out):.6f}",
                        "issue_rounds_toward_reserve": s_in >= x_in and s_in - x_in < 2,
                        "redeem_rounds_toward_reserve": s_out <= x_out and x_out - s_out < 2})
    checks.append((f"integer rounding on all {len(vectors)} reference vectors runs toward the reserve: the issuer receives "
                   "at least, and pays out at most, the exact rational amount, each within 2 atoms",
                   all(v["issue_rounds_toward_reserve"] and v["redeem_rounds_toward_reserve"] for v in vectors)))

    # ---------------- option values
    # Redeem: user hands NAVCoin worth V, gets V*Br/(P0*Ho) of the asset, worth V*Br*P/(P0*Ho) at the live price P.
    #         Exercise only if that beats keeping the NAVCoin: payoff V*max(Br/Ho*R - 1, 0), R = P/P0.
    # Issue:  user pays V*Ai/(P0*Hi) of the asset, worth V*Ai*R/Hi: payoff V*max(1 - Ai/Hi*R, 0).
    # Price age a: the pinned P0 is a bars old when the user reserves. Window w: the user may execute at any
    # 5-minute close up to w bars later (best close taken). One order per start bar; orders overlap.
    ex = SPEC_EXAMPLE
    rows = []
    for prod in ASSETS:
        vals = series[prod]
        n_pts = len(vals)
        for wname, w in WINDOWS.items():
            hi_ = window_extreme(vals, w, True)
            lo_ = window_extreme(vals, w, False)
            for aname, ag in AGES.items():
                r_up, r_dn, r_end = [], [], []
                for k in range(n_pts - ag - w):
                    p0 = vals[k]
                    if p0 is None or hi_[k + ag] is None:
                        continue
                    r_up.append(hi_[k + ag] / p0)
                    r_dn.append(lo_[k + ag] / p0)
                    r_end.append(vals[k + ag + w] / p0)   # no foresight: decide at the window's end
                n_ord = len(r_up)
                red = [max(ex["Br"] / ex["Ho"] * r - 1, 0.0) for r in r_up]
                iss = [max(1 - ex["Ai"] / ex["Hi"] * r, 0.0) for r in r_dn]
                red_f = [max(ex["Br"] / ex["Ho"] * r - 1, 0.0) for r in r_end]
                iss_f = [max(1 - ex["Ai"] / ex["Hi"] * r, 0.0) for r in r_end]
                su, sd = sorted(r_up), sorted(r_dn)
                row = {"asset": prod, "price_age": aname, "window": wname, "orders": n_ord,
                       "redeem_option_bp": sum(red) / n_ord * BPS, "redeem_exercise_pct": sum(x > 0 for x in red) / n_ord * 100,
                       "issue_option_bp": sum(iss) / n_ord * BPS, "issue_exercise_pct": sum(x > 0 for x in iss) / n_ord * 100,
                       "redeem_option_floor_bp": sum(red_f) / n_ord * BPS, "issue_option_floor_bp": sum(iss_f) / n_ord * BPS}
                if w == 0:  # spread sensitivity: the same orders at wider redeem spreads (Ho = 1)
                    for spread_bp in ALT_REDEEM_SPREADS_BP:
                        br = 1 - spread_bp / BPS
                        row[f"redeem_option_at_{spread_bp}bp_spread"] = sum(max(br * r - 1, 0.0) for r in r_up) / n_ord * BPS
                for cq in COVER_Q:
                    # Smallest Ho (largest Hi) that keeps exercise to (1 - cq) of orders.
                    ho_cov = max(ex["Br"] * quantile(su, cq) / BPS, 1.0)
                    hi_cov = min(ex["Ai"] * quantile(sd, 1 - cq) / BPS, 1.0)
                    row[f"Ho_cover_{cq}"] = ho_cov
                    row[f"Hi_cover_{cq}"] = hi_cov
                    row[f"redeem_option_at_Ho_{cq}_bp"] = sum(max(ex["Br"] / BPS / ho_cov * r - 1, 0.0) for r in r_up) / n_ord * BPS
                    row[f"issue_option_at_Hi_{cq}_bp"] = sum(max(1 - ex["Ai"] / BPS / hi_cov * r, 0.0) for r in r_dn) / n_ord * BPS
                    # What the haircut costs an honest user who trades at a fresh price: the extra spread.
                    row[f"honest_redeem_cost_{cq}_bp"] = (1 - 1 / ho_cov) * BPS
                    row[f"honest_issue_cost_{cq}_bp"] = (1 / hi_cov - 1) * BPS
                rows.append(row)
    checks.append(("every option value is non-negative and falls (or stays) at the covering factors",
                   all(r["redeem_option_bp"] >= r["redeem_option_at_Ho_0.99_bp"] >= 0 and
                       r["issue_option_bp"] >= r["issue_option_at_Hi_0.99_bp"] >= 0 for r in rows)))
    checks.append(("a longer window never lowers the option (same asset and price age)",
                   all(r2["redeem_option_bp"] >= r1["redeem_option_bp"] - 1e-12 for r1 in rows for r2 in rows
                       if r1["asset"] == r2["asset"] and r1["price_age"] == r2["price_age"]
                       and list(WINDOWS).index(r2["window"]) == list(WINDOWS).index(r1["window"]) + 1)))

    # ---------------- write
    with open(f"candles_manifest_{tag}.json", "w", newline="\n") as fh:
        json.dump(manifest, fh, indent=1)
    if not a.offline:
        with open(f"candles_fetch_log_{tag}.txt", "w", newline="\n") as fh:
            fh.write("retrieved_utc\turl\trows\n")
            fh.writelines(f"{r}\t{u}\t{n}\n" for r, u, n in FETCH_LOG)
    # Issuer-facing bounds, each conditional on its grid cell: for every asset and reservation window, the longest
    # price age at which the spec's own spreads (5 bp out, 50 bp in) still exceed the mean option, and the fee a
    # reservation would need to price the option at the shortest age (5 min).
    red_spread, iss_spread = (BPS - ex["Br"]) / BPS * BPS, (ex["Ai"] - BPS) / BPS * BPS
    bounds = []
    for prod in ASSETS:
        for wname in WINDOWS:
            cell = [r for r in rows if r["asset"] == prod and r["window"] == wname]

            def longest_age(red_key, iss_key):
                out = "none"
                for r in cell:  # price ages in increasing order; stop at the first that breaks either spread
                    if r[red_key] <= red_spread and r[iss_key] <= iss_spread:
                        out = r["price_age"]
                    else:
                        break
                return out
            first = cell[0]
            bounds.append({"asset": prod, "window": wname,
                           "longest_age_inside_spreads_floor": longest_age("redeem_option_floor_bp", "issue_option_floor_bp"),
                           "longest_age_inside_spreads_upper": longest_age("redeem_option_bp", "issue_option_bp"),
                           "fee_to_zero_edge_5min_redeem_floor_bp": round(first["redeem_option_floor_bp"], 2),
                           "fee_to_zero_edge_5min_redeem_upper_bp": round(first["redeem_option_bp"], 2),
                           "fee_to_zero_edge_5min_issue_floor_bp": round(first["issue_option_floor_bp"], 2),
                           "fee_to_zero_edge_5min_issue_upper_bp": round(first["issue_option_bp"], 2)})
    # How many times its own value a covering haircut costs honest users (volatile assets, redeem side).
    ratios_all = [r["honest_redeem_cost_0.99_bp"] / r["redeem_option_bp"] for r in rows
                  if r["asset"] != "USDT-USD" and r["redeem_option_bp"] > 0]
    ratios_nowin = [r["honest_redeem_cost_0.99_bp"] / r["redeem_option_bp"] for r in rows
                    if r["asset"] != "USDT-USD" and r["window"] == "none" and AGES[r["price_age"]] <= 12]
    with open(f"parameter_bounds_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(bounds[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(bounds)
    cols = list(rows[0].keys())
    with open(f"option_values_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})
    with open(f"reference_vectors_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(vectors[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(vectors)

    # ---------------- print
    print(f"Window: {iso(start)} to {iso(end)} (365 days ending at the 4:00 PM ET close of {tag}); Coinbase 5-minute closes")
    for prod in ASSETS:
        m = manifest["assets"][prod]
        print(f"  {prod}: {m['rows']} closes, {m['gaps']} gaps; close at the pin {m['last_close']}; sha256 {m['sha256'][:16]}")
    print("\nSpec sec. 11.5 pfBTC example terms: issue 1.005, redeem 0.9995, asset factors 1.0000 / 1.0000 "
          f"(spread 50 bp in, 5 bp out)")
    print("\nFree option per order at the spec's example terms (bp of the order; mean over every 5-minute start). With a "
          "window, the floor decides at the window's end with no foresight, and the upper bound takes the best close in "
          "hindsight (exercise rate in brackets). With no window the two are equal.\n")
    print("| Asset | Price age | Window | Redeem: floor | Redeem: upper bound | Issue: floor | Issue: upper bound |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['asset']} | {r['price_age']} | {r['window']} | {r['redeem_option_floor_bp']:.2f} bp | "
              f"{r['redeem_option_bp']:.2f} bp ({r['redeem_exercise_pct']:.1f}%) | {r['issue_option_floor_bp']:.2f} bp | "
              f"{r['issue_option_bp']:.2f} bp ({r['issue_exercise_pct']:.1f}%) |")
    print("\nRedeem option with no window at wider redeem spreads (Ho = 1; sensitivity, not the spec's terms)\n")
    print("| Asset | Price age | At 5 bp (spec) | At 10 bp | At 25 bp |")
    print("|---|---|---|---|---|")
    for r in rows:
        if r["window"] == "none" and r["asset"] != "USDT-USD":
            print(f"| {r['asset']} | {r['price_age']} | {r['redeem_option_bp']:.2f} bp | {r['redeem_option_at_10bp_spread']:.2f} bp | "
                  f"{r['redeem_option_at_25bp_spread']:.2f} bp |")
    print("\nAsset factors that hold exercise to 1% of orders, and what they cost an honest user (bp per order)\n")
    print("| Asset | Price age | Window | Ho (redeem) | Honest redeem cost | Option left | Hi (issue) | Honest issue cost | Option left |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['asset']} | {r['price_age']} | {r['window']} | {r['Ho_cover_0.99']:.4f} | {r['honest_redeem_cost_0.99_bp']:.1f} | "
              f"{r['redeem_option_at_Ho_0.99_bp']:.3f} | {r['Hi_cover_0.99']:.4f} | {r['honest_issue_cost_0.99_bp']:.1f} | "
              f"{r['issue_option_at_Hi_0.99_bp']:.3f} |")
    print(f"\nHonest-user cost of the covering Ho divided by the redeem option it removes (BTC, ETH, XRP): "
          f"{min(ratios_all):.1f} to {max(ratios_all):.1f} times across the grid; {min(ratios_nowin):.1f} to "
          f"{max(ratios_nowin):.1f} times with no window and ages up to 1 h.")
    print("\nReference vectors (sec. 11.2-11.3 integer rules; NAVCoin 6 decimals assumed, prices USD_1E8, asset 8 decimals)\n")
    print("| NAVCoin qty | NAV | Asset price | Ai | Br | Hi | Ho | Issue: asset in (sats) | Exact | Redeem: asset out (sats) | Exact |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for v in vectors:
        print(f"| {v['nav_qty']:,} | {v['nav_usd']} | {v['btc_usd']:,} | {v['Ai']} | {v['Br']} | {v['Hi']} | {v['Ho']} | "
              f"{v['issue_settlement_in_sats']:,} | {v['issue_exact_sats']} | {v['redeem_settlement_out_sats']:,} | "
              f"{v['redeem_exact_sats']} |")
    print("\nBounds, each conditional on its row. Criterion: the spread one honest order pays (5 bp out, 50 bp in) covers "
          "the option one timed order takes. The option is already net of the spread, because the payoff uses Br and Ai. "
          "The fee that zeroes a timed order's edge is the whole option at that cell, shown at a 5-minute price age "
          "(floor / upper bound).\n")
    print("| Asset | Reservation window | Longest price age inside the spreads: floor / upper bound | "
          "Fee to zero the edge at 5 min age: redeem | Issue |")
    print("|---|---|---|---|---|")
    for b in bounds:
        print(f"| {b['asset']} | {b['window']} | {b['longest_age_inside_spreads_floor']} / {b['longest_age_inside_spreads_upper']} | "
              f"{b['fee_to_zero_edge_5min_redeem_floor_bp']:.2f} / {b['fee_to_zero_edge_5min_redeem_upper_bp']:.2f} bp | "
              f"{b['fee_to_zero_edge_5min_issue_floor_bp']:.2f} / {b['fee_to_zero_edge_5min_issue_upper_bp']:.2f} bp |")
    print("\nAssumptions and limits")
    print("- The NAVCoin's own NAV is held fixed (a dollar NAV): this isolates the settlement-asset leg. A NAVCoin whose NAV")
    print("  moves with the settlement asset, or a stale NAV epoch, changes the option.")
    print("- Value is per order and one-sided: the user exercises only when the pinned price favors them. No round trip or")
    print("  secondary market is assumed.")
    print("- 5-minute closes miss moves inside each bar, so the option is understated, more at short ages.")
    print("- Ages and windows are in time. The spec states no block interval, so no blocks are converted.")
    print("- Orders start at every 5-minute close and overlap, so the samples are not independent.")
    print("- The 1-hour quantiles were seen in a data check before the task card; nothing here is pre-registered.")
    print("\nOutput checksums (sha256; the fetch log is excluded because it records retrieval times)")
    for fn in ([manifest["assets"][p_]["file"] for p_ in ASSETS] +
               [f"option_values_{tag}.csv", f"reference_vectors_{tag}.csv", f"parameter_bounds_{tag}.csv"]):
        print(f"  {hashlib.sha256(open(fn, 'rb').read()).hexdigest()}  {fn}")
    print("\nChecks")
    for name, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'} {name}")


if __name__ == "__main__":
    main()
