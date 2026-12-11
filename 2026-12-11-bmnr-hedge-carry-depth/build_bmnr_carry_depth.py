"""BMNRC's hedge leg at a 4:00 PM ET close: xyz:BMNR funding carry, displayed depth, the 15 bp basis gate,
the wBMNRC/USDC Uniswap v4 pool, and the public parts of the keeper's round-trip cost.

Two steps. Standard library only, no keys.
  python build_bmnr_carry_depth.py chain --date 2026-12-11   Ethereum reads at the close block (keyless archive
                                                             nodes) and Coinbase's ETH-USD hour candle; writes
                                                             bmnr_chain_<date>.json
  python build_bmnr_carry_depth.py build --date 2026-12-11   offline: reads the archived files below, prints checks,
                                                             writes bmnr_carry_depth_<date>.csv,
                                                             bmnr_close_reads_<date>.json and RAW_PROOF.md

Archived inputs (same folder): bmnr_capture_<date>.json (Hyperliquid reads at close -10 min, +2 s, +10 min,
+30 min, plus funding and candle history), bmnr_venue_pre/post_<date>.json (fee and funding docs, dex list,
OI caps, every dex's markets), bmnr_nasdaq_r1..r3_<date>.json (Nasdaq quote records and daily history),
bmnr_chain_<date>.json (from the chain step).
"""
import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (rates research script)"
ET = dt.timezone(dt.timedelta(hours=-5))  # EST; December closes
RPCS = ("https://gateway.tenderly.co/public/mainnet", "https://1rpc.io/eth", "https://eth-pokt.nodies.app")
COINBASE = "https://api.exchange.coinbase.com/products/ETH-USD/candles?granularity=3600&start={s}&end={s}"
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"

WBMNRC = "0x8804b6f3a842acf291e57235efda1812e515174b"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
POOL_MANAGER = "0x000000000004444c5dc75cb358380d2e3de08a90"
STATE_VIEW = "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"
POOL_ID = "0x47d8e921dbf0e4d6072005085d00c40d709bf1d2b1e9367dd955ea0b33675a04"
INIT_TOPIC = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
MODIFY_TOPIC = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
TRANSFER_TOPIC ="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
WBMNRC_MINT_BLOCK = 26106440   # first wBMNRC Transfer (mint); the pool cannot predate its token
LIQ_TX = "0xda63cb0d1ebf2fb06abbd64c40fe07b3f50cb820782f132bf844dcdfe7e486dd"  # Initialize + only position
SEL = {"getSlot0": "0xc815641c", "getLiquidity": "0xfa6793d5", "totalSupply": "0x18160ddd", "balanceOf": "0x70a08231"}

COINS = ("xyz:BMNR", "xyz:MSTR", "xyz:COIN")
TICKER = {"xyz:BMNR": "BMNR", "xyz:MSTR": "MSTR", "xyz:COIN": "COIN"}
READS = (("close_-600s", "close -10 min"), ("close_+2s", "close +2 s"), ("close_+600s", "close +10 min"),
         ("close_+1800s", "close +30 min"))
BANDS_BP = (10, 25, 50)
TICKETS = (10_000, 25_000, 50_000, 100_000, 250_000, 1_000_000, 10_000_000)
POST_ORDER = 10_000_000          # NAVCoin economics post: "A $10 million order"
GATE_BP = 15                     # postfiatl1v2 handoff: "Entry gates: basis <= 15 bps"
HANDOFF = ("postfiatorg/postfiatl1v2@5d522dc0f3a201e432d5efbc834754764f28c070 docs/handoffs/"
           "2026-10-01___nazgul__navcoin_create_and_swap_build_phase0_and_bmnrc_opening.md")


def close_utc(day):
    return dt.datetime(day.year, day.month, day.day, 16, 0, tzinfo=ET).astimezone(dt.timezone.utc)


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- chain step (network)
def http(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    hdr = {"User-Agent": UA}
    if data is not None:
        hdr["Content-Type"] = "application/json"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr), timeout=60) as r:
                return r.status, r.headers.get("Date"), r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 + 3 * attempt)
                continue
            return e.code, e.headers.get("Date"), e.read().decode("utf-8", "replace")
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 + 3 * attempt)


LOG = []


def rpc(method, params, label):
    last = None
    for url in RPCS:
        try:
            status, date, text = http(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        except Exception as e:  # noqa: BLE001  try the next keyless node
            last = str(e)
            continue
        try:
            out = json.loads(text)
        except ValueError:
            last = text[:200]
            continue
        if "result" in out:
            LOG.append({"label": label, "endpoint": url, "method": method, "params": params, "status": status,
                        "server_date": date, "fetched_utc": now_utc(), "result": out["result"]})
            return out["result"]
        last = out.get("error")
    sys.exit(f"{label}: no keyless node answered ({last})")


def block(n, label):
    b = rpc("eth_getBlockByNumber", [hex(n), False], label)
    return {"number": int(b["number"], 16), "timestamp": int(b["timestamp"], 16), "hash": b["hash"],
            "baseFeePerGas": int(b["baseFeePerGas"], 16)}


def chain_step(day, folder, close_override=None):
    close = close_override or close_utc(day)
    ts = int(close.timestamp())
    status, date, text = http(LLAMA_BLOCK.format(ts=ts))
    hint = json.loads(text)["height"]
    n = hint
    b = block(n, "close block search")
    while b["timestamp"] > ts:
        n -= 1
        b = block(n, "close block search")
    nxt = block(n + 1, "close block search")
    while nxt["timestamp"] <= ts:
        n += 1
        b, nxt = nxt, block(n + 1, "close block search")
    blk = hex(n)
    pid = POOL_ID[2:]
    call = lambda to, data, label: rpc("eth_call", [{"to": to, "data": data}, blk], label)  # noqa: E731
    reads = {
        "close_block": b, "next_block": nxt, "llama_hint": {"url": LLAMA_BLOCK.format(ts=ts), "height": hint},
        "getSlot0": call(STATE_VIEW, SEL["getSlot0"] + pid, "StateView.getSlot0(poolId) at close block"),
        "getLiquidity": call(STATE_VIEW, SEL["getLiquidity"] + pid, "StateView.getLiquidity(poolId) at close block"),
        "wbmnrc_totalSupply": call(WBMNRC, SEL["totalSupply"], "wBMNRC.totalSupply() at close block"),
        "wbmnrc_poolmanager_balance": call(WBMNRC, SEL["balanceOf"] + POOL_MANAGER[2:].rjust(64, "0"),
                                           "wBMNRC.balanceOf(PoolManager) at close block"),
        "initialize_logs": rpc("eth_getLogs", [{"address": POOL_MANAGER, "topics": [INIT_TOPIC, POOL_ID],
                                                "fromBlock": hex(WBMNRC_MINT_BLOCK), "toBlock": blk}],
                               "PoolManager Initialize logs for poolId"),
        "wbmnrc_transfers": rpc("eth_getLogs", [{"address": WBMNRC, "topics": [TRANSFER_TOPIC],
                                                 "fromBlock": hex(WBMNRC_MINT_BLOCK), "toBlock": blk}],
                                "wBMNRC Transfer logs, mint to close block"),
        "liquidity_receipt": rpc("eth_getTransactionReceipt", [LIQ_TX], "receipt of the Initialize + mint tx"),
    }
    pm = "0x" + POOL_MANAGER[2:].rjust(64, "0")
    swap_txs = sorted({lg["transactionHash"] for lg in reads["wbmnrc_transfers"]
                       if pm in (lg["topics"][1], lg["topics"][2]) and lg["transactionHash"] != LIQ_TX})
    reads["swap_receipts"] = {tx: rpc("eth_getTransactionReceipt", [tx], "pool swap receipt") for tx in swap_txs}
    start = (close - dt.timedelta(hours=1)).replace(minute=0, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = COINBASE.format(s=start)
    status, date, text = http(url)
    reads["coinbase_eth_usd_1h"] = {"url": url, "status": status, "server_date": date, "fetched_utc": now_utc(),
                                    "body": text}
    # Which keyless nodes replay the close-block pool reads byte for byte (named in RAW_PROOF only if they do).
    replay = {}
    for url_ in RPCS:
        got = {}
        for name in ("getSlot0", "getLiquidity"):
            try:
                st_, _, tx_ = http(url_, {"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                                          "params": [{"to": STATE_VIEW, "data": SEL[name] + pid}, blk]})
                got[name] = json.loads(tx_).get("result")
            except Exception as e:  # noqa: BLE001
                got[name] = f"error: {e}"
        replay[url_] = {"fetched_utc": now_utc(), **got,
                        "matches": got.get("getSlot0") == reads["getSlot0"] and got.get("getLiquidity") == reads["getLiquidity"]}
    reads["replay_check"] = replay
    out = {"close_utc": close.strftime("%Y-%m-%d %H:%M:%S"), "rule": "last Ethereum block with timestamp <= close",
           "reads": reads, "rpc_log": LOG}
    path = os.path.join(folder, f"bmnr_chain_{day.isoformat()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"close block {n} ({iso(b['timestamp'] * 1000)} UTC), next {n + 1} ({iso(nxt['timestamp'] * 1000)} UTC)")
    print(f"wrote {os.path.basename(path)}: {len(LOG)} RPC results, {len(swap_txs)} swap receipts")


# ---------------------------------------------------------------- build step (offline)
def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def body(rec):
    return json.loads(rec["body"])


def doc_text(rec):
    """A docs record holds the full page ("body") or, as published, its verbatim lines ("excerpt_lines")."""
    return rec["body"] if "body" in rec else "\n".join(rec["excerpt_lines"])


def words(hexstr):
    h = hexstr[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def signed(v, bits=256):
    return v - (1 << bits) if v >> (bits - 1) else v


def ctx_rows(meta_rec):
    meta, ctxs = body(meta_rec)
    names = [u["name"] for u in meta["universe"]]
    return {c: (meta["universe"][names.index(c)], ctxs[names.index(c)]) for c in COINS}


def book_stats(bk):
    bids = [(float(x["px"]), float(x["sz"])) for x in bk["levels"][0]]
    asks = [(float(x["px"]), float(x["sz"])) for x in bk["levels"][1]]
    mid = (bids[0][0] + asks[0][0]) / 2
    out = {"mid": mid, "spread_bp": (asks[0][0] - bids[0][0]) / mid * 1e4, "time": bk["time"],
           "bids": bids, "asks": asks}
    for side, lv in (("bid", bids), ("ask", asks)):
        out[f"{side}_total"] = sum(p * s for p, s in lv)
        out[f"{side}_reach_bp"] = abs(lv[-1][0] - mid) / mid * 1e4
        for b in BANDS_BP:
            out[f"{side}_{b}"] = sum(p * s for p, s in lv if abs(p - mid) / mid * 1e4 <= b + 1e-9)
    return out


def walk(levels, mid, notional):
    """VWAP slippage (bp from mid) to fill `notional` dollars against displayed levels; None if it runs out."""
    left, cost_units, filled = notional, 0.0, 0.0
    for p, s in levels:
        take = min(left, p * s)
        filled += take / p
        cost_units += take
        left -= take
        if left <= 1e-9:
            return abs(cost_units / filled - mid) / mid * 1e4
    return None


def quantile(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def money(x):
    return f"${x:,.0f}"


def build(day, folder, rehearsal):
    tag = day.isoformat()
    checks, rows = [], []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    def row(section, metric, coin, value, unit, source):
        rows.append({"section": section, "metric": metric, "coin": coin, "value": value, "unit": unit,
                     "source": source})

    cap_path = os.path.join(folder, f"bmnr_capture_{tag}.json")
    cap = load(cap_path)
    close = dt.datetime.strptime(cap["close_utc"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    close_ms = int(close.timestamp() * 1000)
    live = cap["live"]
    if rehearsal:  # a rehearsal capture labels its four reads close_+0s, close_+0s_1, ...
        live = dict(zip([k for k, _ in READS], [live[k] for k in sorted(live)]))
    print(f"BMNRC hedge leg at the {close.astimezone(ET):%B %d, %Y %I:%M %p} ET close ({cap['close_utc']} UTC)")
    print(f"capture: {os.path.basename(cap_path)} sha256 {hashlib.sha256(open(cap_path, 'rb').read()).hexdigest()}")

    # ---- 1. capture integrity and timing
    statuses = [r["status"] for snap in cap["live"].values() for r in snap.values()]
    statuses += [r["status"] for v in cap["history"].values() for r in (v if isinstance(v, list) else [v])]
    check("capture: every Hyperliquid response HTTP 200, problems list empty",
          all(s == 200 for s in statuses) and not cap["problems"], f"{len(statuses)} responses")
    missing = [lab for lab, _ in READS if lab not in live]
    check("capture: close +2 s, +10 min and +30 min reads present", not [m for m in missing if m != "close_-600s"],
          f"skipped: {cap.get('skipped_live_offsets_s')}")
    snaps = {}
    for lab, name in READS:
        if lab not in live:
            continue
        snap = live[lab]
        bk = body(snap["xyz:BMNR_book_sffull"])
        snaps[lab] = {"name": name, "ctx": ctx_rows(snap["meta_and_ctxs"]), "book": book_stats(bk),
                      "book4": book_stats(body(snap["xyz:BMNR_book_sf4"])), "server_date":
                      snap["xyz:BMNR_book_sffull"]["server_date"], "fetched": snap["xyz:BMNR_book_sffull"]["fetched_utc"]}
    c2 = snaps["close_+2s"]
    lag_ms = c2["book"]["time"] - close_ms
    check("close +2 s book: Hyperliquid's own book time within 0-60 s after the close", rehearsal or 0 <= lag_ms <= 60_000,
          f"book time {iso(c2['book']['time'])} UTC, {lag_ms / 1000:.1f} s after the close; server Date {c2['server_date']}")

    # ---- 2. venue settings, read before and after the close
    vpaths = sorted(glob.glob(os.path.join(folder, f"bmnr_venue_*_{tag}.json")))
    venues = {os.path.basename(p): load(p) for p in vpaths}
    settings = {}
    for name, v in venues.items():
        dexes = body(v["info"]["perpDexs"])
        xyz = next(d for d in dexes if d and d["name"] == "xyz")
        mult = dict(xyz["assetToFundingMultiplier"])
        caps = dict(body(v["info"]["perpDexLimits_xyz"])["coinToOiCap"])
        meta, _ = body(v["info"]["metaAndAssetCtxs_xyz"])
        uni = {u["name"]: u for u in meta["universe"]}
        settings[name] = {c: (uni[c].get("deployerFeeScale"), uni[c].get("growthMode"), mult.get(c), caps.get(c))
                          for c in COINS}
        # listings and their delisted flags are settings; open interest moves between reads and is checked below
        settings[name]["bmnr_listings"] = tuple((r["dex"], r["name"], r.get("isDelisted"))
                                                for r in v["summary"]["bmnr_listings"])
    same = len({json.dumps(s, sort_keys=True) for s in settings.values()}) == 1
    check("venue settings identical in every venue read (fee scale, growth mode, funding multiplier, OI cap, "
          "BMNR listings and delisted flags)", same and len(venues) >= 1,
          ", ".join(f"{n} {venues[n]['started_utc']}" for n in venues))
    vname = sorted(venues)[-1]
    v = venues[vname]
    st = settings[vname]
    listings = [(r["dex"], r["name"], r["openInterest"]) for n in sorted(venues)
                for r in venues[n]["summary"]["bmnr_listings"]]
    others = [x for x in listings if x[1] != "xyz:BMNR"]
    check("xyz:BMNR is the only BMNR perpetual with open interest across every dex in perpDexs, in every venue read",
          all(float(x[2]) == 0 for x in others),
          "; ".join(f"{x[1]} OI {x[2]}" for x in listings[:len(venues[vname]['summary']['bmnr_listings'])]))
    fees_md = doc_text(v["docs"]["trading/fees.md"])
    tier0 = next(ln for ln in fees_md.splitlines() if ln.startswith("| 0    |"))
    tier6 = next(ln for ln in fees_md.splitlines() if ln.startswith("| 6    |"))
    t0_taker = float(tier0.split("|")[3].strip().rstrip("%"))
    t0_maker = float(tier0.split("|")[4].strip().rstrip("%"))
    t6_taker = float(tier6.split("|")[3].strip().rstrip("%"))
    funding_md = doc_text(v["docs"]["trading/funding.md"])
    check("fee and funding docs carry the quoted rules",
          "When growth mode is activated for an HIP-3 perp" in fees_md and "args.deployerFeeScale * 2" in fees_md
          and "0.00125% every hour" in funding_md, "fees.md tier table + feeRates(); funding.md interest rate")

    def hip3_scale(c):
        fs = float(st[c][0])
        scale = fs + 1 if fs < 1 else fs * 2
        return scale * (0.1 if st[c][1] == "enabled" else 1.0)

    # ---- 3. funding carry
    carry = {}
    for c in COINS:
        frs = [r for p in cap["history"][f"{c}_funding_pages"] for r in body(p)]
        frs = sorted({r["time"]: r for r in frs if r["time"] <= close_ms}.values(), key=lambda r: r["time"])
        carry[c] = {"rows": frs}
        for days in (30, 90):
            win = [r for r in frs if r["time"] > close_ms - days * 86_400_000]
            rates = [float(r["fundingRate"]) for r in win]
            carry[c][days] = {"n": len(win), "mean_ann": statistics.fmean(rates) * 8760 * 100,
                              "median_ann": statistics.median(rates) * 8760 * 100,
                              "neg": sum(1 for x in rates if x < 0) / len(rates) * 100,
                              "first": win[0], "last": win[-1], "sum": sum(rates)}
        check(f"{c} funding: exactly 720 hourly rows in the 30-day window and 2,160 in the 90-day window",
              carry[c][30]["n"] == 720 and carry[c][90]["n"] == 2160,
              f"30 d {carry[c][30]['n']}, 90 d {carry[c][90]['n']}, first row {iso(frs[0]['time'])}")
    floor = 0.0000125 * float(st["xyz:BMNR"][2]) * 8760 * 100

    # ---- 4. depth at the close, against open interest and the post's $10M order
    oi = {}
    for c in COINS:
        u, x = c2["ctx"][c]
        oi[c] = float(x["openInterest"]) * float(x["oraclePx"])
    bk = c2["book"]
    check("close +2 s full book reaches beyond 50 bp of mid on both sides",
          bk["bid_reach_bp"] > 50 and bk["ask_reach_bp"] > 50,
          f"bid {bk['bid_reach_bp']:.0f} bp, ask {bk['ask_reach_bp']:.0f} bp (20 levels a side)")
    recompute = sum(p * s for p, s in bk["bids"] if abs(p - bk["mid"]) / bk["mid"] * 1e4 <= 25 + 1e-9)
    check("banded notional recomputes from the raw levels", abs(recompute - bk["bid_25"]) < 0.01,
          f"bid within 25 bp {money(recompute)}")

    # ---- 5. basis gate at the Nasdaq close
    npaths = sorted(glob.glob(os.path.join(folder, f"bmnr_nasdaq_r*_{tag}.json")))
    nasdaq_close, nasdaq_src, info_close, info_src = None, None, None, None
    want = day.strftime("%m/%d/%Y")
    want_txt = f"Closed at {day:%b} {day.day}, {day.year}"
    for p in npaths:
        n = load(p)
        h = n["history"]["BMNR"]
        rows_h = body(h)["data"]["tradesTable"]["rows"] if h["status"] == 200 else []
        hit = [r for r in rows_h if r["date"] == want]
        if hit and nasdaq_close is None:
            nasdaq_close = float(hit[0]["close"].lstrip("$"))
            nasdaq_src = (os.path.basename(p), h["server_date"], hit[0])
        inf = body(n["info"]["BMNR"])["data"]
        sec = inf.get("secondaryData") or {}
        if sec.get("lastSalePrice") and want_txt in (sec.get("lastTradeTimestamp") or "") and info_close is None:
            info_close = float(sec["lastSalePrice"].lstrip("$"))
            info_src = (os.path.basename(p), n["info"]["BMNR"]["server_date"], sec)
    if rehearsal and nasdaq_close is None:
        nasdaq_close = float(c2["ctx"]["xyz:BMNR"][1]["oraclePx"])
        nasdaq_src = ("REHEARSAL placeholder: oracle", "", {})
    check("Nasdaq close for the day archived (daily history Close/Last, or the quote record's 'Closed at' sale)",
          nasdaq_close is not None or info_close is not None,
          (f"history {nasdaq_src[0]} {nasdaq_src[2]}" if nasdaq_src else "history row not posted")
          + (f"; quote record {info_src[0]} {info_src[2].get('lastSalePrice')} {info_src[2].get('lastTradeTimestamp')}"
             if info_src else ""))
    u, x = c2["ctx"]["xyz:BMNR"]
    refs = {"mark": float(x["markPx"]), "oracle": float(x["oraclePx"]), "book mid": bk["mid"]}
    closes = {}
    if nasdaq_close is not None:
        closes["Nasdaq official close"] = nasdaq_close
    if info_close is not None:
        closes["Nasdaq quote record close"] = info_close
    gate = {}
    for cn, cv in closes.items():
        for rn, rv in refs.items():
            gate[(cn, rn)] = (rv / cv - 1) * 1e4
    tick_bp = 0.01 / (next(iter(closes.values())) if closes else refs["oracle"]) * 1e4

    # ---- 6. 30-minute exposure
    m1 = sorted(body(cap["history"]["xyz:BMNR_candles_1m"]), key=lambda k: k["t"])
    m1 = [k for k in m1 if close_ms - 86_400_000 <= k["t"] < close_ms]
    cl = [float(k["c"]) for k in m1]
    w30 = [abs(math.log(cl[i + 30] / cl[i])) * 1e4 for i in range(len(cl) - 30)]
    h1 = sorted(body(cap["history"]["xyz:BMNR_candles_1h"]), key=lambda k: k["t"])
    h1 = [k for k in h1 if k["T"] < close_ms]
    hr = [abs(math.log(float(b["c"]) / float(a["c"]))) * 1e4 for a, b in zip(h1, h1[1:])]
    prem = [float(r["premium"]) for r in carry["xyz:BMNR"]["rows"]]
    dprem = [abs(b - a) * 1e4 for a, b in zip(prem, prem[1:])]
    after = {lab: float(snaps[lab]["ctx"]["xyz:BMNR"][1]["markPx"]) for lab in snaps}
    realized = (after["close_+1800s"] / after["close_+2s"] - 1) * 1e4 if "close_+1800s" in after else float("nan")
    check("1-minute candles cover the 24 h before the close", len(m1) >= 1380, f"{len(m1)} candles")

    # ---- 7. Uniswap v4 pool at the close block, gas
    chain = load(os.path.join(folder, f"bmnr_chain_{tag}.json"))
    r = chain["reads"]
    cb, nb = r["close_block"], r["next_block"]
    check("close block: timestamp <= close < next block's timestamp", cb["timestamp"] <= close.timestamp() < nb["timestamp"],
          f"block {cb['number']} at {iso(cb['timestamp'] * 1000)} UTC; {nb['number']} at {iso(nb['timestamp'] * 1000)} UTC")
    s0 = words(r["getSlot0"])
    sqrtp = s0[0] / 2 ** 96
    tick = signed(s0[1])
    proto, lpfee = s0[2], s0[3]
    liq = words(r["getLiquidity"])[0]
    init = r["initialize_logs"]
    check("exactly one Initialize log for the poolId, currency0 wBMNRC, currency1 USDC",
          len(init) == 1 and init[0]["topics"][2][-40:] == WBMNRC[2:] and init[0]["topics"][3][-40:] == USDC[2:],
          f"block {int(init[0]['blockNumber'], 16)}, tx {init[0]['transactionHash'][:12]}..")
    iw = words(init[0]["data"])
    fee_i, spacing, hooks = iw[0], signed(iw[1]), iw[2]
    mods = [lg for lg in r["liquidity_receipt"]["logs"] if lg["address"].lower() == POOL_MANAGER
            and lg["topics"][0] == MODIFY_TOPIC and lg["topics"][1] == POOL_ID]
    check("the Initialize tx holds exactly one ModifyLiquidity for the poolId", len(mods) == 1, f"{len(mods)} found")
    mw = words(mods[0]["data"])
    tl, tu, ld = signed(mw[0]), signed(mw[1]), signed(mw[2])
    check("pool liquidity at the close block equals the single minted position's liquidityDelta", liq == ld,
          f"getLiquidity {liq:,}; ModifyLiquidity ticks {tl}..{tu}, liquidityDelta {ld:,}")
    spl, spu = 1.0001 ** (tl / 2), 1.0001 ** (tu / 2)
    amt0 = liq * (spu - sqrtp) / (sqrtp * spu) / 1e6 if spl < sqrtp < spu else float("nan")
    amt1 = liq * (sqrtp - spl) / 1e6 if spl < sqrtp < spu else float("nan")
    pm_bal = words(r["wbmnrc_poolmanager_balance"])[0] / 1e6
    supply = words(r["wbmnrc_totalSupply"])[0] / 1e6
    price = sqrtp ** 2
    pm = "0x" + POOL_MANAGER[2:].rjust(64, "0")
    touches = [int(lg["blockNumber"], 16) for lg in r["wbmnrc_transfers"] if pm in (lg["topics"][1], lg["topics"][2])]
    zf, oz = proto & 0xFFF, proto >> 12
    swap_fee = zf + lpfee - zf * lpfee / 1e6
    swapped_in = sum(int(lg["data"], 16) for lg in r["wbmnrc_transfers"]
                     if lg["topics"][2] == pm and lg["transactionHash"] != LIQ_TX) / 1e6
    check("PoolManager's wBMNRC balance = position's wBMNRC (from L and range) + swap fees on wBMNRC swapped in",
          abs(pm_bal - amt0 - swapped_in * swap_fee / 1e6) < 0.001,
          f"{pm_bal:.6f} = {amt0:.6f} + {swapped_in:.6f} x {swap_fee / 1e4:.4f}% ({swapped_in * swap_fee / 1e6:.6f})")
    gas_used = [int(rc["gasUsed"], 16) for rc in r["swap_receipts"].values()]
    gas_med = statistics.median(gas_used)
    candles = json.loads(r["coinbase_eth_usd_1h"]["body"])
    eth_candle = next((k for k in candles if k[0] == int(close.timestamp()) - 3600), candles[0])
    eth_usd = float(eth_candle[4])
    check("Coinbase ETH-USD candle is the hour ending at the close", eth_candle[0] == int(close.timestamp()) - 3600,
          f"start {iso(eth_candle[0] * 1000)} UTC, close ${eth_usd:,.2f}")
    gas_usd = gas_med * cb["baseFeePerGas"] / 1e18 * eth_usd

    # ---- 8. tables
    print()
    print("1. Funding carry to a short (simple: mean hourly rate x 8,760); positive = shorts are paid")
    print(f"   {'perp':10} {'30d mean':>9} {'30d med':>8} {'30d neg h':>9} {'90d mean':>9} {'90d med':>8} {'90d neg h':>9}")
    for c in COINS:
        a, b = carry[c][30], carry[c][90]
        print(f"   {c:10} {a['mean_ann']:8.2f}% {a['median_ann']:7.2f}% {a['neg']:8.1f}% {b['mean_ann']:8.2f}% "
              f"{b['median_ann']:7.2f}% {b['neg']:8.1f}%")
        for d in (30, 90):
            row("carry", f"{d}-day mean funding, annualized", c, round(carry[c][d]["mean_ann"], 2), "%/yr",
                f"capture history.{c}_funding_pages")
            row("carry", f"{d}-day median funding, annualized", c, round(carry[c][d]["median_ann"], 2), "%/yr",
                f"capture history.{c}_funding_pages")
            row("carry", f"{d}-day share of hours with negative funding", c, round(carry[c][d]["neg"], 1), "%",
                f"capture history.{c}_funding_pages")
    print(f"   interest-rate baseline (funding equals it when the premium is small; not a floor): 0.00125%/h x xyz "
          f"funding multiplier {st['xyz:BMNR'][2]} x 8,760 = {floor:.3f}%/yr")
    row("carry", "interest-rate baseline (interest rate x xyz multiplier; funding equals it when the premium is small)",
        "xyz:BMNR", round(floor, 3), "%/yr", "funding.md + perpDexs assetToFundingMultiplier")

    print()
    print(f"2. Displayed depth, xyz:BMNR, full-precision book (20 levels a side)")
    for lab, s in snaps.items():
        b_ = s["book"]
        print(f"   {s['name']:14} book time {iso(b_['time'])} UTC  mid {b_['mid']:.4f}  spread {b_['spread_bp']:.1f} bp  "
              + "  ".join(f"<= {b} bp bid {money(b_[f'bid_{b}'])} / ask {money(b_[f'ask_{b}'])}" for b in BANDS_BP)
              + f"  total bid {money(b_['bid_total'])} / ask {money(b_['ask_total'])}")
        for b in BANDS_BP:
            for side in ("bid", "ask"):
                row("depth", f"{s['name']}: resting {side} notional within {b} bp of mid", "xyz:BMNR",
                    round(b_[f"{side}_{b}"], 2), "USD", f"capture live.{lab}.xyz:BMNR_book_sffull")
    b4 = c2["book4"]
    print(f"   close +2 s, 4-sig-fig book: total bid {money(b4['bid_total'])} to {b4['bid_reach_bp']:.0f} bp, "
          f"ask {money(b4['ask_total'])} to {b4['ask_reach_bp']:.0f} bp")
    for c in COINS:
        print(f"   open interest {c}: {money(oi[c])} (openInterest x oraclePx); xyz OI cap (coinToOiCap, read as "
              f"dollars by assumption) {float(st[c][3]):,.0f}")
        row("depth", "open interest at close +2 s", c, round(oi[c], 0), "USD", "capture live.close_+2s.meta_and_ctxs")
    row("depth", "xyz OI cap as published (coinToOiCap)", "xyz:BMNR", st["xyz:BMNR"][3], "as published",
        "venue perpDexLimits_xyz")
    print(f"   the post's $10,000,000 order = {POST_ORDER / bk['bid_50']:,.0f}x bid depth within 50 bp, "
          f"{POST_ORDER / bk['bid_total']:,.0f}x the displayed bid book, {POST_ORDER / oi['xyz:BMNR']:.1f}x open interest")
    row("depth", "post's $10M order / bid depth within 50 bp", "xyz:BMNR", round(POST_ORDER / bk["bid_50"], 1), "x", "derived")
    row("depth", "post's $10M order / open interest", "xyz:BMNR", round(POST_ORDER / oi["xyz:BMNR"], 2), "x", "derived")

    print()
    print(f"3. Basis gate ({GATE_BP} bp, from {HANDOFF.split(' ')[0]}); the handoff gives no price definition, so "
          f"each perp price is tested against each Nasdaq close figure. One cent = {tick_bp:.1f} bp.")
    for (cn, rn), bp in gate.items():
        print(f"   {rn:8} {refs[rn]:.4f} vs {cn} {closes[cn]:.4f}: {bp:+.1f} bp -> {'PASS' if abs(bp) <= GATE_BP else 'FAIL'}")
        row("basis gate", f"{rn} vs {cn}", "xyz:BMNR", round(bp, 1), "bp", "capture close +2 s; Nasdaq archive")
    verdicts = {abs(bp) <= GATE_BP for bp in gate.values()}
    gate_result = ("NOT TESTABLE (no archived Nasdaq close)" if not gate else
                   "PASS" if verdicts == {True} else ("FAIL" if verdicts == {False} else "STRADDLES"))
    print(f"   gate result: {gate_result}")
    row("basis gate", "result across references", "xyz:BMNR", gate_result, "", "derived")

    print()
    print("4. wBMNRC/USDC Uniswap v4 pool at the close block")
    print(f"   block {cb['number']} ({iso(cb['timestamp'] * 1000)} UTC); poolId {POOL_ID}")
    print(f"   price {price:.6f} USDC per wBMNRC (tick {tick}); liquidity {liq:,}; position ticks {tl}..{tu} "
          f"= {1.0001 ** tl:.4f}..{1.0001 ** tu:.4f}; fee {fee_i} pips, tickSpacing {spacing}, hooks {hex(hooks)}")
    print(f"   position holds {amt0:.6f} wBMNRC + {amt1:.6f} USDC = {money(amt0 * price + amt1)} at the pool price "
          f"(not NAV); wBMNRC supply {supply:.6f}")
    row("pool", "position range low", "wBMNRC/USDC", round(1.0001 ** tl, 6), "USDC per wBMNRC", f"ModifyLiquidity tick {tl}")
    row("pool", "position range high", "wBMNRC/USDC", round(1.0001 ** tu, 6), "USDC per wBMNRC", f"ModifyLiquidity tick {tu}")
    print(f"   swap fee {swap_fee / 1e4:.4f}% (lpFee {lpfee} + protocolFee {zf} pips); last wBMNRC move in or out "
          f"of the PoolManager: block {max(touches)} ({len(touches)} moves since the mint)")
    for k, val, unit in (("price", round(price, 6), "USDC per wBMNRC"), ("liquidity", liq, "L"),
                         ("wBMNRC in position", round(amt0, 6), "wBMNRC"), ("USDC in position", round(amt1, 6), "USDC"),
                         ("position value at the pool price (not NAV)", round(amt0 * price + amt1, 2), "USD"),
                         ("swap fee", round(swap_fee / 1e4, 4), "%")):
        row("pool", k, "wBMNRC/USDC", val, unit, f"eth_call at block {cb['number']}")

    print()
    print("5. Keeper round trip, public parts only (bridge-proof and Felix stock-leg costs are unsourced and "
          "excluded from every total)")
    taker0, taker6 = t0_taker * hip3_scale("xyz:BMNR"), t6_taker * hip3_scale("xyz:BMNR")
    print(f"   xyz:BMNR taker fee: base {t0_taker:.3f}% (tier 0) .. {t6_taker:.3f}% (tier 6) x HIP-3 scale "
          f"{hip3_scale('xyz:BMNR'):g} (deployerFeeScale {st['xyz:BMNR'][0]}, growthMode {st['xyz:BMNR'][1]}) = "
          f"{taker0:.3f}% .. {taker6:.3f}%")
    print(f"   gas: base fee {cb['baseFeePerGas'] / 1e9:.3f} gwei x median pool-swap gas {gas_med:,.0f} x ETH "
          f"${eth_usd:,.2f} = ${gas_usd:.2f} per Ethereum swap (tip excluded)")
    print(f"   30-min exposure: BMNR perp |30-min move| over the 24 h of 1-min candles p50 {quantile(w30, .5):.0f} bp, "
          f"p95 {quantile(w30, .95):.0f} bp, max {max(w30):.0f} bp; hourly since listing p95 {quantile(hr, .95):.0f} bp "
          f"(x sqrt(1/2) = {quantile(hr, .95) * math.sqrt(.5):.0f} bp, scaling assumption); realized close +2 s to +30 min "
          f"{'not read' if math.isnan(realized) else f'{realized:+.0f} bp'}; hedged basis risk: hourly premium change p95 "
          f"{quantile(dprem, .95):.1f} bp")
    row("exposure", "30-min |move| p95, 24 h of 1-min candles", "xyz:BMNR", round(quantile(w30, .95), 1), "bp", "capture 1m")
    row("exposure", "1-h |move| p95 since listing", "xyz:BMNR", round(quantile(hr, .95), 1), "bp", "capture 1h")
    row("exposure", "realized close +2 s to +30 min (mark)", "xyz:BMNR",
        "not read" if math.isnan(realized) else round(realized, 1), "bp", "capture live")
    row("exposure", "hourly premium change p95", "xyz:BMNR", round(quantile(dprem, .95), 2), "bp", "capture funding")
    row("keeper", "xyz:BMNR taker fee, tier 0 (base x HIP-3 scale)", "xyz:BMNR", round(taker0, 4), "%", "fees.md + market list")
    row("keeper", "xyz:BMNR taker fee, tier 6 (base x HIP-3 scale)", "xyz:BMNR", round(taker6, 4), "%", "fees.md + market list")
    row("keeper", "gas per Ethereum pool swap (base fee x median swap gas x ETH-USD; tip excluded)", "wBMNRC/USDC",
        round(gas_usd, 4), "USD", f"block {cb['number']} + swap receipts + Coinbase")
    c30 = carry["xyz:BMNR"][30]["mean_ann"]
    c90 = carry["xyz:BMNR"][90]["mean_ann"]

    def days(bp_, ann):
        return bp_ / (ann * 100 / 365) if ann > 0 else float("inf")

    # Headline: sell the whole bid depth within 25 bp (every level is printed in RAW_PROOF), buy it back on the asks.
    head_n = bk["bid_25"]
    head_e, head_x = walk(bk["bids"], bk["mid"], head_n), walk(bk["asks"], bk["mid"], head_n)
    head_rt = head_e + head_x + 2 * taker0 * 100
    print(f"   headline: selling the whole bid depth within 25 bp ({money(head_n)}) averages {head_e:.1f} bp from mid; "
          f"buying the same dollar amount back averages {head_x:.1f} bp; round trip with 2 x {taker0:.3f}% taker = {head_rt:.1f} bp = "
          f"{days(head_rt, c30):.1f} days of 30-day carry, {days(head_rt, c90):.1f} days of 90-day carry")
    for k, val, unit in (("headline ticket (bid depth within 25 bp)", round(head_n, 2), "USD"),
                         ("headline entry, average bp from mid", round(head_e, 1), "bp"),
                         ("headline exit, average bp from mid", round(head_x, 1), "bp"),
                         ("headline perp round trip", round(head_rt, 1), "bp"),
                         ("headline days of 30-day carry", round(days(head_rt, c30), 1), "days"),
                         ("headline days of 90-day carry", round(days(head_rt, c90), 1), "days")):
        row("keeper", k, "xyz:BMNR", val, unit, "derived from close +2 s book")
    print(f"   {'ticket':>12} {'entry bp':>9} {'exit bp':>8} {'perp round trip':>16} "
          f"{'days of 30d carry':>18} {'days of 90d carry':>18}   (bp = average fill vs mid)")
    sizing = []
    for t in TICKETS:
        e = walk(bk["bids"], bk["mid"], t)
        x_ = walk(bk["asks"], bk["mid"], t)
        if e is None or x_ is None:
            print(f"   {money(t):>12} exceeds the displayed close book (bid {money(bk['bid_total'])}, ask {money(bk['ask_total'])})")
            row("keeper", f"ticket {money(t)}: round trip", "xyz:BMNR", "exceeds displayed book", "", "derived")
            continue
        rt = e + x_ + 2 * taker0 * 100
        d30, d90 = days(rt, c30), days(rt, c90)
        sizing.append((t, e, rt, d30, x_, None, d90))
        print(f"   {money(t):>12} {e:9.1f} {x_:8.1f} {rt:13.1f} bp {d30:15.1f} d {d90:15.1f} d")
        row("keeper", f"ticket {money(t)}: perp round trip (2 x tier-0 taker + average entry and exit slippage)",
            "xyz:BMNR", round(rt, 1), "bp", "derived")
        row("keeper", f"ticket {money(t)}: days of 30-day carry to repay the perp round trip", "xyz:BMNR",
            round(d30, 1), "days", "derived")
        row("keeper", f"ticket {money(t)}: days of 90-day carry to repay the perp round trip", "xyz:BMNR",
            round(d90, 1), "days", "derived")
    print(f"   pool leg: swap fee {swap_fee / 1e4:.4f}% and ${gas_usd:.2f} gas per swap; the pool holds "
          f"{money(amt0 * price + amt1)}, so no listed ticket fits through it")
    row("keeper", "bridge-proof cost", "BMNRC", "unsourced", "", "not found in post, docs or repo")
    row("keeper", "Felix stock-leg cost", "BMNRC", "unsourced", "", "not found in post, docs or repo")
    within = [z[0] for z in sizing if z[1] <= 25]
    print()
    print(f"6. Sizing: largest listed ticket whose short entry averages within 25 bp of mid on the close book: "
          f"{money(max(within)) if within else 'none'}; "
          f"{'funding pays the short' if c30 > 0 else 'shorts PAY funding: carry never repays the round trip'}")

    # ---- 9. checks
    print()
    print("Checks")
    for n_, ok, d in checks:
        print(f"   {'PASS' if ok else 'FAIL'}  {n_}" + (f"  [{d}]" if d else ""))
    print(f"   {sum(ok for _, ok, _ in checks)}/{len(checks)} pass")

    with open(os.path.join(folder, f"bmnr_carry_depth_{tag}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["section", "metric", "coin", "value", "unit", "source"])
        w.writeheader()
        w.writerows(rows)
    extract = {"close_utc": cap["close_utc"], "note": "Verbatim xyz:BMNR book responses and the three coins' context "
               "rows from the capture; full responses and their bytes are in bmnr_capture file", "reads": {}}
    for lab, s in snaps.items():
        snap = live[lab]
        extract["reads"][lab] = {
            "xyz:BMNR_book_sffull": {k: snap["xyz:BMNR_book_sffull"][k] for k in ("request", "status", "server_date",
                                                                                 "fetched_utc", "body")},
            "meta_and_ctxs_rows": {c: {"universe": s["ctx"][c][0], "ctx": s["ctx"][c][1]} for c in COINS},
            "meta_and_ctxs_body_sha256": hashlib.sha256(snap["meta_and_ctxs"]["body"].encode()).hexdigest(),
            "meta_and_ctxs_server_date": snap["meta_and_ctxs"]["server_date"]}
    with open(os.path.join(folder, f"bmnr_close_reads_{tag}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(extract, f, indent=1)
        f.write("\n")
    m1_all = sorted(body(cap["history"]["xyz:BMNR_candles_1m"]), key=lambda k: k["t"])
    anchor = next((k for k in m1_all if k["t"] <= bk["time"] <= k["T"]), None)
    anchor_kind = "the 1-minute candle holding the book time"
    if anchor is None:  # no trade in the book's minute: Hyperliquid writes no candle for it
        anchor = next((k for k in reversed(m1_all) if k["T"] < bk["time"]), None)
        anchor_kind = "no trade in the book's minute, so the last 1-minute candle before it"
    write_docs(folder, tag, dict(locals()))
    return all(ok for _, ok, _ in checks)


def write_docs(folder, tag, L):
    """RAW_PROOF.md (verbatim reads, decode, replays for each headline figure) and README.md (the note)."""
    reads_name = f"bmnr_close_reads_{tag}.json"
    lines = open(os.path.join(folder, reads_name), encoding="utf-8").read().split("\n")

    def find(start_key, field, after=0):
        i = next(n for n, ln in enumerate(lines) if n >= after and ln.strip().startswith(f'"{start_key}"'))
        j = next(n for n, ln in enumerate(lines) if n > i and ln.strip().startswith(f'"{field}"'))
        return j + 1, lines[j].strip().rstrip(",")

    c2line = next(n for n, ln in enumerate(lines) if ln.strip().startswith('"close_+2s"'))
    book_n, _ = find("xyz:BMNR_book_sffull", "body", c2line)
    bmnr_ctx = next(n for n, ln in enumerate(lines) if n > c2line and ln.strip().startswith('"xyz:BMNR"'))
    mark_n, mark_l = find("ctx", "markPx", bmnr_ctx)
    orc_n, orc_l = find("ctx", "oraclePx", bmnr_ctx)
    oi_n, oi_l = find("ctx", "openInterest", bmnr_ctx)
    bk, c2, x = L["bk"], L["c2"], L["c2"]["ctx"]["xyz:BMNR"][1]
    raw_book = json.loads(L["live"]["close_+2s"]["xyz:BMNR_book_sffull"]["body"])
    mid = bk["mid"]

    def lv(side, band):
        return [z for z in raw_book["levels"][side] if abs(float(z["px"]) - mid) / mid * 1e4 <= band + 1e-9]

    def vb(levels):
        return " ".join(f"{z['px']}x{z['sz']}" for z in levels)

    b10 = lv(0, 10)
    sum10 = " + ".join(f"{z['px']}x{z['sz']}" for z in b10)
    close_ms, cap_sha = L["close_ms"], hashlib.sha256(open(os.path.join(folder, f"bmnr_capture_{tag}.json"), "rb").read()).hexdigest()
    a = L["anchor"]
    r, cb, nb = L["r"], L["cb"], L["nb"]
    pid = POOL_ID[2:]
    blk = hex(cb["number"])
    carry30 = L["carry"]["xyz:BMNR"][30]
    first, last = carry30["first"], carry30["last"]
    gate_lines = "; ".join(f"{rn} vs {cn}: ({L['refs'][rn]:.4f}/{L['closes'][cn]:.4f} - 1) x 1e4 = {bp:+.1f} bp"
                           for (cn, rn), bp in L["gate"].items())
    ns = L["nasdaq_src"]
    isrc = L["info_src"]
    hp = "https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d"
    for trim in range(4):  # Fable's trim order, applied only as far as needed to stay under 5,600
        p = []
        p.append(f"# Raw proof: xyz:BMNR hedge leg, close of {tag} ({L['cap']['close_utc'][11:]} UTC)")
        p.append(f"`L<n>` = line n of `{reads_name}`: verbatim Hyperliquid responses copied from "
                 f"`bmnr_capture_{tag}.json` (sha256 `{cap_sha}`). Pool reads: `bmnr_chain_{tag}.json`.")
        p.append("\n## 1. Close book and banded depth (Hyperliquid books are live-only)")
        p.append(f"L{book_n}: `{{\"type\":\"l2Book\",\"coin\":\"xyz:BMNR\"}}`, server Date `{c2['server_date']}`, book "
                 f"`time` {raw_book['time']} = {iso(raw_book['time'])} UTC ({(raw_book['time'] - close_ms) / 1000:.1f} s after the close).")
        p.append(f"- Best bid {raw_book['levels'][0][0]['px']} / ask {raw_book['levels'][1][0]['px']}: mid {mid:.4f}, "
                 f"spread {bk['spread_bp']:.1f} bp. Band = levels with |px - mid|/mid <= band; notional = sum px x sz.")
        # Asks the headline exit consumes (buying back the bid depth within 25 bp), verbatim
        need, used = L["head_n"], []
        for z in raw_book["levels"][1]:
            if need <= 1e-9:
                break
            used.append(z)
            need -= float(z["px"]) * float(z["sz"])
        if trim >= 3:
            p.append(f"- Levels as px x sz, both strings verbatim from L{book_n}. Bids within 25 bp: {vb(lv(0, 25))} "
                     f"(bids within 50 bp total {money(bk['bid_50'])}; all levels at L{book_n})")
        else:
            p.append(f"- Levels as px x sz, both strings verbatim from L{book_n}. Bids within 50 bp: {vb(lv(0, 50))}")
        p.append(f"- Asks the headline exit consumes: {vb(used)}")
        p.append((f"- Bid within 10 bp = {sum10} = {money(bk['bid_10'])}. " if trim < 1 else "- ")
                 + f"Within 10/25/50 bp: bid {money(bk['bid_10'])}/{money(bk['bid_25'])}/{money(bk['bid_50'])}, ask "
                 f"{money(bk['ask_10'])}/{money(bk['ask_25'])}/{money(bk['ask_50'])} (ask levels: L{book_n}).")
        units = sum(float(z["sz"]) for z in lv(0, 25))
        p.append(f"- Headline: sell every bid within 25 bp: {money(L['head_n'])} for {units:,.2f} BMNR, VWAP "
                 f"{L['head_n'] / units:.5f}, (mid - VWAP)/mid = {L['head_e']:.1f} bp; buy the same dollar amount back on the "
                 f"asks above: {L['head_x']:.1f} bp; + 2 x {L['taker0']:.3f}% taker = {L['head_rt']:.1f} bp round trip.")
        if a:
            p.append(f"- Anchor, {L['anchor_kind']}: `{json.dumps({k: a[k] for k in ('t', 'o', 'h', 'l', 'c')}, separators=(',', ':'))}`: "
                     f"low {a['l']}, high {a['h']}; book mid {mid:.4f}, best bid {raw_book['levels'][0][0]['px']}, best ask "
                     f"{raw_book['levels'][1][0]['px']}. Replay (Hyperliquid keeps ~5,000 1-minute candles, about 3.5 days): "
                     f"`curl -s {hp} '{{\"type\":\"candleSnapshot\",\"req\":{{\"coin\":\"xyz:BMNR\",\"interval\":\"1m\","
                     f"\"startTime\":{a['t']},\"endTime\":{a['T']}}}}}'`")
        p.append("\n## 2. 15 bp basis gate (postfiatl1v2 handoff: \"Entry gates: basis ≤ 15 bps\"; no price definition given)")
        if ns and ns[0].endswith(".json"):
            p.append(f"- Nasdaq daily history (`{ns[0]}`, server Date `{load(os.path.join(folder, ns[0]))['history']['BMNR']['server_date']}`): "
                     f"`{json.dumps(ns[2], separators=(',', ':'))}`. Replay: `curl -s -A 'Mozilla/5.0' "
                     f"'https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks&fromdate={tag}&todate={tag}'`")
        if isrc:
            p.append(f"- Nasdaq quote record (`{isrc[0]}`, server Date `{isrc[1]}`) secondaryData: "
                     f"`{json.dumps({k: isrc[2].get(k) for k in ('lastSalePrice', 'lastTradeTimestamp')}, separators=(',', ':'))}`")
            if not (ns and ns[0].endswith(".json")):
                p.append(f"- Nasdaq's daily history row for {tag} was not posted when read; once posted, its Close/Last "
                         f"is the official close to compare: `curl -s -A 'Mozilla/5.0' 'https://api.nasdaq.com/api/quote/BMNR/historical"
                         f"?assetclass=stocks&fromdate={tag}&todate={tag}'`")
        gl = gate_lines
        if trim >= 2 and len(L["closes"]) > 1:
            c0 = next(iter(L["closes"]))
            gl = "; ".join((f"{rn} vs {cn}: ({L['refs'][rn]:.4f}/{L['closes'][cn]:.4f} - 1) x 1e4 = {bp:+.1f} bp" if cn == c0
                            else f"{rn} vs {cn} {bp:+.1f} bp") for (cn, rn), bp in L["gate"].items())
        p.append(f"- L{mark_n} `{mark_l}`, L{orc_n} `{orc_l}`, book mid {mid:.4f}: {gl}. Result: **{L['gate_result']}** "
                 f"(one cent = {L['tick_bp']:.1f} bp).")
        p.append("\n## 3. Open interest against the post's $10 million order")
        p.append(f"- L{oi_n} `{oi_l}` x oraclePx {x['oraclePx']} = {money(L['oi']['xyz:BMNR'])}. $10,000,000 / that = "
                 f"{POST_ORDER / L['oi']['xyz:BMNR']:.1f}x; / bid depth within 50 bp {money(bk['bid_50'])} = {POST_ORDER / bk['bid_50']:,.0f}x.")
        p.append(f"\n## 4. wBMNRC/USDC Uniswap v4 pool at block {cb['number']}")
        p.append(f"- Block {cb['number']} time {cb['timestamp']} ({iso(cb['timestamp'] * 1000)} UTC) <= close < block {nb['number']} "
                 f"time {nb['timestamp']} ({iso(nb['timestamp'] * 1000)} UTC).")
        p.append(f"- StateView `{STATE_VIEW}` `getSlot0(bytes32)` `0xc815641c` + poolId -> `{r['getSlot0']}`: word 0 sqrtPriceX96 "
                 f"{words(r['getSlot0'])[0]}, price = (sqrtPriceX96/2^96)^2 = {L['price']:.6f} USDC per wBMNRC (both 6 decimals); "
                 f"word 3 lpFee {L['lpfee']}; word 2 protocolFee {L['proto']} = {L['zf']} pips each way.")
        p.append(f"- `getLiquidity(bytes32)` `0xfa6793d5` + poolId -> `{r['getLiquidity']}` = {L['liq']:,}. Single position, ticks "
                 f"{L['tl']}..{L['tu']} (ModifyLiquidity in tx `{LIQ_TX}`): holds {L['amt0']:.6f} wBMNRC + {L['amt1']:.6f} USDC.")
        good = [u for u, rc in r.get("replay_check", {}).items() if rc.get("matches")]
        first_node = good[0] if good else RPCS[0]
        also = f" (same hex from {', '.join('`' + u + '`' for u in good[1:])})" if len(good) > 1 else ""
        p.append(f"- Replay: `curl -s {first_node} -H 'Content-Type: application/json' -d "
                 f"'{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_call\",\"params\":[{{\"to\":\"{STATE_VIEW}\",\"data\":\"0xfa6793d5{pid}\"}},"
                 f"\"{blk}\"]}}'`{also}; swap 0xfa6793d5 for 0xc815641c for getSlot0.")
        p.append("\n## 5. 30-day funding carry, xyz:BMNR")
        p.append(f"- {carry30['n']} hourly rows, close - 30 d < time <= close; sum of fundingRate {carry30['sum']:.10f}; "
                 f"/ {carry30['n']} x 8,760 = {carry30['mean_ann']:.2f}%/yr. First `{json.dumps(first, separators=(',', ':'))}`, "
                 f"last `{json.dumps(last, separators=(',', ':'))}`.")
        p.append(f"- Replay (500 rows a call; repeat from the last row's time + 1): `curl -s {hp} '{{\"type\":\"fundingHistory\","
                 f"\"coin\":\"xyz:BMNR\",\"startTime\":{first['time']},\"endTime\":{close_ms}}}'`")
        proof = "\n".join(p) + "\n"
        if len(proof) <= 5600:
            break
    with open(os.path.join(folder, "RAW_PROOF.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(proof)
    print(f"RAW_PROOF.md: {len(proof):,} characters")
    if len(proof) > 5600:
        sys.exit(f"FAIL: RAW_PROOF.md is {len(proof):,} characters; the limit is 5,600 (Task Node keeps 6,000)")
    write_readme(folder, tag, L)


def write_readme(folder, tag, L):
    bk, carry, oi, st = L["bk"], L["carry"], L["oi"], L["st"]
    sizing, within = L["sizing"], L["within"]
    c30, c90 = L["c30"], L["c90"]
    best = max(within) if within else None
    bz = next((z for z in sizing if z[0] == best), None)
    close_et = L["close"].astimezone(ET)
    pos_val = L["amt0"] * L["price"] + L["amt1"]
    f = lambda v: f"{v:.2f}"  # noqa: E731
    m = []
    m.append(f"# xyz:BMNR as BMNRC's hedge: carry, displayed depth and keeper costs at the {close_et:%B %d, %Y} close")
    m.append("")
    m.append("## Decision")
    hd = lambda bp_, ann: bp_ / (ann * 100 / 365) if ann > 0 else float("inf")  # noqa: E731
    m.append(f"- **Ticket size:** the close book holds {money(L['head_n'])} of bids within 25 bp of mid. A BMNRC mint whose "
             f"hedge sells all of it averages {L['head_e']:.1f} bp from mid; buying the same dollar amount back averages "
             f"{L['head_x']:.1f} bp. With "
             f"the tier-0 taker fee both ways the perpetual's round trip is {L['head_rt']:.1f} bp, repaid by "
             f"{hd(L['head_rt'], c30):.1f} days of 30-day funding ({c30:.2f}%/yr) or {hd(L['head_rt'], c90):.1f} days of "
             f"90-day funding ({c90:.2f}%/yr)."
             + (f" The largest listed ticket whose entry averages within 25 bp is {money(best)}." if best else ""))
    others_ = [x for x in L["snaps"].values() if x["book"]["time"] != bk["time"]]
    if others_:
        thin = all(bk["bid_25"] < x["book"]["bid_25"] for x in others_)
        m.append(f"- **Timing:** the book 2 s after the bell {'was the thinnest of the ' + str(len(others_) + 1) + ' reads' if thin else 'is the one priced here'}: "
                 f"{money(bk['bid_25'])} of bids within 25 bp, spread {bk['spread_bp']:.1f} bp, against "
                 + "; ".join(f"{money(x['book']['bid_25'])}, spread {x['book']['spread_bp']:.1f} bp, at {x['name']}" for x in others_)
                 + ". The ticket above is sized on the close book; on this day a hedge placed away from the bell met up to "
                 f"{max(x['book']['bid_25'] for x in others_) / bk['bid_25']:.1f}x the bid depth within 25 bp (one day, measured).")
    m.append(f"- **The post's $10 million order** is {POST_ORDER / oi['xyz:BMNR']:.1f}x xyz:BMNR open interest "
             f"({money(oi['xyz:BMNR'])}) and {POST_ORDER / bk['bid_50']:,.0f}x the bid depth within 50 bp ({money(bk['bid_50'])}). "
             f"The whole displayed bid book ({money(bk['bid_total'])}) covers {bk['bid_total'] / POST_ORDER * 100:.1f}% of it. "
             f"The venue's published OI cap for xyz:BMNR is {float(st['xyz:BMNR'][3]):,.0f}; if that is dollars, as its scale "
             f"suggests, depth and not the cap limits a hedge of that size.")
    m.append(f"- **15 bp basis gate:** {L['gate_result']} at the close (see Results).")
    m.append(f"- **Public pool:** the wBMNRC/USDC Uniswap v4 pool holds {money(pos_val)} at the pool price (not NAV) in one "
             f"position between {1.0001 ** L['tl']:.4f} and {1.0001 ** L['tu']:.4f} USDC per wBMNRC, priced {L['price']:.4f} "
             f"at the close block. No listed ticket fits through it.")
    m.append("- **Constraints:** one close; displayed depth only (20 levels a side); public cost parts only. Bridge-proof and "
             "Felix stock-leg costs are unsourced and left out of every total.")
    m.append("")
    m.append("## Who uses it")
    m.append("A network treasury sizing a BMNRC mint, to set the ticket size the hedge can carry and the days of carry that "
             "repay the perpetual's entry and exit. A keeper sizing inventory against the same book.")
    m.append("")
    m.append("## Snapshot")
    m.append("| read | Hyperliquid book time (UTC) | mid | spread bp | bid <=10/25/50 bp | ask <=10/25/50 bp | displayed bid / ask |")
    m.append("|---|---|---|---|---|---|---|")
    for lab, s in L["snaps"].items():
        b = s["book"]
        m.append(f"| {s['name']} | {iso(b['time'])} | {b['mid']:.4f} | {b['spread_bp']:.1f} | "
                 f"{money(b['bid_10'])} / {money(b['bid_25'])} / {money(b['bid_50'])} | "
                 f"{money(b['ask_10'])} / {money(b['ask_25'])} / {money(b['ask_50'])} | {money(b['bid_total'])} / {money(b['ask_total'])} |")
    m.append("")
    m.append("## Not observable at the close (flagged, not filled in)")
    m.append("- **Bridge-proof cost:** unsourced. Not in the NAVCoin economics post, the Hyperliquid docs or the postfiatl1v2 handoffs we read.")
    m.append("- **Felix stock-leg cost and Felix's BMNR price:** unsourced. The Nasdaq close stands in for the stock price in the basis test.")
    m.append("- **BMNRC's own Hyperliquid account:** not published. This note prices the venue BMNRC uses, not BMNRC's position.")
    m.append("- **Depth beyond 20 displayed levels a side:** Hyperliquid's l2Book returns 20 levels; the 4-significant-figure book "
             f"(coarser buckets) shows {money(L['b4']['bid_total'])} of bids to {L['b4']['bid_reach_bp']:.0f} bp.")
    m.append("")
    m.append("## Inputs")
    m.append("| input | source | when |")
    m.append("|---|---|---|")
    m.append(f"| xyz:BMNR book; BMNR, MSTR, COIN open interest, mark, oracle | `POST https://api.hyperliquid.xyz/info` l2Book, metaAndAssetCtxs (dex xyz) | close -10 min, +2 s, +10 min, +30 min |")
    m.append("| hourly funding, 1h and 1-min candles | same endpoint, fundingHistory and candleSnapshot | pulled close +32 min |")
    m.append("| fee schedule, HIP-3 fee formula, funding interest rate | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md, .../trading/funding.md | read before and after the close |")
    m.append("| dex list, funding multiplier, OI caps, every dex's markets | info perpDexs, perpDexLimits, metaAndAssetCtxs per dex | read before and after the close |")
    m.append("| BMNR close: " + " and ".join(k for k in L["closes"]) + " | https://api.nasdaq.com/api/quote/BMNR/historical and /info | read after the close |")
    m.append(f"| wBMNRC/USDC pool state, wBMNRC supply, logs | Ethereum eth_call at block {L['cb']['number']} (StateView https://etherscan.io/address/{STATE_VIEW}, wBMNRC https://etherscan.io/address/{WBMNRC}) | close block |")
    m.append("| ETH-USD for gas | https://api.exchange.coinbase.com/products/ETH-USD/candles (1h candle ending at the close) | close |")
    m.append(f"| BMNRC structure and entry gates | https://github.com/{HANDOFF.split('@')[0]}/blob/{HANDOFF.split('@')[1].split(' ')[0]}/{HANDOFF.split(' ')[1]} | pinned commit |")
    m.append("| keeper cost list, $10 million order | https://postfiat.org/blog/economics-of-the-navcoin/ | retrieved 2026-12-11 |")
    m.append("")
    m.append("## Terms quoted (retrieved 2026-12-11)")
    m.append("- NAVCoin economics post: \"Its cost includes fees, position execution, gas, a bridge proof and exposure during about "
             "30 minutes of settlement. Those costs define the keeper's economic trading band.\" \"A $10 million order need not pass "
             "through a $2 million public pool.\" \"Capacity comes from the strategy's markets.\"")
    m.append("- postfiatl1v2 handoff (2026-10-01): \"The first real NAVCoin, BMNRC (long BMNR stock on Felix, short `xyz:BMNR` on "
             "Hyperliquid), is being opened tonight with Post Fiat's own money.\" \"One $400 fee-inclusive Felix ticket is hedged "
             "isolated at 2x. Entry gates: basis ≤ 15 bps and liquidation distance ≥ 25%.\"")
    m.append("- Hyperliquid fees.md: \"When growth mode is activated for an HIP-3 perp, protocol fees, rebates, volume contributions, "
             "and L1 user rate limit contributions are reduced by 90%.\" Its feeRates() code scales an HIP-3 taker fee by "
             "`deployerFeeScale * 2` when the scale is 1 or more.")
    m.append("- Hyperliquid funding.md: \"interest rate component is predetermined at 0.01% every 8 hours, which is 0.00125% every hour\".")
    m.append("")
    m.append("## Method")
    m.append("- **Carry:** mean of hourly fundingRate over the 720 (30-day) and 2,160 (90-day) hours ending at the close, x 8,760, "
             "simple. Positive pays the short. The interest-rate baseline is the 0.00125%/h interest rate x the xyz funding "
             "multiplier; funding equals it when the premium is small, and goes below it (even negative) when it is not.")
    m.append("- **Depth:** mid = (best bid + best ask)/2 on the full-precision book; band notional = sum of px x sz for levels within "
             "10, 25 or 50 bp of mid. Open interest = openInterest x oraclePx.")
    m.append("- **Execution:** walk the close +2 s book for each ticket (bids for the short's entry, asks for its exit); slippage = "
             "VWAP vs mid, so it includes half the spread. Round trip = entry + exit + 2 x tier-0 taker fee.")
    m.append("- **Fees:** tier-0 base taker from fees.md x the HIP-3 scale from feeRates() (deployerFeeScale and growthMode from "
             "the archived market list). Tier 6 shown as the low end; the keeper's own tier is unknown.")
    m.append("- **Gas:** close block's base fee x the median gas used by the pool's own swaps x Coinbase ETH-USD. Tip excluded.")
    m.append("- **30-minute exposure:** |30-minute log move| of the perp over the 24 h of 1-minute candles before the close; hourly "
             "moves since listing as the long-run check; the hourly change in Hyperliquid's funding premium as the basis risk of a hedged book.")
    m.append("- **Basis gate:** the handoff gives no price definition, so mark, oracle and book mid at close +2 s are each tested "
             "against each archived Nasdaq close figure. PASS if every test is within 15 bp, FAIL if none is, otherwise STRADDLES.")
    m.append("- **Pool:** last Ethereum block at or before the close; StateView getSlot0 and getLiquidity; the single position's "
             "range from its ModifyLiquidity log; token amounts from liquidity and range.")
    m.append("")
    m.append("## Results")
    m.append("| perp | 30-day carry | 30-day median | 30-day hours negative | 90-day carry | 90-day median |")
    m.append("|---|---|---|---|---|---|")
    for c in COINS:
        a, b = carry[c][30], carry[c][90]
        m.append(f"| {c} | {f(a['mean_ann'])}% | {f(a['median_ann'])}% | {a['neg']:.1f}% | {f(b['mean_ann'])}% | {f(b['median_ann'])}% |")
    m.append("")
    m.append(f"Interest-rate baseline: {L['floor']:.3f}%/yr (not a floor). Open interest at close +2 s: " +
             ", ".join(f"{c} {money(oi[c])}" for c in COINS) + ".")
    m.append("")
    m.append("| ticket | entry, average bp from mid | exit, average bp from mid | perp round trip bp | days of 30-day carry | days of 90-day carry |")
    m.append("|---|---|---|---|---|---|")
    for z in sizing:
        m.append(f"| {money(z[0])} | {z[1]:.1f} | {z[4]:.1f} | {z[2]:.1f} | {z[3]:.1f} | {z[6]:.1f} |")
    for t in TICKETS:
        if t not in [z[0] for z in sizing]:
            m.append(f"| {money(t)} | exceeds the displayed book | | | | |")
    m.append("")
    m.append(f"- **Fees:** xyz:BMNR taker {L['taker0']:.3f}% (tier 0) to {L['taker6']:.3f}% (tier 6); pool swap fee "
             f"{L['swap_fee'] / 1e4:.4f}%; gas ${L['gas_usd']:.2f} per Ethereum swap at {L['cb']['baseFeePerGas'] / 1e9:.3f} gwei and "
             f"ETH ${L['eth_usd']:,.2f}.")
    m.append(f"- **30-minute exposure:** p50 {quantile(L['w30'], .5):.0f} bp, p95 {quantile(L['w30'], .95):.0f} bp, max "
             f"{max(L['w30']):.0f} bp over the last 24 h; hourly p95 since listing {quantile(L['hr'], .95):.0f} bp; realized "
             f"close +2 s to +30 min {'not read' if math.isnan(L['realized']) else format(L['realized'], '+.0f') + ' bp'}; "
             f"hourly premium change p95 {quantile(L['dprem'], .95):.1f} bp.")
    gl = "; ".join(f"{rn} vs {cn} {bp:+.1f} bp" for (cn, rn), bp in L["gate"].items())
    m.append(f"- **Basis gate:** {gl}. Result {L['gate_result']}; one cent on the close is {L['tick_bp']:.1f} bp.")
    m.append(f"- **Pool:** price {L['price']:.6f}; liquidity {L['liq']:,}; {L['amt0']:.6f} wBMNRC + {L['amt1']:.6f} USDC; "
             f"wBMNRC supply {L['supply']:.6f}; last wBMNRC move in or out of the PoolManager at block {max(L['touches'])}.")
    m.append("")
    m.append("## Measured and judged")
    m.append("- **Measured:** every figure above, printed by the script from archived reads.")
    m.append("- **Judged:** the 25 bp entry limit used for the ticket size; tier-0 fees as the base case; the Nasdaq close as the "
             "stand-in for Felix's BMNR price; hourly premium changes as the hedged book's 30-minute basis risk.")
    m.append("")
    m.append("## Limitations")
    m.append("- One close and displayed depth only; hidden or off-book liquidity is not seen.")
    m.append("- Bridge-proof and Felix costs are unsourced, so every total here is a floor on the keeper's round trip.")
    m.append("- BMNRC's own account and position size are not published; the note sizes the venue, not BMNRC.")
    m.append("")
    m.append("## What would change the call")
    m.append("- Deeper books or a second venue with BMNR open interest raises the ticket size.")
    m.append("- Funding turning negative for a week or more removes the carry that repays the round trip.")
    m.append("- A published bridge-proof or Felix cost adds to every round-trip figure.")
    m.append("")
    m.append("## Reproduce")
    m.append(f"`python build_bmnr_carry_depth.py build --date {tag}` rebuilds every figure offline from the archived files; "
             f"`python build_bmnr_carry_depth.py chain --date {tag}` re-reads the Ethereum and Coinbase inputs. Standard library "
             "only, no keys. RAW_PROOF.md gives curl replays for the pool, funding and Nasdaq reads.")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(m) + "\n")
    print("README.md written")


def excerpt_step(day, folder):
    """Replace each archived Hyperliquid docs page with the verbatim lines this script uses (the full page's sha256,
    byte count, URL and server Date stay in the record). API responses are left whole."""
    keep_rules = {
        "trading/fees.md": lambda lines: (
            [ln for ln in lines if "When growth mode is activated for an HIP-3 perp" in ln]
            + perps_table(lines) + code_block(lines, "function feeRates(")),
        "trading/funding.md": lambda lines: [ln for ln in lines if "0.00125% every hour" in ln],
        "hyperliquid-improvement-proposals-hips/hip-3-builder-deployed-perpetuals.md":
            lambda lines: [ln for ln in lines if "additional fee share" in ln],
        "hypercore/aligned-quote-assets.md": lambda lines: [ln for ln in lines if ln.startswith("# ")][:1],
    }
    for path in sorted(glob.glob(os.path.join(folder, f"bmnr_venue_*_{day.isoformat()}.json"))):
        v = load(path)
        for page, rec in v["docs"].items():
            if "body" not in rec:
                continue
            rec["excerpt_lines"] = keep_rules[page](rec["body"].split("\n"))
            rec["excerpt_note"] = "verbatim lines of the page; sha256 and bytes are of the full page as fetched"
            del rec["body"]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(v, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print(f"excerpted docs in {os.path.basename(path)}: {os.path.getsize(path):,} bytes")


def perps_table(lines):
    i = next(n for n, ln in enumerate(lines) if ln.startswith("### Perps fee tiers"))
    out = [lines[i]]
    for ln in lines[i + 1:]:
        if ln.startswith("###"):
            break
        if ln.startswith("|"):
            out.append(ln)
    return out


def code_block(lines, marker):
    i = next(n for n, ln in enumerate(lines) if marker in ln)
    start = max(n for n in range(i) if lines[n].startswith("```"))
    end = next(n for n in range(i, len(lines)) if lines[n].startswith("```"))
    return lines[start:end + 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("chain", "build", "excerpt"))
    ap.add_argument("--date", required=True)
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--rehearsal-close-utc", help=argparse.SUPPRESS)
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    if a.step == "chain":
        override = (dt.datetime.strptime(a.rehearsal_close_utc, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
                    if a.rehearsal_close_utc else None)
        chain_step(day, a.dir, override)
    elif a.step == "excerpt":
        excerpt_step(day, a.dir)
    else:
        ok = build(day, a.dir, bool(a.rehearsal_close_utc))
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
