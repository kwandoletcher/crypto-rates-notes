"""Tokenized T-bill funds vs Aave v3 / Compound v3 dollar lending, against the 3-month bill,
pinned to the 4:00 PM ET close, with the treasury decision computed from two constraints.

Run:    python build_tbill_lending_spreads.py                    (December 8, 2026, the published snapshot)
        python build_tbill_lending_spreads.py --date 2027-01-15  (another regular US trading day; early closes not handled)
Needs:  Python 3.9+ and internet access; standard library only. No API keys.
Writes: tbill_lending_inputs_<date>.json (every on-chain read with block, contract, calldata and raw hex;
        every fetched URL; the issuer terms used)
        tbill_lending_spreads_<date>.csv (yields, spreads and the split of each spread)
and prints the Markdown tables, the decision and the checks used in the memo.

Every market input is public. Fund and lending values are read from Ethereum contracts at the
last block at or before the close, through free public nodes (no account needed). The bill is
Treasury's daily 13-week coupon-equivalent rate; SOFR comes from the NY Fed. DefiLlama is used
only as an independent cross-check.
"""
import argparse
import csv
import datetime as dt
import io
import json
import time
import urllib.request

# Free public Ethereum nodes that serve historical state (tried in order, with retries).
RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
TSY_BILLS_CSV = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
    "&field_tdr_date_value={year}&page&_format=csv"
)
SOFR_URL = "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate={start}&endDate={end}"
USYC_REPORTS = "https://usyc.hashnote.com/api/price-reports"
LLAMA_CHART = "https://yields.llama.fi/chart/{pool}"
HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)", "Content-Type": "application/json"}
YEAR_S = 365 * 86400
WINDOW_DAYS = 7
POSITION_USD = 5_000_000  # assumption: the treasury's idle USDC

# Lending markets (Ethereum mainnet).
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
TOKENS = {"USDC": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "USDT": "0xdac17f958d2ee523a2206206994597c13d831ec7"}
ATOKENS = {"USDC": "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c", "USDT": "0x23878914efe38d27c4d67ab83ed1b93a74d4086a"}
COMET = {"USDC": "0xc3d688B66703497DAA19211EEdff47f25384cdc3", "USDT": "0x3Afdc9BCA9213A35503b077a6072F3D0d5AB0840"}
# DefiLlama pool ids, cross-check only. DefiLlama reports Aave as APY and Compound as APR.
LLAMA_POOLS = {"Aave v3 USDC": ("aa70268e-4b52-42bf-a116-608b370f9501", "apy"),
               "Aave v3 USDT": ("f981a304-bb6c-45b8-b0c5-fd2f515ad23a", "apy"),
               "Compound v3 USDC": ("7da72d09-56ca-4ec5-a45f-59114353e487", "apr"),
               "Compound v3 USDT": ("f4d5b566-e815-4ca2-bb07-7bcd8bc797f1", "apr")}
LLAMA_UMBRELLA = {"Aave Umbrella staked USDC": "6f00d46b-8735-49ae-9ced-2a0fccc56ad0",
                  "Aave Umbrella staked USDT": "a90d554a-b548-4f50-b03e-9dcb724b7777"}

# Fund price sources on Ethereum (addresses from DefiLlama's yield adapters and issuer docs; checked by decoding).
REDSTONE_BUIDL = {  # RedStone push feeds: daily dividend accrual rate per share class, 8 decimals
    "BUIDL": ("0x7712c34205737192402172409a8f7ccef8aa2aec", "0x9c303927dC4939692CC60641D6ceABa9185d687a"),
    "BUIDL-I": ("0x6a9DA2D710BB9B700acde7Cb81F10F1fF8C89041", "0xd6156F8177aA1a6E0c5278CE437A9BDB32F203ef"),
}
USYC_ORACLE = "0x74f2199AEb743f68f05943e5715A33EaF2b61f53"     # price per USYC, 18 decimals
USTB_ORACLE = "0x289B5036cd942e619E1Ee48670F98d214E745AAC"     # price per USTB, 6 decimals (daily NAV feed)
OUSG_ORACLE = "0x9Cad45a8BF0Ed41Ff33074449B357C7a1fAb4094"     # getAssetPrice(OUSG), 18 decimals
OUSG_TOKEN = "0x1b19c19393e2d034d8ff31ff34c81252fcbbee92"
USYC_TELLER = "0xeE35F963BFC71b51eC95147f26c030D674ea30e6"      # Circle USYC docs: Ethereum Teller (USDC)
USTB_REDEMPTION = "0x4c21b7577c8fe8b0b0669165ee7c8f67fa1454cf"  # Superstate docs: USTB RedemptionIdle proxy

SEL = {  # function selectors
    "getReserveData(address)": "0x35ea6a75", "getUtilization()": "0x7eb71131",
    "getSupplyRate(uint256)": "0xd955759d", "baseToken()": "0xc55dae63",
    "latestRoundData()": "0xfeaf968c", "getAssetPrice(address)": "0xb3596f07",
    "balanceOf(address)": "0x70a08231", "totalSupply()": "0x18160ddd",
}

# Access tiers for the decision. The memo's constraint 2 is US_QP.
NONE, NON_US, US_QP = "no allowlisting", "non-US institution", "US accredited investor + qualified purchaser"
TIERS = (NONE, NON_US, US_QP)

# Issuer terms (documents, retrieved 2026-12-09; quotes checked on the pages). Every fund price is already
# net of these fees, so they are shown and used only to estimate the yield before fees: nothing is
# subtracted twice. "c1" = the issuer states a 24/7 USDC exit sized at or above POSITION_USD.
RETRIEVED = "2026-12-09"
FUND_TERMS = {
    "BUIDL": {"fee_bp": 50, "fee_est": False, "fee_note": "50 bp management fee on Ethereum",
              "eligible": (US_QP,), "who": "qualified purchasers; $5M minimum",
              "exit": "fund redeems in USD on business days (same day if asked 8:00 AM to 3:00 PM ET); instant only via third parties",
              "c1": False, "quote": "Availability of 3rd party liquidity is not guaranteed.",
              "source": "https://securitize.io/blackrock/buidl"},
    "BUIDL-I": {"fee_bp": None, "fee_est": True, "fee_note": "not published; estimated from the measured accrual gap to BUIDL",
                "eligible": (), "who": "not published", "exit": "not published (assumed as BUIDL)",
                "c1": False, "quote": "", "source": "https://securitize.io/blackrock/buidl"},
    "USYC": {"fee_pct_of_yield": 10, "fee_est": True, "fee_note": "10% of yield; 4 bp to subscribe, 3 bp to redeem",
             "eligible": (NON_US,), "who": "institutions outside the US; $100K minimum",
             "exit": "Teller redeems to USDC 24/7 at the latest price; size shown live on the issuer's page, none stated",
             "c1": False, "quote": "Redemption is available via USYC Teller with USDC 24/7/365",
             "source": "https://usyc.docs.hashnote.com/llms-full.txt"},
    "OUSG": {"fee_bp": 0, "fee_est": False, "waived_bp": 15, "waived_until": "2027-01-01",
             "fee_note": "0.15% management fee waived until Jan 1, 2027; expenses capped at 0.15%; underlying fund fees inside NAV",
             "eligible": (US_QP,), "who": "accredited investors who are also qualified purchasers; $5K minimum for instant",
             "exit": "instant USDC 24/7, 0% fee; $25M per investor and $50M for all investors per 24 h; also limited by Circle USDC",
             "c1": True, "quote": "Instantly mint and redeem OUSG, 24/7/365, even on weekends and bank holidays. "
                                  "| Instant Redemption, 0% Fee | There is also an Individual Limit of $25M within 24 hours.",
             "source": "https://ondo.finance/ousg and https://docs.ondo.finance/qualified-access-products/ousg/instant-limits",
             "fee_source": "https://docs.ondo.finance/qualified-access-products/ousg/fees-and-taxes"},
    "USTB": {"fee_bp": 15, "fee_est": False, "fee_note": "0.15% management fee (0.10% rebated above $25M); no performance fee",
             "eligible": (US_QP,), "who": "accredited investors and qualified purchasers, allowlisted; $100K minimum",
             "exit": "USDC immediately, including non-business days, subject to available liquidity; no size stated",
             "c1": False, "quote": "including non-business days, subject to available liquidity",
             "source": "https://docs.superstate.com/investors/tokenized-funds/available-funds/invesco-ustb.md",
             "fee_source": "https://superstate.com/assets/ustb"},
}

LOG = []      # every on-chain read
FETCHED = []  # every URL fetched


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


def block_ts(b):
    return int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)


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
    LOG.append({"label": label, "block": block, "contract": to, "calldata": data, "raw": raw})
    return raw


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def arg(addr):
    return addr.lower().replace("0x", "").rjust(64, "0")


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


def lending(block):
    out = {}
    for sym, token in TOKENS.items():
        w = words(call(f"Aave v3 {sym} getReserveData", AAVE_POOL, SEL["getReserveData(address)"] + arg(token), block))
        apr = w[2] / 1e27  # currentLiquidityRate, ray, per year
        out[f"Aave v3 {sym}"] = {"apr": apr, "apy": (1 + apr / YEAR_S) ** YEAR_S - 1, "decode_ok": hex(w[8]) == ATOKENS[sym]}
        comet = COMET[sym]
        base = words(call(f"Compound v3 {sym} baseToken", comet, SEL["baseToken()"], block))[0]
        util = int(call(f"Compound v3 {sym} getUtilization", comet, SEL["getUtilization()"], block), 16)
        per_s = int(call(f"Compound v3 {sym} getSupplyRate", comet,
                         SEL["getSupplyRate(uint256)"] + hex(util)[2:].rjust(64, "0"), block), 16) / 1e18
        out[f"Compound v3 {sym}"] = {"apr": per_s * YEAR_S, "apy": (1 + per_s) ** YEAR_S - 1, "decode_ok": hex(base) == TOKENS[sym]}
    return out


def balance(label, token, holder, block):
    return int(call(label, token, SEL["balanceOf(address)"] + arg(holder), block), 16) / 1e6


def exit_cash(block):
    """Stablecoins each exit route held at the close: what a holder could take out right then."""
    out = {}
    for sym, token in TOKENS.items():
        for name, holder in ((f"Aave v3 {sym}", ATOKENS[sym]), (f"Compound v3 {sym}", COMET[sym])):
            cash = balance(f"{name} cash", token, holder, block)
            supplied = int(call(f"{name} totalSupply", holder, SEL["totalSupply()"], block), 16) / 1e6
            out[name] = {"cash_usd": cash, "supplied_usd": supplied}
    out["USYC Teller"] = {"cash_usd": balance("USYC Teller USDC", TOKENS["USDC"], USYC_TELLER, block)}
    out["USTB redemption contract"] = {"cash_usd": balance("USTB redemption USDC", TOKENS["USDC"], USTB_REDEMPTION, block)}
    return out


def round_data(label, oracle, block, decimals):
    w = words(call(label, oracle, SEL["latestRoundData()"], block))
    return w[1] / 10 ** decimals, w[3]  # answer, updatedAt


def ousg_price(block):
    return int(call("OUSG getAssetPrice", OUSG_ORACLE, SEL["getAssetPrice(address)"] + arg(OUSG_TOKEN), block), 16) / 1e18


def ousg_set_time(block):
    """OUSG's oracle emits no event, so find the block where the price in force at `block` was set."""
    p = ousg_price(block)
    lo = block - 7200
    while ousg_price(lo) == p:
        lo -= 7200
    hi = block
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ousg_price(mid) == p:
            hi = mid
        else:
            lo = mid
    return p, block_ts(hi)


def treasury_rows(year):
    return list(csv.DictReader(io.StringIO(http_text(TSY_BILLS_CSV.format(year=year)))))


def llama_bracket(pool, pin):
    """DefiLlama's daily points just before and just after the close."""
    pts = http_json(LLAMA_CHART.format(pool=pool))["data"]
    stamp = lambda q: dt.datetime.strptime(q["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
    before = [q for q in pts if stamp(q) <= pin]
    after = [q for q in pts if stamp(q) > pin]
    return (before[-1] if before else None), (after[0] if after else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-08", help="regular US trading day, YYYY-MM-DD")
    day = dt.date.fromisoformat(ap.parse_args().date)
    tag = day.isoformat()
    pin = int(close_utc(day).timestamp())
    close_hm = utc(pin)[11:16]
    checks = []

    b0 = block_at(pin)
    b0_ts, b0_next = block_ts(b0), block_ts(b0 + 1)
    checks.append((f"close block {b0} is the last block at or before {close_hm} UTC (mined {hms(b0_ts)}; next block {hms(b0_next)})", b0_ts <= pin < b0_next))
    b7 = block_at(pin - WINDOW_DAYS * 86400)
    daily_blocks = [block_at(pin - k * 86400) for k in range(WINDOW_DAYS)]  # the 7 daily closes ending today

    # Lending: spot supply rate at the close block, and its average over the 7 daily closes.
    lend_now = lending(b0)
    lend_days = [lending(b) for b in daily_blocks]
    for name, v in lend_now.items():
        v["apy_7d_avg"] = sum(d[name]["apy"] for d in lend_days) / WINDOW_DAYS
        checks.append((f"{name} read decodes to the right market (aToken or base token matches)", v["decode_ok"]))

    # Funds: 7-day yield from the latest value published before the close vs the one a week earlier.
    funds = {}
    for cls, (token, feed) in REDSTONE_BUIDL.items():
        rates, stamps = [], []
        for b in daily_blocks:
            r, upd = round_data(f"{cls} RedStone accrual", feed, b, 8)
            rates.append(r)
            stamps.append(upd)
        growth = 1.0
        for r in rates:
            growth *= 1 + r
        funds[cls] = {"apy": growth ** (365 / WINDOW_DAYS) - 1, "latest_value": rates[0], "unit": "daily accrual rate",
                      "published": stamps[0], "accruals": list(zip(daily_blocks, rates, stamps)),
                      "source": f"RedStone feed {feed} (latestRoundData), read at the 7 daily closes"}
        checks.append((f"{cls}: each of the 7 accruals was pushed before its own close",
                       all(s < block_ts(b) for b, _, s in funds[cls]["accruals"])))
        checks.append((f"{cls} accrual pushed before the close, within 4 days ({(pin - stamps[0]) / 3600:.1f} h old)",
                       stamps[0] < pin and pin - stamps[0] < 96 * 3600))
    for name, oracle, dec in (("USYC", USYC_ORACLE, 18), ("USTB", USTB_ORACLE, 6)):
        p1, t1 = round_data(f"{name} oracle", oracle, b0, dec)
        p0, t0 = round_data(f"{name} oracle", oracle, b7, dec)
        funds[name] = {"apy": (p1 / p0) ** (365 / WINDOW_DAYS) - 1, "latest_value": p1, "unit": "price per token (USD)",
                       "published": t1, "start_value": p0, "start_published": t0, "source": f"oracle {oracle} (latestRoundData)"}
    p1, t1 = ousg_set_time(b0)
    p0, t0 = ousg_set_time(b7)
    funds["OUSG"] = {"apy": (p1 / p0) ** (365 / WINDOW_DAYS) - 1, "latest_value": p1, "unit": "price per token (USD)",
                     "published": t1, "start_value": p0, "start_published": t0,
                     "source": f"oracle {OUSG_ORACLE} (getAssetPrice), set time found by bisection"}
    for name in ("USYC", "USTB", "OUSG"):
        f = funds[name]
        gap_h = abs((f["published"] - f["start_published"]) - WINDOW_DAYS * 86400) / 3600
        checks.append((f"{name} price published before the close, within 4 days ({(pin - f['published']) / 3600:.1f} h old)",
                       f["published"] < pin and pin - f["published"] < 96 * 3600))
        checks.append((f"{name} two prices are 7 days apart within 6 h ({gap_h:.1f} h off)", gap_h <= 6))

    # BUIDL-I's fee is not published. Estimate it as BUIDL's 50 bp minus the measured accrual gap,
    # assuming both classes hold the same portfolio (so the whole gap is fees).
    gaps = [ri - r for (_, r, _), (_, ri, _) in zip(funds["BUIDL"]["accruals"], funds["BUIDL-I"]["accruals"])]
    accrual_gap_bp = sum(gaps) / len(gaps) * 365 * 1e4
    terms = {k: dict(v) for k, v in FUND_TERMS.items()}
    terms["BUIDL-I"]["fee_bp"] = FUND_TERMS["BUIDL"]["fee_bp"] - accrual_gap_bp
    for t in terms.values():  # a waiver that has ended is already in the price
        if "waived_until" in t and tag >= t["waived_until"]:
            t["fee_bp"], t["waived_bp"] = t["waived_bp"], 0

    # USYC: the issuer's price report for the round in force also has a fee field.
    usyc_round = next((r for r in http_json(USYC_REPORTS)["data"] if int(r["timestamp"]) == funds["USYC"]["published"]), None)
    usyc_fee_ratio = float(usyc_round["fee"]) / float(usyc_round["interest"]) if usyc_round else None

    # 3-month bill: Treasury's 13-week coupon-equivalent rate for the date (quotes near 3:30 PM ET).
    rows = treasury_rows(day.year)
    today = next((r for r in rows if r["Date"] == day.strftime("%m/%d/%Y")), None)
    if today is None:
        raise SystemExit(f"No Treasury bill rates for {tag}: not a US trading day, or not published yet.")
    older = [r for r in rows if dt.datetime.strptime(r["Date"], "%m/%d/%Y").date() < day] or treasury_rows(day.year - 1)
    prior = older[0]
    cey = float(today["13 WEEKS COUPON EQUIVALENT"]) / 100
    cey_prior = float(prior["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill = bill_apy(cey)
    bill_note = (f"Treasury quotes this rate near 3:30 PM ET and publishes it after the close; the {prior['Date']} rate, "
                 f"published before the close, was {cey_prior * 100:.2f}% ({(cey - cey_prior) * 1e4:+.0f} bp).")

    # SOFR: the latest rate published before the close (the prior business day's rate, ~8:00 AM ET).
    sofr_url = SOFR_URL.format(start=(day - dt.timedelta(days=10)).isoformat(), end=tag)
    srows = [r for r in http_json(sofr_url)["refRates"] if r["effectiveDate"] < tag]
    sofr = max(srows, key=lambda r: r["effectiveDate"])
    sofr_apy = (1 + sofr["percentRate"] / 100 / 360) ** 365 - 1
    term_bp = (bill - sofr_apy) * 1e4  # 3-month bill over overnight SOFR, both annual effective
    sofr_age = (day - dt.date.fromisoformat(sofr["effectiveDate"])).days
    checks.append((f"SOFR is the rate for {sofr['effectiveDate']}, at most 4 days before the close", 1 <= sofr_age <= 4))

    cash = exit_cash(b0)
    for name in lend_now:
        lend_now[name].update(cash[name])

    # Independent cross-check: our lending rates sit within DefiLlama's daily points around the close (+/- 10 bp).
    llama = {}
    for name, (pool, basis) in LLAMA_POOLS.items():
        before, after = llama_bracket(pool, pin)
        ours = lend_now[name][basis] * 100
        pts = [q["apyBase"] for q in (before, after) if q and q.get("apyBase") is not None]
        rewards = [q.get("apyReward") or 0 for q in (before, after) if q]
        llama[name] = {"basis": basis, "ours_pct": ours, "points": [(q["timestamp"][:16], q.get("apyBase"), q.get("apyReward"))
                                                                    for q in (before, after) if q]}
        checks.append((f"{name}: our {basis.upper()} {ours:.3f}% lies within DefiLlama's daily points around the close "
                       f"({', '.join(f'{p:.3f}%' for p in pts)}) +/- 10 bp", bool(pts) and min(pts) - 0.10 <= ours <= max(pts) + 0.10))
        checks.append((f"{name}: DefiLlama shows no reward-token yield around the close", max(rewards, default=0) == 0))
    umbrella = {name: [(q["timestamp"][:16], q.get("apyBase"), q.get("apyReward")) for q in llama_bracket(pool, pin) if q]
                for name, pool in LLAMA_UMBRELLA.items()}

    # Yields, fees, and the split of each spread: spread = -(bill minus SOFR) - fee + residual.
    rows_out = []
    for name in ("BUIDL", "BUIDL-I", "USYC", "OUSG", "USTB"):
        f, t = funds[name], terms[name]
        net = f["apy"]
        if "fee_pct_of_yield" in t:
            gross = net / (1 - t["fee_pct_of_yield"] / 100)
            fee_bp = (gross - net) * 1e4
        else:
            fee_bp = t["fee_bp"]
            gross = net + fee_bp / 1e4
        spread = (net - bill) * 1e4
        rows_out.append({"leg": name, "kind": "fund", "net_apy_pct": round(net * 100, 3), "apy_7d_pct": round(net * 100, 3),
                         "spread_to_bill_bp": round(spread, 1), "fee_bp": round(fee_bp, 1), "fee_is_estimate": t["fee_est"],
                         "gross_apy_pct_est": round(gross * 100, 3),
                         "net_after_waiver_pct": round((net - t.get("waived_bp", 0) / 1e4) * 100, 3),
                         "residual_bp": round(spread + term_bp + fee_bp, 1),
                         "observed_utc": utc(f["published"]), "age_h": round((pin - f["published"]) / 3600, 1)})
    for name, v in lend_now.items():
        spread = (v["apy"] - bill) * 1e4
        rows_out.append({"leg": name, "kind": "lending", "net_apy_pct": round(v["apy"] * 100, 3),
                         "apy_7d_pct": round(v["apy_7d_avg"] * 100, 3), "spread_to_bill_bp": round(spread, 1),
                         "fee_bp": 0.0, "fee_is_estimate": False, "gross_apy_pct_est": round(v["apy"] * 100, 3),
                         "net_after_waiver_pct": round(v["apy"] * 100, 3), "residual_bp": round(spread + term_bp, 1),
                         "observed_utc": utc(b0_ts), "age_h": round((pin - b0_ts) / 3600, 3)})

    # Judgment, made explicit: split each residual across the card's three factors.
    #  - Smart-contract risk: 0 bp for every leg. Lending carries the most and pays the least, so no leg is paid for it.
    #  - Redemption liquidity: 0 bp. Funds with no 24/7 exit (BUIDL classes) earn no more, after fees, than those with one.
    #  - Investor access: funds 0 (gated like bills). Every lending leg gets the residual of the best lending leg,
    #    the part all permissionless dollars share. The rest is "other": market- or fund-specific.
    best_lend = max((r for r in rows_out if r["kind"] == "lending"), key=lambda r: r["net_apy_pct"])
    for r in rows_out:
        r["contract_bp"], r["liquidity_bp"] = 0.0, 0.0
        r["access_bp"] = best_lend["residual_bp"] if r["kind"] == "lending" else 0.0
        r["other_bp"] = round(r["residual_bp"] - r["access_bp"], 1)
    for r in rows_out:
        recomputed = (r["net_apy_pct"] - round(bill * 100, 3)) * 100
        checks.append((f"{r['leg']} spread recomputes from the rounded table values (within 0.2 bp)",
                       abs(recomputed - r["spread_to_bill_bp"]) <= 0.2))

    # Decision: for each access tier, the highest 7-day yield among legs that pass constraint 1
    # (a 24/7 USDC exit at least POSITION_USD in size: lending cash on-chain, or the issuer's stated limit).
    by_leg = {r["leg"]: r for r in rows_out}
    passes = {r["leg"]: (lend_now[r["leg"]]["cash_usd"] >= POSITION_USD if r["kind"] == "lending" else terms[r["leg"]]["c1"])
              for r in rows_out}
    decision = {}
    lend_best_7d = max((r for r in rows_out if r["kind"] == "lending" and passes[r["leg"]]), key=lambda r: r["apy_7d_pct"])
    for tier in TIERS:
        cands = [r for r in rows_out if passes[r["leg"]] and (r["kind"] == "lending" or tier in terms[r["leg"]]["eligible"])]
        best = max(cands, key=lambda r: r["apy_7d_pct"])
        after = best["net_after_waiver_pct"] if best["kind"] == "fund" else best["apy_7d_pct"]  # 7-day basis
        decision[tier] = {"leg": best["leg"], "apy_7d_pct": best["apy_7d_pct"], "spot_pct": best["net_apy_pct"],
                          "after_waiver_pct": after,
                          "over_best_lending_7d_bp": round((best["apy_7d_pct"] - lend_best_7d["apy_7d_pct"]) * 100, 1),
                          "over_best_lending_spot_bp": round((best["net_apy_pct"] - best_lend["net_apy_pct"]) * 100, 1),
                          "after_waiver_over_lending_7d_bp": round((after - lend_best_7d["apy_7d_pct"]) * 100, 1)}
    aave = lend_now[lend_best_7d["leg"]]
    util_now = 1 - aave["cash_usd"] / aave["supplied_usd"]
    util_after = 1 - (aave["cash_usd"] + POSITION_USD) / (aave["supplied_usd"] + POSITION_USD)

    inputs = {"date": tag, "close_utc": utc(pin), "close_block": b0, "close_block_time": utc(b0_ts),
              "block_7d_earlier": b7, "daily_close_blocks": daily_blocks, "rpc_nodes": RPC_URLS, "position_usd": POSITION_USD,
              "bill": {"date": today["Date"], "cey_13w_pct": cey * 100, "apy_pct": bill * 100,
                       "prior_published_date": prior["Date"], "prior_cey_13w_pct": cey_prior * 100},
              "sofr": {"effective_date": sofr["effectiveDate"], "rate_pct": sofr["percentRate"], "apy_pct": sofr_apy * 100},
              "lending": lend_now, "funds": funds, "fund_terms": terms, "terms_retrieved": RETRIEVED,
              "buidl_accrual_gap_bp": accrual_gap_bp, "usyc_report_fee_to_interest": usyc_fee_ratio,
              "exit_cash": cash, "defillama_crosscheck": llama, "aave_umbrella_context": umbrella,
              "decision": decision, "urls_fetched": sorted(set(FETCHED)), "reads": LOG}
    with open(f"tbill_lending_inputs_{tag}.json", "w", encoding="utf-8", newline="\n") as f:  # LF on every OS
        json.dump(inputs, f, indent=2)
    with open(f"tbill_lending_spreads_{tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    pos_m = POSITION_USD / 1e6
    print(f"Close {utc(pin)} (4:00 PM ET, {tag}) | block {b0} at {utc(b0_ts)} | 13-week bill {cey * 100:.2f}% coupon-equivalent = {bill * 100:.3f}% annual effective")
    print(bill_note)
    print(f"SOFR {sofr['percentRate']:.2f}% effective {sofr['effectiveDate']} = {sofr_apy * 100:.3f}% annual effective; bill minus SOFR = {term_bp:.1f} bp")

    print(f"\nDecision for a ${pos_m:.0f}M treasury. Constraint 1: 24/7 USDC exit of at least ${pos_m:.0f}M, on-chain cash or issuer-stated limit. Constraint 2 = the last row.")
    print("| Access the treasury has | Best leg passing constraint 1 | 7-day yield | Spot | Over best lending, 7-day | Over best lending, spot | After fee waivers end | Then over best lending, 7-day |\n|---|---|---|---|---|---|---|---|")
    for tier in TIERS:
        d = decision[tier]
        print(f"| {tier} | {d['leg']} | {d['apy_7d_pct']:.3f}% | {d['spot_pct']:.3f}% | {d['over_best_lending_7d_bp']:+.1f} bp | {d['over_best_lending_spot_bp']:+.1f} bp | {d['after_waiver_pct']:.3f}% | {d['after_waiver_over_lending_7d_bp']:+.1f} bp |")
    print("Constraint 1 by leg: " + "; ".join(f"{k} {'pass' if v else 'fail'}" for k, v in passes.items()))
    pick = decision[US_QP]
    fund_rows = [r for r in rows_out if r["kind"] == "fund"]
    print(f"Value of access on ${pos_m:.0f}M, 7-day basis: ${pick['over_best_lending_7d_bp'] / 1e4 * POSITION_USD:,.0f} a year now, "
          f"${pick['after_waiver_over_lending_7d_bp'] / 1e4 * POSITION_USD:,.0f} after fee waivers end. "
          f"Funds over the best lending leg, 7-day: {min(r['apy_7d_pct'] for r in fund_rows) * 100 - lend_best_7d['apy_7d_pct'] * 100:+.1f} "
          f"to {max(r['apy_7d_pct'] for r in fund_rows) * 100 - lend_best_7d['apy_7d_pct'] * 100:+.1f} bp. "
          f"USTB minus OUSG after waivers end: {(by_leg['USTB']['net_after_waiver_pct'] - by_leg['OUSG']['net_after_waiver_pct']) * 100:+.1f} bp.")
    print(f"{lend_best_7d['leg']}: ${aave['cash_usd'] / 1e6:,.1f}M cash at the close = {aave['cash_usd'] / POSITION_USD:.0f}x the position; "
          f"a ${pos_m:.0f}M deposit moves utilization from {util_now * 100:.2f}% to {util_after * 100:.2f}%")

    print("\n| Fund | Price at close | Published | Price 7 days earlier | Published | Source |\n|---|---|---|---|---|---|")
    for name in ("USYC", "OUSG", "USTB"):
        f = funds[name]
        print(f"| {name} | {f['latest_value']:.9f} | {utc(f['published'])} | {f['start_value']:.9f} | {utc(f['start_published'])} | {f['source']} |")
    print("\n| BUIDL accrual in force at the close of | Block | BUIDL (per day) | BUIDL-I (per day) | Last pushed |\n|---|---|---|---|---|")
    for (b, r, pub), (_, r_i, _) in zip(funds["BUIDL"]["accruals"], funds["BUIDL-I"]["accruals"]):
        print(f"| {utc(block_ts(b))[:10]} | {b} | {r * 1e8:.0f}e-8 | {r_i * 1e8:.0f}e-8 | {utc(pub)} |")
    print(f"BUIDL-I accrues {accrual_gap_bp:.1f} bp a year more than BUIDL (mean daily gap x 365).")

    print("\n| Lending market | Supply APR | Supply APY at close | 7-day average APY | Cash at close | Supplied |\n|---|---|---|---|---|---|")
    for name, v in lend_now.items():
        print(f"| {name} | {v['apr'] * 100:.3f}% | {v['apy'] * 100:.3f}% | {v['apy_7d_avg'] * 100:.3f}% | ${v['cash_usd'] / 1e6:,.1f}M | ${v['supplied_usd'] / 1e6:,.1f}M |")
    print(f"| USYC Teller (USDC held) | | | | ${cash['USYC Teller']['cash_usd']:,.0f} | |")
    print(f"| USTB redemption contract (USDC held) | | | | ${cash['USTB redemption contract']['cash_usd']:,.0f} | |")
    for name, pts in umbrella.items():
        print(f"Context, not pinned: {name} on DefiLlama: " + "; ".join(f"{t} base {b}% + reward {rw}%" for t, b, rw in pts))

    print("\n| Fund | Net yield (price, after fees) | Fee | Fee terms | Yield before fee (estimate) | Net after fee waivers end | Fee source |\n|---|---|---|---|---|---|---|")
    for r in rows_out[:5]:
        t = terms[r["leg"]]
        est = " (est.)" if r["fee_is_estimate"] else ""
        print(f"| {r['leg']} | {r['net_apy_pct']:.3f}% | {r['fee_bp']:.1f} bp{est} | {t['fee_note']} | {r['gross_apy_pct_est']:.3f}% | {r['net_after_waiver_pct']:.3f}% | {t.get('fee_source', t['source'])} |")
    if usyc_fee_ratio is not None:
        alt = funds["USYC"]["apy"] / (1 - usyc_fee_ratio) - funds["USYC"]["apy"]
        print(f"USYC's price report for the round in force shows fee / interest = {usyc_fee_ratio * 100:.1f}%; at that rate the fee would be "
              f"{alt * 1e4:.1f} bp and the residual {by_leg['USYC']['residual_bp'] - by_leg['USYC']['fee_bp'] + alt * 1e4:+.1f} bp.")

    print("\n| Leg | Net yield | 7-day basis | Spread to 3-month bill | of which bill minus SOFR | of which fund fee | Residual | Observed | Age at close |\n|---|---|---|---|---|---|---|---|---|")
    for r in rows_out:
        fee = f"{-r['fee_bp']:+.1f} bp" if r["kind"] == "fund" else "n/a"
        print(f"| {r['leg']} | {r['net_apy_pct']:.3f}% | {r['apy_7d_pct']:.3f}% | {r['spread_to_bill_bp']:+.1f} bp | {-term_bp:+.1f} bp | {fee} | {r['residual_bp']:+.1f} bp | {r['observed_utc']} | {r['age_h']} h |")
    print("\nJudgment: the residual split across the card's three factors (rules in the script comments)")
    print("| Leg | Residual | Smart-contract risk | Redemption liquidity | Investor access | Other (market- or fund-specific) |\n|---|---|---|---|---|---|")
    for r in rows_out:
        print(f"| {r['leg']} | {r['residual_bp']:+.1f} bp | {r['contract_bp']:+.1f} bp | {r['liquidity_bp']:+.1f} bp | {r['access_bp']:+.1f} bp | {r['other_bp']:+.1f} bp |")

    print("\nChecks")
    for name, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'}: {name}")
    print(f"\nWrote tbill_lending_inputs_{tag}.json and tbill_lending_spreads_{tag}.csv")


if __name__ == "__main__":
    main()
