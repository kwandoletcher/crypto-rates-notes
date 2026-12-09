"""Sky stUSDS and sUSDS against the 3-month bill at one 4:00 PM ET close, with every stUSDS withdrawal gate
read from the contracts and the contract's own maxWithdraw formula reproduced in integer math.

Run:    python build_sky_withdrawal_gate.py                    (December 8, 2026, the published snapshot)
        python build_sky_withdrawal_gate.py --date 2026-12-07  (another day; 4:00 PM ET, early closes not handled)
Needs:  Python 3.9+ and internet access; standard library only. No API keys.
Writes: sky_gate_inputs_<date>.json (every eth_call with block, contract, calldata and raw hex; every log query;
        every URL fetched) and sky_gate_daily_<date>.csv (the 8-close withdrawal-gate history),
        and prints the tables and checks used in the note.

Every input is public. Contract values are read at the last Ethereum block at or before the close through free
public archive nodes. Contract addresses come from Sky's on-chain chainlog and are checked against it at the block.
The bill is Treasury's daily 13-week coupon-equivalent rate, the latest one published before the close.
DefiLlama's daily prints are used only as an independent cross-check.
"""
import argparse
import csv
import datetime as dt
import io
import json
import math
import time
import urllib.request

RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
TSY_BILLS_CSV = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
    "&field_tdr_date_value={year}&page&_format=csv"
)
LLAMA_CHART = "https://yields.llama.fi/chart/{pool}"
LLAMA_POOLS = {"sUSDS": "d8c4eff5-c8a9-46fc-a888-057c4c668e72", "stUSDS": "9f71f0fd-cfac-54b1-865e-37338f481708"}
HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)", "Content-Type": "application/json"}
YEAR_S = 365 * 86400
RAY = 10 ** 27
WAD = 10 ** 18
WINDOW_DAYS = 7
EXIT_SIZES = (10_000, 100_000, 1_000_000)  # USD of stUSDS sold on Curve at the close

# Sky chainlog (on-chain registry of Sky contract addresses); every address below is checked against it.
CHAINLOG = "0xdA0Ab1e0017DEbCd72Be8599041a2aa3bA7e740F"
ADDR = {
    "STUSDS": "0x99cd4ec3f88a45940936f469e4bb72a2a701eeb9",
    "SUSDS": "0xa3931d71877c0e7a3148cb7eb4463524fec27fbd",
    "USDS": "0xdc035d45d973e3ec169d2276ddab16f1e407384f",
    "MCD_VAT": "0x35d1b3f3d7966a1dfe207aa4514c12a259a0492b",
    "MCD_JUG": "0x19c0976f590d67707e62397c87829d896dc0f1f1",
    "LOCKSTAKE_CLIP": "0x836f56750517b1528b5078cba4ac4b94fbe4a399",
    "STUSDS_RATE_SETTER": "0x30784615252b13e1dbe2bdf598627eac297bf4c5",
    "MCD_LITE_PSM_USDC_A": "0xf6e72db5454dd049d0788e411b06cfaf16853042",
    "MCD_LITE_PSM_USDC_A_POCKET": "0x37305b1cd40574e4c5ce33f8e8306be057fd7341",
}
CURVE_API = "https://api.curve.finance/v1/getPools/all/ethereum"  # list of Curve pools, searched for stUSDS
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
CURVE_POOL = "0x2C7C98A3b1582D83c43987202aEFf638312478aE"   # Curve stable-ng USDS/stUSDS (coin 0 USDS, coin 1 stUSDS)
PENDLE_SUSDS_MARKET = "0x50d24456ed009a1461a159a2b4dcd12adfe6a60b"  # its SY holds sUSDS: a test holder for sUSDS exits
ILK_NAME = "LSEV2-SKY-A"

SEL = {
    "totalSupply()": "0x18160ddd", "chi()": "0xc92aecc4", "rho()": "0x20aba08b", "str()": "0xc15bae84",
    "cap()": "0x355274ea", "line()": "0xb56b8353", "totalAssets()": "0x01e1d114",
    "maxDeposit(address)": "0x402d267d", "maxWithdraw(address)": "0xce96cb77", "balanceOf(address)": "0x70a08231",
    "convertToAssets(uint256)": "0x07a2d13a", "ilks(bytes32)": "0xd9638d36", "base()": "0x5001f3b5",
    "Due()": "0x08bf162f", "ssr()": "0x03607ceb", "ilk()": "0xc5ce281e", "vat()": "0x36569e77", "jug()": "0x84718d89",
    "clip()": "0x39b00e41", "getAddress(bytes32)": "0x21f8a721", "coins(uint256)": "0xc6610657",
    "balances(uint256)": "0x4903b0d1", "stored_rates()": "0xfd0684b1", "get_dy(int128,int128,uint256)": "0x5e0d443f",
    "readTokens()": "0x2c8ce6bc", "tout()": "0xfae036d5", "Line()": "0xbabe8a3f",
}
FILE_TOPIC = "0xe986e40cc8c151830d4f61050f4fb2e4add8567caad2d5f5496f9158e91fe4c7"  # File(bytes32,uint256)
CUT_TOPIC = "0xaaa7de6dcd0061e0bcd3a9bb711f1cc6d76b603c4d5cb97901525c7952076406"   # Cut(uint256,uint256,uint256): a loss write-down
DEPOSIT_TOPIC = "0xdcbc1c05240f31ff3ad067ef1ee35ce4997762752e3a095284754544f4c709d7"   # Deposit(address,address,uint256,uint256)
WITHDRAW_TOPIC = "0xfbde797d201c681b91056529119e0b02407c7bb96a4a2c75c01fc9667232c8db"  # Withdraw(address,address,address,uint256,uint256)

# Issuer terms, quoted from the stUSDS repository README (github.com/sky-ecosystem/stusds, master at 486bfe3,
# retrieved 2026-12-09 UTC).
RETRIEVED = "2026-12-09 UTC"
TERMS_SOURCE = "https://github.com/sky-ecosystem/stusds/blob/486bfe342c01/README.md"
TERMS = [
    "Although, from that total value, users can only redeem USDS limited by the withdrawable amount, which is "
    "determined by the current total value minus:\n* Existing stake engine debt.\n"
    "* Amount of USDS currently in auction (disregarding the liquidation penalty).",
    "operators of the Rate Setter (appointed by governance) can set rates in a way that all funds are borrowed",
    "Withdrawals could be griefed by borrowers.",
]

LOG = []       # every eth_call
LOGS = []      # every eth_getLogs query and its result
FETCHED = []   # every URL fetched


def http_json(url, body=None):
    if body is None:
        FETCHED.append(url)
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_text(url):
    FETCHED.append(url)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8")


def rpc(method, params):
    last = None
    for attempt in range(6):
        for url in RPC_URLS:
            try:
                r = http_json(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
                if "result" in r:
                    return r["result"]
                last = r.get("error")
            except Exception as e:  # rate limits and timeouts on free nodes: back off and retry
                last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{method} failed on every node: {last}")


BLOCK_TS = {}


def block_ts(b):
    if b not in BLOCK_TS:
        BLOCK_TS[b] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
    return BLOCK_TS[b]


def block_at(ts):
    """Last block with timestamp <= ts, checked against the next block."""
    b = http_json(BLOCK_HINT.format(ts=ts))["height"]
    while block_ts(b) > ts:
        b -= 1
    while block_ts(b + 1) <= ts:
        b += 1
    return b


def call(label, to, data, block):
    raw = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    LOG.append({"label": label, "block": block, "block_time_utc": dt.datetime.fromtimestamp(block_ts(block), dt.timezone.utc)
                .strftime("%Y-%m-%d %H:%M:%S"), "contract": to, "calldata": data, "raw": raw})
    return raw


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def word(label, to, sig, block, args=""):
    return words(call(label, to, SEL[sig] + args, block))


def arg(addr):
    return addr.lower().replace("0x", "").rjust(64, "0")


def num(n):
    return hex(n)[2:].rjust(64, "0")


def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def utc(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def hms(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%H:%M:%S")


def bill_apy(cey, days=91):
    return (1 + cey * days / 365) ** (365 / days) - 1


def rpow(x, n, base=RAY):
    """Integer copy of the contracts' _rpow (ray exponentiation by squaring, rounding half up)."""
    if x == 0:
        return base if n == 0 else 0
    z = base if n % 2 == 0 else x
    half = base // 2
    n //= 2
    while n:
        x = (x * x + half) // base
        if n % 2:
            z = (z * x + half) // base
        n //= 2
    return z


def apy(per_second_ray):
    return math.exp(YEAR_S * math.log(per_second_ray / RAY)) - 1


def apr(per_second_ray):
    return (per_second_ray / RAY - 1) * YEAR_S


def usd(x):
    sign = "-" if x < 0 else ""
    x = abs(x)
    return f"{sign}${x / 1e6:,.2f}M" if x >= 1e6 else f"{sign}${x:,.0f}"


def chainlog_ok(block):
    out = {}
    for k, v in ADDR.items():
        got = "0x" + call(f"chainlog {k}", CHAINLOG, SEL["getAddress(bytes32)"] + k.encode().ljust(32, b"\0").hex(), block)[-40:]
        out[k] = got.lower() == v.lower()
    return out


def state(block, ilk_hex):
    """Every stUSDS, Lockstake and sUSDS value at `block`, plus the contract formulas reproduced in integers."""
    ts = block_ts(block)
    st, su = ADDR["STUSDS"], ADDR["SUSDS"]
    s = {"block": block, "ts": ts}
    for k in ("totalSupply()", "chi()", "rho()", "str()", "cap()", "line()", "totalAssets()"):
        s["st_" + k[:-2]] = word(f"stUSDS {k}", st, k, block)[0]
    s["st_maxDeposit"] = word("stUSDS maxDeposit", st, "maxDeposit(address)", block, arg(CURVE_POOL))[0]
    s["st_bal_curve"] = word("stUSDS balanceOf(Curve pool)", st, "balanceOf(address)", block, arg(CURVE_POOL))[0]
    s["st_maxWithdraw_curve"] = word("stUSDS maxWithdraw(Curve pool)", st, "maxWithdraw(address)", block, arg(CURVE_POOL))[0]
    Art, rate, spot, vline, dust = word(f"vat ilks({ILK_NAME})", ADDR["MCD_VAT"], "ilks(bytes32)", block, ilk_hex)[:5]
    duty, rho_j = word(f"jug ilks({ILK_NAME})", ADDR["MCD_JUG"], "ilks(bytes32)", block, ilk_hex)[:2]
    s.update(Art=Art, rate=rate, vat_line=vline, dust=dust, duty=duty, jug_rho=rho_j)
    s["jug_base"] = word("jug base", ADDR["MCD_JUG"], "base()", block)[0]
    s["due"] = word("Lockstake clipper Due", ADDR["LOCKSTAKE_CLIP"], "Due()", block)[0]
    for k in ("ssr()", "chi()", "rho()", "totalAssets()"):
        s["su_" + k[:-2]] = word(f"sUSDS {k}", su, k, block)[0]
    # Contract formulas (StUsds.sol maxWithdraw / maxDeposit / convertToAssets), integer for integer.
    chi_ = rpow(s["st_str"], ts - s["st_rho"]) * s["st_chi"] // RAY if ts > s["st_rho"] else s["st_chi"]
    rate_ = rpow(duty, ts - rho_j) * rate // RAY if ts > rho_j else rate
    total_rad, debt_rad = s["st_totalSupply"] * chi_, Art * rate_
    s["chi_now"], s["rate_now"] = chi_, rate_
    s["assets"] = total_rad // RAY                                   # wad
    s["free"] = (total_rad - debt_rad - s["due"]) // RAY if total_rad > debt_rad + s["due"] else 0
    s["debt"] = debt_rad // RAY                                      # wad, accrued to the block
    s["gap"] = (debt_rad + s["due"] - total_rad) // RAY if debt_rad + s["due"] > total_rad else 0
    s["maxWithdraw_formula_curve"] = min(s["st_bal_curve"] * chi_ // RAY, s["free"])
    s["maxDeposit_formula"] = s["st_cap"] - s["assets"] if s["st_cap"] > s["assets"] else 0
    s["su_chi_now"] = rpow(s["su_ssr"], ts - s["su_rho"]) * s["su_chi"] // RAY if ts > s["su_rho"] else s["su_chi"]
    return s


def st_logs(topic, b_from, b_to):
    out, b = [], b_from
    while b <= b_to:
        q = {"address": ADDR["STUSDS"], "topics": [topic], "fromBlock": hex(b), "toBlock": hex(min(b + 19_999, b_to))}
        res = rpc("eth_getLogs", [q])
        LOGS.append({"query": q, "result": res})
        out += res
        b += 20_000
    return out


def file_events(b_from, b_to):
    return [{"block": int(lg["blockNumber"], 16), "tx": lg["transactionHash"],
             "what": bytes.fromhex(lg["topics"][1][2:]).rstrip(b"\0").decode(), "data": int(lg["data"], 16)}
            for lg in st_logs(FILE_TOPIC, b_from, b_to)]


def flows(topic, b_from, b_to):
    """Deposit or Withdraw events: (block, assets in USDS)."""
    return [(int(lg["blockNumber"], 16), int(lg["data"][2:66], 16) / WAD) for lg in st_logs(topic, b_from, b_to)]


def free_light(block, ilk_hex):
    """Withdrawable USDS at `block` by the contract formula, from the minimum set of reads (used to bisect)."""
    ts = block_ts(block)
    st = ADDR["STUSDS"]
    supply, chi, rho, strr = (word(f"stUSDS {k}", st, k, block)[0] for k in ("totalSupply()", "chi()", "rho()", "str()"))
    Art, rate = word(f"vat ilks({ILK_NAME})", ADDR["MCD_VAT"], "ilks(bytes32)", block, ilk_hex)[:2]
    duty, rho_j = word(f"jug ilks({ILK_NAME})", ADDR["MCD_JUG"], "ilks(bytes32)", block, ilk_hex)[:2]
    due = word("Lockstake clipper Due", ADDR["LOCKSTAKE_CLIP"], "Due()", block)[0]
    chi_ = rpow(strr, ts - rho) * chi // RAY if ts > rho else chi
    rate_ = rpow(duty, ts - rho_j) * rate // RAY if ts > rho_j else rate
    total, owed = supply * chi_, Art * rate_ + due
    return (total - owed) // RAY if total > owed else 0


def curve_exits(block):
    share_val = word("stUSDS convertToAssets(1e18)", ADDR["STUSDS"], "convertToAssets(uint256)", block, num(WAD))[0]
    out = []
    for size in EXIT_SIZES:
        shares = size * WAD * WAD // share_val
        got = word(f"Curve get_dy(1,0,{size} USD of stUSDS)", CURVE_POOL, "get_dy(int128,int128,uint256)", block,
                   num(1) + num(0) + num(shares))[0]
        out.append({"size": size, "usds_out": got / WAD, "discount_bp": (1 - got / WAD / size) * 1e4})
    return share_val, out


def treasury_rows(year):
    return list(csv.DictReader(io.StringIO(http_text(TSY_BILLS_CSV.format(year=year)))))


def llama_bracket(pool, pin):
    pts = http_json(LLAMA_CHART.format(pool=pool))["data"]
    stamp = lambda q: dt.datetime.strptime(q["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
    before = [q for q in pts if stamp(q) <= pin]
    after = [q for q in pts if stamp(q) > pin]
    return [(q, int(stamp(q))) for q in (before[-1:] + after[:1])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-08", help="YYYY-MM-DD; the snapshot is 4:00 PM ET that day")
    day = dt.date.fromisoformat(ap.parse_args().date)
    tag = day.isoformat()
    pin = int(close_utc(day).timestamp())
    checks = []

    b0 = block_at(pin)
    b0_ts, b0_next = block_ts(b0), block_ts(b0 + 1)
    checks.append((f"close block {b0} is the last block at or before {utc(pin)[11:16]} UTC (mined {hms(b0_ts)}; "
                   f"next block {hms(b0_next)})", b0_ts <= pin < b0_next))
    for k, ok in chainlog_ok(b0).items():
        checks.append((f"chainlog {k} = {ADDR[k]} at the close block", ok))
    ilk_raw = call("stUSDS ilk", ADDR["STUSDS"], SEL["ilk()"], b0)
    ilk_hex = ilk_raw[2:]
    checks.append((f"stUSDS ilk() decodes to {ILK_NAME}", bytes.fromhex(ilk_hex).rstrip(b"\0").decode() == ILK_NAME))
    for name, sig, key in (("vat", "vat()", "MCD_VAT"), ("jug", "jug()", "MCD_JUG"), ("clip", "clip()", "LOCKSTAKE_CLIP")):
        got = "0x" + call(f"stUSDS {sig}", ADDR["STUSDS"], SEL[sig], b0)[-40:]
        checks.append((f"stUSDS {sig} is the chainlog {key}", got.lower() == ADDR[key]))

    # Daily closes: the day before the 7-day window, the window, and the snapshot (9 rows).
    days = [day - dt.timedelta(days=k) for k in range(WINDOW_DAYS + 1, -1, -1)]
    blocks = [block_at(int(close_utc(d).timestamp())) for d in days[:-1]] + [b0]
    hist = [state(b, ilk_hex) for b in blocks]
    now, start, prev = hist[-1], hist[1], hist[-2]  # start = 7 days before the snapshot
    w0 = blocks[1] + 1                              # first block of the 7-day window

    for d, s in zip(days, hist):
        checks.append((f"{d}: totalAssets() equals totalSupply x chi grown at str to the block (exact)", s["st_totalAssets"] == s["assets"]))
        checks.append((f"{d}: maxWithdraw(Curve pool) equals min(its assets, free) from the contract formula (exact; "
                       f"{'free' if s['free'] < s['st_bal_curve'] * s['chi_now'] // RAY else 'balance'} binds)",
                       s["st_maxWithdraw_curve"] == s["maxWithdraw_formula_curve"]))
        checks.append((f"{d}: maxDeposit equals cap minus assets (exact)", s["st_maxDeposit"] == s["maxDeposit_formula"]))
        checks.append((f"{d}: vat ilk line is at or under the stUSDS max debt ceiling", s["vat_line"] <= s["st_line"]))
    checks.append(("jug base is 0, so the Lockstake borrow rate is the ilk duty alone", now["jug_base"] == 0))
    global_line = word("vat Line (global debt ceiling)", ADDR["MCD_VAT"], "Line()", b0)[0] / 10 ** 45

    # Rate and limit changes in the window, from the stUSDS File events.
    events = file_events(w0, b0)
    for e in events:
        e["ts"] = block_ts(e["block"])
    str_changes = [e for e in events if e["what"] == "str"]
    line_filings = [e for e in events if e["what"] == "line"]
    cap_filings = [e for e in events if e["what"] == "cap"]
    later = file_events(b0 + 1, b0 + 300)  # anything filed within an hour after the close: shown, never used
    checks.append(("no stUSDS File event in the hour after the close (no backfill risk)", not later))
    cuts = st_logs(CUT_TOPIC, w0, b0)
    checks.append(("no stUSDS Cut (loss write-down) event in the window", not cuts))

    # Gross flows in the window and on the last day, from the Deposit and Withdraw events.
    wd, dep = flows(WITHDRAW_TOPIC, w0, b0), flows(DEPOSIT_TOPIC, w0, b0)
    last_day = lambda xs: [a for b, a in xs if b > prev["block"]]
    net_flow = sum(a for _, a in dep) - sum(a for _, a in wd)
    accrual = (now["assets"] - start["assets"]) / WAD - net_flow
    checks.append((f"value change over the window = deposits - withdrawals + accrual, with accrual between 0 and "
                   f"7 days at the window's opening rate ({usd(accrual)})",
                   0 <= accrual <= start["assets"] / WAD * (apy(start["st_str"]) * WINDOW_DAYS / 365)))

    # When the gate shut: bisect the last day for the first block with nothing withdrawable.
    shut = None
    if prev["free"] > 0 and now["free"] == 0:
        lo, hi = prev["block"], b0
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if free_light(mid, ilk_hex) > 0:
                lo = mid
            else:
                hi = mid
        before = state(lo, ilk_hex)  # the last block with cash withdrawable: the debt leg binds maxWithdraw here
        binds = before["free"] < before["st_bal_curve"] * before["chi_now"] // RAY
        checks.append((f"block {lo}: maxWithdraw(Curve pool) equals the formula's withdrawable "
                       f"{before['free'] / WAD:,.6f} USDS to the wei, with the debt leg binding",
                       binds and before["st_maxWithdraw_curve"] == before["free"]))
        cut_block = max((e["block"] for e in str_changes if e["block"] <= hi), default=None)
        shut = {"block": hi, "ts": block_ts(hi), "last_open_block": lo, "free_before": before["free"] / WAD,
                "cut_block": cut_block, "cut_ts": block_ts(cut_block) if cut_block else None,
                "withdrawn_cut_to_shut": sum(a for b, a in wd if cut_block and cut_block <= b <= hi)}

    # Realized 7-day yields from the share price at the start and end of the window.
    days_elapsed = (now["ts"] - start["ts"]) / 86400
    st_real = (now["chi_now"] / start["chi_now"]) ** (365 / days_elapsed) - 1
    su_real = (now["su_chi_now"] / start["su_chi_now"]) ** (365 / days_elapsed) - 1

    # Curve: every Curve pool on Ethereum that holds stUSDS (from Curve's pool list), read at the close block.
    pools = [p for p in http_json(CURVE_API)["data"]["poolData"]
             if any(c["address"].lower() == ADDR["STUSDS"] for c in p.get("coins", []))]
    curve_pools = []
    for p in sorted(pools, key=lambda p: p["address"].lower()):
        bal = [word(f"Curve {p['name']} balances({i})", p["address"], "balances(uint256)", b0, num(i))[0] / WAD
               for i in range(len(p["coins"]))]
        curve_pools.append({"address": p["address"], "name": p["name"], "coins": [c["symbol"] for c in p["coins"]], "balances": bal})
    checks.append(("the USDS/stUSDS pool used for exits is in Curve's pool list",
                   any(p["address"].lower() == CURVE_POOL.lower() for p in curve_pools)))
    coins = ["0x" + call(f"Curve coins({i})", CURVE_POOL, SEL["coins(uint256)"] + num(i), b0)[-40:] for i in range(2)]
    bals = [word(f"Curve balances({i})", CURVE_POOL, "balances(uint256)", b0, num(i))[0] for i in range(2)]
    rates = word("Curve stored_rates", CURVE_POOL, "stored_rates()", b0)
    share_val, exits = curve_exits(b0)
    checks.append(("Curve pool coins are USDS (0) and stUSDS (1)", coins[0] == ADDR["USDS"] and coins[1] == ADDR["STUSDS"]))
    checks.append(("Curve prices stUSDS at the contract's own share value (stored_rates[1] = convertToAssets(1e18))",
                   rates[-1] == share_val))
    _, exits_prev = curve_exits(prev["block"])

    # sUSDS exit: a real holder (Pendle's SY for the PT-sUSDS market) can withdraw its whole balance.
    sy = "0x" + call("Pendle PT-sUSDS market readTokens", PENDLE_SUSDS_MARKET, SEL["readTokens()"], b0)[26:66]
    sy_bal = word("sUSDS balanceOf(Pendle SY)", ADDR["SUSDS"], "balanceOf(address)", b0, arg(sy))[0]
    sy_assets = word("sUSDS convertToAssets(SY balance)", ADDR["SUSDS"], "convertToAssets(uint256)", b0, num(sy_bal))[0]
    sy_maxw = word("sUSDS maxWithdraw(Pendle SY)", ADDR["SUSDS"], "maxWithdraw(address)", b0, arg(sy))[0]
    checks.append((f"sUSDS maxWithdraw(Pendle SY) equals its full balance ({usd(sy_assets / WAD)}): no utilization gate",
                   sy_bal > 0 and sy_maxw == sy_assets))
    psm_usdc = word("USDC balanceOf(LitePSM pocket)", USDC, "balanceOf(address)", b0, arg(ADDR["MCD_LITE_PSM_USDC_A_POCKET"]))[0] / 1e6
    psm_tout_bp = word("LitePSM tout (fee to take USDC out)", ADDR["MCD_LITE_PSM_USDC_A"], "tout()", b0)[0] / WAD * 1e4

    # 3-month bill: the latest Treasury rate published before the close (the prior trading day's).
    rows = treasury_rows(day.year)
    older = [r for r in rows if dt.datetime.strptime(r["Date"], "%m/%d/%Y").date() < day] or treasury_rows(day.year - 1)
    prior = older[0]
    same = next((r for r in rows if r["Date"] == day.strftime("%m/%d/%Y")), None)
    cey = float(prior["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill = bill_apy(cey)
    bill_note = (f"same-day {same['Date']} rate (quoted ~3:30 PM ET, published after the close): "
                 f"{float(same['13 WEEKS COUPON EQUIVALENT']):.2f}%" if same else "same-day rate not yet published")

    # Rates at the close, annual effective.
    r_st, r_su, r_duty = apy(now["st_str"]), apy(now["su_ssr"]), apy(now["duty"])
    pickup_bp = (r_st - r_su) * 1e4
    per_day_bp = pickup_bp / 365
    for e in exits + exits_prev:
        e["days_of_pickup"] = max(e["discount_bp"], 0) / per_day_bp
    month_bp = 30 * per_day_bp  # a discount the pickup earns back in 30 days

    # Independent cross-check: DefiLlama's daily prints vs the contract rate in force at each print's own time.
    llama = {}
    for name, pool in LLAMA_POOLS.items():
        llama[name] = []
        for q, ts in llama_bracket(pool, pin):
            b = block_at(ts)
            raw = word(f"{name} rate at DefiLlama print {q['timestamp'][:16]}", ADDR["STUSDS" if name == "stUSDS" else "SUSDS"],
                       "str()" if name == "stUSDS" else "ssr()", b)[0]
            ours = apy(raw) * 100
            llama[name].append((q["timestamp"][:16], q.get("apyBase"), ours, b))
            checks.append((f"DefiLlama {name} {q['timestamp'][:16]}: {q.get('apyBase')}% vs contract APY {ours:.3f}% "
                           f"at block {b} (within 1 bp)", q.get("apyBase") is not None and abs(q["apyBase"] - ours) <= 0.01))

    # What frees cash: USDS needed, and how fast the shortfall grows at the close's rates.
    daily_gap_growth = now["debt"] / WAD * (math.log(1 + r_duty) / 365) - now["assets"] / WAD * (math.log(1 + r_st) / 365)
    util = now["debt"] / now["assets"]


    # ---- Output ----
    print(f"Close {utc(pin)} (4:00 PM ET, {tag}) | block {b0} at {utc(b0_ts)} ({hms(b0_ts)})")
    print(f"3-month bill: Treasury 13-week coupon-equivalent {cey * 100:.2f}% for {prior['Date']} (latest published before "
          f"the close) = {bill * 100:.3f}% annual effective; {bill_note}")
    print()
    print("| Leg | Rate at close (annual effective) | Simple APR | 7-day realized | Spread to bill | Withdrawable now |")
    print("|---|---|---|---|---|---|")
    print(f"| stUSDS | {r_st * 100:.3f}% | {apr(now['st_str']) * 100:.3f}% | {st_real * 100:.2f}% | {(r_st - bill) * 1e4:+.1f} bp | {usd(now['free'] / WAD)} |")
    print(f"| sUSDS | {r_su * 100:.3f}% | {apr(now['su_ssr']) * 100:.3f}% | {su_real * 100:.2f}% | {(r_su - bill) * 1e4:+.1f} bp | full balance (no gate) |")
    print(f"| 3-month bill | {bill * 100:.3f}% | | | 0 bp | sold for next-day settlement (assumption) |")
    print(f"stUSDS pickup over sUSDS: {pickup_bp:+.1f} bp a year = {per_day_bp:.2f} bp a day; it earns back a "
          f"{month_bp:.0f} bp exit discount in 30 days. Lockstake borrow rate (duty): {r_duty * 100:.3f}%.")
    print()
    print("| Withdrawal gate at the close | Reading | Effect |")
    print("|---|---|---|")
    print(f"| stUSDS total value (totalSupply x chi) | {usd(now['assets'] / WAD)} | what holders own |")
    print(f"| Lockstake {ILK_NAME} debt (Art x rate) | {usd(now['debt'] / WAD)} | lent out; not withdrawable |")
    print(f"| USDS in Lockstake auctions (clipper Due) | {usd(now['due'] / 10 ** 45)} | not withdrawable until the auction is paid |")
    print(f"| Withdrawable USDS (contract maxWithdraw formula) | {usd(now['free'] / WAD)} | utilization {util * 100:.3f}%; "
          f"debt exceeds value by {usd(now['gap'] / WAD)} |")
    print(f"| stUSDS max debt ceiling (line) | {usd(now['st_line'] / 10 ** 45)} | no new Lockstake borrowing |")
    print(f"| vat {ILK_NAME} debt ceiling | {usd(now['vat_line'] / 10 ** 45)} | no new Lockstake borrowing |")
    print(f"| Supply cap / room for new deposits | {usd(now['st_cap'] / WAD)} / {usd(now['maxDeposit_formula'] / WAD)} | "
          f"new deposits become withdrawable cash one for one while the ceiling is 0 |")
    print(f"| Debt minus value, change per day at close rates | {usd(daily_gap_growth)} | debt accrues at {r_duty * 100:.2f}%, "
          f"value at {r_st * 100:.2f}% |")
    print(f"| Curve USDS/stUSDS pool | {usd(bals[0] / WAD)} USDS and {usd(bals[1] * share_val / WAD / WAD)} stUSDS | "
          f"the deepest stUSDS pool in Curve's list |")
    print(f"| sUSDS exit | full balance | Pendle SY holder can withdraw {usd(sy_assets / WAD)}; LitePSM pocket holds "
          f"{usd(psm_usdc)} USDC; LitePSM fee to take USDC out: {psm_tout_bp:.2f} bp |")
    print(f"Global vat debt ceiling (Line): {usd(global_line)}.")
    print()
    print("Curve pools holding stUSDS (Curve's Ethereum pool list, balances read at the close block):")
    for p in curve_pools:
        print(f"- {p['name']} {p['address']}: " + ", ".join(f"{b:,.0f} {c}" for c, b in zip(p["coins"], p["balances"])))
    print()
    print(f"| Sell stUSDS on Curve | USDS received at the close | Discount | Days of pickup to earn it back | "
          f"USDS received at the {days[-2]} close | Discount then |")
    print("|---|---|---|---|---|---|")
    for e, q in zip(exits, exits_prev):
        print(f"| {usd(e['size'])} | {usd(e['usds_out'])} | {e['discount_bp']:.0f} bp | {e['days_of_pickup']:,.0f} | "
              f"{usd(q['usds_out'])} | {q['discount_bp']:.0f} bp |")
    print()
    print("| Close (21:00 UTC) | Block | stUSDS value | Lockstake debt | Withdrawable | Utilization | stUSDS rate | Borrow rate | Debt ceiling | sUSDS rate |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    csv_rows = []
    for d, s in zip(days, hist):
        row = {"close": d.isoformat(), "block": s["block"], "stusds_value_usd": round(s["assets"] / WAD, 2),
               "lockstake_debt_usd": round(s["debt"] / WAD, 2), "withdrawable_usd": round(s["free"] / WAD, 2),
               "utilization_pct": round(s["debt"] / s["assets"] * 100, 3), "stusds_apy_pct": round(apy(s["st_str"]) * 100, 3),
               "borrow_apy_pct": round(apy(s["duty"]) * 100, 3), "vat_line_usd": round(s["vat_line"] / 10 ** 45, 2),
               "stusds_line_usd": round(s["st_line"] / 10 ** 45, 2), "cap_usd": round(s["st_cap"] / WAD, 2),
               "susds_apy_pct": round(apy(s["su_ssr"]) * 100, 3)}
        csv_rows.append(row)
        print(f"| {d} | {s['block']} | {usd(s['assets'] / WAD)} | {usd(s['debt'] / WAD)} | {usd(s['free'] / WAD)} | "
              f"{row['utilization_pct']:.2f}% | {row['stusds_apy_pct']:.2f}% | {row['borrow_apy_pct']:.2f}% | "
              f"{usd(s['vat_line'] / 10 ** 45)} | {row['susds_apy_pct']:.2f}% |")
    n = lambda k, word_: f"{k} {word_}{'' if k == 1 else 's'}"
    print(f"7-day window {days[1]} to {days[-1]} closes: {n(len(wd), 'withdrawal')} of {usd(sum(a for _, a in wd))} and "
          f"{n(len(dep), 'deposit')} of {usd(sum(a for _, a in dep))}; on the last day {n(len(last_day(wd)), 'withdrawal')} of "
          f"{usd(sum(last_day(wd)))} and {n(len(last_day(dep)), 'deposit')} of {usd(sum(last_day(dep)))}. Value changed by "
          f"{usd((now['assets'] - start['assets']) / WAD)}, of which interest accrual {usd(accrual)}. "
          f"Loss write-downs (Cut events): {len(cuts)}.")
    if shut:
        print(f"Gate shut: withdrawable cash first reached $0 at block {shut['block']} ({utc(shut['ts'])}); "
              f"block {shut['last_open_block']} still had {shut['free_before']:,.2f} USDS. "
              f"From the {utc(shut['cut_ts'])[11:]} rate change (block {shut['cut_block']}) to the shut, holders withdrew "
              f"{usd(shut['withdrawn_cut_to_shut'])} in {(shut['ts'] - shut['cut_ts']) / 60:.0f} minutes.")
    if now["free"] == 0:
        print(f"To free X USDS at the close: X + {usd(now['gap'] / WAD)} of Lockstake repayments or new deposits, plus "
              f"{usd(daily_gap_growth)} for each day at the close's rates.")
    else:
        print(f"The gate was open at the close: {usd(now['free'] / WAD)} withdrawable, first come first served.")
    print()
    print(f"File events on {ADDR['STUSDS']} in the window: {len(str_changes)} rate (str) changes, {len(line_filings)} "
          f"line filings (largest {usd(max([e['data'] for e in line_filings], default=0) / 10 ** 45)}), "
          f"{len(cap_filings)} cap filings.")
    for e in str_changes:
        print(f"- {utc(e['ts'])} block {e['block']}: {apy(e['data']) * 100:.2f}%")
    if later:
        print(f"After the close (not used): {len(later)} File event(s) from block {later[0]['block']}")
    print()
    print("DefiLlama cross-check (daily prints vs the contract rate at each print's time):")
    for name, pts in llama.items():
        for t, theirs, ours, b in pts:
            print(f"- {name} {t}: DefiLlama {theirs}% | contract {ours:.3f}% at block {b}")
    print()
    print("Checks")
    for text, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'}: {text}")
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} checks pass")

    with open(f"sky_gate_daily_{tag}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
        w.writeheader()
        w.writerows(csv_rows)
    inputs = {
        "close_utc": utc(pin), "close_block": b0, "close_block_time_utc": utc(b0_ts),
        "close_block_reads": [r for r in LOG if r["block"] == b0],
        "daily_blocks": dict(zip([d.isoformat() for d in days], blocks)),
        "addresses": ADDR, "chainlog": CHAINLOG, "curve_pool": CURVE_POOL, "pendle_sy": sy, "ilk": ILK_NAME,
        "bill": {"date": prior["Date"], "cey_pct": cey * 100, "apy_pct": bill * 100, "note": bill_note},
        "terms": {"source": TERMS_SOURCE, "retrieved": RETRIEVED, "quotes": TERMS},
        "gate_shut": shut, "curve_pools": curve_pools, "exits": exits, "exits_prev_close": exits_prev,
        "str_changes": [{**e, "apy_pct": apy(e["data"]) * 100} for e in str_changes],
        "file_events": events, "file_events_after_close": later, "llama": llama,
        "checks": [{"check": t, "pass": ok} for t, ok in checks],
        "urls_fetched": FETCHED, "log_queries": LOGS,
        "other_reads": [r for r in LOG if r["block"] != b0],
    }
    with open(f"sky_gate_inputs_{tag}.json", "w", newline="\n") as f:
        json.dump(inputs, f, indent=1)


if __name__ == "__main__":
    main()
