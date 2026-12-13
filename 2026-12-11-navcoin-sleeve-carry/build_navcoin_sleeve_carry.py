"""Treasury NAVCoin instant-redemption sleeve: what it costs to post the same instant-exit share that
OUSG, USTB, USYC and BUIDL post on Ethereum, under the Post Fiat white paper's liquidity gate, at one
4:00 PM ET close. Tests whether the paper's 10-25 bp primary spread band covers that carry.

Run:    python build_navcoin_sleeve_carry.py                    (December 11, 2026, the published snapshot)
        python build_navcoin_sleeve_carry.py --date 2027-01-15  (another regular US trading day; early closes not handled)
Needs:  Python 3.9+ and internet access; standard library only. No API keys.
Writes: sleeve_inputs_<date>.json   (every close-block read: label, block, contract, calldata, raw hex; every URL)
        sleeve_context_reads_<date>.json (the four prior weekday closes, and the reads that date OUSG's
                                     oracle price; bulk, kept apart)
        sleeve_funds_<date>.csv     (per-fund capacity, AUM, share, fees, drag and pass/fail)
        sleeve_grid_<date>.csv      (sensitivity grid over rho_min, core haircut and sleeve haircut)
and prints the tables and checks used in the memo.

Fund reads come from Ethereum contracts at the last block at or before the close, through a free public
archive node. Contract addresses past the four tokens are discovered on-chain (instant manager -> rate
limiter, fee contract, token router -> USDC source -> BUIDL redeemer -> settlement; Teller -> treasury)
and logged. The bill is Treasury's daily 13-week rate published before the close; the white paper is
fetched at a pinned commit and checked for the formula used.
"""
import argparse
import csv
import datetime as dt
import io
import json
import time
import urllib.request

RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
TSY_BILLS_CSV = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all?type=daily_treasury_bill_rates"
    "&field_tdr_date_value={year}&page&_format=csv"
)
WHITEPAPER_SHA = "db159c4e1ab2c84f4ade3bad07a0671ba6effac1"  # postfiatorg/postfiatl1v2 commit of 2026-12-12; fetched at run time
WHITEPAPER_URL = f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{WHITEPAPER_SHA}/docs/whitepaper.md"
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
YEAR_S = 365 * 86400
THRESHOLDS_BP = (10, 25)  # the paper's band; 25 bp chosen after the data check (disclosed)

USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
AUSDC = "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c"

OUSG_TOKEN = "0x1b19c19393e2d034d8ff31ff34c81252fcbbee92"
OUSG_ORACLE = "0x9cad45a8bf0ed41ff33074449b357c7a1fab4094"     # getAssetPrice(OUSG), 18 decimals
OUSG_IM = "0x93358db73b6cd4b98d89c8f5f230e81a95c2643a"         # OUSG_InstantManager (Blockscout-verified name)
USTB_TOKEN = "0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e"
USTB_REDEMPTION = "0x4c21b7577c8fe8b0b0669165ee7c8f67fa1454cf"  # RedemptionIdle proxy (Superstate docs)
USYC_TOKEN = "0x136471a34f6ef19fe571effc1ca711fdb8e49f2b"
USYC_ORACLE = "0x74f2199aeb743f68f05943e5715a33eaf2b61f53"     # price per USYC, 18 decimals
USYC_TELLER = "0xee35f963bfc71b51ec95147f26c030d674ea30e6"      # Teller proxy (Circle USYC docs)
BUIDL_TOKEN = "0x7712c34205737192402172409a8f7ccef8aa2aec"
ZERO = "0x0000000000000000000000000000000000000000"

# Sensitivity grid (assumptions, not observations). h = liquidity factor counted toward V_liq
# (the paper's "haircut" h; 1.00 = cash). The paper requires h_core < rho_min < h_sleeve.
CORE_H = (0.98, 0.99, 0.995)       # the reserve's bills, counted at h_core
FLOOR_K = (0.02, 0.05, 0.1, 0.2, 0.5)  # rho_min = h_core + k (1 - h_core): how far the floor sits toward cash
SLEEVE = {                          # scenario -> (sleeve yield source, sleeve liquidity factors)
    "a: 3-month bills": ("bill", (0.999, 0.9995)),
    "b: idle USDC": ("zero", (1.0,)),
    "c: Aave v3 USDC": ("aave", (1.0, 0.9995, 0.999)),
}

LOG, BULK, FETCHED = [], [], []


# ---------------------------------------------------------------- keccak-256 (function selectors)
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


# ---------------------------------------------------------------- network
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


def word(n):
    return hex(n)[2:].rjust(64, "0")


def arg(addr):
    return addr.lower().replace("0x", "").rjust(64, "0")


def call(label, to, signature, args="", block=None, bulk=False):
    data = sel(signature) + args
    raw = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    (BULK if bulk else LOG).append({"label": label, "block": block, "contract": to, "function": signature,
                                    "calldata": data, "raw": raw})
    return raw


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def addr_of(raw):
    return "0x" + raw[-40:].lower()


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


# ---------------------------------------------------------------- the paper's gate
def sleeve_needed(s, rho, h_core, h_sleeve):
    """Smallest sleeve share c (of V_NAV) whose instant-redemption cap equals s of V_NAV.

    Portfolio: core reserve (1 - c) counted at h_core, sleeve c counted at h_sleeve, no liabilities.
    V_liq = h_core (1 - c) + h_sleeve c. Paying r out of the sleeve removes h_sleeve r from V_liq and r from
    V_NAV, so the paper's gate V_liq - h_sleeve r >= rho (V_NAV - r) caps r at
    r_max = (V_liq - rho V_NAV) / (h_sleeve - rho); with h_sleeve = 1 this is the paper's formula exactly.
    Setting r_max = s and solving: c = (rho - h_core + s (h_sleeve - rho)) / (h_sleeve - h_core).
    Writing delta = (rho - h_core) / (h_sleeve - h_core) (where the floor sits between the two factors),
    c = delta + s (1 - delta). Returns None when the paper's ordering h_core < rho < h_sleeve fails.
    """
    if not (h_core < rho < h_sleeve):
        return None
    return (rho - h_core + s * (h_sleeve - rho)) / (h_sleeve - h_core)


def ratio_after_paying(c, s, h_core, h_sleeve):
    """Forward check, no formula inversion: hold c in the sleeve, pay s of V_NAV out of it, and return the
    liquidity ratio V_liq / V_NAV left afterwards (the paper's gate needs it >= rho_min)."""
    v_liq = h_core * (1 - c) + h_sleeve * (c - s)
    return v_liq / (1 - s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-11", help="regular US trading day, YYYY-MM-DD")
    day = dt.date.fromisoformat(ap.parse_args().date)
    tag = day.isoformat()
    pin = int(close_utc(day).timestamp())
    checks = []

    checks.append(("in-script keccak-256 gives the known selector balanceOf(address) = 0x70a08231",
                   sel("balanceOf(address)") == "0x70a08231"))

    b0 = block_at(pin)
    b0_ts, b0_next = block_ts(b0), block_ts(b0 + 1)
    checks.append((f"close block {b0} is the last block at or before {utc(pin)[11:16]} UTC (mined {hms(b0_ts)}; "
                   f"next block {hms(b0_next)})", b0_ts <= pin < b0_next))

    def u(label, to, sig, args="", bulk=False):
        return words(call(label, to, sig, args, b0, bulk))

    # ---------------- OUSG: instant manager -> rate limiter, fees, token router -> USDC source
    ousg_supply = u("OUSG totalSupply", OUSG_TOKEN, "totalSupply()")[0] / 1e18
    ousg_price = u("OUSG oracle getAssetPrice(OUSG)", OUSG_ORACLE, "getAssetPrice(address)", arg(OUSG_TOKEN))[0] / 1e18
    im_rwa = addr_of(call("OUSG IM rwaToken", OUSG_IM, "rwaToken()", block=b0))
    im_oracle = addr_of(call("OUSG IM ondoOracle", OUSG_IM, "ondoOracle()", block=b0))
    limiter = addr_of(call("OUSG IM ondoRateLimiter", OUSG_IM, "ondoRateLimiter()", block=b0))
    red_fees = addr_of(call("OUSG IM ondoRedemptionFees", OUSG_IM, "ondoRedemptionFees()", block=b0))
    router = addr_of(call("OUSG IM ondoTokenRouter", OUSG_IM, "ondoTokenRouter()", block=b0))
    redeem_paused = u("OUSG IM redeemPaused", OUSG_IM, "redeemPaused()")[0]
    min_redeem = u("OUSG IM minimumRedemptionUSD", OUSG_IM, "minimumRedemptionUSD()")[0] / 1e18
    used, avail_global = u("OUSG limiter getCurrentGlobalRedemptionLimit(OUSG)", limiter,
                           "getCurrentGlobalRedemptionLimit(address)", arg(OUSG_TOKEN))
    g_cfg = u("OUSG limiter globalRedemptionLimits(OUSG)", limiter, "globalRedemptionLimits(address)", arg(OUSG_TOKEN))
    user_cfg = u("OUSG limiter defaultUserRedemptionLimitConfigs(OUSG)", limiter,
                 "defaultUserRedemptionLimitConfigs(address)", arg(OUSG_TOKEN))
    fee_active, fee_flat, fee_bps = u("OUSG redemption fees defaultFee(OUSG)", red_fees, "defaultFee(address)", arg(OUSG_TOKEN))
    source = addr_of(call("OUSG router withdrawTokenSources(OUSG,USDC,0)", router,
                          "withdrawTokenSources(address,address,uint256)", arg(OUSG_TOKEN) + arg(USDC) + word(0), b0))
    router_avail = u("OUSG router availableToWithdraw(OUSG,USDC,0x0)", router,
                     "availableToWithdraw(address,address,bytes32)", arg(OUSG_TOKEN) + arg(USDC) + word(0))[0] / 1e6
    src_usdc_tok = addr_of(call("OUSG USDC source usdcTokenAddress", source, "usdcTokenAddress()", block=b0))
    src_usdc = u("USDC balanceOf(OUSG USDC source)", USDC, "balanceOf(address)", arg(source))[0] / 1e6
    buidl_redeemer = addr_of(call("OUSG USDC source buidlRedeemer", source, "buidlRedeemer()", block=b0))
    ousg_cap = min(router_avail, avail_global / 1e18, user_cfg[0] / 1e18)
    checks += [
        ("OUSG instant manager reads decode to OUSG and its oracle (rwaToken, ondoOracle match)",
         im_rwa == OUSG_TOKEN and im_oracle == OUSG_ORACLE),
        ("OUSG router's USDC source pays USDC (usdcTokenAddress) and its availableToWithdraw equals its USDC balance",
         src_usdc_tok == USDC and abs(router_avail - src_usdc) < 0.01),
        ("OUSG rate limiter: 24 h windows (global and per-user window = 86400 s)", g_cfg[3] == 86400 and user_cfg[1] == 86400),
        ("OUSG redemptions not paused at the close", redeem_paused == 0),
    ]

    # ---------------- USTB: RedemptionIdle cap, priced by its own Chainlink feed
    ustb_supply = u("USTB totalSupply", USTB_TOKEN, "totalSupply()")[0] / 1e6
    ri_token = addr_of(call("USTB RedemptionIdle SUPERSTATE_TOKEN", USTB_REDEMPTION, "SUPERSTATE_TOKEN()", block=b0))
    ri_usdc_tok = addr_of(call("USTB RedemptionIdle USDC", USTB_REDEMPTION, "USDC()", block=b0))
    feed = addr_of(call("USTB RedemptionIdle CHAINLINK_FEED_ADDRESS", USTB_REDEMPTION, "CHAINLINK_FEED_ADDRESS()", block=b0))
    feed_dec = u("USTB RedemptionIdle CHAINLINK_FEED_DECIMALS", USTB_REDEMPTION, "CHAINLINK_FEED_DECIMALS()")[0]
    ustb_max, ustb_px_raw = u("USTB RedemptionIdle maxUstbRedemptionAmount", USTB_REDEMPTION, "maxUstbRedemptionAmount()")
    ri_fee = u("USTB RedemptionIdle redemptionFee", USTB_REDEMPTION, "redemptionFee()")[0]
    ri_den = u("USTB RedemptionIdle FEE_DENOMINATOR", USTB_REDEMPTION, "FEE_DENOMINATOR()")[0]
    ri_paused = u("USTB RedemptionIdle paused", USTB_REDEMPTION, "paused()")[0]
    ri_usdc = u("USDC balanceOf(USTB RedemptionIdle)", USDC, "balanceOf(address)", arg(USTB_REDEMPTION))[0] / 1e6
    rd = u("USTB Chainlink feed latestRoundData", feed, "latestRoundData()")
    ustb_price, ustb_upd = rd[1] / 10 ** feed_dec, rd[3]
    ustb_cap = min(ustb_max / 1e6 * ustb_px_raw / 10 ** feed_dec, ri_usdc)
    checks += [
        ("USTB RedemptionIdle decodes to USTB and pays USDC (SUPERSTATE_TOKEN, USDC match)",
         ri_token == USTB_TOKEN and ri_usdc_tok == USDC),
        (f"USTB cap x feed price matches the USDC it holds (${ustb_max / 1e6 * ustb_px_raw / 10 ** feed_dec:,.2f} vs ${ri_usdc:,.2f})",
         abs(ustb_max / 1e6 * ustb_px_raw / 10 ** feed_dec - ri_usdc) <= 1.0),
        ("USTB cap is priced at the feed's latest round (maxUstbRedemptionAmount price = latestRoundData answer)",
         ustb_px_raw == rd[1]),
        ("USTB redemptions not paused at the close", ri_paused == 0),
        (f"USTB feed price published before the close, within 4 days ({(pin - ustb_upd) / 3600:.1f} h old)",
         ustb_upd < pin and pin - ustb_upd < 96 * 3600),
    ]

    # ---------------- USYC: Teller pulls USDC from a treasury address up to a daily limit
    usyc_supply = u("USYC totalSupply", USYC_TOKEN, "totalSupply()")[0] / 1e6
    t_share = addr_of(call("USYC Teller share", USYC_TELLER, "share()", block=b0))
    t_asset = addr_of(call("USYC Teller asset", USYC_TELLER, "asset()", block=b0))
    t_oracle = addr_of(call("USYC Teller oracle", USYC_TELLER, "oracle()", block=b0))
    treasury = addr_of(call("USYC Teller treasury(USDC)", USYC_TELLER, "treasury(address)", arg(USDC), b0))
    fee_mgr = addr_of(call("USYC Teller feeManager", USYC_TELLER, "feeManager()", block=b0))
    today_ts = u("USYC Teller todayTimestamp", USYC_TELLER, "todayTimestamp()")[0]
    lim_sub, lim_red = u("USYC Teller limit(0x0) (default subscribe, redeem)", USYC_TELLER, "limit(address)", arg(ZERO))
    red_left = u("USYC Teller redemptionLimitRemaining(0x0,today)", USYC_TELLER,
                 "redemptionLimitRemaining(address,uint256)", arg(ZERO) + word(today_ts))[0] / 1e6
    tre_usdc = u("USDC balanceOf(USYC treasury)", USDC, "balanceOf(address)", arg(treasury))[0] / 1e6
    tre_allow = u("USDC allowance(USYC treasury, Teller)", USDC, "allowance(address,address)",
                  arg(treasury) + arg(USYC_TELLER))[0] / 1e6
    fee_1m = u("USYC fee manager computeRedeemFee(0x0,$1M,0,0)", fee_mgr,
               "computeRedeemFee(address,uint256,uint256,uint256)", arg(ZERO) + word(10 ** 12) + word(0) + word(0))[0] / 1e6
    fee_rate_raw = u("USYC fee manager redemptionFeeRate(0x0)", fee_mgr, "redemptionFeeRate(address)", arg(ZERO))[0]
    usyc_rd = u("USYC oracle latestRoundData", USYC_ORACLE, "latestRoundData()")
    usyc_price, usyc_upd = usyc_rd[1] / 1e18, usyc_rd[3]
    usyc_cap = min(tre_usdc, tre_allow, red_left)
    checks += [
        ("USYC Teller decodes to USYC, pays USDC and prices off the USYC oracle (share, asset, oracle match)",
         t_share == USYC_TOKEN and t_asset == USDC and t_oracle == USYC_ORACLE),
        (f"USYC default daily redemption limit in USDC units: limit(0x0).redeem = remaining today = {red_left:,.0f}",
         lim_red / 1e6 == red_left),
        (f"USYC price published before the close, within 4 days ({(pin - usyc_upd) / 3600:.1f} h old)",
         usyc_upd < pin and pin - usyc_upd < 96 * 3600),
    ]

    # ---------------- BUIDL: the Circle redemption that OUSG's USDC source points to
    buidl_supply = u("BUIDL totalSupply", BUIDL_TOKEN, "totalSupply()")[0] / 1e6
    red_asset = addr_of(call("BUIDL redeemer asset", buidl_redeemer, "asset()", block=b0))
    red_liq = addr_of(call("BUIDL redeemer liquidity", buidl_redeemer, "liquidity()", block=b0))
    settlement = addr_of(call("BUIDL redeemer settlement", buidl_redeemer, "settlement()", block=b0))
    set_paused = u("BUIDL settlement paused", settlement, "paused()")[0]
    set_avail = u("BUIDL settlement availableLiquidity", settlement, "availableLiquidity()")[0] / 1e6
    buidl_cap = 0.0 if set_paused else set_avail
    checks.append(("BUIDL redeemer decodes to BUIDL in, USDC out (asset, liquidity match)",
                   red_asset == BUIDL_TOKEN and red_liq == USDC))

    # ---------------- OUSG oracle set time (no event; bisection reads kept in the bulk file)
    def ousg_px(b):
        return words(call("OUSG oracle getAssetPrice(OUSG) [bisection]", OUSG_ORACLE, "getAssetPrice(address)",
                          arg(OUSG_TOKEN), b, bulk=True))[0]
    p = ousg_px(b0)
    lo = b0 - 7200
    while ousg_px(lo) == p:
        lo -= 7200
    hi = b0
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ousg_px(mid) == p:
            hi = mid
        else:
            lo = mid
    ousg_upd = block_ts(hi)
    checks.append((f"OUSG price set at block {hi} ({utc(ousg_upd)}), before the close, within 4 days "
                   f"({(pin - ousg_upd) / 3600:.1f} h old)", ousg_upd < pin and pin - ousg_upd < 96 * 3600))

    # ---------------- the same capacity reads at the four prior weekday closes (context, kept in their own file)
    week = []
    d = day
    prior_days = []
    while len(prior_days) < 4:
        d -= dt.timedelta(days=1)
        if d.weekday() < 5:
            prior_days.append(d)
    for pd_ in reversed(prior_days):
        bp = block_at(int(close_utc(pd_).timestamp()))

        def wv(label, to, sig, a=""):
            return words(call(f"[{pd_.isoformat()} close] {label}", to, sig, a, bp, bulk=True))
        src_p = "0x" + hex(wv("OUSG router withdrawTokenSources(OUSG,USDC,0)", router,
                              "withdrawTokenSources(address,address,uint256)", arg(OUSG_TOKEN) + arg(USDC) + word(0))[0])[2:].rjust(40, "0")
        o_cap = wv("OUSG router availableToWithdraw(OUSG,USDC,0x0)", router, "availableToWithdraw(address,address,bytes32)",
                   arg(OUSG_TOKEN) + arg(USDC) + word(0))[0] / 1e6
        o_aum = (wv("OUSG totalSupply", OUSG_TOKEN, "totalSupply()")[0] / 1e18
                 * wv("OUSG oracle getAssetPrice(OUSG)", OUSG_ORACLE, "getAssetPrice(address)", arg(OUSG_TOKEN))[0] / 1e18)
        t_amt, t_px = wv("USTB RedemptionIdle maxUstbRedemptionAmount", USTB_REDEMPTION, "maxUstbRedemptionAmount()")
        t_usdc = wv("USDC balanceOf(USTB RedemptionIdle)", USDC, "balanceOf(address)", arg(USTB_REDEMPTION))[0] / 1e6
        t_aum = wv("USTB totalSupply", USTB_TOKEN, "totalSupply()")[0] / 1e6 * t_px / 10 ** feed_dec
        s_paused = wv("BUIDL settlement paused", settlement, "paused()")[0]
        s_avail = wv("BUIDL settlement availableLiquidity", settlement, "availableLiquidity()")[0] / 1e6
        y_usdc = wv("USDC balanceOf(USYC treasury)", USDC, "balanceOf(address)", arg(treasury))[0] / 1e6
        week.append({"date": pd_.isoformat(), "block": bp, "ousg_source_same": src_p == source, "ousg_cap": o_cap,
                     "ousg_share": o_cap / o_aum, "ustb_cap": min(t_amt / 1e6 * t_px / 10 ** feed_dec, t_usdc),
                     "ustb_share": min(t_amt / 1e6 * t_px / 10 ** feed_dec, t_usdc) / t_aum,
                     "buidl": "paused" if s_paused else f"${s_avail:,.0f}", "usyc_treasury": y_usdc})
    week.append({"date": tag, "block": b0, "ousg_source_same": True, "ousg_cap": ousg_cap,
                 "ousg_share": ousg_cap / (ousg_supply * ousg_price), "ustb_cap": ustb_cap,
                 "ustb_share": ustb_cap / (ustb_supply * ustb_price), "buidl": "paused" if set_paused else f"${set_avail:,.0f}",
                 "usyc_treasury": tre_usdc})
    checks.append(("OUSG's USDC source is the same contract at all five closes", all(w_["ousg_source_same"] for w_ in week)))

    # ---------------- Aave v3 USDC at the close
    rdata = u("Aave v3 getReserveData(USDC)", AAVE_POOL, "getReserveData(address)", arg(USDC))
    aave_apr = rdata[2] / 1e27
    aave_apy = (1 + aave_apr / YEAR_S) ** YEAR_S - 1
    aave_cash = u("USDC balanceOf(aUSDC)", USDC, "balanceOf(address)", arg(AUSDC))[0] / 1e6
    checks.append(("Aave read decodes to the USDC market (aToken matches)", "0x" + hex(rdata[8])[2:].rjust(40, "0") == AUSDC))

    # ---------------- 3-month bill, published before the close
    rows = list(csv.DictReader(io.StringIO(http_text(TSY_BILLS_CSV.format(year=day.year)))))
    rows_dates = [(dt.datetime.strptime(r["Date"], "%m/%d/%Y").date(), r) for r in rows]
    prior_d, prior = max(((d, r) for d, r in rows_dates if d < day), key=lambda x: x[0])
    same = next((r for d, r in rows_dates if d == day), None)
    cey = float(prior["13 WEEKS COUPON EQUIVALENT"]) / 100
    bill_apy = (1 + cey * 91 / 365) ** (365 / 91) - 1
    same_cey = float(same["13 WEEKS COUPON EQUIVALENT"]) / 100 if same else None
    checks.append((f"bill input is the {prior_d:%m/%d/%Y} row, published before the {day:%m/%d/%Y} close; "
                   f"same-day row {'%.2f%%' % (same_cey * 100) if same else 'n/a'} "
                   f"({'%+.0f bp' % ((same_cey - cey) * 1e4) if same else 'not published'})", prior_d < day))

    # ---------------- white paper at a pinned commit: the formula used is there
    wp = http_text(WHITEPAPER_URL)
    checks.append(("pinned white paper has the r_max formula and the 10-25 bp sentence used here",
                   "r \\le r_{\\max} = \\frac{V_t^{\\text{liq}} - \\rho_{\\min}\\,V_t^{\\text{NAV}}}{1 - \\rho_{\\min}}" in wp
                   and "narrower primary spreads (10–25 bps)" in wp))

    # ---------------- per-fund table
    funds = [
        {"fund": "OUSG", "supply": ousg_supply, "nav": ousg_price, "nav_src": f"oracle {OUSG_ORACLE} getAssetPrice",
         "nav_time": ousg_upd, "cap": ousg_cap, "fee": f"defaultFee active={fee_active} flat={fee_flat} bps={fee_bps}",
         "fee_bp": fee_bps, "cap_note": (f"min(router USDC ${router_avail:,.2f}, global 24 h limit left ${avail_global / 1e18:,.0f}, "
                                        f"per-user 24 h ${user_cfg[0] / 1e18:,.0f}); min redemption ${min_redeem:,.0f}"),
         "comparable": True},
        {"fund": "USTB", "supply": ustb_supply, "nav": ustb_price, "nav_src": f"Chainlink feed {feed} (RedemptionIdle's own)",
         "nav_time": ustb_upd, "cap": ustb_cap, "fee": f"redemptionFee {ri_fee}/{ri_den}", "fee_bp": ri_fee / ri_den * 1e4,
         "cap_note": f"maxUstbRedemptionAmount {ustb_max / 1e6:,.6f} USTB at ${ustb_px_raw / 10 ** feed_dec:.6f}; USDC held ${ri_usdc:,.2f}",
         "comparable": True},
        {"fund": "USYC", "supply": usyc_supply, "nav": usyc_price, "nav_src": f"oracle {USYC_ORACLE} latestRoundData",
         "nav_time": usyc_upd, "cap": usyc_cap, "fee": f"computeRedeemFee($1M) = ${fee_1m:,.2f}; redemptionFeeRate raw {fee_rate_raw}",
         "fee_bp": fee_1m / 1e6 * 1e4,
         "cap_note": (f"min(treasury USDC ${tre_usdc:,.2f}, allowance to Teller ${tre_allow:,.2f}, "
                      f"default limit left today ${red_left:,.0f})"),
         "comparable": False},
        {"fund": "BUIDL", "supply": buidl_supply, "nav": 1.0, "nav_src": "assumed $1.00 (stable-NAV share class; not read)",
         "nav_time": None, "cap": buidl_cap, "fee": "n/a (no facility at the close)", "fee_bp": None,
         "cap_note": f"Circle settlement {settlement}: paused={set_paused}, availableLiquidity ${set_avail:,.2f}",
         "comparable": True},
    ]
    spread = {"bill": 0.0, "zero": bill_apy, "aave": bill_apy - aave_apy}  # bill yield given up per $ of sleeve
    for f in funds:
        f["aum"] = f["supply"] * f["nav"]
        f["share"] = f["cap"] / f["aum"]
        f["drag_idle_bp"] = f["share"] * spread["zero"] * 1e4
        f["drag_aave_bp"] = f["share"] * spread["aave"] * 1e4
        for t in THRESHOLDS_BP:  # largest delta (floor position) that keeps drag <= t
            for k in ("zero", "aave"):
                x = t / 1e4 / spread[k]
                f[f"delta_max_{k}_{t}"] = (x - f["share"]) / (1 - f["share"]) if x >= f["share"] else None

    # ---------------- grid
    grid = []
    for f in funds:
        if not f["comparable"] or f["cap"] == 0:
            continue
        for scen, (ysrc, hs_list) in SLEEVE.items():
            for h_core in CORE_H:
                for k in FLOOR_K:
                    rho = round(h_core + k * (1 - h_core), 6)
                    for h_s in hs_list:
                        c = sleeve_needed(f["share"], rho, h_core, h_s)
                        row = {"fund": f["fund"], "scenario": scen, "h_core": h_core, "floor_k": k, "rho_min": rho,
                               "h_sleeve": h_s, "share_s": round(f["share"], 6)}
                        if c is None:
                            row.update(feasible="no (needs h_core < rho_min < h_sleeve)")
                        else:
                            drag = c * spread[ysrc] * 1e4
                            row.update(feasible="yes", delta=round((rho - h_core) / (h_s - h_core), 6),
                                       sleeve_c=round(c, 6), drag_bp=round(drag, 2),
                                       **{f"pass_{t}bp": ("n/a (zero drag by construction)" if ysrc == "bill"
                                                          else drag <= t) for t in THRESHOLDS_BP})
                            row["r_max_check"] = (abs(ratio_after_paying(c, f["share"], h_core, h_s) - rho) < 1e-12
                                                  and ratio_after_paying(c - 1e-6, f["share"], h_core, h_s) < rho)
                        grid.append(row)
    checks.append((f"forward check on every feasible grid sleeve: paying the fund's share out of it leaves V_liq/V_NAV exactly "
                   f"at rho_min, and a sleeve smaller by 1e-6 of V_NAV breaches it ({sum(1 for g in grid if g.get('r_max_check'))} rows)",
                   all(g.get("r_max_check", True) for g in grid)))
    checks.append(("lower bound holds: every feasible sleeve is at least the fund's share (c >= s)",
                   all(g["sleeve_c"] >= g["share_s"] - 1e-9 for g in grid if g["feasible"] == "yes")))

    # Recompute the printed per-fund drags from the rounded printed figures.
    def r2(x, n):
        return round(x, n)
    for f in funds:
        if f["comparable"] and f["cap"] > 0:
            s_pct = r2(f["share"] * 100, 2)
            ok = abs(r2(s_pct / 100 * r2(bill_apy * 100, 3) / 100 * 1e4, 1) - r2(f["drag_idle_bp"], 1)) <= 0.1
            ok &= abs(r2(s_pct / 100 * r2((bill_apy - aave_apy) * 100, 3) / 100 * 1e4, 1) - r2(f["drag_aave_bp"], 1)) <= 0.1
            checks.append((f"{f['fund']} printed drags recompute from the printed share and rates (within 0.1 bp)", ok))
    largest_lent = max(f["cap"] for f in funds if f["comparable"])
    checks.append((f"Aave v3 USDC cash at the close (${aave_cash / 1e6:,.1f}M) covers the largest incumbent-sized lent sleeve "
                   f"(${largest_lent / 1e6:,.2f}M) {aave_cash / largest_lent:,.0f} times", aave_cash >= largest_lent))

    # ---------------- write files
    inputs = {"date": tag, "close_utc": utc(pin), "close_block": b0, "close_block_time": utc(b0_ts),
              "reads": LOG, "fetched": FETCHED, "whitepaper": WHITEPAPER_URL,
              "bill_row_used": prior, "bill_row_same_day": same,
              "grid_assumptions": {"core_h": CORE_H, "floor_k": FLOOR_K, "sleeve": {k: v[1] for k, v in SLEEVE.items()}}}
    with open(f"sleeve_inputs_{tag}.json", "w", newline="\n") as fh:
        json.dump(inputs, fh, indent=1)
    with open(f"sleeve_context_reads_{tag}.json", "w", newline="\n") as fh:
        json.dump({"note": "context reads: the four prior weekday closes, and the OUSG oracle reads that date the price "
                           "in force at the close", "reads": BULK}, fh, indent=1)
    fcols = ["fund", "supply", "nav", "nav_src", "aum", "cap", "share", "fee", "drag_idle_bp", "drag_aave_bp",
             "delta_max_zero_10", "delta_max_zero_25", "delta_max_aave_10", "delta_max_aave_25", "comparable", "cap_note"]
    with open(f"sleeve_funds_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fcols, extrasaction="ignore")
        w.writeheader()
        for f in funds:
            w.writerow({k: (round(v, 8) if isinstance(v, float) else v) for k, v in f.items()})
    gcols = ["fund", "scenario", "h_core", "floor_k", "rho_min", "h_sleeve", "share_s", "feasible", "delta", "sleeve_c",
             "drag_bp", "pass_10bp", "pass_25bp"]
    with open(f"sleeve_grid_{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=gcols, extrasaction="ignore")
        w.writeheader()
        w.writerows(grid)

    # ---------------- print
    print(f"Close {utc(pin)} (4:00 PM ET, {tag}) | block {b0} at {utc(b0_ts)}")
    print(f"3-month bill: {prior_d:%m/%d/%Y} 13-week coupon-equivalent {cey * 100:.2f}% = {bill_apy * 100:.3f}% annual effective "
          f"(latest published before the close)")
    print(f"Aave v3 USDC supply: {aave_apr * 100:.3f}% APR = {aave_apy * 100:.3f}% APY; cash ${aave_cash / 1e6:,.1f}M")
    print(f"Bill yield given up per dollar of sleeve: idle USDC {spread['zero'] * 1e4:.1f} bp; Aave-lent {spread['aave'] * 1e4:.1f} bp; "
          f"3-month bills 0.0 bp")
    print("\nInputs: observed at the close, or assumed\n")
    print("| Input | Value | Observed or assumed | Source |")
    print("|---|---|---|---|")
    print(f"| 3-month bill | {cey * 100:.2f}% CEY = {bill_apy * 100:.3f}% APY | observed ({prior_d:%m/%d/%Y} row, published before the close) | Treasury daily bill rates CSV |")
    print(f"| Aave v3 USDC supply rate | {aave_apy * 100:.3f}% APY | observed at block {b0} | Pool getReserveData(USDC) |")
    print(f"| Fund supply, NAV, instant capacity, fee | per-fund table | observed at block {b0} (BUIDL NAV assumed $1.00) | contract reads in sleeve_inputs_{tag}.json |")
    print(f"| r_max formula, 10-25 bp band | paper Sec. 1.2 and Part 2 | observed (fetched at {WHITEPAPER_SHA[:7]}) | {WHITEPAPER_URL} |")
    print(f"| h_core (bills' liquidity factor) | {', '.join(map(str, CORE_H))} | assumed (grid) | none published for a treasury NAVCoin |")
    print(f"| rho_min (liquidity floor) | h_core + k (1 - h_core), k = {', '.join(map(str, FLOOR_K))} | assumed (grid) | none published for a treasury NAVCoin |")
    print(f"| h_sleeve (sleeve's liquidity factor) | bills {SLEEVE['a: 3-month bills'][1]}, idle 1.0, Aave {SLEEVE['c: Aave v3 USDC'][1]} | assumed (grid) | our reading of the card's three scenarios |")
    print(f"| 25 bp threshold | 25 bp/yr (also 10 bp) | chosen after the data check, not pre-registered | the paper's 10-25 bp band |")
    print(f"| USYC share | not computed | not observable at the close (other chains' supply not read) | - |")
    print("\nPosted instant-exit share at the close (Ethereum supply x NAV; observed = read on-chain at the block)\n")
    print("| Fund | Supply | NAV | AUM (Ethereum) | Instant exit posted | Share | Redemption fee | How capacity is set |")
    print("|---|---|---|---|---|---|---|---|")
    for f in funds:
        share = f"{f['share'] * 100:.2f}%" if f["comparable"] else "not comparable (multichain)"
        if f["comparable"] and f["cap"] == 0:
            share = "0 (no instant facility at the close: paused, 0)" if set_paused else "0 (no liquidity posted)"
        print(f"| {f['fund']} | {f['supply']:,.2f} | ${f['nav']:.6f} | ${f['aum'] / 1e6:,.1f}M | ${f['cap'] / 1e6:,.2f}M | {share} | "
              f"{f['fee']} | {f['cap_note']} |")
    print("\nThe same capacity reads at the five weekday closes ending on the snapshot (context; reads in "
          f"sleeve_context_reads_{tag}.json)\n")
    print("| Close | Block | OUSG posted | OUSG share | USTB posted | USTB share | BUIDL facility | USYC treasury USDC |")
    print("|---|---|---|---|---|---|---|---|")
    for w_ in week:
        print(f"| {w_['date']} | {w_['block']} | ${w_['ousg_cap'] / 1e6:,.2f}M | {w_['ousg_share'] * 100:.2f}% | "
              f"${w_['ustb_cap']:,.2f} | {w_['ustb_share'] * 100:.2f}% | {w_['buidl']} | ${w_['usyc_treasury'] / 1e6:,.2f}M |")
    print("\nCarry of a cash-counted sleeve matching each share (lower bound: rho_min just above h_core, so c = s; "
          "25 bp threshold set after the data check, disclosed)\n")
    print("| Fund | Share s | Idle USDC drag | 10 bp | 25 bp | Aave-lent drag | 10 bp | 25 bp | Max floor position delta for 25 bp, idle / lent |")
    print("|---|---|---|---|---|---|---|---|---|")
    for f in funds:
        if not f["comparable"] or f["cap"] == 0:
            continue
        pf = lambda d, t: "pass" if d <= t else "FAIL"
        dm = lambda k: "none" if f[f"delta_max_{k}_25"] is None else f"{f[f'delta_max_{k}_25']:.3f}"
        print(f"| {f['fund']} | {f['share'] * 100:.2f}% | {f['drag_idle_bp']:.1f} bp | {pf(f['drag_idle_bp'], 10)} | "
              f"{pf(f['drag_idle_bp'], 25)} | {f['drag_aave_bp']:.1f} bp | {pf(f['drag_aave_bp'], 10)} | {pf(f['drag_aave_bp'], 25)} | "
              f"{dm('zero')} / {dm('aave')} |")
    print("\nShares use Ethereum supply only; supply on other chains is not read, so each share is an upper bound.")
    for f in funds:
        if f["comparable"] and f["cap"] > 0 and f["drag_idle_bp"] > 25:
            be = f["cap"] / (25 / 1e4 / spread["zero"])
            print(f"{f['fund']}: its idle sleeve fits 25 bp if all-chain AUM is above ${be / 1e6:,.1f}M "
                  f"({(be / f['aum'] - 1) * 100:.0f}% above its Ethereum AUM of ${f['aum'] / 1e6:,.1f}M).")
    print("The band is read as a yearly budget: one round trip of primary volume per unit of AUM per year, so the budget "
          "scales with turnover; AUM fees are not counted.")
    print("\nCeiling on rho_min for drag at or under each band end (rho_min = h_core + delta_max (h_sleeve - h_core); "
          "idle and Aave sleeves counted at 1.0)\n")
    print("| Fund | h_core | Idle USDC, 10 bp | Idle USDC, 25 bp | Aave-lent, 10 bp | Aave-lent, 25 bp |")
    print("|---|---|---|---|---|---|")
    for f in funds:
        if not f["comparable"] or f["cap"] == 0:
            continue
        for h_core in CORE_H:
            ceil = lambda k, t: "none (fails at any rho_min)" if f[f"delta_max_{k}_{t}"] is None else \
                f"{h_core + f[f'delta_max_{k}_{t}'] * (1 - h_core):.5f}"
            print(f"| {f['fund']} | {h_core} | {ceil('zero', 10)} | {ceil('zero', 25)} | {ceil('aave', 10)} | {ceil('aave', 25)} |")
    print("\nSensitivity grid (drag per year; c = delta + s (1 - delta), delta = (rho_min - h_core) / (h_sleeve - h_core); "
          "pass/FAIL at 25 bp; full grid with 10 bp marks in the CSV)\n")
    cell = {(g["fund"], g["scenario"], g["h_core"], g["floor_k"], g["h_sleeve"]): g for g in grid}
    print("| h_core | k | rho_min | OUSG idle | OUSG Aave h=1 | OUSG Aave h=0.999 | OUSG bills h=0.999: sleeve | "
          "USTB idle | USTB Aave h=1 | USTB Aave h=0.999 | USTB bills h=0.999: sleeve |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")

    def show(g, size_only=False):
        if g is None or g["feasible"] != "yes":
            return "infeasible"
        if size_only:
            return f"{g['sleeve_c'] * 100:.2f}%"
        return f"{g['drag_bp']:.1f} bp ({g['sleeve_c'] * 100:.1f}%) {'pass' if g['pass_25bp'] else 'FAIL'}"
    for h_core in CORE_H:
        for k in FLOOR_K:
            rho = round(h_core + k * (1 - h_core), 6)
            cols = []
            for fund in ("OUSG", "USTB"):
                cols += [show(cell.get((fund, "b: idle USDC", h_core, k, 1.0))),
                         show(cell.get((fund, "c: Aave v3 USDC", h_core, k, 1.0))),
                         show(cell.get((fund, "c: Aave v3 USDC", h_core, k, 0.999))),
                         show(cell.get((fund, "a: 3-month bills", h_core, k, 0.999)), size_only=True)]
            print(f"| {h_core} | {k} | {rho} | " + " | ".join(cols) + " |")
    infeasible = sum(1 for g in grid if g["feasible"] != "yes")
    print(f"\n{len(grid)} grid rows in sleeve_grid_{tag}.csv; {infeasible} infeasible (the paper needs h_core < rho_min < h_sleeve).")
    print(f"USYC: posted ${usyc_cap / 1e6:,.2f}M against ${funds[2]['aum'] / 1e6:,.1f}M of Ethereum supply; USYC also trades on "
          f"other chains, whose supply is not read at this block, so no share is computed.")
    print("\nChecks")
    for name, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'} {name}")


if __name__ == "__main__":
    main()
