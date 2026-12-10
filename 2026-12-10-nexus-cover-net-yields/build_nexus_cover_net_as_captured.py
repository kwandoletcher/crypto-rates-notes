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
       "getProduct(uint256)": "0xb9db15b4", "getProduct(uint256,uint256)": "0x24f346ab"}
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
    return {"apr": apr, "apy": apy_from_apr(apr), "atoken": addr(w[8]), "decode_ok": addr(w[8]) == ATOKENS[key]}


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
    rows = list(csv.DictReader(io.StringIO(http_bytes(TSY_BILLS_CSV.format(year=day.year)).decode("utf-8"))))
    bill_row = next((r for r in rows if dt.datetime.strptime(r["Date"], "%m/%d/%Y").date() <= day), None)
    if bill_row is None:
        raise SystemExit("No Treasury bill rate on or before the date.")
    if bill_row["Date"] != day.strftime("%m/%d/%Y") and not rehearse:
        raise SystemExit(f"Treasury has not published {tag} yet (latest {bill_row['Date']}). Rerun after it does.")
    cey = float(bill_row["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill = bill_apy(cey)

    # Quotes: group by product and term; recompute every accepted premium from on-chain pool prices.
    blocks = {}
    rows_out, recon = [], []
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
                parts.append({"pool": pool, "usd": amt, "price_bp": price, "premium": amt * price / PRICE_DENOMINATOR * period / 365})
            recomputed = sum(p["premium"] for p in parts)
            quoted = int(q["premiumInAsset"]) / 1e6
            gap = recomputed - quoted
            recon.append({"product": pid, "period": period, "usd": usd, "quote_block": bq, "fetched_utc": e["fetched_utc"],
                          "quoted": quoted, "recomputed": recomputed, "gap": gap, "parts": parts,
                          "annual_price_bp": int(q["annualPrice"])})
            cost = quoted / usd * 365 / period              # annual cover cost, simple rate, as Nexus quotes it
            cost_app = cost * COMMISSION_DENOMINATOR / (COMMISSION_DENOMINATOR - commission)
            yld = rates[info["rate"]]["apy"]
            rows_out.append({"leg": info["leg"], "product": pid, "peril": info["peril"], "term_days": period, "cover_usd": usd,
                             "premium_usd": round(quoted, 2), "cover_cost_pct": round(cost * 100, 4),
                             "cover_cost_app_pct": round(cost_app * 100, 4), "yield_pct": round(yld * 100, 4),
                             "net_direct_pct": round((yld - cost) * 100, 4), "net_app_pct": round((yld - cost_app) * 100, 4),
                             "spread_direct_bp": round((yld - cost - bill) * 1e4, 1), "spread_app_bp": round((yld - cost_app - bill) * 1e4, 1),
                             "fetched_utc": e["fetched_utc"], "quote_block": bq})
        pair["last_ok"] = max((u for u, _, _ in pair["ok"]), default=None)
        pair["first_bad"] = min((u for u, _, _ in pair["bad"] if pair["last_ok"] is None or u > pair["last_ok"]), default=None)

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
    checks.append(("Every wording file is a PDF", all(w["pdf"] for w in wording.values())))
    checks.append(("Every table value recomputes from its inputs", all(
        abs(r["net_direct_pct"] - (r["yield_pct"] - r["cover_cost_pct"])) < 1e-3 and
        abs(r["spread_direct_bp"] - (r["net_direct_pct"] - bill * 100) * 100) < 0.2 for r in rows_out)))

    # ------------------------------------------------------------ outputs
    inputs = {"date": tag, "rehearsal": rehearse, "pin_utc": utc(pin), "close_block": b0, "close_block_time_utc": utc(t0),
              "bill": {"raw_row": bill_row, "date": bill_row["Date"], "cey_pct": cey * 100, "apy_pct": bill * 100, "url": TSY_BILLS_CSV.format(year=day.year),
                       "convention": "Treasury's 13-week coupon-equivalent rate dated the close day: quoted near 3:30 PM ET, published after the close"},
              "rates": rates, "cover_products": prods, "commission_ratio": {str(k): int(v["commissionRatio"]) for k, v in ptypes.items() if k in (0, 21)},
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
    print(f"Commission listed by the API (product types 0 and 21): {inputs['commission_ratio']} bp; buyCover adds it on top: premium x 10000/(10000 - ratio)")
    print(f"Sky Protocol (product {SKY_PROTOCOL_ID}) coverAssets bitmap 0x{prods[SKY_PROTOCOL_ID]['coverAssets']:x}: USDC {'offered' if prods[SKY_PROTOCOL_ID]['usdc'] else 'not offered'}")
    print()
    print("| Leg | Cover | Term | Size | Cover cost | Net (direct) | vs bill | Net (10% commission) | vs bill |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in rows_out:
        print(f"| {r['leg']} {r['yield_pct']:.3f}% | {r['product']} | {r['term_days']}d | ${r['cover_usd']:,} | {r['cover_cost_pct']:.3f}% | "
              f"{r['net_direct_pct']:.3f}% | {r['spread_direct_bp']:+.1f} bp | {r['net_app_pct']:.3f}% | {r['spread_app_bp']:+.1f} bp |")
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
    for text, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {text}")
        failed += not ok
    print(f"\n{len(checks) - failed}/{len(checks)} checks pass")
    return failed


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
