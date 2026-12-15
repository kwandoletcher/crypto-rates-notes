#!/usr/bin/env python3
"""Maple syrupUSDC and syrupUSDT over Treasury bills, December 14, 2026 4:00 PM ET close block. See RULES.md, README.md.

  python maple_credit.py           rebuild every number from the archived reads (no network); exit 1 if any check fails
  python maple_credit.py fetch     read every public source, keyless; appends raw reads to reads_raw.jsonl (resumable)
  python maple_credit.py split     split reads_raw.jsonl into reads_key.jsonl (direct reads) and reads_bulk.jsonl.gz
  python maple_credit.py sums      write SHA256SUMS for the archived inputs
Python 3.9+, standard library only.
"""
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import statistics
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "reads_raw.jsonl")
KEY_FILE = os.path.join(HERE, "reads_key.jsonl")
BULK_FILE = os.path.join(HERE, "reads_bulk.jsonl.gz")
REGISTRY = os.path.join(HERE, "MapleAddressRegistryETH.md")
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"
TSY_BILLS = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
             "{y}/all?type=daily_treasury_bill_rates&field_tdr_date_value={y}&page&_format=csv")
ETH_NODES = ["https://gateway.tenderly.co/public/mainnet", "https://eth-pokt.nodies.app"]
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
THROTTLE_S = 0.6
CLOSE_DAY = dt.date(2026, 12, 14)
DAYS_BACK = 90
SHARES = 10 ** 12
MULTICALL3 = "0xcA11bde05977b3631167028862bE2a173976CA11"
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
USDT = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
POOLS = {
    "syrupUSDC": {"pool": "0x80ac24aA929eaF5013f6436cdA2a7ba190f5Cc0b", "pm": "0x7aD5fFa5fdF509E30186F4609c2f6269f4B6158F",
                  "wm": "0x1bc47a0Dd0FdaB96E9eF982fdf1F34DC6207cfE3", "cover": "0x9e62FE15d0E99cE2b30CE0D256e9Ab7b6893AfF5",
                  "asset": USDC},
    "syrupUSDT": {"pool": "0x356B8d89c1e1239Cbbb9dE4815c39A1474d5BA7D", "pm": "0x0cdA32E08B48bFDDbc7eE96B44b09cf286F9E21a",
                  "wm": "0x86eBDf902d800F2a82038290B6DBb2A5eE29eB8C", "cover": "0x610d99d86d48b385b2ed17a0063e53B5c98E15A1",
                  "asset": USDT},
}
MAX_STRATEGIES = 16
KEY_DAYS = (0, 7, 30, 90)   # blocks whose share-price and Aave reads are also made as direct eth_calls

# ---------------------------------------------------------------- keccak-256 (function selectors), pure Python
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


def w(v):
    return hex(v)[2:].rjust(64, "0")


def addr_arg(a):
    return a.lower()[2:].rjust(64, "0")


def words(hexdata):
    h = hexdata[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def as_addr(v):
    return "0x" + hex(v)[2:].rjust(40, "0")


# ---------------------------------------------------------------- time
def close_utc(day):
    """4:00 PM ET on `day`, as a UTC unix time (EDT from the 2nd Sunday of March to the 1st Sunday of November)."""
    def nth_sunday(y, m, n):
        d = dt.date(y, m, 1)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    edt = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return int(dt.datetime(day.year, day.month, day.day, 20 if edt else 21, tzinfo=dt.timezone.utc).timestamp())


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- archived public reads (append-only JSONL, resumable)
def read_archive():
    """reads_raw.jsonl while fetching; after `split`, reads_key.jsonl plus reads_bulk.jsonl.gz."""
    out = []
    if os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            out = [json.loads(ln) for ln in f if ln.strip()]
    elif os.path.exists(KEY_FILE):
        with open(KEY_FILE, encoding="utf-8") as f:
            out = [json.loads(ln) for ln in f if ln.strip()]
        with gzip.open(BULK_FILE, "rt", encoding="utf-8") as f:
            out += [json.loads(ln) for ln in f if ln.strip()]
    return out


def is_key_read(r):
    return " direct " in r["label"]


def split():
    recs = read_archive()
    key = [json.dumps(r, sort_keys=True) for r in recs if is_key_read(r)]
    bulk = [json.dumps(r, sort_keys=True) for r in recs if not is_key_read(r)]
    with open(KEY_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(key) + "\n")
    with open(BULK_FILE, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as g:
            g.write(("\n".join(bulk) + "\n").encode("utf-8"))
    print(f"split: {len(key)} direct reads -> reads_key.jsonl, {len(bulk)} other reads -> reads_bulk.jsonl.gz")


def sums():
    names = ["MapleAddressRegistryETH.md", "reads_key.jsonl", "reads_bulk.jsonl.gz"]
    lines = [f"{hashlib.sha256(open(os.path.join(HERE, n), 'rb').read()).hexdigest()}  {n}" for n in names]
    with open(os.path.join(HERE, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"SHA256SUMS: {len(lines)} files")


class Source:
    def __init__(self, fetch):
        self.fetch = fetch
        self.index = {}
        for r in read_archive():
            self.index[self.key(r["url"], r["body"])] = r

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label, nodes=None, text=False):
        k = self.key(url, body)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err, node, resp = None, None, None
        for attempt in range(10):
            node = nodes[attempt % len(nodes)] if nodes else url
            try:
                req = urllib.request.Request(node, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
                raw = urllib.request.urlopen(req, timeout=90).read()
                resp = raw.decode("utf-8").split("\n") if text else json.loads(raw)
                if isinstance(resp, dict) and resp.get("error"):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep(2 + 4 * attempt)
        else:
            raise SystemExit(f"{label}: {node} failed: {err}")
        time.sleep(THROTTLE_S)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        if nodes:
            rec["node"] = node
        if text:
            rec["format"] = "text response split on newline; join with newline to restore the bytes"
        with open(RAW, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        self.index[k] = rec
        return resp

    def call(self, to, data, block, label, nodes=None):
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to.lower(), "data": data}, hex(block)]}
        return self.get("ethereum" if nodes is None else nodes[0], body, label, nodes=nodes or ETH_NODES)["result"]

    def rpc(self, method, params, label):
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return self.get("ethereum", body, label, nodes=ETH_NODES)["result"]


def block_at_or_before(src, ts, label):
    h = src.get(LLAMA_BLOCK.format(ts=ts), None, f"{label}: DefiLlama block hint")["height"]
    t = lambda b: int(src.rpc("eth_getBlockByNumber", [hex(b), False], f"{label}: block {b} header")["timestamp"], 16)
    for _ in range(40):
        tb, tn = t(h), t(h + 1)
        if tb <= ts < tn:
            return h, tb, tn
        h += 1 if tn <= ts else -1
    raise SystemExit(f"{label}: could not pin the block at {ts}")


# ---------------------------------------------------------------- Multicall3 tryAggregate(false, calls)
def mc_encode(calls):
    tuples = []
    for target, data in calls:
        b = bytes.fromhex(data[2:])
        pad = b + b"\x00" * ((-len(b)) % 32)
        tuples.append(addr_arg(target) + w(0x40) + w(len(b)) + pad.hex())
    offs, pos = [], 32 * len(calls)
    for t in tuples:
        offs.append(w(pos))
        pos += len(t) // 2
    return sel("tryAggregate(bool,(address,bytes)[])") + w(0) + w(0x40) + w(len(calls)) + "".join(offs) + "".join(tuples)


def mc_decode(hexdata):
    h = bytes.fromhex(hexdata[2:])
    word = lambda o: int.from_bytes(h[o:o + 32], "big")
    arr = word(0)
    n = word(arr)
    base = arr + 32
    out = []
    for i in range(n):
        t = base + word(base + 32 * i)
        ok = word(t) == 1
        bo = t + word(t + 32)
        ln = word(bo)
        out.append((ok, "0x" + h[bo + 32:bo + 32 + ln].hex()))
    return out


def multicall(src, calls, block, label):
    """calls: list of (sublabel, target, calldata). Returns {sublabel: (ok, raw hex)}."""
    res = mc_decode(src.call(MULTICALL3, mc_encode([(t, d) for _, t, d in calls]), block, label))
    return {lab: r for (lab, _, _), r in zip(calls, res)}


def base_calls():
    calls = []
    for name, p in POOLS.items():
        calls += [
            (f"{name} pool.convertToAssets(1e12)", p["pool"], sel("convertToAssets(uint256)") + w(SHARES)),
            (f"{name} pool.convertToExitAssets(1e12)", p["pool"], sel("convertToExitAssets(uint256)") + w(SHARES)),
            (f"{name} pool.totalSupply()", p["pool"], sel("totalSupply()")),
            (f"{name} poolManager.totalAssets()", p["pm"], sel("totalAssets()")),
            (f"{name} poolManager.unrealizedLosses()", p["pm"], sel("unrealizedLosses()")),
            (f"{name} asset.balanceOf(pool)", p["asset"], sel("balanceOf(address)") + addr_arg(p["pool"])),
            (f"{name} poolManager.strategyListLength()", p["pm"], sel("strategyListLength()")),
            (f"{name} withdrawalManager.queue()", p["wm"], sel("queue()")),
            (f"{name} withdrawalManager.totalShares()", p["wm"], sel("totalShares()")),
            (f"{name} pool.balanceOf(withdrawalManager)", p["pool"], sel("balanceOf(address)") + addr_arg(p["wm"])),
            (f"{name} asset.balanceOf(PoolDelegateCover)", p["asset"], sel("balanceOf(address)") + addr_arg(p["cover"])),
        ]
        calls += [(f"{name} poolManager.strategyList({i})", p["pm"], sel("strategyList(uint256)") + w(i))
                  for i in range(MAX_STRATEGIES)]
    for sym, a in (("USDC", USDC), ("USDT", USDT)):
        calls += [(f"Aave {sym} getReserveNormalizedIncome", AAVE_POOL, sel("getReserveNormalizedIncome(address)") + addr_arg(a)),
                  (f"Aave {sym} getReserveData", AAVE_POOL, sel("getReserveData(address)") + addr_arg(a))]
    return calls


def fetch_day(src, k):
    day = CLOSE_DAY - dt.timedelta(days=k)
    close = close_utc(day)
    tag = f"k={k} {day.isoformat()}"
    block, tb, tn = block_at_or_before(src, close, tag)
    base = multicall(src, base_calls(), block, f"{tag} multicall base")
    second = []
    for name, p in POOLS.items():
        n = words(base[f"{name} poolManager.strategyListLength()"][1])[0]
        for i in range(n):
            s = as_addr(words(base[f"{name} poolManager.strategyList({i})"][1])[0])
            second += [(f"{name} strategy {i} {s} assetsUnderManagement()", s, sel("assetsUnderManagement()")),
                       (f"{name} strategy {i} {s} unrealizedLosses()", s, sel("unrealizedLosses()"))]
    for sym, a in (("USDC", USDC), ("USDT", USDT)):
        atoken = as_addr(words(base[f"Aave {sym} getReserveData"][1])[8])
        second.append((f"Aave {sym} asset.balanceOf(aToken {atoken})", a, sel("balanceOf(address)") + addr_arg(atoken)))
    multicall(src, second, block, f"{tag} multicall strategies")
    if k in KEY_DAYS:
        for name, p in POOLS.items():
            src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), block, f"{tag} {name} direct convertToAssets(1e12)")
            src.call(p["pm"], sel("unrealizedLosses()"), block, f"{tag} {name} direct unrealizedLosses()")
            src.call(p["wm"], sel("totalShares()"), block, f"{tag} {name} direct withdrawalManager.totalShares()")
        for sym, a in (("USDC", USDC), ("USDT", USDT)):
            src.call(AAVE_POOL, sel("getReserveNormalizedIncome(address)") + addr_arg(a), block,
                     f"{tag} Aave {sym} direct getReserveNormalizedIncome")
        if k in (0, DAYS_BACK):   # second keyless archive node, same reads
            for name, p in POOLS.items():
                src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), block,
                         f"{tag} {name} direct convertToAssets(1e12) second node", nodes=[ETH_NODES[1]])
    print(f"{tag} block {block} time {iso(tb)} next {iso(tn)} close {iso(close)}", flush=True)
    return block


EV_CREATED = "RequestCreated(uint256,address,uint256)"
EV_PROCESSED = "RequestProcessed(uint256,address,uint256,uint256)"
LOG_CHUNK = 200_000
LOG_LEAD_BLOCKS = 216_000   # about 30 days before the window, so requests created earlier still get a wait


def topic(sig):
    return "0x" + keccak256(sig.encode()).hex()


def fetch_logs(src, first_block, last_block):
    """RequestCreated and RequestProcessed events of both withdrawal managers, in fixed 200,000-block chunks."""
    for name, p in POOLS.items():
        lo = first_block - LOG_LEAD_BLOCKS
        while lo <= last_block:
            hi = min(lo + LOG_CHUNK - 1, last_block)
            src.rpc("eth_getLogs", [{"address": p["wm"].lower(), "topics": [[topic(EV_CREATED), topic(EV_PROCESSED)]],
                                     "fromBlock": hex(lo), "toBlock": hex(hi)}], f"{name} withdrawal events {lo}-{hi}")
            lo = hi + 1
        print(f"{name} withdrawal events fetched", flush=True)


def reconcile_calls(src, block):
    """Diagnostic added after the pre-registered reconciliation failed: MaplePoolManager.totalAssets() counts
    assetsOf(poolManager) for a strategy manager and assetsUnderManagement() otherwise (pool-v2 d7e04b4, L544-547)."""
    base = multicall(src, base_calls(), block, f"k=0 {CLOSE_DAY.isoformat()} multicall base")
    calls = []
    for name, p in POOLS.items():
        n = words(base[f"{name} poolManager.strategyListLength()"][1])[0]
        for i in range(n):
            s = as_addr(words(base[f"{name} poolManager.strategyList({i})"][1])[0])
            calls += [(f"{name} strategy {i} {s} poolManager.isStrategyManager", p["pm"], sel("isStrategyManager(address)") + addr_arg(s)),
                      (f"{name} strategy {i} {s} assetsOf(poolManager)", s, sel("assetsOf(address)") + addr_arg(p["pm"]))]
    return calls, multicall(src, calls, block, f"k=0 {CLOSE_DAY.isoformat()} multicall reconcile (diagnostic)")


LOAN_MANAGER = {"syrupUSDC": "0x6aceb4caba81fa6a8065059f3a944fb066a10fac", "syrupUSDT": "0x616022e54324ef9c13b99c229dac8ea69af4faff"}
AAVE_STRATEGY = {"syrupUSDC": "0x083ae322f060777bcf5a2801c5c13a8e3ec54ec1", "syrupUSDT": "0x029f491a17a52a8d052f711a037c1d88c9330692"}


def tier_direct_reads(src, block):
    """Direct eth_calls at the close block behind the tier figures, so each can be cited and replayed on its own."""
    tag = f"k=0 {CLOSE_DAY.isoformat()}"
    out = {}
    for name, p in POOLS.items():
        out[name] = {
            "total_assets": src.call(p["pm"], sel("totalAssets()"), block, f"{tag} {name} direct poolManager.totalAssets()"),
            "cash": src.call(p["asset"], sel("balanceOf(address)") + addr_arg(p["pool"]), block, f"{tag} {name} direct asset.balanceOf(pool)"),
            "aave_aum": src.call(AAVE_STRATEGY[name], sel("assetsUnderManagement()"), block,
                                 f"{tag} {name} direct Aave V3 strategy assetsUnderManagement()"),
            "loans_aum": src.call(LOAN_MANAGER[name], sel("assetsUnderManagement()"), block,
                                  f"{tag} {name} direct OpenTermLoanManager assetsUnderManagement()")}
    return out


def fetch():
    src = Source(fetch=True)
    blocks = [fetch_day(src, k) for k in range(0, DAYS_BACK + 1)]
    reconcile_calls(src, blocks[0])
    tier_direct_reads(src, blocks[0])
    fetch_logs(src, blocks[-1], blocks[0])
    for y in (2026,):
        src.get(TSY_BILLS.format(y=y), None, f"Treasury daily bill rates {y}", text=True)
    print("fetch complete", flush=True)


# ---------------------------------------------------------------- build (no network)
TIER_OF = {"Aave V3": "T1", "USTB": "T2", "PYUSD": "T2", "USDtb": "T2", "DEX LP": "T3", "Basis": "T3", "DeFi": "T3"}
SIZES = (1e6, 10e6, 50e6, 100e6)
YIELD_DAYS = (7, 30, 90)


def registry_labels():
    """{pool name: {address: label}} from the archived registry's syrupUSDC and syrupUSDT sections."""
    out, cur = {}, None
    for line in open(REGISTRY, encoding="utf-8"):
        if line.startswith("## "):
            cur = line[3:].strip() if line[3:].strip() in POOLS else None
            if cur:
                out[cur] = {}
        elif cur and line.startswith("| ") and "0x" in line:
            label = line.split("|")[1].strip()
            addr = line.split("[")[1].split("]")[0].lower()
            out[cur][addr] = label
    return out


def tier(label):
    if label == "OpenTermLoanManager":
        return "T4"
    for k, v in TIER_OF.items():
        if label == f"StrategyManager ({k})":
            return v
    return "unlabelled"


def treasury_rows(lines):
    rdr = csv.DictReader([ln for ln in lines if ln.strip()])
    return {dt.datetime.strptime(r["Date"], "%m/%d/%Y").date(): r for r in rdr}


def u(hexdata, i=0):
    return words(hexdata)[i]


def day_state(src, k, labels):
    day = CLOSE_DAY - dt.timedelta(days=k)
    close = close_utc(day)
    tag = f"k={k} {day.isoformat()}"
    block, tb, tn = block_at_or_before(src, close, tag)
    base_calls_ = base_calls()
    base = mc_decode(src.call(MULTICALL3, mc_encode([(t, d) for _, t, d in base_calls_]), block, f"{tag} multicall base"))
    b = {lab: r for (lab, _, _), r in zip(base_calls_, base)}
    st = {"k": k, "day": day, "close": close, "block": block, "block_time": tb, "next_time": tn, "pools": {}, "aave": {}}
    second = []
    for name, p in POOLS.items():
        n = u(b[f"{name} poolManager.strategyListLength()"][1])
        strat = [as_addr(u(b[f"{name} poolManager.strategyList({i})"][1])) for i in range(n)]
        for i, s in enumerate(strat):
            second += [(f"{name} strategy {i} {s} assetsUnderManagement()", s, sel("assetsUnderManagement()")),
                       (f"{name} strategy {i} {s} unrealizedLosses()", s, sel("unrealizedLosses()"))]
        nxt, last = words(b[f"{name} withdrawalManager.queue()"][1])[:2]
        st["pools"][name] = {
            "price": u(b[f"{name} pool.convertToAssets(1e12)"][1]) / SHARES,
            "exit_price": u(b[f"{name} pool.convertToExitAssets(1e12)"][1]) / SHARES,
            "supply": u(b[f"{name} pool.totalSupply()"][1]) / 1e6,
            "total_assets": u(b[f"{name} poolManager.totalAssets()"][1]) / 1e6,
            "unrealized_losses": u(b[f"{name} poolManager.unrealizedLosses()"][1]) / 1e6,
            "cash": u(b[f"{name} asset.balanceOf(pool)"][1]) / 1e6,
            "queue_next": nxt, "queue_last": last,
            "queue_shares": u(b[f"{name} withdrawalManager.totalShares()"][1]) / 1e6,
            "wm_pool_shares": u(b[f"{name} pool.balanceOf(withdrawalManager)"][1]) / 1e6,
            "cover": u(b[f"{name} asset.balanceOf(PoolDelegateCover)"][1]) / 1e6,
            "strategies": [{"addr": s, "label": labels[name].get(s, "unlabelled")} for s in strat]}
    atokens = {}
    for sym, a in (("USDC", USDC), ("USDT", USDT)):
        rd = words(b[f"Aave {sym} getReserveData"][1])
        atokens[sym] = as_addr(rd[8])
        st["aave"][sym] = {"income": u(b[f"Aave {sym} getReserveNormalizedIncome"][1]) / 1e27, "atoken": atokens[sym]}
        second.append((f"Aave {sym} asset.balanceOf(aToken {atokens[sym]})", a, sel("balanceOf(address)") + addr_arg(atokens[sym])))
    sec = mc_decode(src.call(MULTICALL3, mc_encode([(t, d) for _, t, d in second]), block, f"{tag} multicall strategies"))
    s2 = {lab: r for (lab, _, _), r in zip(second, sec)}
    for name in POOLS:
        for i, s in enumerate(st["pools"][name]["strategies"]):
            s["aum"] = u(s2[f"{name} strategy {i} {s['addr']} assetsUnderManagement()"][1]) / 1e6
            s["losses"] = u(s2[f"{name} strategy {i} {s['addr']} unrealizedLosses()"][1]) / 1e6
            s["tier"] = tier(s["label"])
    for sym in ("USDC", "USDT"):
        st["aave"][sym]["available"] = u(s2[f"Aave {sym} asset.balanceOf(aToken {atokens[sym]})"][1]) / 1e6
    return st


def build():
    src = Source(fetch=False)
    checks = []

    def check(text, ok):
        checks.append((text, bool(ok)))

    sp = os.path.join(HERE, "SHA256SUMS")
    if os.path.exists(sp):
        bad = [ln.split("  ", 1)[1].strip() for ln in open(sp, encoding="ascii")
               if hashlib.sha256(open(os.path.join(HERE, ln.split("  ", 1)[1].strip()), "rb").read()).hexdigest() != ln.split("  ")[0]]
        check(f"SHA256SUMS: archived inputs match ({'mismatch: ' + ', '.join(bad) if bad else 'all match'})", not bad)
    else:
        check("SHA256SUMS present", False)

    labels = registry_labels()
    days = [day_state(src, k, labels) for k in range(0, DAYS_BACK + 1)]
    for d in days:
        check(f"k={d['k']:>2} {d['day']}: block {d['block']} at {iso(d['block_time'])} <= close {iso(d['close'])} < next block "
              f"{iso(d['next_time'])}", d["block_time"] <= d["close"] < d["next_time"])
    tsy = treasury_rows(src.get(TSY_BILLS.format(y=2026), None, "Treasury daily bill rates 2026", text=True))
    created_t = topic(EV_CREATED)

    res = {"close_block": days[0]["block"], "close_block_time": iso(days[0]["block_time"]), "pools": {}}
    for name, p in POOLS.items():
        ser = [d["pools"][name] for d in days]
        c = ser[0]
        r = {"close": {key: c[key] for key in ("price", "exit_price", "supply", "total_assets", "unrealized_losses", "cash",
                                               "queue_next", "queue_last", "queue_shares", "wm_pool_shares", "cover")}}
        # reconciliation and queue checks
        strat_sum = sum(s["aum"] for s in c["strategies"])
        check(f"{name}: strategies' AUM + pool cash = totalAssets within $1 at the close ({strat_sum + c['cash'] - c['total_assets']:+.6f})",
              abs(strat_sum + c["cash"] - c["total_assets"]) <= 1)
        rc_calls, rc = reconcile_calls(src, days[0]["block"])
        pm_rule = c["cash"]
        for i, s in enumerate(c["strategies"]):
            is_mgr = u(rc[f"{name} strategy {i} {s['addr']} poolManager.isStrategyManager"][1]) == 1
            s["is_strategy_manager"] = is_mgr
            s["assets_of_pool_manager"] = u(rc[f"{name} strategy {i} {s['addr']} assetsOf(poolManager)"][1]) / 1e6 if is_mgr else None
            pm_rule += s["assets_of_pool_manager"] if is_mgr else s["aum"]
        r["reconcile_pm_rule_gap"] = pm_rule - c["total_assets"]
        dr = tier_direct_reads(src, days[0]["block"])[name]
        aum = {s["addr"]: s["aum"] for s in c["strategies"]}
        check(f"{name}: direct close-block reads equal the multicall values (totalAssets, pool cash, Aave strategy and loan manager AUM)",
              u(dr["total_assets"]) / 1e6 == c["total_assets"] and u(dr["cash"]) / 1e6 == c["cash"]
              and u(dr["aave_aum"]) / 1e6 == aum[AAVE_STRATEGY[name]] and u(dr["loans_aum"]) / 1e6 == aum[LOAN_MANAGER[name]])
        check(f"{name} (diagnostic, added after the failure above): cash + assetsOf(poolManager) for strategy managers + "
              f"assetsUnderManagement() otherwise = totalAssets ({pm_rule - c['total_assets']:+.6f})", abs(pm_rule - c["total_assets"]) <= 1e-6)
        wm_ok = all(s["wm_pool_shares"] + 1e-9 >= s["queue_shares"] for s in ser)
        check(f"{name}: pool.balanceOf(withdrawalManager) >= totalShares at all 91 blocks "
              f"(largest difference {max(s['wm_pool_shares'] - s['queue_shares'] for s in ser):,.6f} shares)", wm_ok)
        # yields
        r["yields"] = {}
        for n in YIELD_DAYS:
            y = (c["price"] / ser[n]["price"] - 1) * 365 / n
            start = days[n]["day"]
            row_day = max(dd for dd in tsy if dd < start)
            col = "13 WEEKS COUPON EQUIVALENT" if n == 90 else "4 WEEKS COUPON EQUIVALENT"
            bill = float(tsy[row_day][col]) / 100
            aave = {sym: (days[0]["aave"][sym]["income"] / days[n]["aave"][sym]["income"] - 1) * 365 / n for sym in ("USDC", "USDT")}
            r["yields"][n] = {"start_day": start.isoformat(), "start_price": ser[n]["price"], "yield": y, "bill_row": row_day.isoformat(),
                              "bill_col": col, "bill": bill, "spread_bp": (y - bill) * 1e4, "aave_usdc": aave["USDC"],
                              "aave_usdt": aave["USDT"], "tenor_mismatch": n == 7}
        # 90-day yield from the direct raw reads
        d0 = src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), days[0]["block"], f"k=0 {CLOSE_DAY} {name} direct convertToAssets(1e12)")
        d90 = src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), days[90]["block"],
                       f"k=90 {days[90]['day']} {name} direct convertToAssets(1e12)")
        y90_direct = (u(d0) / u(d90) - 1) * 365 / 90
        check(f"{name}: 90-day yield recomputes from the two direct raw reads ({y90_direct * 100:.6f}%)",
              abs(y90_direct - r["yields"][90]["yield"]) < 1e-15)
        for k in (0, 90):
            a = src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), days[k]["block"],
                         f"k={k} {days[k]['day']} {name} direct convertToAssets(1e12)")
            bb = src.call(p["pool"], sel("convertToAssets(uint256)") + w(SHARES), days[k]["block"],
                          f"k={k} {days[k]['day']} {name} direct convertToAssets(1e12) second node", nodes=[ETH_NODES[1]])
            check(f"{name} k={k}: second keyless node returns the same share-price hex", a == bb)
        # losses
        declines = [(days[i]["day"].isoformat(), ser[i + 1]["price"] - ser[i]["price"]) for i in range(DAYS_BACK)
                    if ser[i]["price"] < ser[i + 1]["price"]]
        loss_blocks = [days[i]["day"].isoformat() for i, s in enumerate(ser)
                       if s["unrealized_losses"] > 0 or any(x["losses"] > 0 for x in s["strategies"]) or s["exit_price"] < s["price"]]
        r["losses"] = {"down_days": declines, "loss_blocks": loss_blocks,
                       "largest_decline": max((x[1] for x in declines), default=0.0)}
        # cash, cover, queue
        shares = [s["cash"] / s["total_assets"] for s in ser]
        r["cash_share"] = {"close": shares[0], "min": min(shares), "median": statistics.median(shares),
                           "min_day": days[shares.index(min(shares))]["day"].isoformat()}
        r["cover_share_close"] = c["cover"] / c["total_assets"]
        r["cover_max_91"] = max(s["cover"] for s in ser)
        depth = [s["queue_shares"] * s["exit_price"] for s in ser]
        i_max = depth.index(max(depth))
        r["queue"] = {"close_usd": depth[0], "deepest_usd": depth[i_max], "deepest_day": days[i_max]["day"].isoformat(),
                      "deepest_share": depth[i_max] / ser[i_max]["total_assets"],
                      "pending_close": max(0, c["queue_last"] - c["queue_next"] + 1)}
        created = [ser[i]["queue_last"] - ser[i + 1]["queue_last"] for i in range(DAYS_BACK)]
        processed = [ser[i]["queue_next"] - ser[i + 1]["queue_next"] for i in range(DAYS_BACK)]
        r["requests"] = {"created_90d": sum(created), "processed_90d": sum(processed), "max_created_day": max(created),
                         "max_processed_day": max(processed), "days_with_requests": sum(x > 0 for x in created)}
        # exit time from events
        logs = []
        for rec in src.index.values():
            if rec["label"].startswith(f"{name} withdrawal events"):
                logs += rec["response"]["result"]
        made, done = {}, {}
        for lg in logs:
            rid = int(lg["topics"][1], 16)
            ts = int(lg["blockTimestamp"], 16)
            (made if lg["topics"][0] == created_t else done)[rid] = (ts, int(lg["blockNumber"], 16))
        waits, orphan, longest = [], 0, None
        for rid, (ts, blk) in sorted(done.items()):
            if blk <= days[90]["block"]:
                continue
            if rid in made:
                wt = (ts - made[rid][0]) / 3600
                waits.append(wt)
                if longest is None or wt > longest["hours"]:
                    longest = {"request_id": rid, "hours": wt, "created_block": made[rid][1], "created_time": iso(made[rid][0]),
                               "processed_block": blk, "processed_time": iso(ts)}
            else:
                orphan += 1
        r["exit_time"] = {"processed_in_window": len(waits) + orphan, "measured": len(waits), "created_before_pulled_range": orphan,
                          "median_hours": statistics.median(waits) if waits else None, "max_hours": max(waits) if waits else None,
                          "p90_hours_added_after_rules": sorted(waits)[int(0.9 * (len(waits) - 1))] if waits else None,
                          "created_events": len(made), "processed_events": len(done), "longest": longest}
        # asset and share path over the window (observed)
        ta = [s["total_assets"] for s in ser]
        sup = [s["supply"] for s in ser]
        i_pk = ta.index(max(ta))
        r["asset_path"] = {"close": ta[0], "d30": ta[30], "d90": ta[90], "peak": ta[i_pk], "peak_day": days[i_pk]["day"].isoformat(),
                           "change_from_peak": ta[0] / ta[i_pk] - 1, "change_30d": ta[0] / ta[30] - 1, "change_90d": ta[0] / ta[90] - 1,
                           "supply_close": sup[0], "supply_peak": max(sup), "supply_peak_day": days[sup.index(max(sup))]["day"].isoformat(),
                           "supply_change_from_peak": sup[0] / max(sup) - 1, "loans_close": sum(x["aum"] for x in c["strategies"] if x["tier"] == "T4"),
                           "loans_d90": sum(x["aum"] for x in ser[90]["strategies"] if x["tier"] == "T4"),
                           "loans_peak": max(sum(x["aum"] for x in s["strategies"] if x["tier"] == "T4") for s in ser)}
        # tiers and uncovered share at the close
        sym = "USDC" if p["asset"] == USDC else "USDT"
        t = {"T0": c["cash"], "T1": 0.0, "T2": 0.0, "T3": 0.0, "T4": 0.0, "unlabelled": 0.0}
        for s in c["strategies"]:
            amt = min(s["aum"], days[0]["aave"][sym]["available"]) if s["tier"] == "T1" else s["aum"]
            t[s["tier"]] += amt
        ta = c["total_assets"]
        ladder = {"T0": t["T0"], "T0+T1": t["T0"] + t["T1"], "T0+T1+T2": t["T0"] + t["T1"] + t["T2"]}
        r["tiers"] = {key: {"usd": v, "share": v / ta} for key, v in t.items()}
        r["ladder"] = {key: {"usd": v, "share": v / ta} for key, v in ladder.items()}
        q_cases = {"queue at close": depth[0], "deepest queue in 91 days": depth[i_max], "10% of totalAssets exits first": 0.10 * ta,
                   "25% of totalAssets exits first": 0.25 * ta}
        grid = []
        for qn, q in q_cases.items():
            for rung, L in ladder.items():
                for e in SIZES:
                    cov = min(1.0, max(0.0, (L - q) / e))
                    grid.append({"Q_case": qn, "Q_usd": q, "ladder": rung, "L_usd": L, "E_usd": e, "uncovered_share": 1 - cov})
        r["uncovered"] = grid
        r["headline"] = {
            "close_queue_full_ladder": [g for g in grid if g["Q_case"] == "queue at close" and g["ladder"] == "T0+T1+T2"],
            "exit25_T0_T1": [g for g in grid if g["Q_case"] == "25% of totalAssets exits first" and g["ladder"] == "T0+T1"]}
        def flagged(i, s):
            down = i < DAYS_BACK and s["price"] < ser[i + 1]["price"]
            return bool(down or s["unrealized_losses"] > 0 or s["exit_price"] < s["price"] or any(x["losses"] > 0 for x in s["strategies"]))
        r["daily"] = [{"day": days[i]["day"].isoformat(), "block": days[i]["block"], "price": s["price"], "exit_price": s["exit_price"],
                       "supply": s["supply"], "total_assets": s["total_assets"], "cash": s["cash"], "cash_share": s["cash"] / s["total_assets"],
                       "unrealized_losses": s["unrealized_losses"], "loss_flag": flagged(i, s),
                       "queue_shares": s["queue_shares"], "queue_usd": depth[i], "queue_share": depth[i] / s["total_assets"],
                       "queue_next": s["queue_next"], "queue_last": s["queue_last"],
                       "cover": s["cover"], "aave_income": days[i]["aave"][sym]["income"],
                       "aave_available": days[i]["aave"][sym]["available"]} for i, s in enumerate(ser)]
        r["strategies_close"] = c["strategies"]
        res["pools"][name] = r
    return res, checks


def write_outputs(res):
    rows = []
    for name, r in res["pools"].items():
        for d in r["daily"]:
            rows.append(dict({"pool": name}, **d))
    with open(os.path.join(HERE, "maple_daily_2026-12-14.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    yrows = [{"pool": name, "window_days": n, "start_day": y["start_day"], "pool_yield": y["yield"], "bill_row": y["bill_row"],
              "bill_tenor": y["bill_col"], "bill": y["bill"], "spread_bp": y["spread_bp"], "aave_usdc": y["aave_usdc"],
              "aave_usdt": y["aave_usdt"], "tenor_mismatch": y["tenor_mismatch"]}
             for name, r in res["pools"].items() for n, y in r["yields"].items()]
    with open(os.path.join(HERE, "maple_yields_2026-12-14.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(yrows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(yrows)
    grid = [dict({"pool": name}, **g) for name, r in res["pools"].items() for g in r["uncovered"]]
    with open(os.path.join(HERE, "maple_uncovered_2026-12-14.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(grid[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(grid)
    slim = {"close_block": res["close_block"], "close_block_time": res["close_block_time"],
            "pools": {n: {k: v for k, v in r.items() if k not in ("daily", "uncovered")} for n, r in res["pools"].items()}}
    with open(os.path.join(HERE, "results_2026-12-14.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(slim, f, indent=1, sort_keys=True, default=str)
        f.write("\n")


def report(res, checks):
    print(f"Close block {res['close_block']} at {res['close_block_time']} (4:00 PM ET = 21:00 UTC, Dec 14 2026)")
    for name, r in res["pools"].items():
        c = r["close"]
        print(f"\n{name}: share price {c['price']:.12f}, exit price {c['exit_price']:.12f}, total assets ${c['total_assets']:,.2f}, "
              f"cash ${c['cash']:,.2f}, delegate cover ${c['cover']:,.2f}")
        for n, y in r["yields"].items():
            print(f"  {n:>2}d from {y['start_day']}: {y['yield'] * 100:.3f}%  bill {y['bill'] * 100:.2f}% ({y['bill_col'].split(' COUPON')[0].lower()}, "
                  f"{y['bill_row']} row) spread {y['spread_bp']:+.1f} bp{'  [tenor mismatch]' if y['tenor_mismatch'] else ''}; "
                  f"Aave USDC {y['aave_usdc'] * 100:.3f}%, Aave USDT {y['aave_usdt'] * 100:.3f}%")
        lo = r["losses"]
        print(f"  losses: {len(lo['down_days'])} down days, {len(lo['loss_blocks'])} blocks with unrealized losses or exit < price")
        cs = r["cash_share"]
        print(f"  cash share: close {cs['close'] * 100:.4f}%, min {cs['min'] * 100:.4f}% ({cs['min_day']}), median {cs['median'] * 100:.4f}%")
        q, rq, ex = r["queue"], r["requests"], r["exit_time"]
        print(f"  queue: close ${q['close_usd']:,.2f}, deepest ${q['deepest_usd']:,.2f} on {q['deepest_day']} "
              f"({q['deepest_share'] * 100:.3f}% of assets); requests 90d created {rq['created_90d']}, processed {rq['processed_90d']}, "
              f"busiest day {rq['max_created_day']} created / {rq['max_processed_day']} processed")
        if ex["measured"]:
            print(f"  exit time: {ex['measured']} requests measured (+{ex['created_before_pulled_range']} created before the pulled range): "
                  f"median {ex['median_hours']:.2f} h ({ex['median_hours'] * 60:.1f} min), 90th pct (added after the rules) "
                  f"{ex['p90_hours_added_after_rules']:.2f} h, max {ex['max_hours']:.2f} h; events: {ex['created_events']} created, "
                  f"{ex['processed_events']} processed in the pulled range")
            lg = ex["longest"]
            print(f"  longest wait: request {lg['request_id']} created block {lg['created_block']} at {lg['created_time']}, "
                  f"processed block {lg['processed_block']} at {lg['processed_time']} ({lg['hours']:.2f} h)")
        ap = r["asset_path"]
        print(f"  total assets: 90 days back ${ap['d90']:,.2f}, peak ${ap['peak']:,.2f} on {ap['peak_day']}, 30 days back "
              f"${ap['d30']:,.2f}, close ${ap['close']:,.2f}; change from peak {ap['change_from_peak'] * 100:.2f}%, 30 days "
              f"{ap['change_30d'] * 100:.2f}%, 90 days {ap['change_90d'] * 100:.2f}%")
        print(f"  shares outstanding: peak {ap['supply_peak']:,.2f} on {ap['supply_peak_day']}, close {ap['supply_close']:,.2f} "
              f"({ap['supply_change_from_peak'] * 100:.2f}%); open-term loans: 90 days back ${ap['loans_d90']:,.2f}, peak "
              f"${ap['loans_peak']:,.2f}, close ${ap['loans_close']:,.2f}")
        lad = r["ladder"]
        print("  ladder: " + ", ".join(f"{k} ${v['usd']:,.0f} ({v['share'] * 100:.2f}%)" for k, v in lad.items())
              + f"; Aave {('USDC' if POOLS[name]['asset'] == USDC else 'USDT')} available ${r['daily'][0]['aave_available']:,.0f}")
        print("  tiers: " + ", ".join(f"{k} ${v['usd']:,.0f} ({v['share'] * 100:.2f}%)" for k, v in r["tiers"].items()))
        for key, rows in r["headline"].items():
            print(f"  uncovered share, {key}: " + ", ".join(f"${g['E_usd'] / 1e6:,.0f}M {g['uncovered_share'] * 100:.1f}%" for g in rows))
    print("\nChecks:")
    for text, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {text}")
    fails = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - fails} PASS, {fails} FAIL")
    return fails


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "fetch":
        fetch()
    elif mode == "test":
        fetch_day(Source(fetch=True), int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    elif mode == "split":
        split()
    elif mode == "sums":
        sums()
    else:
        out, chk = build()
        write_outputs(out)
        sys.exit(1 if report(out, chk) else 0)
