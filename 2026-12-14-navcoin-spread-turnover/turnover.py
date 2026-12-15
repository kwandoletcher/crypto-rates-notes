#!/usr/bin/env python3
"""What the Post Fiat white paper's 50/5 bp primary spread earns at the turnover OUSG, USTB, USYC and BUIDL actually show,
365 days to the December 14, 2026 4:00 PM ET close block. Rules: RULES.md (committed before any result). Memo: README.md.

  python turnover.py           rebuild every number from the archived reads (no network); exit 1 if any check fails
  python turnover.py fetch     read every public source, keyless; appends to reads_raw.jsonl (resumable)
  python turnover.py split     write the archive files from reads_raw.jsonl
  python turnover.py sums      write SHA256SUMS
Python 3.9+, standard library only.
"""
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.request
from decimal import Decimal, getcontext

getcontext().prec = 50
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "reads_raw.jsonl")
NODE = "https://gateway.tenderly.co/public/mainnet"
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"
BLOCKSCOUT = "https://eth.blockscout.com/api/v2/addresses/{a}"
SOURCIFY = "https://sourcify.dev/server/v2/contract/1/{a}"
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
THROTTLE_S = 0.6
CLOSE_DAY = dt.date(2026, 12, 14)
CLOSE_BLOCK = 26631068
DAYS = 365
LOG_CHUNK = 200_000
LEAD_BLOCKS = 216_000
PROBE_FROM, PROBE_TO = 26431068, 26631068
MULTICALL3 = "0xcA11bde05977b3631167028862bE2a173976CA11"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO_T = "0x" + "0" * 64
FUNDS = {
    "OUSG": {"token": "0x1b19c19393e2d034d8ff31ff34c81252fcbbee92", "dec": 18},
    "USTB": {"token": "0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e", "dec": 6},
    "USYC": {"token": "0x136471a34f6ef19fe571effc1ca711fdb8e49f2b", "dec": 6},
    "BUIDL": {"token": "0x7712c34205737192402172409a8f7ccef8aa2aec", "dec": 6},
}
OUSG_ORACLE = "0x9cad45a8bf0ed41ff33074449b357c7a1fab4094"
USTB_ORACLE = "0xe4fa682f94610ccd170680cc3b045d77d9e528a8"
USTB_CHAINLINK = "0x289b5036cd942e619e1ee48670f98d214e745aac"
USYC_ORACLE = "0x74f2199aeb743f68f05943e5715a33eaf2b61f53"

# ---------------------------------------------------------------- keccak-256 (selectors and topics), pure Python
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


def sel(sig):
    return "0x" + keccak256(sig.encode()).hex()[:8]


def topic(sig):
    return "0x" + keccak256(sig.encode()).hex()


def w(v):
    return hex(v)[2:].rjust(64, "0")


def addr_arg(a):
    return a.lower()[2:].rjust(64, "0")


def words(h):
    h = h[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def close_utc(day):
    def nth_sunday(y, m, n):
        d = dt.date(y, m, 1)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    edt = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return int(dt.datetime(day.year, day.month, day.day, 20 if edt else 21, tzinfo=dt.timezone.utc).timestamp())


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- archived reads (append-only JSONL, resumable)
ARCHIVE_FILES = ("reads_key.jsonl", "reads_daily.jsonl.gz", "logs_OUSG.jsonl.gz", "logs_USTB.jsonl.gz", "logs_USYC.jsonl.gz",
                 "logs_BUIDL.jsonl.gz", "labels.jsonl.gz")


def read_archive():
    if os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]
    out = []
    for name in ARCHIVE_FILES:
        p = os.path.join(HERE, name)
        if os.path.exists(p):
            opener = gzip.open if name.endswith(".gz") else open
            with opener(p, "rt", encoding="utf-8") as f:
                out += [json.loads(x) for x in f if x.strip()]
    return out


class Source:
    def __init__(self, fetch):
        self.fetch = fetch
        self.index = {self.key(r["url"], r["body"]): r for r in read_archive()}

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label, kind, allow_error=False):
        k = self.key(url, body)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err, resp = None, None
        for attempt in range(8):
            try:
                req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
                resp = json.loads(urllib.request.urlopen(req, timeout=120).read())
                if isinstance(resp, dict) and resp.get("error") and not allow_error:
                    err = resp["error"]
                else:
                    break
            except urllib.error.HTTPError as e:
                if allow_error and e.code in (404, 400):
                    resp = {"http_error": e.code}
                    break
                err = e
            except Exception as e:
                err = e
            time.sleep(2 + 4 * attempt)
        else:
            raise SystemExit(f"{label}: failed: {err}")
        time.sleep(THROTTLE_S)
        rec = {"label": label, "kind": kind, "url": url, "body": body,
               "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": resp}
        with open(RAW, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        self.index[k] = rec
        return resp

    def rpc(self, method, params, label, kind, allow_error=False):
        return self.get(NODE, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label, kind, allow_error)

    def call(self, to, data, block, label, kind="key"):
        return self.rpc("eth_call", [{"to": to.lower(), "data": data}, hex(block)], label, kind)["result"]


def block_at_or_before(src, ts, label):
    h = src.get(LLAMA_BLOCK.format(ts=ts), None, f"{label}: DefiLlama block hint", "daily")["height"]
    t = lambda b: int(src.rpc("eth_getBlockByNumber", [hex(b), False], f"{label}: block {b} header", "daily")["result"]["timestamp"], 16)
    for _ in range(60):
        tb, tn = t(h), t(h + 1)
        if tb <= ts < tn:
            return h, tb, tn
        h += 1 if tn <= ts else -1
    raise SystemExit(f"{label}: could not pin the block at {ts}")


def mc_encode(calls):
    tuples = []
    for target, data in calls:
        b = bytes.fromhex(data[2:])
        tuples.append(addr_arg(target) + w(0x40) + w(len(b)) + (b + b"\x00" * ((-len(b)) % 32)).hex())
    offs, pos = [], 32 * len(calls)
    for t_ in tuples:
        offs.append(w(pos))
        pos += len(t_) // 2
    return sel("tryAggregate(bool,(address,bytes)[])") + w(0) + w(0x40) + w(len(calls)) + "".join(offs) + "".join(tuples)


def mc_decode(hexdata):
    h = bytes.fromhex(hexdata[2:])
    word = lambda o: int.from_bytes(h[o:o + 32], "big")
    arr = word(0)
    base = arr + 32
    out = []
    for i in range(word(arr)):
        t_ = base + word(base + 32 * i)
        bo = t_ + word(t_ + 32)
        out.append((word(t_) == 1, "0x" + h[bo + 32:bo + 32 + word(bo)].hex()))
    return out


def daily_calls():
    calls = [(f"{s} totalSupply()", f["token"], sel("totalSupply()")) for s, f in FUNDS.items()]
    calls += [("OUSG oracle getAssetPrice(OUSG)", OUSG_ORACLE, sel("getAssetPrice(address)") + addr_arg(FUNDS["OUSG"]["token"])),
              ("USTB SuperstateOracle latestRoundData()", USTB_ORACLE, sel("latestRoundData()")),
              ("USTB Chainlink latestRoundData()", USTB_CHAINLINK, sel("latestRoundData()")),
              ("USYC oracle latestRoundData()", USYC_ORACLE, sel("latestRoundData()"))]
    return calls


def fetch_day(src, k):
    day = CLOSE_DAY - dt.timedelta(days=k)
    tag = f"k={k} {day.isoformat()}"
    block, tb, tn = block_at_or_before(src, close_utc(day), tag)
    calls = daily_calls()
    src.call(MULTICALL3, mc_encode([(t_, d) for _, t_, d in calls]), block, f"{tag} multicall supply and NAV", kind="daily")
    if k in (0, 30, 90, 365):   # direct reads behind the headline denominators, replayable one by one
        for lab, t_, d in calls:
            src.call(t_, d, block, f"{tag} direct {lab}")
    return block


def fetch_logs(src, sym, first, last):
    tok = FUNDS[sym]["token"]
    for what, topics in (("mint", [TRANSFER, ZERO_T]), ("burn", [TRANSFER, None, ZERO_T]), ("all", None)):
        lo = first
        while lo <= last:
            hi = min(lo + LOG_CHUNK - 1, last)
            spans = [(lo, hi)]
            while spans:
                a, b = spans.pop(0)
                flt = {"address": tok, "fromBlock": hex(a), "toBlock": hex(b)}
                if topics:
                    flt["topics"] = topics
                r = src.rpc("eth_getLogs", [flt], f"{sym} {what} logs {a}-{b}", f"logs_{sym}", allow_error=True)
                if "error" in r:                     # too many results: halve the span (each half is archived on its own)
                    mid = (a + b) // 2
                    spans = [(a, mid), (mid + 1, b)] + spans
            lo = hi + 1
        print(f"{sym} {what} logs fetched", flush=True)


def counterparties(src, first, last):
    seen = set()
    for sym, f in FUNDS.items():
        for rec in list(src.index.values()):
            if rec["label"].startswith(f"{sym} mint logs") or rec["label"].startswith(f"{sym} burn logs"):
                for lg in rec["response"].get("result", []):
                    idx = 2 if lg["topics"][1] == ZERO_T else 1
                    seen.add("0x" + lg["topics"][idx][26:])
    return sorted(seen)


BRIDGE_WORDS = ("crosschain", "tokenminter", "tokenmessenger", "bridge", "tokenpool", "wormhole", "layerzero", "ccip", "teleport")


def contract_names(bs):
    names = [bs.get("name") or ""] + [x.get("name") or "" for x in (bs.get("implementations") or [])]
    return [n for n in names if n]


def is_bridge_name(names):
    import re
    return any(any(wd in n.lower() for wd in BRIDGE_WORDS) or re.search(r"\bOFT\b", n) for n in names)


def fetch_labels(src, addrs):
    for a in addrs:
        src.rpc("eth_getCode", [a, hex(CLOSE_BLOCK)], f"code {a} at close", "labels")
        bs = src.get(BLOCKSCOUT.format(a=a), None, f"blockscout {a}", "labels", allow_error=True)
        if isinstance(bs, dict) and is_bridge_name(contract_names(bs)):
            src.get(SOURCIFY.format(a=a), None, f"sourcify {a}", "labels", allow_error=True)


def fetch():
    src = Source(fetch=True)
    blocks = [fetch_day(src, k) for k in range(0, DAYS + 1)]
    print("daily blocks fetched", flush=True)
    first = blocks[-1] - LEAD_BLOCKS
    for sym in FUNDS:
        fetch_logs(src, sym, first, CLOSE_BLOCK)
    addrs = counterparties(src, first, CLOSE_BLOCK)
    print(f"{len(addrs)} counterparties", flush=True)
    fetch_labels(src, addrs)
    print("fetch complete", flush=True)


# ---------------------------------------------------------------- archive files
def split():
    """Write the committed archive files from reads_raw.jsonl: key reads plain, the rest gzip with a fixed mtime."""
    recs = read_archive()
    groups = {name: [] for name in ARCHIVE_FILES}
    for r in recs:
        k = r["kind"]
        name = {"key": "reads_key.jsonl", "daily": "reads_daily.jsonl.gz", "labels": "labels.jsonl.gz"}.get(k, f"{k}.jsonl.gz")
        groups[name].append(json.dumps(r, sort_keys=True) + "\n")
    for name, lines in groups.items():
        data = "".join(lines).encode("utf-8")
        p = os.path.join(HERE, name)
        if name.endswith(".gz"):
            with open(p, "wb") as raw_f:
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=0, compresslevel=9) as g:
                    g.write(data)
        else:
            with open(p, "wb") as f:
                f.write(data)
        print(f"{name}: {len(lines)} reads, {os.path.getsize(p):,} bytes")


SUM_FILES = ARCHIVE_FILES + ("prerules_lookups.json.gz", "probe2.py", "probe2_out.txt", "whitepaper_8d03798.md")


def sums():
    lines = [f"{hashlib.sha256(open(os.path.join(HERE, n), 'rb').read()).hexdigest()}  {n}" for n in SUM_FILES
             if os.path.exists(os.path.join(HERE, n))]
    with open(os.path.join(HERE, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"SHA256SUMS: {len(lines)} files")


# ---------------------------------------------------------------- the study
WINDOWS = (30, 90, 365)
COSTS = (36_000, 100_000, 250_000, 500_000)
SUB_SPREAD, RED_SPREAD = Decimal("0.0050"), Decimal("0.0005")
CHURN_BLOCKS = 7_200
DIVIDEND_MIN_LOGS = 5
NAV_DEC = {"OUSG": 18, "USTB": 6, "USYC": 18}
CHAINLINK_DEC = 6                       # decimals() of the Chainlink proxy, read before the rules (prerules_lookups)
PROBE_TOTALS = {"OUSG": ("99208.31", "97505.84"), "USTB": ("23423806.58", "14693889.01"),
                "USYC": ("450019729.10", "465675630.54"), "BUIDL": ("455713.79", "5428093.26")}
EV = {n: topic(s) for n, s in (("Bridge", "Bridge(address,address,uint256,address,string,uint256)"),
                               ("Subscribe", "Subscribe(address,address,address,uint256,uint256,uint256,uint256)"),
                               ("SubscribeV2", "SubscribeV2(address,address,address,uint256,uint256,uint256)"),
                               ("OffchainRedeem", "OffchainRedeem(address,address,uint256)"),
                               ("AdminBurn", "AdminBurn(address,address,uint256)"),
                               ("Mint", "Mint(address,address,uint256)"))}
CLASSES = ("bridge", "issuer_internal", "dividend", "churn", "unclassified", "holder")
Q6 = Decimal("0.000001")


def no_code(code):
    c = (code or "0x").lower()
    return c == "0x" or (c.startswith("0xef0100") and len(c) == 2 + 46)


def build():
    checks = []

    def check(text, ok):
        checks.append((text, bool(ok)))

    src = Source(fetch=False)
    recs = list(src.index.values())
    by_label = {r["label"]: r["response"] for r in recs}

    # daily blocks, supply and NAV
    days = []
    for k in range(DAYS, -1, -1):
        day = CLOSE_DAY - dt.timedelta(days=k)
        ts = close_utc(day)
        tag = f"k={k} {day.isoformat()}"
        block, tb, tn = block_at_or_before(src, ts, tag)
        res = mc_decode(by_label[f"{tag} multicall supply and NAV"]["result"])
        names = [c[0] for c in daily_calls()]
        r = dict(zip(names, res))
        d = {"k": k, "day": day.isoformat(), "close_utc": iso(ts), "block": block, "block_ts": tb, "next_ts": tn,
             "supply": {}, "nav": {}, "nav_flag": {}}
        for s in FUNDS:
            ok, data = r[f"{s} totalSupply()"]
            d["supply"][s] = int(data, 16) if ok and len(data) > 2 else None
        reads = {"OUSG": r["OUSG oracle getAssetPrice(OUSG)"], "USTB": r["USTB SuperstateOracle latestRoundData()"],
                 "USYC": r["USYC oracle latestRoundData()"]}
        for s, (ok, data) in reads.items():
            v = None
            if ok and len(data) > 2:
                ws = words(data)
                raw_v = ws[0] if s == "OUSG" else ws[1]
                v = Decimal(raw_v) / Decimal(10) ** NAV_DEC[s] if raw_v > 0 else None
            d["nav"][s] = v
        d["nav"]["BUIDL"] = Decimal(1)
        ok, data = r["USTB Chainlink latestRoundData()"]
        d["ustb_chainlink"] = Decimal(words(data)[1]) / Decimal(10) ** CHAINLINK_DEC if ok and len(data) > 2 else None
        days.append(d)
    for i, d in enumerate(days):                     # carry the latest earlier NAV forward, flagged
        for s in FUNDS:
            d["nav_flag"][s] = d["nav"][s] is None
            if d["nav"][s] is None and i > 0:
                d["nav"][s] = days[i - 1]["nav"][s]
    check(f"each of the {len(days)} daily blocks is the last at or before 4:00 PM New York time (block ts <= close < next ts)",
          all(d["block_ts"] <= close_utc(dt.date.fromisoformat(d["day"])) < d["next_ts"] for d in days))
    check(f"close block {days[-1]['block']} is {CLOSE_BLOCK}", days[-1]["block"] == CLOSE_BLOCK)
    nav_flags = {s: sum(d["nav_flag"][s] for d in days) for s in FUNDS}
    check(f"NAV read at every daily block, no carried values (carried: {nav_flags})", not any(nav_flags.values()))
    dblocks = [d["block"] for d in days]
    by_k = {d["k"]: d for d in days}
    start_block = {W: by_k[W]["block"] for W in WINDOWS}

    def day_at(block):
        lo, hi = 0, len(dblocks) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if dblocks[mid] <= block:
                lo = mid
            else:
                hi = mid - 1
        return days[lo]

    # logs
    lead_from = start_block[365] - LEAD_BLOCKS
    logs, ev_by_tx = [], {}
    for s, f in FUNDS.items():
        seen = set()
        for r in recs:
            if r["kind"] != f"logs_{s}":
                continue
            what = r["label"].split()[1]
            for lg in r["response"].get("result", []):
                if what == "all":
                    ev_by_tx.setdefault((s, lg["transactionHash"]), set()).add(lg["topics"][0])
                    continue
                key = (lg["transactionHash"], int(lg["logIndex"], 16))
                if key in seen:
                    continue
                seen.add(key)
                frm, to = "0x" + lg["topics"][1][26:], "0x" + lg["topics"][2][26:]
                mint = lg["topics"][1] == ZERO_T
                logs.append({"fund": s, "block": int(lg["blockNumber"], 16), "log_index": int(lg["logIndex"], 16),
                             "tx": lg["transactionHash"], "dir": "mint" if mint else "burn", "cp": to if mint else frm,
                             "raw": int(lg["data"], 16) if len(lg["data"]) > 2 else 0})
    logs.sort(key=lambda x: (list(FUNDS).index(x["fund"]), x["block"], x["log_index"]))
    check(f"every mint and burn log lies in the pulled span {lead_from}-{CLOSE_BLOCK}",
          all(lead_from <= x["block"] <= CLOSE_BLOCK for x in logs))
    for x in logs:
        x["in365"] = x["block"] > start_block[365]

    # labels
    code = {lab[5:47]: resp.get("result") for lab, resp in by_label.items() if lab.startswith("code 0x")}
    bscout = {lab[11:53]: resp for lab, resp in by_label.items() if lab.startswith("blockscout 0x")}
    cps = sorted({x["cp"] for x in logs})
    check(f"code and a Blockscout read archived for each of the {len(cps)} counterparties",
          all(c in code and c in bscout for c in cps))
    srcf = {lab[9:51]: resp for lab, resp in by_label.items() if lab.startswith("sourcify 0x")}
    named = sorted(c for c in cps if isinstance(bscout.get(c), dict) and is_bridge_name(contract_names(bscout[c])))
    check(f"a Sourcify read archived for each of the {len(named)} bridge-named counterparties", all(c in srcf for c in named))
    sourcify_rows = [(c, "|".join(contract_names(bscout[c])), (srcf.get(c) or {}).get("match") or
                      f"not found (HTTP {(srcf.get(c) or {}).get('http_error')})") for c in named]

    # classification, rules 1-6 in order
    tx_mints = {}
    for x in logs:
        if x["dir"] == "mint":
            tx_mints[(x["fund"], x["tx"])] = tx_mints.get((x["fund"], x["tx"]), 0) + 1
    both = {}
    for x in logs:
        if x["in365"]:
            both.setdefault((x["fund"], x["cp"]), set()).add(x["dir"])
    for x in logs:
        evs = ev_by_tx.get((x["fund"], x["tx"]), set())
        bs = bscout.get(x["cp"])
        names = contract_names(bs) if isinstance(bs, dict) and "http_error" not in bs else []
        x["names"] = "|".join(names)
        x["has_code"] = not no_code(code.get(x["cp"]))
        cls = None
        if EV["Bridge"] in evs or is_bridge_name(names):
            cls = "bridge"
        elif EV["AdminBurn"] in evs or (x["cp"] == FUNDS[x["fund"]]["token"] and
                                         not evs & {EV["Subscribe"], EV["SubscribeV2"], EV["OffchainRedeem"]}):
            cls = "issuer_internal"
        elif x["fund"] == "BUIDL" and x["dir"] == "mint" and tx_mints[(x["fund"], x["tx"])] >= DIVIDEND_MIN_LOGS:
            cls = "dividend"
        x["cls"], x["pair"], x["xcp_match"] = cls, "", ""
    # rule 4: same-size churn, greedy in block and log order
    for s in FUNDS:
        pool = [x for x in logs if x["fund"] == s and x["cls"] is None]
        by_amt = {}
        for i, x in enumerate(pool):
            by_amt.setdefault(x["raw"], []).append(i)
        for i, x in enumerate(pool):
            if x["cls"] is not None:
                continue
            for j in by_amt[x["raw"]]:
                y = pool[j]
                if j <= i or y["cls"] is not None or y["dir"] == x["dir"] or y["block"] - x["block"] > CHURN_BLOCKS:
                    continue
                if y["tx"] == x["tx"] or y["cp"] == x["cp"]:
                    x["cls"] = y["cls"] = "churn"
                    x["pair"] = f"{y['block']}:{y['log_index']}"
                    y["pair"] = f"{x['block']}:{x['log_index']}"
                    break
        allf = [x for x in logs if x["fund"] == s]
        by_amt2 = {}
        for x in allf:
            by_amt2.setdefault(x["raw"], []).append(x)
        for x in allf:
            if any(y["dir"] != x["dir"] and y["cp"] != x["cp"] and abs(y["block"] - x["block"]) <= CHURN_BLOCKS
                   for y in by_amt2[x["raw"]]):
                x["xcp_match"] = "yes"
    for x in logs:
        if x["cls"] is not None:
            continue
        evs = ev_by_tx.get((x["fund"], x["tx"]), set())
        if x["fund"] == "USTB" and x["dir"] == "mint" and EV["Mint"] in evs and not evs & {EV["Subscribe"], EV["SubscribeV2"]}:
            x["cls"] = "unclassified"
        elif not x["has_code"] and both.get((x["fund"], x["cp"])) == {"mint", "burn"}:
            x["cls"] = "unclassified"
        else:
            x["cls"] = "holder"

    # value
    for x in logs:
        if x["in365"]:
            d = day_at(x["block"])
            x["nav_day"], x["nav"] = d["day"], d["nav"][x["fund"]]
            x["amount"] = Decimal(x["raw"]) / Decimal(10) ** FUNDS[x["fund"]]["dec"]
            x["value"] = (x["amount"] * x["nav"]).quantize(Q6) if x["nav"] is not None else None
        else:
            x["nav_day"], x["nav"], x["amount"], x["value"] = "", None, None, None

    check(f"each of the {len(logs)} logs has exactly one class out of {len(CLASSES)}", all(x["cls"] in CLASSES for x in logs))
    out = {"close_block": CLOSE_BLOCK, "close_utc": iso(close_utc(CLOSE_DAY)), "window_start_blocks": start_block,
           "lead_from_block": lead_from, "funds": {},
           "sourcify_bridge_names": [{"address": a, "blockscout_names": n, "sourcify": m} for a, n, m in sourcify_rows]}
    for s, f in FUNDS.items():
        fl = [x for x in logs if x["fund"] == s and x["in365"]]
        mint_raw = sum(x["raw"] for x in fl if x["dir"] == "mint")
        burn_raw = sum(x["raw"] for x in fl if x["dir"] == "burn")
        d_sup = by_k[0]["supply"][s] - by_k[365]["supply"][s]
        check(f"{s}: 365-day mints minus burns = change in totalSupply, raw units ({mint_raw - burn_raw} vs {d_sup})",
              mint_raw - burn_raw == d_sup)
        cls_raw = {c: {dr: sum(x["raw"] for x in fl if x["cls"] == c and x["dir"] == dr) for dr in ("mint", "burn")}
                   for c in CLASSES}
        check(f"{s}: class totals add up to the raw totals (mint {mint_raw}, burn {burn_raw})",
              sum(v["mint"] for v in cls_raw.values()) == mint_raw and sum(v["burn"] for v in cls_raw.values()) == burn_raw)
        pl = [x for x in logs if x["fund"] == s and PROBE_FROM <= x["block"] <= PROBE_TO]
        dec = Decimal(10) ** f["dec"]
        pm = (Decimal(sum(x["raw"] for x in pl if x["dir"] == "mint")) / dec).quantize(Decimal("0.01"))
        pb = (Decimal(sum(x["raw"] for x in pl if x["dir"] == "burn")) / dec).quantize(Decimal("0.01"))
        check(f"{s}: probe blocks {PROBE_FROM}-{PROBE_TO} reproduced: mints {pm:,} (probe {Decimal(PROBE_TOTALS[s][0]):,}), "
              f"burns {pb:,} (probe {Decimal(PROBE_TOTALS[s][1]):,})",
              pm == Decimal(PROBE_TOTALS[s][0]) and pb == Decimal(PROBE_TOTALS[s][1]))
        probe_cls = {c: {dr: str((Decimal(sum(x["raw"] for x in pl if x["cls"] == c and x["dir"] == dr)) / dec).quantize(Decimal("0.01")))
                         for dr in ("mint", "burn")} for c in CLASSES}
        fo = {"token": f["token"], "supply_close": str(Decimal(by_k[0]["supply"][s]) / dec),
              "supply_365_back": str(Decimal(by_k[365]["supply"][s]) / dec),
              "nav_close": str(by_k[0]["nav"][s]), "logs_365": len(fl),
              "raw_365": {"mint": str(Decimal(mint_raw) / dec), "burn": str(Decimal(burn_raw) / dec)},
              "class_365": {c: {dr: str(Decimal(v[dr]) / dec) for dr in v} for c, v in cls_raw.items()},
              "probe_by_class": probe_cls, "windows": {}}
        for W in WINDOWS:
            wl = [x for x in fl if x["block"] > start_block[W]]
            denom_days = [by_k[k] for k in range(W)]
            denom = sum(Decimal(d["supply"][s]) / dec * d["nav"][s] for d in denom_days) / len(denom_days)
            val = {c: {dr: sum((x["value"] for x in wl if x["cls"] == c and x["dir"] == dr), Decimal(0)) for dr in ("mint", "burn")}
                   for c in CLASSES}
            unval = sum(1 for x in wl if x["value"] is None)
            wo = {"start_block": start_block[W], "logs": len(wl), "unvalued_logs": unval, "supply_denominator": str(denom.quantize(Q6)),
                  "value_by_class": {c: {dr: str(v[dr]) for dr in v} for c, v in val.items()}, "bounds": {}}
            for bound, cl in (("lower", ("holder",)), ("upper", ("holder", "unclassified"))):
                subs = sum(val[c]["mint"] for c in cl)
                reds = sum(val[c]["burn"] for c in cl)
                ann = Decimal(365) / Decimal(W)
                inc = (SUB_SPREAD * subs + RED_SPREAD * reds) * ann
                per_dollar = inc / denom if denom else Decimal(0)
                wo["bounds"][bound] = {
                    "subscriptions": str(subs), "redemptions": str(reds),
                    "turnover": str(((subs + reds) / denom).quantize(Q6)),
                    "turnover_annualized": str(((subs + reds) / denom * ann).quantize(Q6)),
                    "sub_turnover_annualized": str((subs / denom * ann).quantize(Q6)),
                    "red_turnover_annualized": str((reds / denom * ann).quantize(Q6)),
                    "income_usd_annualized": str(inc.quantize(Decimal("0.01"))),
                    "income_subs_usd_annualized": str((SUB_SPREAD * subs * ann).quantize(Decimal("0.01"))),
                    "income_reds_usd_annualized": str((RED_SPREAD * reds * ann).quantize(Decimal("0.01"))),
                    "income_bp_of_assets": str((per_dollar * 10_000).quantize(Decimal("0.0001"))),
                    "breakeven_assets": {str(c): (str((Decimal(c) / per_dollar).quantize(Decimal("1"))) if per_dollar > 0
                                                  else "not defined") for c in COSTS}}
            hu = sum(val["holder"].values()) + sum(val["unclassified"].values())
            wo["unclassified_share"] = str((sum(val["unclassified"].values()) / hu).quantize(Q6)) if hu else "n/a"
            fo["windows"][str(W)] = wo
        check(f"{s}: every 365-day log valued at a daily NAV ({fo['windows']['365']['unvalued_logs']} unvalued)",
              fo["windows"]["365"]["unvalued_logs"] == 0)
        out["funds"][s] = fo
    bd = out["funds"]["BUIDL"]
    div_yield = Decimal(bd["class_365"]["dividend"]["mint"]) / Decimal(bd["windows"]["365"]["supply_denominator"])
    out["buidl_dividend_yield_365"] = str(div_yield.quantize(Q6))
    check(f"BUIDL dividend mints over 365 days / mean supply = {div_yield * 100:.3f}%, between 2% and 6%",
          Decimal("0.02") <= div_yield <= Decimal("0.06"))
    so, cl_ = by_k[0]["nav"]["USTB"], by_k[0]["ustb_chainlink"]
    out["ustb_close_nav"] = {"superstate": str(so), "chainlink": str(cl_)}
    check(f"USTB SuperstateOracle {so} vs Chainlink {cl_} at the close block: within 0.1%",
          cl_ is not None and abs(so / cl_ - 1) <= Decimal("0.001"))
    out["daily"] = [{"k": d["k"], "day": d["day"], "block": d["block"],
                     "supply": {s: d["supply"][s] for s in FUNDS}, "nav": {s: str(d["nav"][s]) for s in FUNDS}} for d in days]
    return out, logs, checks


LOG_FIELDS = ("fund", "block", "log_index", "tx", "dir", "counterparty", "raw_amount", "amount", "nav_day", "nav", "value_usd",
              "class", "in_365", "churn_pair", "exact_match_other_counterparty", "counterparty_has_code", "counterparty_names")


def render(out, logs):
    import io
    files = {}
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(LOG_FIELDS)
    for x in logs:
        wr.writerow([x["fund"], x["block"], x["log_index"], x["tx"], x["dir"], x["cp"], x["raw"],
                     "" if x["amount"] is None else str(x["amount"]), x["nav_day"], "" if x["nav"] is None else str(x["nav"]),
                     "" if x["value"] is None else str(x["value"]), x["cls"], int(x["in365"]), x["pair"], x["xcp_match"],
                     int(x["has_code"]), x["names"]])
    files["logs_classified_2026-12-14.csv"] = buf.getvalue().encode("utf-8")
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(["fund", "window_days", "bound", "supply_denominator", "subscriptions", "redemptions", "turnover",
                 "turnover_annualized", "sub_turnover_annualized", "red_turnover_annualized", "income_usd_annualized",
                 "income_bp_of_assets"] + [f"breakeven_assets_{c}" for c in COSTS] + ["unclassified_share"])
    for s, fo in out["funds"].items():
        for W, wo in fo["windows"].items():
            for bound, b in wo["bounds"].items():
                wr.writerow([s, W, bound, wo["supply_denominator"], b["subscriptions"], b["redemptions"], b["turnover"],
                             b["turnover_annualized"], b["sub_turnover_annualized"], b["red_turnover_annualized"],
                             b["income_usd_annualized"], b["income_bp_of_assets"]] +
                            [b["breakeven_assets"][str(c)] for c in COSTS] + [wo["unclassified_share"]])
    files["turnover_summary_2026-12-14.csv"] = buf.getvalue().encode("utf-8")
    files["results_2026-12-14.json"] = (json.dumps(out, indent=1, sort_keys=True, default=str) + "\n").encode("utf-8")
    return files


def fmt_usd(v):
    return f"${Decimal(v):,.0f}"


def report(out, logs, checks):
    print(f"Close block {out['close_block']} ({out['close_utc']}); window start blocks {out['window_start_blocks']}; "
          f"logs pulled from block {out['lead_from_block']}")
    for s, fo in out["funds"].items():
        print(f"\n{s}  token {fo['token']}  supply at close {Decimal(fo['supply_close']):,.2f}  NAV {fo['nav_close']}  "
              f"logs in 365 days {fo['logs_365']}")
        print(f"  365-day raw: minted {Decimal(fo['raw_365']['mint']):,.2f}, burned {Decimal(fo['raw_365']['burn']):,.2f} (units)")
        for c, v in fo["class_365"].items():
            if Decimal(v["mint"]) or Decimal(v["burn"]):
                print(f"    {c:<16} minted {Decimal(v['mint']):>20,.2f}  burned {Decimal(v['burn']):>20,.2f}")
        for W, wo in fo["windows"].items():
            print(f"  {W}-day window (blocks {wo['start_block'] + 1}-{out['close_block']}): {wo['logs']} logs, supply denominator "
                  f"{fmt_usd(wo['supply_denominator'])}, unclassified share {Decimal(wo['unclassified_share']) * 100 if wo['unclassified_share'] != 'n/a' else 'n/a'}"
                  f"{'%' if wo['unclassified_share'] != 'n/a' else ''}")
            for bound, b in wo["bounds"].items():
                be = ", ".join(f"${c // 1000}K {('$' + format(int(b['breakeven_assets'][str(c)]), ',')) if b['breakeven_assets'][str(c)] != 'not defined' else 'not defined'}"
                               for c in COSTS)
                print(f"    {bound}: subs {fmt_usd(b['subscriptions'])}, reds {fmt_usd(b['redemptions'])}; turnover "
                      f"{Decimal(b['turnover']):.4f}x, annualized {Decimal(b['turnover_annualized']):.4f}x "
                      f"(subs {Decimal(b['sub_turnover_annualized']):.4f}x, reds {Decimal(b['red_turnover_annualized']):.4f}x); "
                      f"income {fmt_usd(b['income_usd_annualized'])}/yr (subs {fmt_usd(b['income_subs_usd_annualized'])}, "
                      f"reds {fmt_usd(b['income_reds_usd_annualized'])}) = {Decimal(b['income_bp_of_assets']):.2f} bp of assets; "
                      f"break-even assets {be}")
        top = {}
        for x in logs:
            if x["fund"] == s and x["in365"] and x["cls"] == "unclassified":
                t_ = top.setdefault(x["cp"], [Decimal(0), Decimal(0), 0, x["has_code"], x["names"]])
                t_[0 if x["dir"] == "mint" else 1] += x["value"]
                t_[2] += 1
        print(f"  supply 365 days back {Decimal(fo['supply_365_back']):,.2f} units, at the close {Decimal(fo['supply_close']):,.2f}")
        hold = {}
        for x in logs:
            if x["fund"] == s and x["in365"] and x["cls"] == "holder":
                t_ = hold.setdefault(x["cp"], [Decimal(0), Decimal(0), x["names"] or ("contract" if x["has_code"] else "no code")])
                t_[0 if x["dir"] == "mint" else 1] += x["value"]
        for i, lab in ((0, "subscribers"), (1, "redeemers")):
            tot = sum(v[i] for v in hold.values())
            tops = sorted(((v[i], cp, v[2]) for cp, v in hold.items() if v[i] > 0), reverse=True)[:2]
            print(f"  holder class, 365 days, top {lab} of {fmt_usd(tot)}: " +
                  ("; ".join(f"{cp} ({nm}) {fmt_usd(v)}" for v, cp, nm in tops) or "none"))
        br = {}
        for x in logs:
            if x["fund"] == s and x["in365"] and x["cls"] == "bridge":
                t_ = br.setdefault(x["cp"], [Decimal(0), Decimal(0), 0, x["names"]])
                t_[0 if x["dir"] == "mint" else 1] += x["amount"]
                t_[2] += 1
        for cp, (m, b, n, nm) in sorted(br.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:4]:
            print(f"  bridge, 365 days: {cp} {nm or 'unnamed (bridge event in the transaction)'}: {n} logs, "
                  f"minted {m:,.2f}, burned {b:,.2f} (units)")
        for cp, (m, b, n, hc, nm) in sorted(top.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:3]:
            print(f"  unclassified, 365 days:{cp} {'contract ' + (nm or 'unnamed') if hc else 'no code'}: "
                  f"{n} logs, minted {fmt_usd(m)}, burned {fmt_usd(b)}")
        pc = fo["probe_by_class"]
        if s == "USYC":
            print(f"  USYC probe blocks {PROBE_FROM}-{PROBE_TO} by class: " + "; ".join(
                f"{c} minted {Decimal(v['mint']):,.2f} burned {Decimal(v['burn']):,.2f}" for c, v in pc.items()
                if Decimal(v["mint"]) or Decimal(v["burn"])))
    print("\nBridge-named counterparties (Blockscout name) cross-checked on Sourcify:")
    for row in out["sourcify_bridge_names"]:
        print(f"  {row['address']} {row['blockscout_names']}: Sourcify: {row['sourcify']}")
    print(f"\nBUIDL dividend mints / mean supply, 365 days: {Decimal(out['buidl_dividend_yield_365']) * 100:.3f}%")
    print(f"USTB NAV at the close block: SuperstateOracle {out['ustb_close_nav']['superstate']}, "
          f"Chainlink {out['ustb_close_nav']['chainlink']}")
    print("\nChecks:")
    for text, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {text}")
    fails = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - fails} PASS, {fails} FAIL")
    return fails


def main_build():
    out, logs, checks = build()
    sp = os.path.join(HERE, "SHA256SUMS")
    if os.path.exists(sp):
        bad = [ln.split("  ", 1)[1] for ln in open(sp, encoding="ascii").read().splitlines() if ln.strip() and
               hashlib.sha256(open(os.path.join(HERE, ln.split("  ", 1)[1]), "rb").read()).hexdigest() != ln.split("  ", 1)[0]]
        checks.insert(0, (f"every archived input matches SHA256SUMS ({'mismatch: ' + ', '.join(bad) if bad else 'all match'})", not bad))
    else:
        checks.insert(0, ("SHA256SUMS present", False))
    files = render(out, logs)
    for name, data in files.items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(data)
    again = render(*build()[:2])
    same = [n for n, data in again.items() if open(os.path.join(HERE, n), "rb").read() == data]
    checks.append((f"a second build from the archive gives byte-identical outputs, the per-log CSV included "
                   f"({len(same)} of {len(again)} files)", len(same) == len(again)))
    return 1 if report(out, logs, checks) else 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "fetch":
        fetch()
    elif mode == "split":
        split()
    elif mode == "sums":
        sums()
    else:
        sys.exit(main_build())
