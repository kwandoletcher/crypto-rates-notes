"""Capture, at one 4:00 PM ET close, the public option quotes a venue credit spread (VCS) snapshot needs:
COIN and IBKR put chains (Nasdaq's public option-chain API, 15-minute delayed) and BTC and ETH option books
(Deribit public API, live). Both sources serve live state only, so every response is archived raw with its
URL, the server's Date header and the local fetch time.

Usage:  python capture_vcs_quotes.py --date 2026-12-10 --out <folder>    (waits for the close; run it a few minutes before)
        python capture_vcs_quotes.py --rehearse --out <folder>            (runs now, for testing)

Timing: Deribit is read 2 s after the close (live book). Equity options stop trading at 4:00 PM ET and Nasdaq
delays quotes 15 minutes, so the chains are read at close + 20 min (primary) and close + 40 min (stability check).
Python 3 standard library only; no keys.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (rates research script)"
NASDAQ_CHAIN = ("https://api.nasdaq.com/api/quote/{t}/option-chain?assetclass=stocks&callput=put&money=all&type=all"
                "&limit=5000&fromdate={d0}&todate={d1}")
NASDAQ_INFO = "https://api.nasdaq.com/api/quote/{t}/info?assetclass=stocks"
DERIBIT_BOOK = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency={c}&kind=option"
DERIBIT_INDEX = "https://www.deribit.com/api/v2/public/get_index_price?index_name={i}"
TICKERS = ("COIN", "IBKR")
START_DELAY_S = 2
CHAIN_OFFSETS_MIN = (20, 40)


def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def fetch(url):
    """One GET, returning status, the server Date header and the raw body text. Retries transport errors and 5xx."""
    last = None
    for attempt in range(5):
        t0 = now_utc()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return {"url": url, "status": r.status, "server_date": r.headers.get("Date"), "fetched_utc": t0,
                        "body": r.read().decode("utf-8")}
        except urllib.error.HTTPError as e:
            last = {"url": url, "status": e.code, "server_date": e.headers.get("Date") if e.headers else None,
                    "fetched_utc": t0, "body": e.read().decode("utf-8", "replace")[:2000]}
            if e.code < 500:
                return last
        except Exception as e:  # timeouts and resets: back off and retry
            last = {"url": url, "status": None, "server_date": None, "fetched_utc": t0, "body": f"{type(e).__name__}: {e}"}
        time.sleep(3 * (attempt + 1))
    return last


def fetch_curl(url):
    """Nasdaq's API refuses Python's HTTP client (an "Access Denied" page) but serves curl with the same plain
    User-Agent, so Nasdaq reads go through curl. Same record shape as fetch()."""
    last = None
    for attempt in range(5):
        t0 = now_utc()
        try:
            r = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-D", "-", url], capture_output=True, timeout=90)
            raw = r.stdout.decode("utf-8", "replace")
            head, _, body = raw.partition("\r\n\r\n")
            status = int(head.split(" ")[1]) if head.startswith("HTTP/") else None
            date = next((l.split(":", 1)[1].strip() for l in head.split("\r\n") if l.lower().startswith("date:")), None)
            last = {"url": url, "status": status, "server_date": date, "fetched_utc": t0, "client": "curl", "body": body}
            if status == 200 or (status is not None and status < 500):
                return last
        except Exception as e:
            last = {"url": url, "status": None, "server_date": None, "fetched_utc": t0, "client": "curl",
                    "body": f"{type(e).__name__}: {e}"}
        time.sleep(3 * (attempt + 1))
    return last


def save(path, obj):
    tmp = path + ".tmp"
    for attempt in range(10):
        try:
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                json.dump(obj, f)
                f.write("\n")
            os.replace(tmp, path)
            return
        except OSError:
            time.sleep(1)
    raise RuntimeError(f"could not write {path}")


def wait_until(ts):
    while True:
        left = ts - time.time()
        if left <= 0:
            return
        time.sleep(min(left, 30))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-10")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rehearse", action="store_true", help="capture now instead of at the close")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    os.makedirs(a.out, exist_ok=True)
    close = close_utc(day).timestamp()
    if a.rehearse:
        close = time.time() - START_DELAY_S
        offsets = (0, 0)
        tag = "rehearsal"
    else:
        early = close - time.time()
        if early > 15 * 60:
            sys.exit(f"The close is {early / 60:.0f} minutes away. Start the capture within 15 minutes of it.")
        if time.time() > close + 10 * 60:
            sys.exit("More than 10 minutes past the close: the Deribit read would not be at the close. Not capturing.")
        offsets = CHAIN_OFFSETS_MIN
        tag = a.date
    path = os.path.join(a.out, f"vcs_quotes_{tag}.json")
    cap = {"close_utc": dt.datetime.fromtimestamp(close, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
           "rehearsal": a.rehearse, "user_agent": UA, "deribit": {}, "nasdaq": {}, "problems": []}

    wait_until(close + START_DELAY_S)
    for c in ("BTC", "ETH"):
        cap["deribit"][f"{c}_options"] = fetch(DERIBIT_BOOK.format(c=c))
        cap["deribit"][f"{c}_index"] = fetch(DERIBIT_INDEX.format(i=c.lower() + "_usd"))
        save(path, cap)

    d0, d1 = day.isoformat(), (day + dt.timedelta(days=400)).isoformat()
    for k, off in enumerate(offsets):
        wait_until(close + off * 60)
        snap = {}
        for t in TICKERS:
            snap[f"{t}_info"] = fetch_curl(NASDAQ_INFO.format(t=t))
            snap[f"{t}_puts"] = fetch_curl(NASDAQ_CHAIN.format(t=t, d0=d0, d1=d1))
            cap["nasdaq"][f"read_{k + 1}_close_plus_{off}min"] = snap
            save(path, cap)

    for src in ("deribit", "nasdaq"):
        for name, r in cap[src].items():
            items = r.items() if name.startswith("read_") else [(name, r)]
            for n2, resp in items:
                if resp.get("status") != 200:
                    cap["problems"].append(f"{src} {name} {n2}: status {resp.get('status')}")
    save(path, cap)
    size = os.path.getsize(path)
    print(f"Captured {path} ({size:,} bytes) at {now_utc()} UTC; problems: {cap['problems'] or 'none'}")
    if cap["problems"]:
        print("CAPTURE INCOMPLETE")
        sys.exit(2)


if __name__ == "__main__":
    main()
