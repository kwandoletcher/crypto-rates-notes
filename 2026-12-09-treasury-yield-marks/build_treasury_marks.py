"""Treasury yield marks: for 14 dollar instruments at one 4:00 PM ET Ethereum close, may a network
treasury mark at the published yield, mark with a stated haircut, or must it reject the published figure?

Run:    python build_treasury_marks.py                    (December 9, 2026 close)
        python build_treasury_marks.py --date 2026-12-08  (another regular US trading day; early closes not handled)
Needs:  Python 3.9+ and internet access; standard library only. No API keys.
Reads:  marking_params.json (every threshold; fixed before the December 9 close)
Writes: marking_close_reads_<date>.jsonl  every eth_call at the close block, one per line
        marking_inputs_<date>.json        every other read, the published records used, every URL fetched
        marking_policy_<date>.csv         the call for each instrument at each trade size
        RAW_PROOF.md                      the raw reads behind each call (under 6,000 characters)
and prints the tables and the checks.

Chain figures come from Ethereum contracts at the last block at or before the close, through free
public nodes. Published figures come from the Pendle API (hourly records) and DefiLlama (daily
points); the DefiLlama method for each pool is replicated from chain reads at the point's own time.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import time
import urllib.request

RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
PENDLE_HOUR = ("https://api-v2.pendle.finance/core/v2/1/markets/{m}/historical-data"
               "?time_frame=hour&timestamp_start={t}&timestamp_end={t}&fields=impliedApy,tvl")
LLAMA_CHART = "https://yields.llama.fi/chart/{pool}"
HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)", "Content-Type": "application/json"}
YEAR_S = 365 * 86400
PARAMS_FILE = "marking_params.json"
# Pre-registered before the December 9, 2026 close: commit caa71e6b21ee380626a8e6ff67eb26145df7ccf8 (2026-12-09 05:06:21 UTC).
PREREGISTERED = ("57d0cb3eeea4bbaa37628263d1328ced64fd45bc9a208fd13811c895813faef4",
                 "https://github.com/kwandoletcher/crypto-rates-notes/commit/caa71e6b21ee380626a8e6ff67eb26145df7ccf8")

ROUTER_STATIC = "0x263833d47eA3fA4a30f269323aba6a107f9eB14C"  # Pendle deployments/1-core.json "routerStatic"
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
USDC, USDT = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "0xdac17f958d2ee523a2206206994597c13d831ec7"
BUIDL_FEED = "0x9c303927dC4939692CC60641D6ceABa9185d687a"   # RedStone daily accrual, BUIDL standard class, 8 dp
USYC_ORACLE = "0x74f2199AEb743f68f05943e5715A33EaF2b61f53"  # 18 dp
OUSG_ORACLE, OUSG_TOKEN = "0x9Cad45a8BF0Ed41Ff33074449B357C7a1fAb4094", "0x1b19c19393e2d034d8ff31ff34c81252fcbbee92"
USTB_ORACLE = "0x289B5036cd942e619E1Ee48670F98d214E745AAC"  # 6 dp
DEFILLAMA_ADAPTERS = "https://github.com/DefiLlama/yield-server/tree/7f54603858628482eb9a7872e17abfb17260defa/src/adaptors"

SEL = {"_storage()": "0xc3fb90d6", "expiry()": "0xe184c9be", "readTokens()": "0x2c8ce6bc",
       "exchangeRate()": "0x3ba0b9a9", "buy": "0xb1f36065", "sell": "0x1e0b8294",
       "getReserveData(address)": "0x35ea6a75", "getVirtualUnderlyingBalance(address)": "0x6fb07f96",
       "calculateInterestRates": "0xb90db31b", "totalSupply()": "0x18160ddd", "totalBorrow()": "0x8285ef40",
       "getUtilization()": "0x7eb71131", "getSupplyRate(uint256)": "0xd955759d", "baseToken()": "0xc55dae63",
       "latestRoundData()": "0xfeaf968c", "latestAnswer()": "0x50d25bcd", "getAssetPrice(address)": "0xb3596f07",
       "balanceOf(address)": "0x70a08231"}

# (family, name, details). "llama" = DefiLlama pool id; None = DefiLlama lists no pool.
INSTRUMENTS = [
    ("pendle", "PT-sUSDe Feb-2027", {"market": "0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2", "llama": "6b67be3e-ca2b-5e99-8266-b1826c107286"}),
    ("pendle", "PT-sUSDS May-2027", {"market": "0x50d24456ed009a1461a159a2b4dcd12adfe6a60b", "llama": "822bc01d-32f1-5328-ae2d-6a41c1fe2d8a"}),
    ("pendle", "PT-USDe Feb-2027", {"market": "0xf1f53912c156a8c06927746cb20ba11ecec526ce", "llama": "2e99173d-0b3e-5887-8ef7-a45dbd649825"}),
    ("pendle", "PT-USDe May-2027", {"market": "0x00b0d4645233b74fd84f39ea3df52bd0202a1448", "llama": "b91c189c-e646-5aa7-b9bb-9c49f3eab651"}),
    ("pendle", "PT-USDe Aug-2027", {"market": "0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9", "llama": None}),
    ("pendle", "PT-USDe Nov-2027", {"market": "0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b", "llama": "37abb0b2-68fe-5213-a90d-338d878eb7cf"}),
    ("fund", "BUIDL", {"llama": "b2b1d98f-cac1-4e7b-8cd8-d67b576fd259"}),
    ("fund", "USYC", {"llama": "448a64ff-06fd-4e56-b63c-03662ac39010"}),
    ("fund", "OUSG", {"llama": "7436db9b-2872-46c8-81a2-da6baff902b7"}),
    ("fund", "USTB", {"llama": "1910847a-f8b5-40ce-a1ab-1dafdded5fbb"}),
    ("lending", "Aave v3 USDC", {"token": USDC, "atoken": "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c", "llama": "aa70268e-4b52-42bf-a116-608b370f9501"}),
    ("lending", "Aave v3 USDT", {"token": USDT, "atoken": "0x23878914efe38d27c4d67ab83ed1b93a74d4086a", "llama": "f981a304-bb6c-45b8-b0c5-fd2f515ad23a"}),
    ("lending", "Compound v3 USDC", {"token": USDC, "comet": "0xc3d688B66703497DAA19211EEdff47f25384cdc3", "llama": "7da72d09-56ca-4ec5-a45f-59114353e487"}),
    ("lending", "Compound v3 USDT", {"token": USDT, "comet": "0x3Afdc9BCA9213A35503b077a6072F3D0d5AB0840", "llama": "f4d5b566-e815-4ca2-bb07-7bcd8bc797f1"}),
]

FUND_EXIT = {}  # issuer redemption terms, loaded from marking_params.json (fund_exit_terms)

LOG = []      # every eth_call: label, block, block time, contract, calldata, raw (or the revert message)
FETCHED = []  # every URL fetched
RAW = {}      # published records used, verbatim
_TS = {}


def http_json(url, body=None):
    if body is None:
        FETCHED.append(url)
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
    try:
        entry["raw"] = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    except Revert as e:
        entry["revert"] = str(e)
        LOG.append(entry)
        raise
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


def eff_from_apr(apr):
    return (1 + apr / YEAR_S) ** YEAR_S - 1


# ---------------------------------------------------------------- chain figures and liquidity
def pendle(name, market, b, sizes):
    st = words(call(f"{name} _storage", market, SEL["_storage()"], b))
    expiry = words(call(f"{name} expiry", market, SEL["expiry()"], b))[0]
    tok = words(call(f"{name} readTokens", market, SEL["readTokens()"], b))
    sy = addr(tok[0])
    rate = words(call(f"{name} SY exchangeRate", sy, SEL["exchangeRate()"], b))[0] / 1e18
    years = (expiry - block_ts(b)) / YEAR_S
    c = math.exp(st[2] / 1e18) - 1
    price = (1 + c) ** -years  # PT price in the SY's asset at the chain implied rate
    out = {"C": c, "ln_implied_rate": st[2], "total_pt": st[0] / 1e18, "total_sy": st[1] / 1e18,
           "sy": sy, "pt": addr(tok[1]), "sy_rate": rate, "expiry": expiry, "years": years, "floor": {}}
    for T in sizes:
        res = {}
        try:
            syin = int(T / rate * 1e18)
            r = words(call(f"{name} buy quote ${T:,}", ROUTER_STATIC, SEL["buy"] + arg(market) + arg(syin), b))
            res["buy_bp"] = (c - ((r[0] / 1e18) / (syin / 1e18 * rate)) ** (1 / years) + 1) * 1e4
        except Revert as e:
            res["buy_revert"] = str(e)
        try:
            ptin = int(T / price * 1e18)
            r = words(call(f"{name} sell quote ${T:,}", ROUTER_STATIC, SEL["sell"] + arg(market) + arg(ptin), b))
            res["sell_bp"] = (((ptin / 1e18) / (r[0] / 1e18 * rate)) ** (1 / years) - 1 - c) * 1e4
        except Revert as e:
            res["sell_revert"] = str(e)
        res["pass"] = "buy_bp" in res and "sell_bp" in res
        res["L"] = max(res["buy_bp"], res["sell_bp"]) if res["pass"] else None
        res["why"] = ("buy and sell quotes fill" if res["pass"] else
                      "no fill: " + " and ".join(s for s in ("buy", "sell") if f"{s}_revert" in res) + " quote reverts")
        out["floor"][T] = res
    return out


def aave(name, d, b, sizes):
    w = words(call(f"{name} getReserveData", AAVE_POOL, SEL["getReserveData(address)"] + arg(d["token"]), b))
    liq_rate, strategy, vdebt, unbacked = w[2], addr(w[11]), addr(w[10]), w[13]
    reserve_factor = (w[0] >> 64) & 0xFFFF
    debt = words(call(f"{name} variable debt totalSupply", vdebt, SEL["totalSupply()"], b))[0]
    cash = words(call(f"{name} virtual underlying balance", AAVE_POOL,
                      SEL["getVirtualUnderlyingBalance(address)"] + arg(d["token"]), b))[0]

    def rate_after(T):  # the reserve's own rate strategy, with T of liquidity added
        data = (SEL["calculateInterestRates"] + arg(unbacked) + arg(T * 10 ** 6) + arg(0) + arg(debt)
                + arg(reserve_factor) + arg(d["token"]) + arg(1) + arg(cash))
        return words(call(f"{name} calculateInterestRates +${T:,}", strategy, data, b))[0] / 1e27

    apr = liq_rate / 1e27
    out = {"C": eff_from_apr(apr), "apr": apr, "aToken_ok": addr(w[8]) == d["atoken"], "cash_usd": cash / 1e6,
           "strategy": strategy, "reserve_factor_bp": reserve_factor, "recomputed_apr_0": rate_after(0), "floor": {}}
    for T in sizes:
        L = (out["C"] - eff_from_apr(rate_after(T))) * 1e4
        ok = cash / 1e6 >= T
        out["floor"][T] = {"pass": ok, "L": L if ok else None,
                           "why": f"${cash / 1e12:,.1f}M cash" + ("" if ok else f" below ${T:,}")}
    return out


def compound(name, d, b, sizes):
    comet = d["comet"]
    base = addr(words(call(f"{name} baseToken", comet, SEL["baseToken()"], b))[0])
    util = int(call(f"{name} getUtilization", comet, SEL["getUtilization()"], b), 16)
    rate = lambda u: int(call(f"{name} getSupplyRate", comet, SEL["getSupplyRate(uint256)"] + arg(u), b), 16) / 1e18
    per_s = rate(util)
    supply = int(call(f"{name} totalSupply", comet, SEL["totalSupply()"], b), 16)
    borrow = int(call(f"{name} totalBorrow", comet, SEL["totalBorrow()"], b), 16)
    cash = int(call(f"{name} cash", d["token"], SEL["balanceOf(address)"] + arg(comet), b), 16)
    # getUtilization uses the stored indices and totalSupply()/totalBorrow() the accrued ones, so scale the
    # contract's own utilization by supply / (supply + T); at T = 0 this is getUtilization exactly.
    out = {"C": (1 + per_s) ** YEAR_S - 1, "apr": per_s * YEAR_S, "base_ok": base == d["token"],
           "util": util, "util_from_totals": borrow * 10 ** 18 // supply, "cash_usd": cash / 1e6, "floor": {}}
    out["rate_at_0_ok"] = rate(util * supply // supply) == per_s
    for T in sizes:
        new_u = util * supply // (supply + T * 10 ** 6)
        L = (out["C"] - ((1 + rate(new_u)) ** YEAR_S - 1)) * 1e4
        ok = cash / 1e6 >= T
        out["floor"][T] = {"pass": ok, "L": L if ok else None,
                           "why": f"${cash / 1e12:,.1f}M cash" + ("" if ok else f" below ${T:,}")}
    return out


def round_data(label, oracle, b, dec):
    w = words(call(label, oracle, SEL["latestRoundData()"], b))
    return w[1] / 10 ** dec, w[3]


def ousg_price(b):
    return int(call("OUSG getAssetPrice", OUSG_ORACLE, SEL["getAssetPrice(address)"] + arg(OUSG_TOKEN), b), 16) / 1e18


def ousg_set_time(b):
    """OUSG's oracle emits no event: find the first block with the price in force at `b`."""
    p = ousg_price(b)
    lo = b - 7200
    while ousg_price(lo) == p:
        lo -= 7200
    hi = b
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ousg_price(mid) == p:
            hi = mid
        else:
            lo = mid
    return p, block_ts(hi)


def funds(b0, b7, daily_blocks, sizes):
    out = {}
    rates, stamps = [], []
    for b in daily_blocks:
        r, upd = round_data("BUIDL RedStone accrual", BUIDL_FEED, b, 8)
        rates.append(r)
        stamps.append(upd)
    out["BUIDL"] = {"C": math.prod(1 + r for r in rates) ** (365 / 7) - 1, "published": stamps[0],
                    "accruals": list(zip(daily_blocks, rates, stamps)), "start_published": None}
    for name, oracle, dec in (("USYC", USYC_ORACLE, 18), ("USTB", USTB_ORACLE, 6)):
        p1, t1 = round_data(f"{name} oracle", oracle, b0, dec)
        p0, t0 = round_data(f"{name} oracle", oracle, b7, dec)
        out[name] = {"C": (p1 / p0) ** (365 / 7) - 1, "price": p1, "start_price": p0, "published": t1, "start_published": t0}
    p1, t1 = ousg_set_time(b0)
    p0, t0 = ousg_set_time(b7)
    out["OUSG"] = {"C": (p1 / p0) ** (365 / 7) - 1, "price": p1, "start_price": p0, "published": t1, "start_published": t0}
    for name, f in out.items():
        x = FUND_EXIT.get(name, {})
        f["floor"] = {}
        for T in sizes:
            if not x.get("quote"):
                ok, why = False, "no verbatim issuer quote for a redemption path"
            elif x["limit_usd"] is not None:
                ok, why = x["limit_usd"] >= T, f"issuer limit ${x['limit_usd'] / 1e6:.0f}M per 24 h"
            else:
                ok, why = x["within_one_business_day"], "pass on terms (assumption): issuer states redemption within one business day, no size"
            f["floor"][T] = {"pass": ok, "L": x["redeem_fee_bp"] if ok else None, "why": why}
    return out


# ---------------------------------------------------------------- published figures
def pendle_hour(market, pin):
    t = utc(pin, "%Y-%m-%dT%H:%M:%S.000Z")
    d = http_json(PENDLE_HOUR.format(m=market, t=t))
    rec = next((r for r in d.get("results", []) if r["timestamp"] == t), None)
    RAW[f"pendle_hour {market}"] = rec
    return rec


def llama_point(pool, pin):
    """DefiLlama's last daily point stamped at or before the close, and the first one after it."""
    pts = http_json(LLAMA_CHART.format(pool=pool))["data"]
    stamp = lambda q: int(dt.datetime.strptime(q["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())
    before = [q for q in pts if stamp(q) <= pin]
    after = [q for q in pts if stamp(q) > pin]
    p = before[-1] if before else None
    RAW[f"defillama {pool}"] = {"used": p, "next_after_close": after[0] if after else None}
    return (p, stamp(p)) if p else (None, None)


def llama_replicate(family, name, d, ts):
    """The DefiLlama adapter's own method, from chain reads at the block of the point's timestamp.
    Returns (value in DefiLlama's convention, in %, annual effective in %)."""
    b = block_at(ts)
    if family == "pendle":
        v = (math.exp(words(call(f"{name} _storage", d["market"], SEL["_storage()"], b))[2] / 1e18) - 1) * 100
        return v, v
    if name.startswith("Aave"):
        apr = words(call(f"{name} getReserveData", AAVE_POOL, SEL["getReserveData(address)"] + arg(d["token"]), b))[2] / 1e27
        return apr * 100, eff_from_apr(apr) * 100
    if name.startswith("Compound"):
        u = int(call(f"{name} getUtilization", d["comet"], SEL["getUtilization()"], b), 16)
        per_s = int(call(f"{name} getSupplyRate", d["comet"], SEL["getSupplyRate(uint256)"] + arg(u), b), 16) / 1e18
        return per_s * YEAR_S * 100, ((1 + per_s) ** YEAR_S - 1) * 100
    if name == "BUIDL":
        r = round_data("BUIDL RedStone accrual", BUIDL_FEED, b, 8)[0]
        v = ((1 + r) ** 365 - 1) * 100
        return v, v
    b30 = block_at(ts - 30 * 86400)
    if name == "OUSG":
        g = ousg_price(b) / ousg_price(b30)
        v = round((g ** (365 / 30) - 1) * 100, 2)
        return v, v
    if name == "USYC":  # the USYC adapter reads latestRoundData().answer (18 dp)
        p, p30 = (round_data("USYC oracle", USYC_ORACLE, x, 18)[0] for x in (b, b30))
    else:  # the USTB adapter reads latestAnswer() (6 dp)
        p, p30 = (int(call("USTB latestAnswer", USTB_ORACLE, SEL["latestAnswer()"], x), 16) / 1e6 for x in (b, b30))
    simple = (p - p30) / p30 * 365 / 30
    return simple * 100, ((1 + simple * 30 / 365) ** (365 / 30) - 1) * 100


def to_effective(family, name, p_pct):
    """A DefiLlama apyBase in % to an annual effective rate, using the adapter's own convention."""
    if family == "lending":
        return eff_from_apr(p_pct / 100) * 100
    if name in ("USYC", "USTB"):
        return ((1 + p_pct / 100 * 30 / 365) ** (365 / 30) - 1) * 100
    return p_pct  # Pendle implied APY, BUIDL daily compounding and OUSG are already annual effective


# ---------------------------------------------------------------- the policy
def decide(P, g, m, floor, th):
    """Apply marking_params.json rules in order. Returns (call, haircut bp or None, reason)."""
    if P is None:
        return "reject", None, "no published figure stamped at or before the close"
    if not floor["pass"]:
        return "reject", None, f"liquidity floor fails ({floor['why']})"
    if abs(m) > th["reject_if_method_gap_above"]:
        return "reject", None, f"published figure does not reproduce from chain at its own time (m {m:+.1f} bp)"
    h = math.ceil(max(0.0, g) + floor["L"] - 1e-9)
    if h > th["reject_if_haircut_above"]:
        return "reject", h, f"haircut {h} bp exceeds {th['reject_if_haircut_above']} bp"
    if h <= th["mark_if_haircut_at_most"]:
        return "mark", h, f"haircut {h} bp within {th['mark_if_haircut_at_most']} bp"
    return "haircut", h, f"g {g:+.1f} bp, L {floor['L']:.1f} bp"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-09", help="regular US trading day, YYYY-MM-DD")
    day = dt.date.fromisoformat(ap.parse_args().date)
    tag = day.isoformat()
    params_bytes = open(PARAMS_FILE, "rb").read().replace(b"\r\n", b"\n")  # a Windows checkout may add CRs
    params = json.loads(params_bytes)
    params_sha = hashlib.sha256(params_bytes).hexdigest()
    th = params["thresholds_bp"]
    FUND_EXIT.update({k: v for k, v in params["fund_exit_terms"].items() if k != "retrieved_utc"})
    sizes = params["trade_size_usd"]["columns"]
    T0 = params["trade_size_usd"]["primary"]
    pin = int(close_utc(day).timestamp())
    checks = [(f"{PARAMS_FILE} is byte-identical to the pre-registered file, line endings as LF ({PREREGISTERED[1]}): sha256 {params_sha[:16]}",
               params_sha == PREREGISTERED[0])]

    b0 = block_at(pin)
    checks.append((f"close block {b0} is the last block at or before {utc(pin, '%H:%M')} UTC "
                   f"(mined {utc(block_ts(b0), '%H:%M:%S')}; next block {utc(block_ts(b0 + 1), '%H:%M:%S')})",
                   block_ts(b0) <= pin < block_ts(b0 + 1)))
    b7 = block_at(pin - 7 * 86400)
    daily = [block_at(pin - k * 86400) for k in range(7)]

    # Chain figures and liquidity at the close block.
    chain = {}
    for fam, name, d in INSTRUMENTS:
        if fam == "pendle":
            chain[name] = pendle(name, d["market"], b0, sizes)
        elif name.startswith("Aave"):
            chain[name] = aave(name, d, b0, sizes)
        elif name.startswith("Compound"):
            chain[name] = compound(name, d, b0, sizes)
    chain.update(funds(b0, b7, daily, sizes))
    n_close = sum(1 for e in LOG if e["block"] == b0)

    # Published figures: the last stamped at or before the close; the publisher's method replicated at its own time.
    rows, table = [], []
    for fam, name, d in INSTRUMENTS:
        c = chain[name]
        pubs = []
        if fam == "pendle":
            rec = pendle_hour(d["market"], pin)
            if rec:
                P = rec["impliedApy"] * 100
                rep = (math.exp(words(call(f"{name} _storage", d["market"], SEL["_storage()"], block_at(pin)))[2] / 1e18) - 1) * 100
                pubs.append({"source": "Pendle API hour", "stamp": pin, "P": P, "P_eff": P, "rep": rep})
            checks.append((f"{name}: Pendle API hourly record stamped at the close exists", rec is not None))
        if d.get("llama"):
            pt, ts = llama_point(d["llama"], pin)
            if pt:
                P = pt["apyBase"]
                rep, _ = llama_replicate(fam, name, d, ts)
                pubs.append({"source": "DefiLlama", "stamp": ts, "P": P, "P_eff": to_effective(fam, name, P), "rep": rep})
                nxt = RAW[f"defillama {d['llama']}"]["next_after_close"]
                checks.append((f"{name}: DefiLlama point stamped {utc(ts, '%m-%d %H:%M')} is before the close "
                               f"({(pin - ts) / 3600:.1f} h old), from an earlier UTC day, shows no reward yield; the close "
                               f"day's own point is already stamped after the close ({nxt['timestamp'][5:16] if nxt else 'missing'}), "
                               f"so the choice is final", ts <= pin and utc(ts, "%Y-%m-%d") < tag and nxt is not None
                               and not pt.get("apyReward")))
        primary = pubs[0] if pubs else None
        for p in pubs:
            p["g"] = (p["P_eff"] - c["C"] * 100) * 100
            p["m"] = (p["P"] - p["rep"]) * 100
        for T in sizes:
            fl = c["floor"][T]
            call_, h, why = decide(primary and primary["P"], primary["g"] if primary else 0, primary["m"] if primary else 0, fl, th)
            if call_ in ("mark", "haircut"):
                marked, basis = round(primary["P_eff"] - h / 100, 3), "published"
            elif fl["pass"]:  # on_reject: chain figure less L
                marked, basis = round(c["C"] * 100 - fl["L"] / 100, 3), "chain less L"
            else:
                marked, basis = None, "no mark"
            g_conv = (primary["P_eff"] - primary["P"]) * 100 if primary else None
            rows.append({"instrument": name, "family": fam, "trade_usd": T, "close_block": b0,
                         "chain_pct": round(c["C"] * 100, 3),
                         "published_source": primary["source"] if primary else "none",
                         "published_stamp_utc": utc(primary["stamp"]) if primary else "",
                         "published_pct": round(primary["P"], 3) if primary else None,
                         "published_eff_pct": round(primary["P_eff"], 3) if primary else None,
                         "g_bp": nz(primary["g"]) if primary else None, "g_convention_bp": nz(g_conv) if primary else None,
                         "staleness_bp": nz(primary["g"] - primary["m"]) if primary else None, "m_bp": nz(primary["m"]) if primary else None,
                         "floor_pass": fl["pass"], "floor_why": fl["why"], "L_bp": None if fl["L"] is None else round(fl["L"], 1),
                         "haircut_bp": h, "call": call_, "marked_pct": marked, "mark_basis": basis, "reason": why})
        table.append((fam, name, c, pubs))

    # Checks on the reads.
    for fam, name, d in INSTRUMENTS:
        c = chain[name]
        if fam == "pendle":
            checks.append((f"{name}: market not expired at the close ({c['years'] * 365:.0f} days left)", c["years"] > 0))
        elif name.startswith("Aave"):
            checks.append((f"{name}: reserve's aToken matches; rate strategy at +$0 reproduces liquidityRate "
                           f"({c['recomputed_apr_0'] * 100:.6f}% vs {c['apr'] * 100:.6f}%)",
                           c["aToken_ok"] and abs(c["recomputed_apr_0"] - c["apr"]) < 1e-6))
        elif name.startswith("Compound"):
            drift = abs(c["util_from_totals"] - c["util"]) / c["util"]
            checks.append((f"{name}: base token matches; totalBorrow / totalSupply is within 1e-6 of getUtilization "
                           f"({drift:.1e}, accrued vs stored indices); getSupplyRate at the scaled utilization for +$0 is "
                           f"the close rate exactly", c["base_ok"] and drift < 1e-6 and c["rate_at_0_ok"]))
    for name in ("USYC", "USTB", "OUSG"):
        f = chain[name]
        off = abs((f["published"] - f["start_published"]) - 7 * 86400) / 3600
        checks.append((f"{name}: price in force published before the close ({(pin - f['published']) / 3600:.1f} h old); "
                       f"the two prices are 7 days apart within 6 h ({off:.1f} h off)", f["published"] < pin and off <= 6))
    checks.append(("BUIDL: each of the 7 accruals was pushed before its own close",
                   all(s < block_ts(b) for b, _, s in chain["BUIDL"]["accruals"])))
    for r in rows:
        if r["call"] == "reject" and r["marked_pct"] is not None:
            L = r["L_bp"] or 0
            checks.append((f"{r['instrument']} ${r['trade_usd']:,}: rejected, so marked at chain less L",
                           abs(r["marked_pct"] - (r["chain_pct"] - L / 100)) < 0.0015))
        if r["call"] in ("mark", "haircut"):
            checks.append((f"{r['instrument']} ${r['trade_usd']:,}: marked yield = published (effective) - haircut",
                           abs(r["marked_pct"] - (r["published_eff_pct"] - r["haircut_bp"] / 100)) < 0.0015))
    checks.append((f"every instrument has a call at every trade size ({len(rows)} rows)", len(rows) == len(INSTRUMENTS) * len(sizes)))

    # Files.
    close_reads = [e for e in LOG if e["block"] == b0]
    with open(f"marking_close_reads_{tag}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for e in close_reads:
            f.write(json.dumps(e) + "\n")
    line_of = {}
    for i, e in enumerate(close_reads, 1):
        line_of.setdefault(e["label"], i)
    inputs = {"date": tag, "close_utc": utc(pin), "close_block": b0, "close_block_time_utc": utc(block_ts(b0)),
              "block_7d_earlier": b7, "daily_close_blocks": daily, "params_file_sha256": params_sha,
              "defillama_adapters": DEFILLAMA_ADAPTERS,
              "chain": chain, "published_records": RAW, "urls_fetched": sorted(set(FETCHED)),
              "other_reads": [e for e in LOG if e["block"] != b0]}
    with open(f"marking_inputs_{tag}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(inputs, f, indent=1, default=str)
    with open(f"marking_policy_{tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Printed tables.
    print(f"Close {utc(pin, '%Y-%m-%d %H:%M')} UTC (4:00 PM ET, {tag}) | block {b0} mined {utc(block_ts(b0))} UTC | "
          f"{n_close} reads at the close block | parameters {PARAMS_FILE} sha256 {params_sha}")
    print(f"\nPolicy table at ${T0:,} (primary trade size). Rates are annual effective; g and m in bp.")
    print("| Instrument | Close block | Chain at close | Published (source, stamp UTC) | Published, effective | g | m | Staleness (g - m) | Convention (not in g) | Floor | L | Haircut | Call | Reason | Marked yield (basis) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in (x for x in rows if x["trade_usd"] == T0):
        pub = (f"{r['published_pct']:.3f}% ({r['published_source']}, {r['published_stamp_utc'][5:16]})"
               if r["published_pct"] is not None else "none")
        floor = ("pass" if r["floor_pass"] else "fail") + ": " + r["floor_why"]
        cells = [r["instrument"], str(r["close_block"]), f"{r['chain_pct']:.3f}%", pub, fmt(r["published_eff_pct"], ".3f", "%"),
                 fmt(r["g_bp"], "+.1f"), fmt(r["m_bp"], "+.1f"), fmt(r["staleness_bp"], "+.1f"), fmt(r["g_convention_bp"], "+.1f"),
                 floor, fmt(r["L_bp"], ".1f"),
                 fmt(r["haircut_bp"], "d"), f"**{r['call']}**", r["reason"],
                 (fmt(r["marked_pct"], ".3f", "%") + f" ({r['mark_basis']})") if r["marked_pct"] is not None else "no mark"]
        print("| " + " | ".join(cells) + " |")
    print("\nCall by trade size")
    print("| Instrument | " + " | ".join(f"${T:,}" for T in sizes) + " |\n|---|" + "---|" * len(sizes))
    for fam, name, d in INSTRUMENTS:
        cells = []
        for T in sizes:
            r = next(x for x in rows if x["instrument"] == name and x["trade_usd"] == T)
            cells.append(r["call"] + ("" if r["haircut_bp"] is None or r["call"] == "reject" else f" ({r['haircut_bp']} bp)"))
        print(f"| {name} | " + " | ".join(cells) + " |")
    print("\nPendle second source (DefiLlama), not used for the call")
    for fam, name, c, pubs in table:
        if fam == "pendle":
            s = [p for p in pubs if p["source"] == "DefiLlama"]
            print(f"- {name}: " + (f"{s[0]['P']:.3f}% stamped {utc(s[0]['stamp'], '%m-%d %H:%M')}, g {nz(s[0]['g']):+.1f} bp, m {nz(s[0]['m']):+.1f} bp"
                                    if s else "no DefiLlama pool"))
    print("\nPendle quotes at the close block (bp of yield to maturity; 'revert' = no fill)")
    for fam, name, d in INSTRUMENTS:
        if fam == "pendle":
            c = chain[name]
            q = "; ".join(f"${T:,} buy {fmt_q(c['floor'][T], 'buy')} sell {fmt_q(c['floor'][T], 'sell')}" for T in sizes)
            print(f"- {name} (SY {c['total_sy']:,.0f}, PT {c['total_pt']:,.0f}): {q}")

    write_raw_proof(tag, pin, b0, b7, rows, chain, line_of, params_sha, T0)

    print("\nChecks")
    for text, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'}: {text}")
    n_pass = sum(1 for _, ok in checks if ok)
    print(f"{n_pass}/{len(checks)} checks pass")


def nz(x):
    """Round to 0.1 bp without a signed zero."""
    v = round(x, 1)
    return 0.0 if v == 0 else v


def fmt(v, spec, suffix=""):
    return "" if v is None else format(v, spec) + suffix


def fmt_q(fl, side):
    return f"{fl[side + '_bp']:+.1f}" if side + "_bp" in fl else "revert"


def write_raw_proof(tag, pin, b0, b7, rows, chain, line_of, params_sha, T0):
    """RAW_PROOF.md: the reads behind each call and the decode of the figures that drive the calls,
    from the logged entries, under 6,000 characters (Task Node's evidence resolver keeps 6,000)."""
    by_label = {}
    for e in LOG:
        if e["block"] == b0:
            by_label.setdefault(e["label"], e)
    primary = {r["instrument"]: r for r in rows if r["trade_usd"] == T0}
    pools = {n: (f, d) for f, n, d in INSTRUMENTS}
    key = {"pendle": ("_storage", 2), "BUIDL": ("BUIDL RedStone accrual", 1), "USYC": ("USYC oracle", 1),
           "USTB": ("USTB oracle", 1), "OUSG": ("OUSG getAssetPrice", 0), "Aave": ("getReserveData", 2),
           "Compound": ("getSupplyRate", 0)}
    ln = lambda e: line_of[e["label"]]
    w0 = lambda e: "0x" + (e["raw"][2:66].lstrip("0") or "0")
    num = lambda h: int(h, 16) / 1e18
    out = [f"# Raw reads behind the calls ({tag} close)",
           f"Block {b0} (mined {utc(block_ts(b0), '%H:%M:%S')} UTC), the last at or before the {utc(pin, '%H:%M')} UTC close. "
           f"(n) = line n of `marking_close_reads_{tag}.jsonl`, verbatim. `0xSEL+X` = selector, X padded to 32 bytes.",
           "", f"| Instrument | Contract `calldata` (line) | Raw word | Chain | Published (effective) | g bp | Call at ${T0 // 1000}K |",
           "|---|---|---|---|---|---|---|"]
    for fam, name, d in INSTRUMENTS:
        k = key["pendle"] if fam == "pendle" else key.get(name) or key[name.split()[0]]
        label = next(l for l in by_label if l.startswith(name if fam != "fund" else k[0]) and k[0] in l)
        e = by_label[label]
        word = e["raw"][2 + 64 * k[1]: 2 + 64 * (k[1] + 1)].lstrip("0") or "0"
        r = primary[name]
        pub = "none" if r["published_pct"] is None else (
            f"{r['published_pct']:.3f}%" if fam == "pendle" else f"{r['published_pct']:.3f}% ({r['published_eff_pct']:.3f}%)")
        cd = e["calldata"] if len(e["calldata"]) <= 10 else e["calldata"][:10] + "+" + e["calldata"][-40:].lstrip("0")
        call_ = r["call"] + ("" if r["haircut_bp"] is None or r["call"] == "reject" else f" {r['haircut_bp']}")
        out.append(f"| {name} | {e['contract']} `{cd}` ({line_of[label]}) | 0x{word} (w{k[1]}) | {r['chain_pct']:.3f}% | "
                   f"{pub} | {fmt(r['g_bp'], '+.1f')} | {call_} |")
    out += ["", "Decode: Pendle APY = exp(w2/1e18)-1. Aave APR = w2/1e27, effective (1+APR/31536000)^31536000-1. "
                "Compound (1+w0/1e18)^31536000-1. BUIDL w1 = daily accrual x 1e8. Price: USYC w1/1e18, USTB w1/1e6, OUSG w0/1e18."]

    # Pendle: the quotes behind the liquidity cost, decoded, and one no-fill.
    for fam, name, d in INSTRUMENTS:
        c = chain[name] if fam == "pendle" else None
        if c and c["floor"][T0]["pass"]:
            buy, sell = by_label[f"{name} buy quote ${T0:,}"], by_label[f"{name} sell quote ${T0:,}"]
            syin, ptout = num(buy["calldata"][-64:]), num(buy["raw"][2:66])
            ptin, syout = num(sell["calldata"][-64:]), num(sell["raw"][2:66])
            rate, yrs, C = c["sy_rate"], c["years"], c["C"]
            apy_b = (ptout / (syin * rate)) ** (1 / yrs) - 1
            apy_s = (ptin / (syout * rate)) ** (1 / yrs) - 1
            sy_e, ex_e = by_label[f"{name} SY exchangeRate"], by_label[f"{name} expiry"]
            out += ["", f"**{name} at ${T0:,}** ({primary[name]['call']}, L {c['floor'][T0]['L']:.1f} bp). RouterStatic {ROUTER_STATIC}. "
                        f"SY rate {rate:.7f} ({ln(sy_e)}), {yrs * 365:.3f} days to expiry ({ln(ex_e)}), chain {C * 100:.3f}%.",
                    f"- Buy ({ln(buy)}): `{buy['calldata']}` -> w0 `{w0(buy)}` = {ptout:,.2f} PT for {syin:,.2f} SY "
                    f"(${syin * rate:,.0f}): ({ptout:,.2f}/{syin * rate:,.2f})^(365/{yrs * 365:.3f})-1 = {apy_b * 100:.3f}%, "
                    f"{(C - apy_b) * 1e4:.1f} bp below chain.",
                    f"- Sell ({ln(sell)}): `{sell['calldata']}` -> w0 `{w0(sell)}` = {syout:,.2f} SY for "
                    f"{ptin:,.2f} PT: ({ptin:,.2f}/{syout * rate:,.2f})^(365/{yrs * 365:.3f})-1 = {apy_s * 100:.3f}%, {(apy_s - C) * 1e4:.1f} bp above chain."]
            break
    nofill = next((by_label[f"{n} buy quote ${T0:,}"] for f, n, d in INSTRUMENTS
                   if f == "pendle" and n.startswith("PT-USDe") and "revert" in by_label.get(f"{n} buy quote ${T0:,}", {})), None)
    if nofill:
        out.append(f"- No fill, {nofill['label']} ({ln(nofill)}): `{nofill['calldata']}` -> `{nofill['revert'][:60]}`")

    # A fund's 7-day chain yield from its two price reads (the close block and the close block 7 days earlier).
    fund_price = {"USYC": ("USYC oracle", 1, 1e18), "USTB": ("USTB oracle", 1, 1e6), "OUSG": ("OUSG getAssetPrice", 0, 1e18)}

    def price_line(name):
        lab, w, dec = fund_price[name]
        p1 = next(e for e in LOG if e["label"] == lab and e["block"] == b0)
        p0 = next(e for e in LOG if e["label"] == lab and e["block"] == b7)
        wd = lambda e: "0x" + (e["raw"][2 + 64 * w: 2 + 64 * (w + 1)].lstrip("0") or "0")
        a1, a0 = int(wd(p1), 16) / dec, int(wd(p0), 16) / dec
        return (f"7-day chain yield: `{p1['calldata']}` at {p1['contract']}, w{w}: block {b0} ({ln(p1)}) `{wd(p1)}` = {a1:.6f}; "
                f"block {b7} (= {hex(b7)}, `marking_inputs_{tag}.json` other_reads) `{wd(p0)}` = {a0:.6f}; "
                f"({a1:.6f}/{a0:.6f})^(365/7)-1 = {((a1 / a0) ** (365 / 7) - 1) * 100:.3f}%.")

    def conv(name, rec, eff):  # the published figure, verbatim, and its conversion to annual effective
        v = rec["apyBase"]
        if name in ("USYC", "USTB"):
            return f"Published {v}% simple over 30 days: (1+{v / 100:.7g}*30/365)^(365/30)-1 = {eff:.3f}% effective"
        if name.startswith(("Aave", "Compound")):
            return f"Published {v}% APR, compounded per second = {eff:.3f}% effective"
        return f"Published {v}% (already annual effective)"

    # The largest haircut, reconciled: chain read (with a fund's two prices), published record verbatim, g, m, L, h.
    hc = [r for r in primary.values() if r["call"] == "haircut"]
    shown = None
    if hc:
        r = max(hc, key=lambda x: x["haircut_bp"])
        fam, d = pools[r["instrument"]]
        rec = RAW.get("defillama " + d["llama"], {}).get("used")
        shown = r["instrument"] if r["instrument"] in fund_price else None
        out += ["", f"**{r['instrument']}, haircut {r['haircut_bp']} bp.** Chain {r['chain_pct']:.3f}% (table row). "
                    + (price_line(shown) + " " if shown else "")
                    + conv(r["instrument"], rec, r["published_eff_pct"]) + f"; g {r['g_bp']:+.1f}, "
                    f"m {r['m_bp']:+.1f}, L {r['L_bp']:.1f}: h = ceil({max(0, r['g_bp']):.1f} + {r['L_bp']:.1f}) = {r['haircut_bp']}. "
                    f"Record, {LLAMA_CHART.format(pool=d['llama'])}:", f"`{json.dumps(rec)}`"]
    if shown is None:
        out += ["", "**OUSG** " + price_line("OUSG")]

    an = "Aave v3 USDC"
    ar, ad = primary[an], pools[an][1]
    rd, cash_e = by_label[f"{an} getReserveData"], by_label[f"{an} virtual underlying balance"]
    s0, sT = by_label[f"{an} calculateInterestRates +$0"], by_label[f"{an} calculateInterestRates +${T0:,}"]
    word = lambda e, i=0: "0x" + (e["raw"][2 + 64 * i: 2 + 64 * (i + 1)].lstrip("0") or "0")
    arec = RAW.get("defillama " + ad["llama"], {}).get("used")
    g, aL = ar["g_bp"], chain[an]["floor"][T0]["L"]  # L unrounded, as decide() uses it
    out += ["", f"**{an}, {ar['call']} {ar['haircut_bp']} bp.** ({ln(rd)}) w2/1e27 = {int(word(rd, 2), 16) / 1e25:.6f}% APR = "
                f"{ar['chain_pct']:.3f}% effective. Published apyBase {arec['apyBase']}% ({LLAMA_CHART.format(pool=ad['llama'])}, "
                f"{arec['timestamp'][5:16].replace('T', ' ')}) = {ar['published_eff_pct']:.3f}% effective, g {g:+.1f} bp"
                + (", so max(0, g) = 0" if g < 0 else "") + f". L: strategy {s0['contract']} calculateInterestRates +$0 "
                f"({ln(s0)}) w0 {word(s0)}, +${T0:,} ({ln(sT)}) w0 {word(sT)}: {aL:.3f} bp. Cash ({ln(cash_e)}) "
                f"{word(cash_e)} = ${int(word(cash_e), 16) / 1e12:,.1f}M. h = ceil({max(0.0, g):.1f} + {aL:.3f}) = {ar['haircut_bp']}."]

    e = by_label[next(l for l in by_label if l.startswith("PT-sUSDe Feb-2027 _storage"))]
    out += ["", f"Replay any read with no key (block {b0} = {hex(b0)}):", "```",
            "curl -s -X POST https://gateway.tenderly.co/public/mainnet -H \"Content-Type: application/json\" --data "
            f"'{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_call\",\"params\":[{{\"to\":\"{e['contract']}\",\"data\":\"{e['calldata']}\"}},\"{hex(b0)}\"]}}'",
            "```", f"It returns line {line_of[e['label']]}'s \"raw\" verbatim; word w2 is 0x{e['raw'][130:194].lstrip('0')}. "
            f"Thresholds: `marking_params.json`, sha256 {params_sha[:16]}, pre-registered in commit caa71e6."]
    text = "\n".join(out) + "\n"
    with open("RAW_PROOF.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"\nRAW_PROOF.md: {len(text):,} characters")


if __name__ == "__main__":
    main()
