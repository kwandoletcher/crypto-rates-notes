#!/usr/bin/env python3
"""A666 NAVCoin hedge-book carry replay at epoch-8 sizes, over the 30 days and since the book opened (first nonzero
NEAR stake), both ending at the epoch-8 checkpoint (Arbitrum block 490442989, 2026-08-02 20:35 UTC). See README.md.

  python a666_hedge_carry.py                    replay from the archived reads (no network)
  python a666_hedge_carry.py --fetch            re-read every public source, keyless; rewrites the archives
Python 3.9+, standard library only. Exit code 1 if any check fails.
"""
import argparse
import base64
import calendar
import csv
import io
import json
import os
import sys
import time
import urllib.request

# ---------------------------------------------------------------- pinned inputs
END_TS = 1785702900                       # epoch-8 Arbitrum checkpoint time (block 490442989)
END_ARB_BLOCK = 490442989
HL_BLOCK = 42138107                       # epoch-8 HyperEVM checkpoint (reader log with the account snapshot)
HL_READER = "0xddb4ed1edf1f0d81f7531cddb27810080601a2cb"
OWNER = "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0"
NEAR_POOL = "astro-stakers.poolv1.near"
NEAR_ACCOUNT = "eed15bedebb4ac46d1528187a8c2f00aa59b441398d3e346c44eb2dcb2fc1d9a"
NEAR_END_BLOCK = 209654573                # epoch-8 NEAR snapshot block
NEAR_LAST_ZERO = 202324665               # bracket of the first nonzero stake (a 3 NEAR test deposit), from a bisection
NEAR_FIRST_STAKE = 202324666             # over get_account (bisection_log.jsonl); the script re-reads both ends
NEAR_PRE_MAIN = 202327468                # bracket of the main deposit (first block above 100 NEAR), second bisection
NEAR_MAIN_DEPOSIT = 202327469
AAVE_POOL = "0x794a61358d6845594f94dc1db02a252b5b4814ad"
WETH = "0x82af49447d8a07e3bd95bd0d56f35241523fbab1"
USDC = "0xaf88d065e77c8cc2239327c5edb3a432268e5831"
NEAR_USD_PROXY = "0xbf5c3fb2633e924598a46b9d07a174a9dbcf57c0"   # Chainlink NEAR/USD on Arbitrum
NAV_E8 = 2839694289118                    # epoch-8 verified net assets, USD e8 (checked against expected-results.json)
EXPECTED_RESULTS = ("https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/"
                    "tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/expected-results.json")
CLOSES_CSV = ("https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/ecfcc357dad611ebe155740cef64ac901c49e67c/"
              "2026-12-11-a666-aave-leg/a666_aave_closes_2026-12-11.csv")
TSY_BILLS_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                 "2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv")
NODES = {"arb": "https://arbitrum-one.public.blastapi.io", "hyperevm": "https://rpc.hyperliquid.xyz/evm",
         "hlinfo": "https://api.hyperliquid.xyz/info",
         "near": ["https://archival-rpc.mainnet.fastnear.com", "https://archival-rpc.mainnet.near.org"]}
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
HL_EVENT = b"HyperCoreSnapshot(bytes32,uint64,bytes)"
PERP_NAMES = {1: "ETH", 5: "SOL", 74: "NEAR", 159: "HYPE", 224: "XMR"}   # Hyperliquid perp index -> name (info `meta`)
YEAR_S = 365 * 86400
HOUR_MS = 3_600_000

# ---------------------------------------------------------------- keccak-256 (selectors, event topic)
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def keccak256(data):
    rate = 136
    p = bytearray(data) + b"\x01"
    p += b"\x00" * ((-len(p)) % rate)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        for rc in _RC:
            c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
            a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
            a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            a[0][0] ^= rc
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def sel(signature):
    return "0x" + keccak256(signature.encode()).hex()[:8]


def word(data, offset):
    return int.from_bytes(data[offset:offset + 32], "big")


def signed(v, bits=256):
    return v - (1 << bits) if v >= 1 << (bits - 1) else v


# ---------------------------------------------------------------- pure carry arithmetic
def funding_usd(size, events, prices):
    """Funding received by a position of `size` units (negative = short) over hourly events.
    Hyperliquid: positive fundingRate means longs pay shorts, so a short receives -size x price x rate.
    events: [(hour_ms, rate)]; prices: {hour_ms: price}. Returns (usd, n_events)."""
    total = 0.0
    for hour, rate in events:
        total += -size * prices[hour] * rate
    return total, len(events)


def interest_usd(principal_usd, steps):
    """Linear accrual of an APR step function: steps = [(apr, seconds)]."""
    return sum(principal_usd * apr * secs / YEAR_S for apr, secs in steps)


def step_segments(points, start, end):
    """points: sorted [(ts, value)]; value holds from ts until the next point. Returns [(value, seconds)] covering
    [start, end); the last point at or before `start` opens the window."""
    prior = [p for p in points if p[0] <= start]
    if not prior:
        raise ValueError("no rate observation at or before the window start")
    segs, cur_t, cur_v = [], start, prior[-1][1]
    for ts, v in points:
        if start < ts < end:
            segs.append((cur_v, ts - cur_t))
            cur_t, cur_v = ts, v
    segs.append((cur_v, end - cur_t))
    return segs


def bp(usd, nav_usd):
    return usd / nav_usd * 1e4


def annualize(bp_window, seconds):
    return bp_window * YEAR_S / seconds


# ---------------------------------------------------------------- Hyperliquid reader payload (as in the counterparty split)
def hl_snapshot(log_data_hex):
    d = bytes.fromhex(log_data_hex[2:])
    off = word(d, 32)
    p = d[off + 32:off + 32 + word(d, off)]
    po, so = word(p, 192), word(p, 224)
    perps = [{"perp": word(p, po + 32 + 96 * i), "szi": signed(word(p, po + 64 + 96 * i)),
              "mark_px": word(p, po + 96 + 96 * i)} for i in range(word(p, po))]
    spots = [{"token": word(p, so + 32 + 160 * i), "total": word(p, so + 64 + 160 * i),
              "wei_decimals": word(p, so + 128 + 160 * i), "price_usd_e8": word(p, so + 160 + 160 * i)}
             for i in range(word(p, so))]
    return {"account": "0x" + p[12:32].hex(), "account_value_e6": signed(word(p, 32)), "ntl_pos_e6": word(p, 96),
            "withdrawable_e6": word(p, 160), "perps": perps, "spots": spots}


# ---------------------------------------------------------------- archived public reads
class Source:
    def __init__(self, archive, fetch):
        self.fetch, self.archive = fetch, archive
        archive.setdefault("reads", [])
        self.index = {self.key(r["net"], r["body"]): r for r in archive["reads"]}
        self.used = []                     # keys read by this run, in order: only these are written back

    @staticmethod
    def key(net, body):
        return f"{net}|{json.dumps(body, sort_keys=True)}"

    def post(self, net, body, label):
        k = self.key(net, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        nodes = NODES[net] if isinstance(NODES[net], list) else [NODES[net]]
        err, tries = None, 16 if net == "near" else 8   # NEAR archival nodes throttle hard; back off longer
        for attempt in range(tries):
            node = nodes[attempt % len(nodes)]
            try:
                req = urllib.request.Request(node, data=json.dumps(body).encode(), headers=HEADERS)
                resp = json.loads(urllib.request.urlopen(req, timeout=90).read())
                if isinstance(resp, dict) and resp.get("error"):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep((15 + 10 * attempt) if net == "near" else (4 + 6 * attempt))
        else:
            raise SystemExit(f"{label}: {nodes} failed: {err}")
        time.sleep(6 if net == "near" else 0.4)
        rec = {"label": label, "net": net, "node": node, "body": body,
               "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": resp}
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def rpc(self, net, method, params, label):
        return self.post(net, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label)["result"]

    def eth_call(self, to, data, block, label):
        return self.rpc("arb", "eth_call", [{"to": to, "data": data}, hex(block)], label)

    def near_staked(self, block, label):
        args = base64.b64encode(json.dumps({"account_id": NEAR_ACCOUNT}, separators=(",", ":")).encode()).decode()
        r = self.rpc("near", "query", {"request_type": "call_function", "block_id": block, "account_id": NEAR_POOL,
                                       "method_name": "get_account", "args_base64": args}, label)
        return int(json.loads(bytes(r["result"]).decode())["staked_balance"])

    def near_time(self, block, label):
        return self.rpc("near", "block", {"block_id": block}, label)["header"]["timestamp"] / 1e9


def http_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
    return urllib.request.urlopen(req, timeout=90).read().decode("utf-8")


# ---------------------------------------------------------------- the replay
def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def near_block_at_or_before(src, ts, label):
    """Find the NEAR block at or before `ts` by secant steps from the epoch-8 snapshot (about 0.61 s per block)."""
    end_t = src.near_time(NEAR_END_BLOCK, "NEAR snapshot block time")
    h = NEAR_END_BLOCK - int((end_t - ts) / 0.613)
    for i in range(6):
        t = src.near_time(h, f"{label} block time (step {i})")
        step = int((t - ts) / 0.613)
        if t <= ts and step > -400:
            return h, t
        h -= step + (200 if t > ts else -100)
    raise SystemExit("could not bracket the NEAR window start block")


def arb_block_at_or_before(src, ts, label):
    """Last Arbitrum block with timestamp <= ts: secant steps from the epoch-8 block, then a short linear finish."""
    t_end = int(src.rpc("arb", "eth_getBlockByNumber", [hex(END_ARB_BLOCK), False], "Arbitrum epoch-8 block")["timestamp"], 16)
    h = END_ARB_BLOCK - int((t_end - ts) * 3.95)
    for i in range(12):
        t = int(src.rpc("arb", "eth_getBlockByNumber", [hex(h), False], f"{label} (step {i})")["timestamp"], 16)
        if t <= ts:
            t_next = int(src.rpc("arb", "eth_getBlockByNumber", [hex(h + 1), False], f"{label} (step {i}, next)")["timestamp"], 16)
            if t_next > ts:
                return h, t
        h -= max(1, int((t - ts) * 3.95)) if t > ts else -max(1, int((ts - t) * 3.95))
    raise SystemExit(f"could not find the Arbitrum block at {ts}")


def run(src, archive):
    res = {"checks": []}
    nav_usd = NAV_E8 / 1e8
    # 1. Epoch-8 sizes: the Hyperliquid snapshot from the public HyperEVM receipt
    rc = src.rpc("hyperevm", "eth_getBlockReceipts", [hex(HL_BLOCK)], "HyperEVM eth_getBlockReceipts (epoch-8 snapshot)")
    logs = [lg for r in rc for lg in r["logs"] if lg["address"].lower() == HL_READER
            and lg["topics"][0] == "0x" + keccak256(HL_EVENT).hex()]
    check(res, f"one HyperCoreSnapshot log from the reader in HyperEVM block {HL_BLOCK}", len(logs) == 1)
    snap = hl_snapshot(logs[0]["data"])
    check(res, "snapshot account = reserve owner", snap["account"] == OWNER)
    sz_dec = {1: 4, 5: 2, 74: 1, 159: 2, 224: 3}     # Hyperliquid szDecimals (info `meta`); price decimals = 6 - szDecimals
    sizes = {PERP_NAMES[p["perp"]]: p["szi"] / 10 ** sz_dec[p["perp"]] for p in snap["perps"]}
    marks = {PERP_NAMES[p["perp"]]: p["mark_px"] / 10 ** (6 - sz_dec[p["perp"]]) for p in snap["perps"]}
    check(res, "all five perps short at epoch 8", all(v < 0 for v in sizes.values()) and len(sizes) == 5)
    check(res, f"units x mark price sum to the account's ntl_pos ${snap['ntl_pos_e6'] / 1e6:,.6f} (decimals confirmed)",
          abs(sum(abs(sizes[k]) * marks[k] for k in sizes) - snap["ntl_pos_e6"] / 1e6) < 1e-6)
    exp = json.loads(archive.setdefault("expected_results_json", http_text(EXPECTED_RESULTS) if src.fetch else ""))
    ep8 = next(e for e in exp["epochs"] if int(e["observation_epoch"]) == 8)
    check(res, f"NAV {NAV_E8} USD e8 = epoch 8 verified_net_assets in Post Fiat's expected-results.json "
               f"(gross {ep8['gross_assets']} - liabilities {ep8['total_liabilities']})",
          int(ep8["verified_net_assets"]) == NAV_E8 == int(ep8["gross_assets"]) - int(ep8["total_liabilities"]))
    # 2. Aave epoch-8 position and NEAR epoch-8 stake and price
    acct = bytes.fromhex(src.eth_call(AAVE_POOL, sel("getUserAccountData(address)") + OWNER[2:].rjust(64, "0"),
                                      END_ARB_BLOCK, "Aave getUserAccountData(owner), epoch 8")[2:])
    coll_usd, debt_usd = word(acct, 0) / 1e8, word(acct, 32) / 1e8
    check(res, f"Aave collateral {word(acct, 0)} and debt {word(acct, 32)} = the published epoch-8 leg",
          (word(acct, 0), word(acct, 32)) == (56466228620, 20094965843))
    near_px_raw = bytes.fromhex(src.eth_call(NEAR_USD_PROXY, sel("latestRoundData()"), END_ARB_BLOCK,
                                             "Chainlink NEAR/USD latestRoundData, epoch 8")[2:])
    near_px = signed(word(near_px_raw, 32)) / 1e8
    staked_end = src.near_staked(NEAR_END_BLOCK, "NEAR get_account, epoch-8 snapshot")
    check(res, f"NEAR staked at the snapshot {staked_end} = the published epoch-8 leg",
          staked_end == 4885632639079020712717133038)
    # 3. Book open: the two reads that bracket the first nonzero stake
    lo, hi = NEAR_LAST_ZERO, NEAR_FIRST_STAKE
    s_lo = src.near_staked(lo, "NEAR get_account, last block with zero stake")
    s_hi = src.near_staked(hi, "NEAR get_account, first block with nonzero stake")
    check(res, f"stake is 0 at NEAR block {lo} and {s_hi} at block {hi}: the book opens at {hi}", s_lo == 0 and s_hi > 0)
    open_ts = src.near_time(hi, "NEAR first-stake block time")
    windows = {"30d": END_TS - 30 * 86400, "since_open": int(open_ts)}
    # The first stake is a small test deposit; the main deposit came later. Rewards are measured after the last deposit.
    s_pre = src.near_staked(NEAR_PRE_MAIN, "NEAR get_account, last block before the main deposit")
    s_main = src.near_staked(NEAR_MAIN_DEPOSIT, "NEAR get_account, first block after the main deposit")
    check(res, f"main deposit bracketed: {s_pre / 1e24:.6f} NEAR at block {NEAR_PRE_MAIN}, {s_main / 1e24:.6f} NEAR at "
               f"block {NEAR_MAIN_DEPOSIT}", s_pre <= 100 * 10 ** 24 < s_main)
    t_main = src.near_time(NEAR_MAIN_DEPOSIT, "NEAR main-deposit block time")
    t_near_end = src.near_time(NEAR_END_BLOCK, "NEAR snapshot block time")
    near_rate = (staked_end - s_main) / s_main / (t_near_end - t_main)   # realized pool reward per second, after deposits
    # 4. Inputs over the longest window
    start_min = min(windows.values())
    funding, prices = {}, {}
    for coin in sizes:
        rows, t = [], start_min * 1000
        while True:
            page = src.post("hlinfo", {"type": "fundingHistory", "coin": coin, "startTime": t, "endTime": END_TS * 1000},
                            f"Hyperliquid fundingHistory {coin} from {t}")
            rows += page
            if len(page) < 500:
                break
            t = page[-1]["time"] + 1
        funding[coin] = sorted({(r["time"] // HOUR_MS * HOUR_MS, float(r["fundingRate"])) for r in rows})
        candles = src.post("hlinfo", {"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h",
                                      "startTime": start_min * 1000 - HOUR_MS, "endTime": END_TS * 1000}},
                           f"Hyperliquid candleSnapshot {coin} 1h")
        prices[coin] = {c["t"]: float(c["o"]) for c in candles}     # price at the top of each funding hour
        check(res, f"{coin}: every funding hour has an hourly price", all(h in prices[coin] for h, _ in funding[coin]))
    # The account's own funding ledger (Hyperliquid userFunding): one entry per perp per UTC day, stamped at the start of
    # the day it pays (nSamples hourly fundings). Read from two days before the book opened, to show the build-up.
    ledger, t = [], (start_min // 86400 - 2) * 86400 * 1000
    while True:
        page = src.post("hlinfo", {"type": "userFunding", "user": OWNER, "startTime": t, "endTime": END_TS * 1000},
                        f"Hyperliquid userFunding(owner) from {t}")
        ledger += page
        if len(page) < 500:
            break
        t = page[-1]["time"] + 1
    ent = {c: sorted((e["time"], float(e["delta"]["usdc"]), float(e["delta"]["szi"]), e["delta"]["nSamples"])
                     for e in ledger if e["delta"]["coin"] == c) for c in sizes}
    # First day from which every perp's every entry carries the epoch-8 size
    const_from = max(max([e[0] + 24 * HOUR_MS for e in ent[c] if abs(e[2] - sizes[c]) > 1e-9] or [ent[c][0][0]]) for c in sizes)
    res["build_up"] = sorted((e[0], c, e[2], e[3], e[1]) for c in sizes for e in ent[c] if e[0] < const_from)
    n_const = {c: sum(1 for e in ent[c] if e[0] >= const_from) for c in sizes}
    check(res, f"from {time.strftime('%Y-%m-%d', time.gmtime(const_from / 1000))} 00:00 UTC every daily entry of all five perps "
               f"carries the epoch-8 size ({', '.join(f'{c} {n_const[c]}' for c in sizes)} entries); "
               f"{len(res['build_up'])} earlier entries show the book being built", all(n_const[c] > 0 for c in sizes))
    res["const_from"] = const_from
    res["ledger"] = {}
    for wname, wstart in windows.items():
        day_lo = -(-wstart // 86400) * 86400 * 1000               # first full UTC day inside the window
        res["ledger"][wname] = {}
        for coin in sizes:
            full = [e for e in ent[coin] if e[0] >= day_lo and e[0] + 24 * HOUR_MS <= END_TS * 1000]
            lo_ms, hi_ms = full[0][0], full[-1][0] + 24 * HOUR_MS
            mine = funding_usd(sizes[coin], [(h, r) for h, r in funding[coin] if lo_ms <= h < hi_ms], prices[coin])[0]
            actual = sum(e[1] for e in full)
            res["ledger"][wname][coin] = {"entries": len(full), "actual_usd": actual, "replayed_usd": mine,
                                          "from": lo_ms, "to": hi_ms}
            check(res, f"{wname}: {coin} replayed funding ${mine:,.2f} vs the account's ledger ${actual:,.2f} over the same "
                       f"{len(full)} full days ({(mine - actual) / actual * 100:+.2f}%)", abs(mine - actual) <= 0.005 * abs(actual))
    closes = list(csv.DictReader(io.StringIO(archive.setdefault("closes_csv", http_text(CLOSES_CSV) if src.fetch else ""))))
    rate_pts = {"weth_supply": [], "usdc_borrow": []}
    dprov, borrow_diffs = None, []
    for row in closes:
        blk = int(row["block"])
        ts = calendar.timegm(time.strptime(row["close"] + " " + row["close_utc"], "%Y-%m-%d %H:%M"))
        if ts > END_TS or ts < start_min - 6 * 86400:
            continue
        if dprov is None:
            prov = "0x" + src.eth_call(AAVE_POOL, sel("ADDRESSES_PROVIDER()"), END_ARB_BLOCK, "Aave Pool ADDRESSES_PROVIDER")[-40:]
            dprov = "0x" + src.eth_call(prov, sel("getPoolDataProvider()"), END_ARB_BLOCK, "Aave getPoolDataProvider")[-40:]
        for asset, key, w in ((WETH, "weth_supply", 5), (USDC, "usdc_borrow", 6)):
            d = bytes.fromhex(src.eth_call(dprov, sel("getReserveData(address)") + asset[2:].rjust(64, "0"), blk,
                                           f"Aave getReserveData({'WETH' if asset == WETH else 'USDC'}) at {row['close']}")[2:])
            rate_pts[key].append((ts, word(d, 32 * w) / 1e27))
        borrow_apy = (1 + rate_pts["usdc_borrow"][-1][1] / YEAR_S) ** YEAR_S - 1
        borrow_diffs.append(abs(borrow_apy * 100 - float(row["usdc_borrow_apy_pct"])))
    check(res, f"USDC borrow APY read at all {len(borrow_diffs)} daily closes equals the Dec 11 note's CSV to its 4 decimals "
               f"(max difference {max(borrow_diffs):.6f} pp)", borrow_diffs and max(borrow_diffs) <= 5.0001e-5)
    # Rates at each window start, so every window opens on an observed rate
    for wname, wstart in sorted(windows.items(), key=lambda kv: kv[1]):
        blk, bts = arb_block_at_or_before(src, wstart, f"Arbitrum block at the {wname} window start")
        for asset, key, w in ((WETH, "weth_supply", 5), (USDC, "usdc_borrow", 6)):
            d = bytes.fromhex(src.eth_call(dprov, sel("getReserveData(address)") + asset[2:].rjust(64, "0"), blk,
                                           f"Aave getReserveData({'WETH' if asset == WETH else 'USDC'}) at the {wname} window start")[2:])
            rate_pts[key].append((bts, word(d, 32 * w) / 1e27))
    for key in rate_pts:
        rate_pts[key].sort()
    bills_text = archive.setdefault("bills_csv", http_text(TSY_BILLS_CSV) if src.fetch else "")
    # a bill row dated D is used from D 21:00 UTC, after Treasury publishes it
    bill_pts = sorted((calendar.timegm(time.strptime(r["Date"], "%m/%d/%Y")) + 21 * 3600,
                       float(r["13 WEEKS COUPON EQUIVALENT"]) / 100) for r in csv.DictReader(io.StringIO(bills_text)))
    # 5. Carry per window
    res["sizes"], res["windows"] = sizes, {}
    res["inputs"] = {"collateral_usd": coll_usd, "debt_usd": debt_usd, "near_staked": staked_end / 1e24, "near_px": near_px,
                     "nav_usd": nav_usd, "account_value_usd": snap["account_value_e6"] / 1e6, "open_block": hi,
                     "open_ts": open_ts, "open_staked": s_hi / 1e24}
    for name, start in windows.items():
        secs = END_TS - start
        rows = {}
        for coin, size in sizes.items():
            ev = [(h, r) for h, r in funding[coin] if start * 1000 < h <= END_TS * 1000]
            usd, n = funding_usd(size, ev, prices[coin])
            rows[coin] = {"funding_usd": usd, "funding_hours": n, "other_usd": 0.0}
        # NEAR pool rewards, applied pro forma to the epoch-8 stake at the epoch-8 NEAR/USD price.
        # 30 days: growth realized inside the window (it lies after the main deposit).
        # Since open: the post-deposit realized rate, applied over the whole window (the stake was smaller before).
        if name == "30d":
            b0, t0 = near_block_at_or_before(src, start, "NEAR 30-day window start")
            s0 = src.near_staked(b0, "NEAR get_account, 30-day window start")
            growth = (staked_end - s0) / s0
            rate_30 = growth / (t_near_end - t0)
            check(res, f"no material deposit or withdrawal inside the 30 days: stake rises from {s0 / 1e24:.6f} to {staked_end / 1e24:.6f} "
                       f"NEAR, at {rate_30 * YEAR_S * 100:.3f}%/yr vs {near_rate * YEAR_S * 100:.3f}%/yr since the main deposit",
                  s0 >= s_main and abs(rate_30 - near_rate) < 0.25 * near_rate)
        else:
            b0, growth = NEAR_MAIN_DEPOSIT, near_rate * secs
        rows["NEAR"]["other_usd"] = growth * staked_end / 1e24 * near_px
        rows["NEAR"]["near_growth"], rows["NEAR"]["near_start_block"] = growth, b0
        # Aave: WETH supply interest on collateral (ETH row), USDC borrow interest on debt (USDC row)
        rows["ETH"]["other_usd"] = interest_usd(coll_usd, step_segments(rate_pts["weth_supply"], start, END_TS))
        rows["USDC"] = {"funding_usd": 0.0, "funding_hours": 0,
                        "other_usd": -interest_usd(debt_usd, step_segments(rate_pts["usdc_borrow"], start, END_TS))}
        total = sum(r["funding_usd"] + r["other_usd"] for r in rows.values())
        # independent total: each carry source once, straight from its inputs
        indep = (sum(funding_usd(sizes[c], [(h, r) for h, r in funding[c] if start * 1000 < h <= END_TS * 1000], prices[c])[0]
                     for c in sizes)
                 + growth * staked_end / 1e24 * near_px
                 + interest_usd(coll_usd, step_segments(rate_pts["weth_supply"], start, END_TS))
                 - interest_usd(debt_usd, step_segments(rate_pts["usdc_borrow"], start, END_TS)))
        bill_usd = interest_usd(nav_usd, step_segments(bill_pts, start, END_TS))
        prior = [p for p in bill_pts if p[0] <= start][-1]
        used = [prior] + [p for p in bill_pts if start < p[0] < END_TS]
        bill_rows = [(time.strftime("%m/%d/%Y", time.gmtime(ts - 21 * 3600)), cey) for ts, cey in used]
        bill_avg = bill_usd / nav_usd * YEAR_S / secs
        funded = sorted(k for k, r in rows.items() if r["funding_hours"])
        accrued = sorted(k for k, r in rows.items() if r["other_usd"] != 0.0)
        check(res, f"{name}: no double counting: funding only on the five perps {funded}, and non-funding carry only on "
                   f"{accrued} (NEAR rewards, WETH supply, USDC borrow); idle legs at zero",
              funded == sorted(sizes) and accrued == ["ETH", "NEAR", "USDC"])
        check(res, f"{name}: per-asset rows sum to an independently computed reserve total (diff {total - indep:.2e} USD)",
              abs(total - indep) < 1e-9)
        res["windows"][name] = {"start": start, "seconds": secs, "rows": rows, "total_usd": total, "bill_usd": bill_usd,
                                "bill_rows": bill_rows, "bill_avg": bill_avg,
                                "ex_hype_usd": total - rows["HYPE"]["funding_usd"]}
    return res


def report_md(res):
    nav = res["inputs"]["nav_usd"]
    L = ["# A666 hedge-book carry at epoch-8 sizes (pro forma)", "",
         f"NAV ${nav:,.2f} (epoch 8). Positive = income to the reserve. Windows end at the epoch-8 checkpoint, "
         f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(END_TS))}.", ""]
    labels = {"30d": "Last 30 days", "since_open": "Since the book opened"}
    for name, w in res["windows"].items():
        days = w["seconds"] / 86400
        L += [f"## {labels[name]}: {time.strftime('%Y-%m-%d %H:%M', time.gmtime(w['start']))} to the checkpoint ({days:.2f} days)", "",
              "| Asset | Position held | Funding (USD) | Other carry (USD) | Net (USD) | bp of NAV in window | bp of NAV per year |",
              "|---|---|---:|---:|---:|---:|---:|"]
        held = {"ETH": f"short {res['sizes']['ETH']:,.4f} perp; Aave WETH collateral ${res['inputs']['collateral_usd']:,.2f} (supply rate)",
                "SOL": f"short {res['sizes']['SOL']:,.2f} perp; 14.499 SOL in deactivated stake (no yield)",
                "NEAR": f"short {res['sizes']['NEAR']:,.1f} perp; {res['inputs']['near_staked']:,.4f} NEAR staked (pool rewards)",
                "XMR": f"short {res['sizes']['XMR']:,.3f} perp; XMR1 and native XMR (no yield)",
                "HYPE": f"short {res['sizes']['HYPE']:,.2f} perp; no HYPE held (unhedged)",
                "USDC": f"Aave USDC debt ${res['inputs']['debt_usd']:,.2f} (borrow rate); Hyperliquid margin (no yield)"}
        for k in ("ETH", "SOL", "NEAR", "XMR", "USDC", "HYPE"):
            r = w["rows"][k]
            net = r["funding_usd"] + r["other_usd"]
            L.append(f"| {k} | {held[k]} | {r['funding_usd']:,.2f} | {r['other_usd']:,.2f} | {net:,.2f} | "
                     f"{bp(net, nav):,.2f} | {annualize(bp(net, nav), w['seconds']):,.1f} |")
        for lab, v in (("**Reserve, excluding HYPE**", w["ex_hype_usd"]), ("**Reserve total**", w["total_usd"]),
                       ("3-month bill on NAV (benchmark)", w["bill_usd"]),
                       ("**Reserve total minus the bill**", w["total_usd"] - w["bill_usd"])):
            L.append(f"| {lab} | | | | {v:,.2f} | {bp(v, nav):,.2f} | {annualize(bp(v, nav), w['seconds']):,.1f} |")
        L += ["", f"Bill rows used (13-week coupon equivalent, a row dated D applies from D 21:00 UTC): "
                  + ", ".join(f"{d} {c * 100:.2f}%" for d, c in w["bill_rows"]) + f"; time-weighted {w['bill_avg'] * 100:.4f}%."]
        n = w["rows"]["NEAR"]
        L += ["", f"Funding hours: " + ", ".join(f"{k} {w['rows'][k]['funding_hours']}" for k in ("ETH", "SOL", "NEAR", "HYPE", "XMR")) +
              f". NEAR pool growth {n['near_growth'] * 100:.4f}% from block {n['near_start_block']}.", ""]
    L += ["## Cross-check: the account's own funding ledger (Hyperliquid userFunding)", "",
          "Hyperliquid stamps one entry per perp at the start of each UTC day; it pays that day's hourly fundings. "
          f"From {time.strftime('%Y-%m-%d', time.gmtime(res['const_from'] / 1000))} 00:00 UTC every entry carries the epoch-8 "
          "size, so funding from then on is realized at these sizes. The earlier entries below show the book being built; "
          "hours before that date in the since-open window are pro forma.", ""]
    labels_l = {"30d": "Last 30 days", "since_open": "Since the book opened"}
    for wname, lg in res["ledger"].items():
        first = time.strftime('%Y-%m-%d', time.gmtime(min(v["from"] for v in lg.values()) / 1000))
        last = time.strftime('%Y-%m-%d', time.gmtime(max(v["to"] for v in lg.values()) / 1000 - 86400))
        L += [f"{labels_l[wname]}: full days {first} to {last}", "",
              "| Perp | Daily entries | Ledger funding (USD) | Replayed over the same hours (USD) | Difference |",
              "|---|---:|---:|---:|---:|"]
        for k in ("ETH", "SOL", "NEAR", "HYPE", "XMR"):
            v = lg[k]
            L.append(f"| {k} | {v['entries']} | {v['actual_usd']:,.2f} | {v['replayed_usd']:,.2f} | "
                     f"{(v['replayed_usd'] - v['actual_usd']) / v['actual_usd'] * 100:+.2f}% |")
        tot_a, tot_r = sum(v["actual_usd"] for v in lg.values()), sum(v["replayed_usd"] for v in lg.values())
        L += [f"| **All five** | | **{tot_a:,.2f}** | **{tot_r:,.2f}** | {(tot_r - tot_a) / tot_a * 100:+.2f}% |", ""]
    L += ["Build-up entries (before every perp reached its epoch-8 size), verbatim fields: day, perp, szi, nSamples, usdc", ""]
    L += [f"- {time.strftime('%Y-%m-%d', time.gmtime(d / 1000))} {c} {s} {n} {u}" for d, c, s, n, u in res["build_up"]] + [""]
    L += ["## Checks", ""] + [f"- {'PASS' if ok else 'FAIL'} {t}" for t, ok in res["checks"]]
    return "\n".join(L) + "\n"


def write_archives(path, archive):
    """Chain reads (one per line) in `path`; bulky Hyperliquid hourly series and the two CSVs in a sibling file."""
    bulk = os.path.join(os.path.dirname(path) or ".", "reads_hourly_and_csv.json")
    chain = [r for r in archive["reads"] if r["net"] != "hlinfo"]
    hourly = [r for r in archive["reads"] if r["net"] == "hlinfo"]
    for target, reads, extra in ((path, chain, {}), (bulk, hourly, {"closes_csv": archive.get("closes_csv", ""),
                                                                    "bills_csv": archive.get("bills_csv", ""),
                                                                    "expected_results_json": archive.get("expected_results_json", ""),
                                                                    "expected_results_source": EXPECTED_RESULTS,
                                                                    "closes_csv_source": CLOSES_CSV, "bills_csv_source": TSY_BILLS_CSV})):
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            head = dict({"nodes": NODES, "note": "Raw responses, one per line, in read order."}, **extra)
            fh.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in head.items()) + ",\n")
            fh.write('"reads": [\n' + ",\n".join(json.dumps(r, sort_keys=True) for r in reads) + "\n]}\n")


def read_archives(path):
    with open(path, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(os.path.join(os.path.dirname(path) or ".", "reads_hourly_and_csv.json"), encoding="utf-8") as fh:
        b = json.load(fh)
    a["reads"] += b["reads"]
    a["closes_csv"], a["bills_csv"] = b["closes_csv"], b["bills_csv"]
    if b.get("expected_results_json"):
        a["expected_results_json"] = b["expected_results_json"]
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archive", default="reads_hedge_carry.json")
    ap.add_argument("--report", default="report_hedge_carry.md")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--resume", action="store_true", help="with --fetch: keep reads already in the archives")
    a = ap.parse_args()
    if a.fetch and a.resume and os.path.exists(a.archive):
        archive = read_archives(a.archive)       # reuse reads already archived (same request, same raw response)
    else:
        archive = {} if a.fetch else read_archives(a.archive)
    src = Source(archive, a.fetch)
    try:
        res = run(src, archive)
    finally:
        if a.fetch:
            archive["reads"] = [src.index[k] for k in src.used if k in src.index]   # drop reads this run did not use
            write_archives(a.archive, archive)
    md = report_md(res)
    with open(a.report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for t, ok in res["checks"] if not ok]
    print(f"\n{len(res['checks']) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
