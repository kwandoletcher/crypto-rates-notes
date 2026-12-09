"""Pendle stablecoin PT curve priced against Treasury bills and SOFR at the 4:00 PM ET close.

Run:    python build_pendle_curve.py                    (December 8, 2026, the published snapshot)
        python build_pendle_curve.py --bills treasury   (the same snapshot from public data only)
        python build_pendle_curve.py --date 2027-01-15  (any other US trading day)
Needs:  Python 3.9+ and internet access; standard library only.
Writes: pendle_curve_inputs_<date>.json (every fetched input with its URL)
        pendle_curve_<date>.csv (the curve table)
and prints the Markdown tables and checks used in the note.

Bills: for 2026-12-08 the script reads the TradingView closes from the raw bars archived in
tradingview_bills_2026-12-08.json (TradingView has no public API). With --bills treasury,
or on any date without an archive, it uses Treasury's daily coupon-equivalent bill rates
for that date, which are based on quotes near 3:30 PM ET.
"""
import argparse
import csv
import datetime as dt
import io
import json
import urllib.request

# Liquidity screen. Assumption: a $100K reference trade should be at most 10% of pool
# TVL (primary screen, $1M) or 40% (secondary screen, $250K). Pools under $250K are
# excluded from the curve and shown as indicative only.
TRADE_USD = 100_000
SCREENS = {"primary": 1_000_000, "secondary": 250_000}

# Pendle markets on Ethereum named in the task: (label, market address).
MARKETS = [
    ("PT-USDe Feb-2027", "0xf1f53912c156a8c06927746cb20ba11ecec526ce"),
    ("PT-USDe May-2027", "0x00b0d4645233b74fd84f39ea3df52bd0202a1448"),
    ("PT-USDe Aug-2027", "0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9"),
    ("PT-USDe Nov-2027", "0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b"),
    ("PT-sUSDe Feb-2027", "0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2"),
    ("PT-sUSDS May-2027", "0x50d24456ed009a1461a159a2b4dcd12adfe6a60b"),
]

PENDLE_MARKET = "https://api-v2.pendle.finance/core/v1/1/markets/{addr}"
PENDLE_HIST = (
    "https://api-v2.pendle.finance/core/v2/1/markets/{addr}/historical-data"
    "?time_frame=hour&timestamp_start={t}&timestamp_end={t}"
    "&fields=impliedApy,underlyingApy,tvl"
)
SOFR_URL = (
    "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json"
    "?startDate={start}&endDate={end}"
)
TSY_BILLS_CSV = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
    "&field_tdr_date_value={year}&page&_format=csv"
)

# Nominal bill terms in days. Assumption: the curve uses each bill's nominal term,
# not the exact days left on the specific on-the-run bill.
BILL_TERMS = [("8-week", 56), ("13-week", 91), ("17-week", 119), ("26-week", 182), ("52-week", 364)]
TSY_COLUMNS = {name: f"{name.split('-')[0]} WEEKS COUPON EQUIVALENT" for name, _ in BILL_TERMS}

# December 8, 2026: TradingView generic US bill yields (coupon-equivalent on the
# on-the-run bills). TradingView has no public API, so the raw 1-hour bars we pulled
# are archived next to this script in tradingview_bills_2026-12-08.json. Value = close
# of the last bar ending at or before the 21:00 UTC (4:00 PM ET) close; "last_print_et"
# is when that bar closed. Run with --bills treasury to use public data only.
TV_SYMBOLS = {"8-week": "TVC:US02MY", "13-week": "TVC:US03MY", "17-week": "TVC:US04MY",
              "26-week": "TVC:US06MY", "52-week": "TVC:US01Y"}
TV_ARCHIVE = "tradingview_bills_{tag}.json"


def tradingview_bills(tag, pin):
    """Read the archived TradingView bars, if this date has an archive."""
    try:
        with open(TV_ARCHIVE.format(tag=tag), encoding="utf-8") as f:
            bars = json.load(f)["bars"]
    except FileNotFoundError:
        return None
    out = {}
    for name, sym in TV_SYMBOLS.items():
        last = [b for b in bars[sym] if b["t"] + 3600 <= pin.timestamp()][-1]
        end_et = dt.datetime.fromtimestamp(last["t"] + 3600, dt.timezone.utc) - (pin - pin.replace(hour=16))
        out[name] = {"cey_pct": last["c"], "symbol": sym, "last_print_et": end_et.strftime("%I:%M %p").lstrip("0")}
    return out

HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)"}


def get(url):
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


def bill_apy(cey, days):
    """Coupon-equivalent bill yield (decimal) to annual effective yield."""
    if days <= 182:
        return (1 + cey * days / 365) ** (365 / days) - 1
    return (1 + cey / 2) ** 2 - 1


def sofr_apy(rate):
    """Overnight SOFR (decimal, ACT/360), compounded daily for a year at a flat rate."""
    return (1 + rate / 360) ** 365 - 1


def interp(points, x):
    """Linear interpolation on (days, value) points, sorted by days."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    raise ValueError(f"{x:.1f} days is outside the bill range")


def screen_label(tvl):
    if tvl >= SCREENS["primary"]:
        return "included"
    if tvl >= SCREENS["secondary"]:
        return "included (secondary screen only)"
    return "excluded (indicative only)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-08", help="US trading day, YYYY-MM-DD")
    ap.add_argument("--bills", choices=("tradingview", "treasury"), default="tradingview",
                    help="bill source: the archived TradingView closes (where an archive exists) or Treasury's public rates")
    args = ap.parse_args()
    day = dt.date.fromisoformat(args.date)
    tag = day.isoformat()
    pin = close_utc(day)
    pin_iso = pin.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    inputs = {"date": tag, "snapshot_utc": pin_iso, "markets": []}
    checks = []

    # Pendle: market terms plus the hourly record stamped at the close.
    for label, addr in MARKETS:
        meta_url, hist_url = PENDLE_MARKET.format(addr=addr), PENDLE_HIST.format(addr=addr, t=pin_iso)
        meta = json.loads(get(meta_url))
        results = json.loads(get(hist_url)).get("results") or []
        if not results:
            print(f"{label}: no Pendle record at {pin_iso}, left out")
            continue
        point = results[0]
        expiry = dt.datetime.strptime(meta["expiry"], "%Y-%m-%dT%H:%M:%S.000Z").replace(tzinfo=dt.timezone.utc)
        inputs["markets"].append({
            "label": label, "market": addr, "expiry_utc": meta["expiry"],
            "timestamp": point["timestamp"], "implied_apy": point["impliedApy"],
            "underlying_apy": point.get("underlyingApy"), "tvl_usd": point["tvl"],
            "days_to_expiry": (expiry - pin).total_seconds() / 86400,
            "source_url": hist_url, "terms_url": meta_url,
        })
        checks.append((f"{label} record is stamped at the close", point["timestamp"] == pin_iso))

    # SOFR: the latest rate published before the close, i.e. the prior business day's
    # rate, which the NY Fed publishes at about 8:00 AM ET.
    sofr_url = SOFR_URL.format(start=(day - dt.timedelta(days=10)).isoformat(), end=tag)
    if not inputs["markets"]:
        raise SystemExit(f"No Pendle records at {pin_iso}: the date is in the future or before these pools existed.")
    rows = [r for r in json.loads(get(sofr_url))["refRates"] if r["effectiveDate"] < tag]
    if not rows:
        raise SystemExit(f"No SOFR published in the 10 days before {tag}.")
    sofr = max(rows, key=lambda r: r["effectiveDate"])
    inputs["sofr"] = {"effective_date": sofr["effectiveDate"], "rate_pct": sofr["percentRate"], "source_url": sofr_url}
    checks.append((f"SOFR effective {sofr['effectiveDate']} is before {tag}", sofr["effectiveDate"] < tag))
    s_apy = sofr_apy(sofr["percentRate"] / 100)

    # Treasury's daily coupon-equivalent bill rates (quotes near 3:30 PM ET, published
    # after the close): the bill source for other dates, a cross-check for Dec 8.
    tsy_url = TSY_BILLS_CSV.format(year=day.year)
    tsy_rows = list(csv.DictReader(io.StringIO(get(tsy_url))))
    tsy = next((r for r in tsy_rows if r["Date"] == day.strftime("%m/%d/%Y")), None)
    if tsy is None:
        raise SystemExit(f"No Treasury bill rates for {tag}: not a US trading day, or not published yet.")
    recorded = tradingview_bills(tag, pin) if args.bills == "tradingview" else None
    bills = []
    for name, days in BILL_TERMS:
        tsy_cey = float(tsy[TSY_COLUMNS[name]])
        if recorded:
            rec = recorded[name]
            bills.append({"bill": name, "days": days, "cey_pct": rec["cey_pct"], "source": f"TradingView {rec['symbol']}",
                          "last_print_et": rec["last_print_et"]})
            diff_bp = (rec["cey_pct"] - tsy_cey) * 100
            checks.append((f"{name} TradingView vs Treasury coupon-equivalent within 3 bp ({diff_bp:+.1f} bp)", abs(diff_bp) <= 3))
        else:
            bills.append({"bill": name, "days": days, "cey_pct": tsy_cey, "source": "Treasury daily bill rates",
                          "last_print_et": "3:30 PM (quote time)"})
    inputs["bills"] = bills
    inputs["treasury_bill_rates_url"] = tsy_url
    curve_pts = [(b["days"], bill_apy(b["cey_pct"] / 100, b["days"])) for b in bills]

    table = []
    for m in inputs["markets"]:
        days, tvl = m["days_to_expiry"], m["tvl_usd"]
        t_apy = interp(curve_pts, days)
        row = {
            "market": m["label"], "expiry": m["expiry_utc"][:10], "days": round(days, 1),
            "implied_apy_pct": round(m["implied_apy"] * 100, 3),
            "underlying_apy_pct": None if not m["underlying_apy"] else round(m["underlying_apy"] * 100, 3),
            "tvl_usd": round(tvl), "trade_pct_of_tvl": round(100 * TRADE_USD / tvl, 1),
            "bill_apy_pct": round(t_apy * 100, 3),
            "spread_bill_bp": round((m["implied_apy"] - t_apy) * 10000, 1),
            "sofr_apy_pct": round(s_apy * 100, 3),
            "spread_sofr_bp": round((m["implied_apy"] - s_apy) * 10000, 1),
            "fixed_minus_floating_bp": None if not m["underlying_apy"] else round((m["implied_apy"] - m["underlying_apy"]) * 10000, 1),
            "screen": screen_label(tvl),
        }
        table.append(row)
        checks.append((f"{m['label']} maturity inside the bill range", curve_pts[0][0] <= days <= curve_pts[-1][0]))
        recomputed = (row["implied_apy_pct"] - row["bill_apy_pct"]) * 100
        checks.append((f"{m['label']} spread recomputes from the rounded table values (within 0.2 bp)", abs(recomputed - row["spread_bill_bp"]) <= 0.2))

    with open(f"pendle_curve_inputs_{tag}.json", "w", encoding="utf-8", newline="\r\n") as f:  # CRLF on every OS, as published
        json.dump(inputs, f, indent=2)
    with open(f"pendle_curve_{tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0].keys()))
        w.writeheader()
        w.writerows(table)

    print(f"Snapshot {pin_iso} (4:00 PM ET, {tag}) | SOFR {sofr['percentRate']:.2f}% effective {sofr['effectiveDate']} = {s_apy*100:.3f}% annual effective")
    print("\n| Pool | Market address | Expiry | Record stamp (UTC) | Implied APY | Underlying APY | TVL |\n|---|---|---|---|---|---|---|")
    for m in sorted(inputs["markets"], key=lambda m: m["days_to_expiry"]):
        und = "0 (no yield)" if not m["underlying_apy"] else f"{m['underlying_apy']*100:.3f}%"
        print(f"| {m['label']} | `{m['market']}` | {m['expiry_utc'][:10]} | {m['timestamp'][:16]} | {m['implied_apy']*100:.3f}% | {und} | ${m['tvl_usd']:,.0f} |")
    print("\n| Bill | Days | Coupon-equivalent | Annual effective | Source | Last print |\n|---|---|---|---|---|---|")
    for b, (_, a) in zip(bills, curve_pts):
        print(f"| {b['bill']} | {b['days']} | {b['cey_pct']:.3f}% | {a*100:.3f}% | {b['source']} | {b['last_print_et']} ET |")
    print("\n| Pool | Days | PT fixed yield | Floating yield | TVL | $100K as % of TVL | Bill (interp.) | Spread to bill | Spread to SOFR | Fixed minus floating | Screen |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(table, key=lambda r: r["days"]):
        flo = "n/a" if r["underlying_apy_pct"] is None else f"{r['underlying_apy_pct']:.2f}%"
        fmf = "n/a" if r["fixed_minus_floating_bp"] is None else f"{r['fixed_minus_floating_bp']:+.0f} bp"
        print(f"| {r['market']} | {r['days']} | {r['implied_apy_pct']:.2f}% | {flo} | ${r['tvl_usd']:,} | {r['trade_pct_of_tvl']}% | {r['bill_apy_pct']:.2f}% | {r['spread_bill_bp']:+.1f} bp | {r['spread_sofr_bp']:+.1f} bp | {fmf} | {r['screen']} |")
    print("\nChecks")
    for name, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'}: {name}")


if __name__ == "__main__":
    main()
