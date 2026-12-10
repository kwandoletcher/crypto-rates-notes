"""Aave v3 USDC, Spark Lend USDC and Sky sUSDS yields net of Nexus Mutual cover, against the 3-month bill,
pinned to the 4:00 PM ET close.

Two steps, because Nexus quotes are live only:
  python build_nexus_cover_net.py capture [--date 2026-12-10]   run at the close; archives the raw Nexus API
                                                                 responses (quotes, capacity, products) with fetch times
  python build_nexus_cover_net.py build   [--date 2026-12-10]   reads Ethereum at the close block and at each quote's
                                                                 block, recomputes every quoted premium from the staking
                                                                 pools' on-chain prices, and writes the tables
  Add --rehearse to either step to pin to the capture's start time instead of the 4:00 PM ET close.
Needs:  Python 3.9+ and internet access; standard library only. No API keys.
Writes: nexus_capture_<date>.json   (capture: every Nexus API response, raw, with HTTP status and fetch time)
        nexus_static_<date>.json    (capture: /v2/products and /v2/product-types, raw)
        nexus_inputs_<date>.json    (build: close-block reads first, then every pool-price read, each with block,
                                     contract, calldata and raw hex; every URL fetched)
        nexus_cover_net_<date>.csv  (build: cover-net yield and bill spread for every accepted quote)

Every input is public. Nexus quotes come from api.nexusmutual.io (no account). Rates and pool prices are read from
Ethereum contracts through free public nodes. The bill is Treasury's daily 13-week coupon-equivalent rate.
"""
import argparse
import csv
import datetime as dt
import email.utils
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request

RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
NEXUS_API = "https://api.nexusmutual.io/v2"
NEXUS_IPFS = "https://api.nexusmutual.io/ipfs/{cid}"
TSY_BILLS_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                 "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
                 "&field_tdr_date_value={year}&page&_format=csv")
HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)", "Content-Type": "application/json"}
YEAR_S = 365 * 86400
DAY_S = 86400
USDC_ID = 6            # Nexus cover-asset id for USDC; bit 6 of a product's coverAssets bitmap
PERIODS = (90, 365)    # cover terms, days
LADDER_USD = (100_000, 250_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 20_000_000)
RESOLUTION_USD = 10_000  # bisection stops when first refused - last accepted <= this

# Ethereum contracts
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
SPARK_POOL = "0xC13e21B648A5Ee794902342038FF3aDAB66BE987"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
SUSDS = "0xa3931d71877c0e7a3148cb7eb4463524fec27fbd"
COVER_PRODUCTS = "0xcafead81a2c2508e7344155eB0DA67a3a487AA8d"   # NexusMutual/smart-contracts deployments/src/addresses.json
STAKING_PRODUCTS = "0xcafea573fBd815B5f59e8049E71E554bde3477E4"
SEL = {"getReserveData(address)": "0x35ea6a75", "ssr()": "0x03607ceb",
       "getProduct(uint256)": "0xb9db15b4", "getProduct(uint256,uint256)": "0x24f346ab",
       "totalSupply()": "0x18160ddd", "balanceOf(address)": "0x70a08231", "getAverageStableRate()": "0x90f6fcf2",
       "getVirtualUnderlyingBalance(address)": "0x6fb07f96",
       # calculateInterestRates((uint256,uint256,uint256,uint256,uint256,address,bool,uint256)): Aave v3.2+ (virtual balance)
       "calculateInterestRates_v32": "0xb90db31b",
       # calculateInterestRates((uint256,uint256,uint256,uint256,uint256,uint256,uint256,address,address)): Aave v3.0, as Spark Lend runs
       "calculateInterestRates_v30": "0xa5898709"}
# Nexus constants, from contracts/modules/cover/Cover.sol and contracts/modules/staking/StakingProducts.sol
PRICE_CHANGE_PER_DAY = 200       # bp per day that a bumped price decays toward the target
DEFAULT_MIN_PRICE = 100          # bp; used when a product's minPrice is 0
PRICE_DENOMINATOR = 10_000
COMMISSION_DENOMINATOR = 10_000

# What each product covers. Each row: Nexus product id -> the yield it protects and how.
PRODUCTS = {
    97: {"leg": "Aave v3 USDC", "rate": "aave", "peril": "protocol failure (Single Protocol Cover)"},
    115: {"leg": "Spark Lend USDC", "rate": "spark", "peril": "protocol failure (Single Protocol Cover)"},
    261: {"leg": "Sky sUSDS", "rate": "susds", "peril": "USDS depeg (Crypto Cover; sUSDS listed in the annex)"},
}
SKY_PROTOCOL_ID = 45  # Sky Protocol cover: checked for a USDC cover asset, not priced
ATOKENS = {"aave": "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c", "spark": "0x377c3bd93f2a2984e1e7be6a5c22c525ed4a4815"}
# Cover wording (IPFS CIDs from the product-type and product metadata). Fetched and hashed at build time.
WORDING = {
    "Protocol Cover T&C (product type 0)": "QmQQ88vaZkgEY9qXKPtq7Se6caSjB2RTqF1GAnBLW1k8EY",
    "Aave v3 annex (product 97)": "QmWAdgxbaPGj6umcoZJk5xwc8K5rxZRSFx5DSyMxNfSkuJ",
    "Crypto Cover T&C (product type 21)": "QmPczDAzeBtV3r5b1YEbxod7ukCTk4YBt1DHN2uXNJ58SJ",
    "Sky USDS Depeg annex (product 261)": "QmT5B6YuUD4hL4tEKUtcqnuzkrJKrFRfXpexCyyGrNm9QN",
}

LOG = []      # every on-chain read
FETCHED = []  # every URL fetched (build step)
_TS = {}


# ---------------------------------------------------------------- plumbing
def http_raw(url, body=None, timeout=60):
    """Return (status, text). HTTP errors are returned, not raised: a refused quote is data."""
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # timeout, reset, DNS
        return None, f"{type(e).__name__}: {e}"


def http_json(url, body=None):
    if body is None:
        FETCHED.append(url)
    status, text = http_raw(url, body)
    if status != 200:
        raise RuntimeError(f"HTTP {status} from {url}: {text[:200]}")
    return json.loads(text)


def http_bytes(url):
    FETCHED.append(url)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


class Revert(Exception):
    pass


def rpc(method, params):
    last = None
    for attempt in range(6):
        for url in RPC_URLS:
            try:
                r = http_json(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
                if "result" in r:
                    return r["result"]
                err = r.get("error") or {}
                if "revert" in str(err.get("message", "")).lower():
                    raise Revert(err.get("message"))
                last = err
            except Revert:
                raise
            except Exception as e:  # rate limits and timeouts on free nodes: back off and retry
                last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{method} failed on every node: {last}")


def block_ts(b):
    if b not in _TS:
        _TS[b] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
    return _TS[b]


def block_at(ts):
    """Last block with timestamp <= ts, checked against the next block."""
    b = http_json(BLOCK_HINT.format(ts=ts))["height"]
    while block_ts(b) > ts:
        b -= 1
    while block_ts(b + 1) <= ts:
        b += 1
    return b


def utc(ts, fmt="%Y-%m-%d %H:%M:%S"):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime(fmt)


def call(label, to, data, block):
    entry = {"label": label, "block": block, "block_time_utc": utc(block_ts(block)), "contract": to, "calldata": data}
    entry["raw"] = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    LOG.append(entry)
    return entry["raw"]


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def arg(x):
    return (x.lower().replace("0x", "") if isinstance(x, str) else hex(x)[2:]).rjust(64, "0")


def addr(word):
    return "0x" + hex(word)[2:].rjust(40, "0")


def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def apy_from_apr(apr):
    return (1 + apr / YEAR_S) ** YEAR_S - 1


def bill_apy(cey, days=91):
    return (1 + cey * days / 365) ** (365 / days) - 1


def sha256(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- capture (run at the close)
REFUSAL = "Not enough capacity for the cover amount"  # the API's refusal: HTTP 400 with this message
START_DELAY_S = 2  # start 2 s after the close, so a local clock running slightly fast can't quote before it


def quote_url(api, pid, usd, period):
    return f"{api}/quote?productId={pid}&amount={usd * 10**6}&period={period}&coverAsset={USDC_ID}&paymentAsset={USDC_ID}"


def classify(status, text):
    """accepted / refused / error. Only the API's capacity message counts as a refusal; anything else is an error."""
    if status == 200:
        try:
            return "accepted" if "quote" in json.loads(text) else "error"
        except ValueError:
            return "error"
    if status == 400 and REFUSAL in text:
        return "refused"
    return "error"


def capture(day, rehearse, out_dir, api=NEXUS_API, timeout=30, force=False):
    tag = day.isoformat()
    path = f"{out_dir}/nexus_capture_{tag}.json"
    if os.path.exists(path) and not force:
        raise SystemExit(f"{path} exists. Pass --force to overwrite it.")
    pin = int(time.time()) if rehearse else int(close_utc(day).timestamp())
    if not rehearse:
        wait = pin + START_DELAY_S - time.time()
        if wait > 600:
            raise SystemExit(f"The close is {wait / 60:.0f} minutes away. Start the capture within 10 minutes of it.")
        if wait > 0:
            print(f"Waiting {wait:.0f} s for the close ({utc(pin)} UTC)...", flush=True)
            time.sleep(wait)
        if time.time() - pin > 900:
            raise SystemExit("More than 15 minutes past the close: the quotes would not be close quotes. Not captured.")
    doc = {"date": tag, "rehearsal": rehearse, "pin_unix": pin, "pin_utc": utc(pin), "api": api,
           "note": ("Raw Nexus API responses, verbatim, written after every response. A quote is accepted on HTTP 200 with a "
                    f"'quote' body and refused only on HTTP 400 with '{REFUSAL}'; anything else (timeout, 429, 5xx) is an error, "
                    "retried, and never counted as a refusal. 'server_date' is the API's own Date header."),
           "entries": [], "pairs": {}}

    def save():
        tmp = path + ".tmp"
        for attempt in range(10):  # a sync client or scanner can hold the file for a moment: retry, never crash mid-capture
            try:
                with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(doc, f, indent=1)
                os.replace(tmp, path)
                return
            except OSError:
                time.sleep(0.2)
        print("warning: could not save the capture file this time; the next save will retry", flush=True)

    def fetch(kind, url, **meta):
        for attempt in range(1, 5):
            t0 = time.time()
            req = urllib.request.Request(url, headers=HEADERS)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    status, text, date = resp.status, resp.read().decode("utf-8"), resp.headers.get("Date")
            except urllib.error.HTTPError as e:
                status, text, date = e.code, e.read().decode("utf-8", "replace"), e.headers.get("Date")
            except Exception as e:  # timeout, reset, DNS: logged and retried
                status, text, date = None, f"{type(e).__name__}: {e}", None
            outcome = classify(status, text) if kind == "quote" else ("ok" if status == 200 else "error")
            doc["entries"].append({"kind": kind, "url": url, "fetched_utc": utc(t0) + f".{int(t0 % 1 * 1000):03d}",
                                   "fetched_unix": round(t0, 3), "server_date": date, "http_status": status,
                                   "outcome": outcome, "attempt": attempt, "body": text, **meta})
            save()
            if outcome != "error":
                return outcome
            time.sleep(attempt)
        return "error"

    def usdc_capacity(pid, period):
        for e in reversed(doc["entries"]):
            if e["kind"] == "capacity" and e["product"] == pid and e["period"] == period and e["http_status"] == 200:
                return next((int(a["amount"]) / 1e6 for a in json.loads(e["body"])["availableCapacity"] if a["assetId"] == USDC_ID), None)
        return None

    def bracket(pid, period, run):
        if fetch("capacity", f"{api}/capacity/{pid}?period={period}", product=pid, period=period, run=run) == "error":
            return None, None, "capacity fetch failed"
        ok_usd, bad_usd = None, None
        for usd in LADDER_USD:  # ladder up to the first refusal
            r = fetch("quote", quote_url(api, pid, usd, period), product=pid, period=period, usd=usd, run=run)
            if r == "error":
                return ok_usd, bad_usd, f"quote error at ${usd:,}"
            if r == "accepted":
                ok_usd = usd
            else:
                bad_usd = usd
                break
        if ok_usd is None or bad_usd is None:
            return ok_usd, bad_usd, "ladder did not bracket"
        while bad_usd - ok_usd > RESOLUTION_USD:  # bisect to the largest size the API will quote
            mid = (ok_usd + bad_usd) // 2 // 1000 * 1000
            r = fetch("quote", quote_url(api, pid, mid, period), product=pid, period=period, usd=mid, run=run)
            if r == "error":
                return ok_usd, bad_usd, f"quote error at ${mid:,}"
            if r == "accepted":
                ok_usd = mid
            else:
                bad_usd = mid
        cap = usdc_capacity(pid, period)
        if cap is None or not ok_usd <= cap < bad_usd:
            return ok_usd, bad_usd, f"bracket ${ok_usd:,}-${bad_usd:,} disagrees with /v2/capacity {cap}"
        return ok_usd, bad_usd, None

    problems = []
    for pid in PRODUCTS:
        for period in PERIODS:
            for run in (1, 2):  # one redo if the pair failed or disagreed with the capacity endpoint
                lo, hi, err = bracket(pid, period, run)
                doc["pairs"][f"{pid}/{period}"] = {"run": run, "last_accepted_usd": lo, "first_refused_usd": hi, "problem": err}
                save()
                if err is None:
                    break
            if err:
                problems.append(f"product {pid} {period}d: {err}")
    for period in PERIODS:  # Sky Protocol: capacity, and one quote to document what the API says for a USDC cover
        fetch("capacity", f"{api}/capacity/{SKY_PROTOCOL_ID}?period={period}", product=SKY_PROTOCOL_ID, period=period, run=1)
    fetch("quote", quote_url(api, SKY_PROTOCOL_ID, 1_000_000, 365), product=SKY_PROTOCOL_ID, period=365, usd=1_000_000, run=1)
    doc["started_utc"], doc["finished_utc"] = doc["entries"][0]["fetched_utc"], doc["entries"][-1]["fetched_utc"]
    doc["problems"] = problems
    save()
    static = {}
    for name in ("products", "product-types"):
        status, text = http_raw(f"{api}/{name}")
        static[name] = {"url": f"{api}/{name}", "http_status": status, "fetched_utc": utc(time.time()), "body": text}
    with open(f"{out_dir}/nexus_static_{tag}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(static, f, indent=1)
    print(f"Captured {len(doc['entries'])} responses from {doc['started_utc']} to {doc['finished_utc']} UTC -> {path}")
    for k, v in doc["pairs"].items():
        print(f"  {k}: largest accepted {v['last_accepted_usd']}, first refused {v['first_refused_usd']}, run {v['run']}"
              + (f", PROBLEM: {v['problem']}" if v["problem"] else ""))
    if problems or any(v["http_status"] != 200 for v in static.values()):
        print("CAPTURE INCOMPLETE. Rerun with --force within 15 minutes of the close:", "; ".join(problems) or "static files failed")
        return 2
    return 0


# ---------------------------------------------------------------- build
def reserve_rate(name, pool, block, key):
    w = words(call(f"{name} getReserveData(USDC)", pool, SEL["getReserveData(address)"] + arg(USDC), block))
    apr = w[2] / 1e27
    return {"apr": apr, "apy": apy_from_apr(apr), "atoken": addr(w[8]), "decode_ok": addr(w[8]) == ATOKENS[key], "_w": w}


def deposit_model(name, pool, w, block, encoding, sizes):
    """Supply rate after a deposit of each size, from the reserve's own interest-rate strategy at the close block.
    Aave v3 takes the v3.2+ parameters (virtual balance); Spark Lend takes the v3.0 parameters (stable debt, aToken).
    The rate at a zero deposit must reproduce the stored liquidity rate (checked in build)."""
    cfg = w[0]
    rf, atoken, sdebt, vdebt, strategy, unbacked = cfg >> 64 & 0xFFFF, addr(w[8]), addr(w[9]), addr(w[10]), addr(w[11]), w[13]
    debt = words(call(f"{name} variable debt totalSupply()", vdebt, SEL["totalSupply()"], block))[0]
    supply = words(call(f"{name} aToken totalSupply()", atoken, SEL["totalSupply()"], block))[0]
    if encoding == "v32":
        cash = words(call(f"{name} getVirtualUnderlyingBalance(USDC)", pool, SEL["getVirtualUnderlyingBalance(address)"] + arg(USDC), block))[0]
        params = lambda T: arg(unbacked) + arg(T) + arg(0) + arg(debt) + arg(rf) + arg(USDC) + arg(1) + arg(cash)
    else:
        cash = words(call(f"{name} USDC balanceOf(aToken)", USDC, SEL["balanceOf(address)"] + arg(atoken), block))[0]
        sdebt_total = words(call(f"{name} stable debt totalSupply()", sdebt, SEL["totalSupply()"], block))[0]
        avg_stable = words(call(f"{name} stable debt getAverageStableRate()", sdebt, SEL["getAverageStableRate()"], block))[0]
        params = lambda T: (arg(unbacked) + arg(T) + arg(0) + arg(sdebt_total) + arg(debt) + arg(avg_stable) + arg(rf)
                            + arg(USDC) + arg(atoken))
    after = {}
    for usd in [0] + sorted(set(sizes)):
        raw = call(f"{name} calculateInterestRates deposit +${usd:,}", strategy,
                   SEL[f"calculateInterestRates_{encoding}"] + params(usd * 10 ** 6), block)
        after[usd] = words(raw)[0] / 1e27
    return {"strategy": strategy, "encoding": encoding, "reserve_factor_bp": rf, "active": bool(cfg >> 56 & 1),
            "frozen": bool(cfg >> 57 & 1), "paused": bool(cfg >> 60 & 1), "supply_cap_usdc": cfg >> 116 & (2 ** 36 - 1),
            "supply_usdc": supply / 1e6, "borrow_usdc": debt / 1e6, "cash_usdc": cash / 1e6, "utilization": debt / supply,
            "apr_after_deposit": {str(k): v for k, v in after.items()}, "apy_after_deposit": {str(k): apy_from_apr(v) for k, v in after.items()}}


def susds_rate(block):
    ssr = int(call("sUSDS ssr()", SUSDS, SEL["ssr()"], block), 16)
    return {"ssr": ssr, "apy": (ssr / 1e27) ** YEAR_S - 1}


def cover_product(pid, block):
    w = words(call(f"CoverProducts getProduct({pid})", COVER_PRODUCTS, SEL["getProduct(uint256)"] + arg(pid), block))
    return {"productType": w[0], "minPrice": w[1], "coverAssets": w[3], "initialPriceRatio": w[4],
            "isDeprecated": bool(w[6]), "useFixedPrice": bool(w[7]), "usdc": bool(w[3] >> USDC_ID & 1)}


def pool_product(pool, pid, block):
    w = words(call(f"StakingProducts getProduct(pool {pool}, product {pid})", STAKING_PRODUCTS,
                   SEL["getProduct(uint256,uint256)"] + arg(pool) + arg(pid), block))
    return {"lastEffectiveWeight": w[0], "targetWeight": w[1], "targetPrice": w[2], "bumpedPrice": w[3], "bumpedPriceUpdateTime": w[4]}


def base_price(pp, min_price, ts):
    """StakingProducts.getBasePrice with the product floor applied, as Cover passes it: max(target, bumped - decay)."""
    target = max(pp["targetPrice"], min_price)
    drop = PRICE_CHANGE_PER_DAY * (ts - pp["bumpedPriceUpdateTime"]) // DAY_S
    return target if pp["bumpedPrice"] < target + drop else pp["bumpedPrice"] - drop


def price_branch(pp, min_price, ts):
    """Which branch of base_price applied: the target price, or the bumped price still decaying toward it."""
    target = max(pp["targetPrice"], min_price)
    drop = PRICE_CHANGE_PER_DAY * (ts - pp["bumpedPriceUpdateTime"]) // DAY_S
    return "target" if pp["bumpedPrice"] < target + drop else "decaying bumped price"


def build(day, rehearse, out_dir):
    tag = day.isoformat()
    with open(f"{out_dir}/nexus_capture_{tag}.json", encoding="utf-8") as f:
        cap = json.load(f)
    with open(f"{out_dir}/nexus_static_{tag}.json", encoding="utf-8") as f:
        static = json.load(f)
    if cap["rehearsal"] != rehearse:
        raise SystemExit("The capture file's rehearsal flag does not match this run.")
    pin = cap["pin_unix"]
    b0 = block_at(pin)
    t0 = block_ts(b0)
    checks = []

    # Close-block reads first: the three rates and the cover products.
    rates = {"aave": reserve_rate("Aave v3", AAVE_POOL, b0, "aave"), "spark": reserve_rate("Spark Lend", SPARK_POOL, b0, "spark"),
             "susds": susds_rate(b0)}
    prods = {pid: cover_product(pid, b0) for pid in list(PRODUCTS) + [SKY_PROTOCOL_ID]}
    ptypes = {int(t["id"]): t for t in json.loads(static["product-types"]["body"])}
    api_products = {int(p["id"]): p for p in json.loads(static["products"]["body"])}

    # Bill: Treasury's 13-week coupon-equivalent rate dated the close day (quoted ~3:30 PM ET, published after the close).
    csv_text = http_bytes(TSY_BILLS_CSV.format(year=day.year)).decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    bill_row = next((r for r in rows if dt.datetime.strptime(r["Date"], "%m/%d/%Y").date() <= day), None)
    bill_line = next((ln for ln in csv_text.splitlines() if bill_row and ln.startswith(bill_row["Date"])), "")
    if bill_row is None:
        raise SystemExit("No Treasury bill rate on or before the date.")
    if bill_row["Date"] != day.strftime("%m/%d/%Y") and not rehearse:
        raise SystemExit(f"Treasury has not published {tag} yet (latest {bill_row['Date']}). Rerun after it does.")
    cey = float(bill_row["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill = bill_apy(cey)

    # Quotes: group by product and term; recompute every accepted premium from on-chain pool prices.
    blocks = {}
    rows_out, recon = [], []
    exact_gap_bp, compounding_bp = [], []
    by_pair = {}
    final_run = {k: v["run"] for k, v in cap["pairs"].items()}  # a pair that was redone is read from its last run only
    for e in cap["entries"]:
        if e["kind"] != "quote" or e["product"] not in PRODUCTS or e["run"] != final_run[f"{e['product']}/{e['period']}"]:
            continue
        if classify(e["http_status"], e["body"]) != e["outcome"]:
            raise SystemExit(f"Recorded outcome disagrees with the raw response: {e['url']}")
        pair = by_pair.setdefault((e["product"], e["period"]), {"ok": [], "bad": []})
        if e["outcome"] == "accepted":
            pair["ok"].append((e["usd"], e, json.loads(e["body"])["quote"]))
        elif e["outcome"] == "refused":
            pair["bad"].append((e["usd"], e, json.loads(e["body"])["message"]))
    for (pid, period), pair in sorted(by_pair.items()):
        info = PRODUCTS[pid]
        prod = prods[pid]
        min_price = prod["minPrice"] or DEFAULT_MIN_PRICE
        commission = int(ptypes[prod["productType"]]["commissionRatio"])
        for usd, e, q in sorted(pair["ok"], key=lambda x: x[0]):
            ts = int(e["fetched_unix"])
            if ts not in blocks:
                blocks[ts] = block_at(ts)
            bq = blocks[ts]
            parts = []
            for a in q["poolAllocationRequests"]:
                pool = int(a["poolId"])
                pp = pool_product(pool, pid, bq)
                price = base_price(pp, min_price, ts)
                amt = int(a["coverAmountInAsset"]) / 1e6
                parts.append({"pool": pool, "usd": amt, "price_bp": price, "branch": price_branch(pp, min_price, ts),
                              "premium": amt * price / PRICE_DENOMINATOR * period / 365})
            recomputed = sum(p["premium"] for p in parts)
            quoted = int(q["premiumInAsset"]) / 1e6
            gap = recomputed - quoted
            recon.append({"product": pid, "period": period, "usd": usd, "quote_block": bq, "fetched_utc": e["fetched_utc"],
                          "quoted": quoted, "recomputed": recomputed, "gap": gap, "parts": parts,
                          "annual_price_bp": int(q["annualPrice"])})
            cost = quoted / usd * 365 / period              # annual cover cost, simple rate, as Nexus quotes it
            cost_app = cost * COMMISSION_DENOMINATOR / (COMMISSION_DENOMINATOR - commission)
            yld = rates[info["rate"]]["apy"]
            # Yield, cost and bill are rounded to 3 decimals (in %) first; net and spread come from the rounded figures,
            # so every printed row adds up exactly. The gap to unrounded arithmetic is checked below.
            y3, c3, ca3, b3 = round(yld * 100, 3), round(cost * 100, 3), round(cost_app * 100, 3), round(bill * 100, 3)
            rows_out.append({"leg": info["leg"], "product": pid, "peril": info["peril"], "term_days": period, "cover_usd": usd,
                             "premium_usd": round(quoted, 2), "cover_cost_pct": c3, "cover_cost_app_pct": ca3, "yield_pct": y3,
                             "net_direct_pct": round(y3 - c3, 3), "net_app_pct": round(y3 - ca3, 3),
                             "spread_direct_bp": round((y3 - c3 - b3) * 100, 1), "spread_app_bp": round((y3 - ca3 - b3) * 100, 1),
                             "fetched_utc": e["fetched_utc"], "quote_block": bq, "_cost": cost})
            exact_gap_bp.append(abs(round((y3 - c3 - b3) * 100, 1) - (yld - cost - bill) * 1e4))
            compounding_bp.append(((1 + cost * period / 365) ** (365 / period) - 1 - cost) * 1e4)
        pair["last_ok"] = max((u for u, _, _ in pair["ok"]), default=None)
        pair["first_bad"] = min((u for u, _, _ in pair["bad"] if pair["last_ok"] is None or u > pair["last_ok"]), default=None)

    # The same pool-price reads at the close block, for every pool that priced a quote (quotes land 2-35 s after it).
    close_price = {}
    for r in recon:
        min_price = prods[r["product"]]["minPrice"] or DEFAULT_MIN_PRICE
        for p in r["parts"]:
            key = f"{p['pool']}/{r['product']}"
            if key not in close_price:
                close_price[key] = base_price(pool_product(p["pool"], r["product"], b0), min_price, t0)
            p["price_at_close_bp"] = close_price[key]
    branches = {}
    for r in recon:
        for p in r["parts"]:
            branches[p["branch"]] = branches.get(p["branch"], 0) + 1

    # Uninsured spread, and the supply rate after a deposit of each quoted size (Aave and Spark; the sUSDS rate is set by ssr()).
    b3 = round(bill * 100, 3)
    uninsured = {k: {"apy_pct": round(rates[k]["apy"] * 100, 3), "spread_bp": round((round(rates[k]["apy"] * 100, 3) - b3) * 100, 1)}
                 for k in rates}
    sizes = {k: [r["cover_usd"] for r in rows_out if PRODUCTS[r["product"]]["rate"] == k] for k in ("aave", "spark")}
    depth = {"aave": deposit_model("Aave v3", AAVE_POOL, rates["aave"].pop("_w"), b0, "v32", sizes["aave"]),
             "spark": deposit_model("Spark Lend", SPARK_POOL, rates["spark"].pop("_w"), b0, "v30", sizes["spark"])}
    for r in rows_out:
        k = PRODUCTS[r["product"]]["rate"]
        y2 = depth[k]["apy_after_deposit"][str(r["cover_usd"])] if k in depth else rates[k]["apy"]
        cost = r.pop("_cost")
        y3 = round(y2 * 100, 3)
        r["yield_after_deposit_pct"] = y3
        r["net_after_deposit_pct"] = round(y3 - r["cover_cost_pct"], 3)
        r["spread_after_deposit_bp"] = round((y3 - r["cover_cost_pct"] - b3) * 100, 1)
        exact_gap_bp.append(abs(r["spread_after_deposit_bp"] - (y2 - cost - bill) * 1e4))

    # Wording files: fetch and hash (the clauses quoted in the note come from these bytes).
    wording = {}
    for name, cid in WORDING.items():
        b = http_bytes(NEXUS_IPFS.format(cid=cid))
        wording[name] = {"cid": cid, "url": NEXUS_IPFS.format(cid=cid), "bytes": len(b), "sha256": sha256(b), "pdf": b[:5] == b"%PDF-"}

    # ------------------------------------------------------------ checks
    checks.append(("Close block is the last block at or before the pin", t0 <= pin < block_ts(b0 + 1)))
    checks.append(("Aave v3 getReserveData(USDC) decodes to the aUSDC token", rates["aave"]["decode_ok"]))
    checks.append(("Spark Lend getReserveData(USDC) decodes to the spUSDC token", rates["spark"]["decode_ok"]))
    for pid in PRODUCTS:
        checks.append((f"Product {pid} sells USDC cover on-chain (coverAssets bit 6) and is not deprecated",
                       prods[pid]["usdc"] and not prods[pid]["isDeprecated"]))
        checks.append((f"Product {pid} on-chain coverAssets matches /v2/products", prods[pid]["coverAssets"] ==
                       sum(1 << int(a["assetId"]) for a in api_products[pid]["coverAssets"])))
    checks.append((f"Product {SKY_PROTOCOL_ID} (Sky Protocol) offers no USDC cover asset on-chain", not prods[SKY_PROTOCOL_ID]["usdc"]))
    late = max(e["fetched_unix"] for e in cap["entries"]) - pin
    checks.append((f"Every quote was fetched within 15 minutes after the pin (last at +{late:.0f} s)", 0 <= min(e["fetched_unix"] for e in cap["entries"]) - pin and late <= 900))
    for (pid, period), pair in sorted(by_pair.items()):
        lo, hi = pair["last_ok"], pair["first_bad"]
        checks.append((f"Product {pid} {period}d: largest accepted ${lo:,} below first refused ${hi:,}, within ${RESOLUTION_USD:,}" if lo and hi else
                       f"Product {pid} {period}d: an accepted and a refused size were both captured", bool(lo and hi and 0 < hi - lo <= RESOLUTION_USD)))
    for (pid, period), pair in sorted(by_pair.items()):
        capd = next((json.loads(e["body"]) for e in reversed(cap["entries"]) if e["kind"] == "capacity" and e["product"] == pid
                     and e["period"] == period and e["http_status"] == 200 and e["run"] == final_run[f"{pid}/{period}"]), {})
        usdc_cap = next((int(a["amount"]) / 1e6 for a in capd.get("availableCapacity", []) if a["assetId"] == USDC_ID), None)
        pair["capacity"] = usdc_cap
        checks.append((f"Product {pid} {period}d: /v2/capacity USDC ${usdc_cap:,.0f} lies between the largest accepted and first refused size",
                       usdc_cap is not None and pair["last_ok"] is not None and pair["first_bad"] is not None
                       and pair["last_ok"] <= usdc_cap < pair["first_bad"]))
    checks.append(("The capture recorded no unresolved errors", not cap["problems"]))
    skew = [abs(email.utils.parsedate_to_datetime(e["server_date"]).timestamp() - int(e["fetched_unix"]))
            for e in cap["entries"] if e.get("server_date")]
    first_server = min(email.utils.parsedate_to_datetime(e["server_date"]).timestamp() for e in cap["entries"] if e.get("server_date"))
    checks.append((f"The API's own Date header is within 5 s of the local fetch clock on all {len(skew)} responses (max {max(skew):.0f} s), "
                   f"and the first is at or after the pin", max(skew) <= 5 and first_server >= pin))
    worst = max(abs(r["gap"]) / r["quoted"] for r in recon) if recon else 1
    checks.append((f"Every quoted premium recomputes from on-chain pool prices ({len(recon)} quotes; worst gap {worst * 1e6:.1f} ppm)", worst <= 1e-4))
    n_parts = sum(len(r["parts"]) for r in recon)
    checks.append((f"Pool prices read at the close block equal those at each quote's block ({len(close_price)} pool/product pairs, {n_parts} quote legs)",
                   all(p["price_at_close_bp"] == p["price_bp"] for r in recon for p in r["parts"])))
    for k, name in (("aave", "Aave v3 USDC"), ("spark", "Spark Lend USDC")):
        d = depth[k]
        gap_bp = (d["apr_after_deposit"]["0"] - rates[k]["apr"]) * 1e4
        checks.append((f"{name}: the rate strategy with no deposit reproduces the stored supply rate "
                       f"({d['apr_after_deposit']['0'] * 100:.6f}% vs {rates[k]['apr'] * 100:.6f}% APR, gap {gap_bp:+.4f} bp)", abs(gap_bp) < 0.1))
        checks.append((f"{name}: reserve active, not frozen, not paused at the close block", d["active"] and not d["frozen"] and not d["paused"]))
        checks.append((f"{name}: the supply rate falls (or holds) as the deposit grows",
                       all(a >= b for a, b in zip(list(d["apr_after_deposit"].values()), list(d["apr_after_deposit"].values())[1:]))))
    checks.append(("Every wording file is a PDF", all(w["pdf"] for w in wording.values())))
    same = lambda x, y: abs(x - y) < 1e-9
    checks.append((f"Every printed row adds up exactly: net = yield - cost and spread = net - bill ({b3:.3f}%), on the printed figures", all(
        same(r["net_direct_pct"], round(r["yield_pct"] - r["cover_cost_pct"], 3)) and
        same(r["net_app_pct"], round(r["yield_pct"] - r["cover_cost_app_pct"], 3)) and
        same(r["net_after_deposit_pct"], round(r["yield_after_deposit_pct"] - r["cover_cost_pct"], 3)) and
        same(r["spread_direct_bp"], round((r["net_direct_pct"] - b3) * 100, 1)) and
        same(r["spread_app_bp"], round((r["net_app_pct"] - b3) * 100, 1)) and
        same(r["spread_after_deposit_bp"], round((r["net_after_deposit_pct"] - b3) * 100, 1)) for r in rows_out)
        and all(same(u["spread_bp"], round((u["apy_pct"] - b3) * 100, 1)) for u in uninsured.values())))
    checks.append((f"Rounding moves no printed spread more than 0.2 bp from unrounded arithmetic (max {max(exact_gap_bp):.3f} bp)",
                   max(exact_gap_bp) <= 0.2))

    # ------------------------------------------------------------ outputs
    inputs = {"date": tag, "rehearsal": rehearse, "pin_utc": utc(pin), "close_block": b0, "close_block_time_utc": utc(t0),
              "bill": {"raw_row": bill_row, "raw_line": bill_line, "date": bill_row["Date"], "cey_pct": cey * 100, "apy_pct": bill * 100,
                       "url": TSY_BILLS_CSV.format(year=day.year),
                       "convention": "Treasury's 13-week coupon-equivalent rate dated the close day: quoted near 3:30 PM ET, published after the close"},
              "rates": rates, "uninsured_vs_bill": uninsured, "deposit_depth": depth,
              "pool_price_branches": branches, "close_block_pool_prices_bp": close_price,
              "cover_products": prods, "commission_ratio": {str(k): int(v["commissionRatio"]) for k, v in ptypes.items() if k in (0, 21)},
              "wording": wording, "reads": LOG, "premium_reconciliation": recon, "fetched": FETCHED}
    with open(f"{out_dir}/nexus_inputs_{tag}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(inputs, f, indent=1)
    with open(f"{out_dir}/nexus_cover_net_{tag}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)

    print(f"Pin {utc(pin)} UTC{' (REHEARSAL, not the close)' if rehearse else ' (4:00 PM ET close)'} | block {b0} at {utc(t0)} UTC")
    print(f"Bill: 13-week {cey * 100:.2f}% coupon-equivalent ({bill_row['Date']}) = {bill * 100:.3f}% annual effective")
    print(f"Rates at the close block: Aave v3 USDC {rates['aave']['apy'] * 100:.3f}% APY ({rates['aave']['apr'] * 100:.3f}% APR); "
          f"Spark Lend USDC {rates['spark']['apy'] * 100:.3f}% APY ({rates['spark']['apr'] * 100:.3f}% APR); sUSDS {rates['susds']['apy'] * 100:.3f}% APY")
    names = {"aave": "Aave v3 USDC", "spark": "Spark Lend USDC", "susds": "Sky sUSDS"}
    print("Uninsured, before any cover: " + "; ".join(f"{names[k]} {u['apy_pct']:.3f}% = {u['spread_bp']:+.1f} bp vs bill" for k, u in uninsured.items()))
    for k, d in depth.items():
        print(f"Depth at the close block, {names[k]}: supplied ${d['supply_usdc'] / 1e6:,.2f}M, borrowed ${d['borrow_usdc'] / 1e6:,.2f}M "
              f"({d['utilization'] * 100:.1f}% utilized), cash ${d['cash_usdc'] / 1e6:,.2f}M, supply cap field {d['supply_cap_usdc']:,} USDC; "
              f"supply APY {d['apy_after_deposit']['0'] * 100:.3f}% with no deposit, "
              + ", ".join(f"{d['apy_after_deposit'][str(s)] * 100:.3f}% after +${s / 1e6:g}M" for s in (1_000_000, 5_000_000) if str(s) in d["apy_after_deposit"]))
    print(f"Pool prices behind the {len(recon)} accepted quotes ({n_parts} pool legs): " + ", ".join(f"{v} at {k}" for k, v in sorted(branches.items()))
          + f"; the close-block reads of the same {len(close_price)} pool/product pairs give the same prices; quotes priced at block "
          + ", ".join(f"{b} x{n}" for b, n in sorted({r['quote_block']: sum(1 for x in recon if x['quote_block'] == r['quote_block']) for r in recon}.items())))
    print(f"Commission listed by the API (product types 0 and 21): {inputs['commission_ratio']} bp; buyCover adds it on top: premium x 10000/(10000 - ratio)")
    print(f"Cover cost is a simple annual rate. Compounded to an annual effective rate it would be at most {max(compounding_bp):.2f} bp higher "
          f"(90-day terms; 0 at 365 days)")
    print(f"Sky Protocol (product {SKY_PROTOCOL_ID}) coverAssets bitmap 0x{prods[SKY_PROTOCOL_ID]['coverAssets']:x}: USDC {'offered' if prods[SKY_PROTOCOL_ID]['usdc'] else 'not offered'}")
    print()
    print("| Leg (cover) | Term | Quotes | Sizes | Cover cost | vs bill, direct | vs bill, 10% commission | vs bill, after deposit | Largest accepted | First refused |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    rng = lambda v, f: f.format(min(v)) if min(v) == max(v) else f.format(min(v)) + " to " + f.format(max(v))
    for (pid, period), pair in sorted(by_pair.items(), key=lambda kv: (list(PRODUCTS).index(kv[0][0]), kv[0][1])):
        g = [r for r in rows_out if r["product"] == pid and r["term_days"] == period]
        print(f"| {PRODUCTS[pid]['leg']} ({pid}) | {period}d | {len(g)} | ${min(r['cover_usd'] for r in g):,} to ${max(r['cover_usd'] for r in g):,} | "
              f"{rng([r['cover_cost_pct'] for r in g], '{:.3f}%')} | {rng([r['spread_direct_bp'] for r in sorted(g, key=lambda x: -x['spread_direct_bp'])], '{:+.1f} bp')} | "
              f"{rng([r['spread_app_bp'] for r in g], '{:+.1f} bp')} | {rng([r['spread_after_deposit_bp'] for r in g], '{:+.1f} bp')} | "
              f"${pair['last_ok']:,} | ${pair['first_bad']:,} |")
    print()
    print("| Leg | Cover | Term | Size | Cover cost | Net (direct) | vs bill | Net (10% commission) | vs bill | Yield after deposit | Net after deposit | vs bill |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows_out:
        print(f"| {r['leg']} {r['yield_pct']:.3f}% | {r['product']} | {r['term_days']}d | ${r['cover_usd']:,} | {r['cover_cost_pct']:.3f}% | "
              f"{r['net_direct_pct']:.3f}% | {r['spread_direct_bp']:+.1f} bp | {r['net_app_pct']:.3f}% | {r['spread_app_bp']:+.1f} bp | "
              f"{r['yield_after_deposit_pct']:.3f}% | {r['net_after_deposit_pct']:.3f}% | {r['spread_after_deposit_bp']:+.1f} bp |")
    print()
    print("| Cover | Term | Largest accepted | First refused | /v2/capacity USDC | Refusal message |")
    print("|---|---|---|---|---|---|")
    for (pid, period), pair in sorted(by_pair.items()):
        msg = next((m for u, _, m in pair["bad"] if u == pair["first_bad"]), "")
        print(f"| {pid} | {period}d | ${pair['last_ok']:,} | ${pair['first_bad']:,} | ${pair['capacity']:,.0f} | {msg} |")
    print()
    print("| Cover | Term | Size | Quoted premium | Recomputed | Gap | Pools (price bp) |")
    print("|---|---|---|---|---|---|---|")
    for r in recon:
        pools = ", ".join(f"{p['pool']}: ${p['usd']:,.0f} @ {p['price_bp']}" for p in r["parts"])
        print(f"| {r['product']} | {r['period']}d | ${r['usd']:,} | ${r['quoted']:,.2f} | ${r['recomputed']:,.2f} | {r['gap']:+.4f} | {pools} |")
    print()
    for name, w_ in wording.items():
        print(f"Wording: {name}: {w_['url']} ({w_['bytes']:,} bytes, sha256 {w_['sha256'][:16]}...)")
    print()
    failed = 0
    print("Checks")
    for text, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'} {text}")
        failed += not ok
    print(f"\n{len(checks) - failed}/{len(checks)} checks pass")
    size = write_raw_proof(out_dir, tag, cap, inputs, rows_out, recon, by_pair, depth, b0, t0)
    print(f"Wrote RAW_PROOF.md ({size:,} characters)")
    return failed


RAW_PROOF_MAX = 5_600  # Task Node keeps the first 6,000 characters of the evidence; the summary puts ~380 characters of links first


def write_raw_proof(out_dir, tag, cap, inputs, rows_out, recon, by_pair, depth, b0, t0):
    """RAW_PROOF.md: the raw reads behind the headline figures (the best cell, and the Spark leg closest to the bill), with replays."""
    reads = inputs["reads"]
    idx = lambda label, block=None: next(i for i, r in enumerate(reads) if r["label"] == label and (block is None or r["block"] == block))
    word = lambda i, n: words(reads[i]["raw"])[n]
    bill = inputs["bill"]
    u = inputs["uninsured_vs_bill"]
    d = depth["spark"]
    b3 = round(bill["apy_pct"], 3)

    def cell(n, pid, period, usd, title):
        q_i = next(i for i, e in enumerate(cap["entries"]) if e["kind"] == "quote" and e["product"] == pid and e["period"] == period
                   and e["usd"] == usd and e["outcome"] == "accepted" and e["run"] == cap["pairs"][f"{pid}/{period}"]["run"])
        e = cap["entries"][q_i]
        q = json.loads(e["body"])["quote"]
        rec = next(r for r in recon if r["product"] == pid and r["period"] == period and r["usd"] == usd)
        part = rec["parts"][0]
        g_i = idx(f"StakingProducts getProduct(pool {part['pool']}, product {pid})", rec["quote_block"])
        g0_i = idx(f"StakingProducts getProduct(pool {part['pool']}, product {pid})", b0)
        g = words(reads[g_i]["raw"])
        row = next(r for r in rows_out if r["product"] == pid and r["term_days"] == period and r["cover_usd"] == usd)
        out = [f"## {n}. {title}: product {pid}, {period} days, ${usd:,}",
               f"entries[{q_i}], {e['fetched_utc']} UTC (API Date {e['server_date']}), HTTP {e['http_status']}, verbatim:",
               "```", e["body"], "```",
               f"- Pool {part['pool']} getProduct({part['pool']}, {pid}) at quote block {rec['quote_block']}, reads[{g_i}]: targetPrice {g[2]}, "
               f"bumpedPrice {g[3]}, bumped at {g[4]} -> {part['price_bp']} bp ({part['branch']}); at the close block, reads[{g0_i}]: {part['price_at_close_bp']} bp.",
               f"- Premium {int(q['poolAllocationRequests'][0]['coverAmountInAsset']) / 1e6:,.6f} x {part['price_bp']}/10000 x {period}/365 = "
               f"{rec['recomputed']:,.6f} = premiumInAsset {q['premiumInAsset']}. Cost {rec['quoted']:,.6f}/{usd:,} x 365/{period} = "
               f"{row['cover_cost_pct']:.3f}%.",
               f"- Net {row['yield_pct']:.3f} - {row['cover_cost_pct']:.3f} = {row['net_direct_pct']:.3f}%; vs bill {row['net_direct_pct']:.3f} - "
               f"{b3:.3f} = {row['spread_direct_bp']:+.1f} bp"
               + ("." if row["yield_after_deposit_pct"] == row["yield_pct"] else
                  f". After the deposit {row['yield_after_deposit_pct']:.3f} - {row['cover_cost_pct']:.3f} = {row['net_after_deposit_pct']:.3f}% "
                  f"= {row['spread_after_deposit_bp']:+.1f} bp."), ""]
        return out, g_i, rec["quote_block"], reads[g_i]

    ssr_i, a_i, s_i = idx("sUSDS ssr()"), idx("Aave v3 getReserveData(USDC)"), idx("Spark Lend getReserveData(USDC)")
    debt_i, sup_i, cash_i = idx("Spark Lend variable debt totalSupply()"), idx("Spark Lend aToken totalSupply()"), idx("Spark Lend USDC balanceOf(aToken)")
    r0_i, r1_i = idx("Spark Lend calculateInterestRates deposit +$0"), idx("Spark Lend calculateInterestRates deposit +$1,000,000")
    best, gb_i, gb_block, gb = cell(4, 261, 90, 100_000, "Best cell")
    spark, _, _, _ = cell(5, 115, 90, 1_000_000, "Spark cell")
    pair = by_pair[(115, 90)]
    bad_i = next(i for i, e in enumerate(cap["entries"]) if e["kind"] == "quote" and e["product"] == 115 and e["period"] == 90
                 and e["usd"] == pair["first_bad"] and e["outcome"] == "refused")
    with open(__file__, encoding="utf-8") as f:
        src = f.read().splitlines()
    stop = next(n for n, s in enumerate(src) if s.startswith("def write_raw_proof"))
    code = [(n + 1, s.strip()) for n, s in enumerate(src[:stop]) if any(k in s for k in (
        "cost = quoted / usd * 365 / period", "y3, c3, ca3, b3 = round(", '"net_direct_pct": round(y3 - c3, 3)',
        '"spread_direct_bp": round((y3 - c3 - b3) * 100, 1)'))]
    o = [f"# Raw reads behind the cover-net figures ({tag} close)",
         f"Block {b0} (mined {utc(t0)} UTC), last at or before {inputs['pin_utc']} UTC. reads[n] = item n of `reads` in "
         f"`nexus_inputs_{tag}.json`; entries[n] = item n of `entries` in `nexus_capture_{tag}.json`. Rates are ray (1e27).",
         "", "## 1. Bill",
         f"Treasury bill CSV, row {bill['date']}, verbatim: `{bill['raw_line']}`. 13-week coupon equivalent {bill['cey_pct']:.2f}% -> "
         f"(1 + {bill['cey_pct'] / 100:.4f} x 91/365)^(365/91) - 1 = {b3:.3f}%.",
         "", "## 2. Supply rates at the close block, no cover",
         f"- sUSDS ssr(), reads[{ssr_i}], verbatim:", "```", json.dumps(reads[ssr_i]), "```",
         f"  {int(reads[ssr_i]['raw'], 16)} / 1e27, ^31536000 - 1 = {u['susds']['apy_pct']:.3f}%; vs bill {u['susds']['spread_bp']:+.1f} bp.",
         f"- Aave v3 getReserveData(USDC) reads[{a_i}] word 2 {word(a_i, 2)} = {word(a_i, 2) / 1e25:.4f}% APR -> {u['aave']['apy_pct']:.3f}% APY; "
         f"{u['aave']['spread_bp']:+.1f} bp. Spark Lend reads[{s_i}] word 2 {word(s_i, 2)} = {word(s_i, 2) / 1e25:.4f}% APR -> "
         f"{u['spark']['apy_pct']:.3f}% APY; {u['spark']['spread_bp']:+.1f} bp.",
         f"- Spark depth: aToken totalSupply reads[{sup_i}] {word(sup_i, 0)}, debt reads[{debt_i}] {word(debt_i, 0)}, cash reads[{cash_i}] "
         f"{word(cash_i, 0)} ({d['utilization'] * 100:.1f}% lent). Its strategy's calculateInterestRates word 0: no deposit reads[{r0_i}] "
         f"{word(r0_i, 0)} ({word(r0_i, 0) / 1e25:.6f}% APR vs stored {word(s_i, 2) / 1e25:.6f}%); +$1,000,000 reads[{r1_i}] {word(r1_i, 0)} "
         f"-> {d['apy_after_deposit']['1000000'] * 100:.3f}% APY.", ""]
    o += best + spark
    o += [f"## 6. Capacity, product 115, 90 days: largest accepted ${pair['last_ok']:,}; first refused ${pair['first_bad']:,}",
          f"entries[{bad_i}], HTTP {cap['entries'][bad_i]['http_status']}, body verbatim: `{cap['entries'][bad_i]['body']}`",
          "", "## 7. The lines that compute cost and spread (build_nexus_cover_net.py)", "```"]
    o += [f"{n}: {s}" for n, s in code]
    o += ["```", "", "## Replay (keyless)",
          f"reads[{gb_i}]: `curl -s {RPC_URLS[0]} -H 'Content-Type: application/json' --data "
          f"'{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_call\",\"params\":[{{\"to\":\"{gb['contract']}\",\"data\":\"{gb['calldata']}\"}},"
          f"\"{hex(gb_block)}\"]}}'` returns its `raw`; any read: its contract, calldata and block. "
          f"Bill: `curl -s '{bill['url']}' | grep {bill['date']}`. Nexus quotes are live only, so they can't be replayed; "
          "the capture keeps each raw response with HTTP status, fetch time and the API's Date header."]
    text = "\n".join(o) + "\n"
    if len(text) > RAW_PROOF_MAX:
        raise SystemExit(f"RAW_PROOF.md is {len(text):,} characters; the limit is {RAW_PROOF_MAX:,}")
    with open(f"{out_dir}/RAW_PROOF.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return len(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("capture", "build"))
    ap.add_argument("--date", default="2026-12-10")
    ap.add_argument("--rehearse", action="store_true", help="pin to the capture's start time, not the close")
    ap.add_argument("--out", default=".")
    ap.add_argument("--force", action="store_true", help="capture: overwrite an existing capture file")
    ap.add_argument("--api", default=NEXUS_API, help=argparse.SUPPRESS)               # failure-path tests only
    ap.add_argument("--timeout", type=float, default=30, help=argparse.SUPPRESS)      # failure-path tests only
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    if a.step == "capture":
        sys.exit(capture(day, a.rehearse, a.out, a.api, a.timeout, a.force))
    else:
        sys.exit(1 if build(day, a.rehearse, a.out) else 0)


if __name__ == "__main__":
    main()
