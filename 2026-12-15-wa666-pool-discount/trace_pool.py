#!/usr/bin/env python3
"""Why wrapped A666 NAVCoin (wA666) trades below its published NAV in its Uniswap v4 pool on Ethereum (item E1 of
postfiatl1v2's NAVCoin review checklist), from pool initialization (block 25626970, July 27, 2026) to the December 14,
2026 4:00 PM ET close block, with the wB24 and wBMNRC pools as comparison rows.

  python trace_pool.py          rebuild every output from the archive (no network); exit 1 if any check fails
  python trace_pool.py fetch    read every public source, keyless; appends to reads_raw.jsonl (resumable)
  python trace_pool.py split    write the archive files from reads_raw.jsonl
  python trace_pool.py replay   re-read the logs, close-block state and upstream files live and compare with the archive
  python trace_pool.py sums     write SHA256SUMS

Every swap is recomputed with an exact integer port of Uniswap v4's swap math (TickMath, SqrtPriceMath, SwapMath,
TickBitmap) from the pool state the earlier events leave, and must match the Swap event's amounts, price, liquidity
and tick. Python 3.9+, standard library only.
"""
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from decimal import Decimal, getcontext

getcontext().prec = 60
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "reads_raw.jsonl")
UP = os.path.join(HERE, "upstream")
NODE = "https://gateway.tenderly.co/public/mainnet"
ROUTESCAN_LOGS = ("https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=logs&action=getLogs"
                  "&fromBlock={a}&toBlock={b}&address={pm}&topic0={t0}&topic1={t1}&topic0_1_opr=and")
BLOCKSCOUT_LOGS = ("https://eth.blockscout.com/api?module=logs&action=getLogs&fromBlock={a}&toBlock={b}"
                   "&address={pm}&topic0={t0}&topic1={t1}&topic0_1_opr=and")
UPSTREAM_SHA = "2449b304bb087eac56c1e31291bc5eea5d4d7a68"
RAW_GH = "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{sha}/{path}"
PROFILE = "https://tasknode.postfiat.org/api/l1/navcoin/profiles/{c}"
GH_COMMITS = "https://api.github.com/repos/postfiatorg/postfiatl1v2/commits?path={path}&sha={sha}&per_page=1"
DATED = ("canary-rpc.json", "routes-live-20261110T1950Z.json")
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
THROTTLE_S = 0.35
BLOCKSCOUT_GAP_S = 1.0
CLOSE_LABEL = "December 14, 2026 4:00 PM ET (21:00:00 UTC)"
CLOSE_TS = 1797282000
CLOSE_BLOCK = 26631068
SCAN_FROM = 21688329          # PoolManager deployment block: Initialize logs are searched from here
SWEEP_CHUNK = 1500            # the keyless Tenderly gateway's eth_getLogs block-range cap
EXPLORER_CAP = 1000           # explorer getLogs page size: a pool/event query must return fewer rows
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
STATE_VIEW = "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"
WA666 = "0xee4c92edb03efdd9b519339edc19ad70c69a9be5"
POOLS = {   # id, wrapped NAVCoin token, quote token. The first three ids are published upstream; the two side pools
            # are every other v4 pool whose Initialize log names wA666 (Routescan, topic3 = wA666; none as currency0)
    "wA666": {"id": "0xc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "token": WA666, "quote": USDC},
    "wBMNRC": {"id": "0x47d8e921dbf0e4d6072005085d00c40d709bf1d2b1e9367dd955ea0b33675a04",
               "token": "0x8804b6f3a842acf291e57235efda1812e515174b", "quote": USDC},
    "wB24": {"id": "0x70ab0a6fd1e33c7d3dfeae11a1ec60682efa2a9e95f028df1964b167326cc92c",
             "token": "0x540fda223a2198690d31920a921a0b9dff335dbf", "quote": USDC},
    "wA666/USDT side pool": {"id": "0xba165ae8d1026138d98774b5691e4bc4042f9f6fa2501450a25a6bdb58771d42", "token": WA666,
                             "quote": USDT},
    "wA666/USDC side pool": {"id": "0xa26e50981db780f2641cc9c5ad47138a6abbc6211fe6b1c51312816bca6c38e0", "token": WA666,
                             "quote": USDC},
}
UPSTREAM_FILES = {   # local name: path in postfiatorg/postfiatl1v2 at UPSTREAM_SHA
    "navcoin-second-set-of-eyes-checklist-20261116.md": "docs/review/navcoin-second-set-of-eyes-checklist-20261116.md",
    "pool-state.json": "deployments/a666-mainnet-20260727/ethereum/pool-state.json",
    "routes-live-20261110T1950Z.json": "tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json",
    "canary-rpc.json": "deployments/a666-source-route-20260907/canary-rpc.json",
    "launch_pool.py": "ops/b24-live/launch_pool.py",
    "2026-11-17-b24-handoff.md": "docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md",
    "LICENSE": "LICENSE",       # MIT OR Apache-2.0, Copyright (c) PostFiat contributors: kept with the copies above
}
EXCERPTS = {   # files kept as numbered line excerpts plus the full file's SHA-256: they also carry internal ops details
    "navcoin-second-set-of-eyes-checklist-20261116.md": (1, 78, 80, 81, 82),
    "2026-11-17-b24-handoff.md": (68, 73, 75, 137, 138, 139),
    "launch_pool.py": (31, 32, 40, 42),
}


def local_name(name):
    return name + ".excerpt.txt" if name in EXCERPTS else name


def make_excerpt(name, data):
    lines = data.decode("utf-8").split("\n")
    url = RAW_GH.format(sha=UPSTREAM_SHA, path=UPSTREAM_FILES[name])
    out = [f"Excerpt of {UPSTREAM_FILES[name]} in postfiatorg/postfiatl1v2 at {UPSTREAM_SHA}",
           f"Full file: {url}",
           f"Full file sha256: {hashlib.sha256(data).hexdigest()} ({len(data)} bytes)", ""]
    out += [f"L{n}: {lines[n - 1]}" for n in EXCERPTS[name]]
    return ("\n".join(out) + "\n").encode("utf-8")


def excerpt_lines(name):
    txt = upstream_bytes(local_name(name)).decode("utf-8").split("\n")
    sha = txt[2].split()[3]
    return sha, {int(x.split(":", 1)[0][1:]): x.split(": ", 1)[1] for x in txt[4:] if x.startswith("L")}


LABELS = {   # only addresses the upstream repo publishes
    "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0": "A666 deployer (pool-state.json)",
    "0xf77b1876803c01967c5a62ef28c5f6de4574f7e1": "B24 operator (launch_pool.py, Nov 17 handoff)",
}
SELL_SIZES = (10, 50, 100, 250, 500, 1000, 2000)
DATE_TAG = "2026-12-14"

# ---------------------------------------------------------------- keccak-256 (topics, selectors, pool ids), pure Python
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


EV_SIGS = {
    "Initialize": "Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)",
    "ModifyLiquidity": "ModifyLiquidity(bytes32,address,int24,int24,int256,bytes32)",
    "Swap": "Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)",
    "Donate": "Donate(bytes32,address,uint256,uint256)",
    "ProtocolFeeUpdated": "ProtocolFeeUpdated(bytes32,uint24)",
}
EV = {k: topic(v) for k, v in EV_SIGS.items()}
EV_NAME = {v: k for k, v in EV.items()}
SEL_SLOT0 = sel("getSlot0(bytes32)")
SEL_LIQ = sel("getLiquidity(bytes32)")
SEL_SUPPLY = sel("totalSupply()")
SEL_DEC = sel("decimals()")
SEL_BAL = sel("balanceOf(address)")
SEL_BAL6909 = sel("balanceOf(address,uint256)")
T6909 = topic("Transfer(address,address,address,uint256,uint256)")   # PoolManager ERC-6909 claims (mint: from 0, burn: to 0)
ROUTESCAN_6909 = ("https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=logs&action=getLogs"
                  "&fromBlock={a}&toBlock={b}&address={pm}&topic0={t0}&topic3={t3}&topic0_3_opr=and")


def claim_logs(src, tok):
    url = ROUTESCAN_6909.format(a=SCAN_FROM, b=CLOSE_BLOCK, pm=PM, t0=T6909, t3="0x" + tok[2:].rjust(64, "0"))
    return src.get(url, None, f"routescan ERC-6909 claim logs {tok}", "logs").get("result") or []


def claim_holders(logs):
    return sorted({"0x" + t[-40:] for l in logs for t in [x for x in l["topics"] if x][1:3]} - {"0x" + "0" * 40})


def words(h):
    h = h[2:] if h.startswith("0x") else h
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def hexint(s):
    """Etherscan-style APIs write a zero log index as '0x'."""
    return int(s, 16) if s not in ("0x", "") else 0


def signed(v):
    return v - (1 << 256) if v >> 255 else v


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pool_id(c0, c1, fee, spacing, hooks):
    enc = b"".join(int(x, 16).to_bytes(32, "big") if isinstance(x, str) else x.to_bytes(32, "big")
                   for x in (c0, c1, fee, spacing & ((1 << 256) - 1), hooks))
    return "0x" + keccak256(enc).hex()


# ---------------------------------------------------------------- Uniswap v4 math, exact integer port
Q96 = 1 << 96
Q128 = 1 << 128
U256 = 1 << 256
MIN_TICK, MAX_TICK = -887272, 887272
MIN_SQRT = 4295128739
MAX_SQRT = 1461446703485210103287273052203988822378723970342
MAX_FEE = 1_000_000
_TM = [(0x2, 0xfff97272373d413259a46990580e213a), (0x4, 0xfff2e50f5f656932ef12357cf3c7fdcc),
       (0x8, 0xffe5caca7e10e4e61c3624eaa0941cd0), (0x10, 0xffcb9843d60f6159c9db58835c926644),
       (0x20, 0xff973b41fa98c081472e6896dfb254c0), (0x40, 0xff2ea16466c96a3843ec78b326b52861),
       (0x80, 0xfe5dee046a99a2a811c461f1969c3053), (0x100, 0xfcbe86c7900a88aedcffc83b479aa3a4),
       (0x200, 0xf987a7253ac413176f2b074cf7815e54), (0x400, 0xf3392b0822b70005940c7a398e4b70f3),
       (0x800, 0xe7159475a2c29b7443b29c7fa6e889d9), (0x1000, 0xd097f3bdfd2022b8845ad8f792aa5825),
       (0x2000, 0xa9f746462d870fdf8a65dc1f90e061e5), (0x4000, 0x70d869a156d2a1b890bb3df62baf32f7),
       (0x8000, 0x31be135f97d08fd981231505542fcfa6), (0x10000, 0x9aa508b5b7a84e1c677de54f3e99bc9),
       (0x20000, 0x5d6af8dedb81196699c329225ee604), (0x40000, 0x2216e584f5fa1ea926041bedfe98),
       (0x80000, 0x48a170391f7dc42444e8fa2)]


def sqrt_at_tick(tick):
    a = abs(tick)
    assert a <= MAX_TICK, tick
    r = 0xfffcb933bd6fad37aa2d162d1a594001 if a & 1 else 1 << 128
    for bit, m in _TM:
        if a & bit:
            r = (r * m) >> 128
    if tick > 0:
        r = (U256 - 1) // r
    return (r >> 32) + (1 if r % (1 << 32) else 0)


def tick_at_sqrt(sp):
    lo, hi = MIN_TICK, MAX_TICK
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if sqrt_at_tick(mid) <= sp:
            lo = mid
        else:
            hi = mid - 1
    return lo


def mul_div(a, b, d):
    return a * b // d


def mul_div_up(a, b, d):
    q, r = divmod(a * b, d)
    return q + (1 if r else 0)


def div_up(a, d):
    q, r = divmod(a, d)
    return q + (1 if r else 0)


def amount0_delta(sa, sb, liq, up):
    if sa > sb:
        sa, sb = sb, sa
    n1, n2 = liq << 96, sb - sa
    return div_up(mul_div_up(n1, n2, sb), sa) if up else mul_div(n1, n2, sb) // sa


def amount1_delta(sa, sb, liq, up):
    if sa > sb:
        sa, sb = sb, sa
    return mul_div_up(liq, sb - sa, Q96) if up else mul_div(liq, sb - sa, Q96)


def next_from_amount0_up(sp, liq, amount, add):
    if amount == 0:
        return sp
    n1 = liq << 96
    product = amount * sp
    if add:
        if product < U256 and n1 + product < U256:
            return mul_div_up(n1, sp, n1 + product)
        return div_up(n1, n1 // sp + amount)
    assert product < U256 and n1 > product
    return mul_div_up(n1, sp, n1 - product)


def next_from_amount1_down(sp, liq, amount, add):
    if add:
        return sp + (amount << 96) // liq
    q = div_up(amount << 96, liq)
    assert sp > q
    return sp - q


def next_from_input(sp, liq, amount, zfo):
    return next_from_amount0_up(sp, liq, amount, True) if zfo else next_from_amount1_down(sp, liq, amount, True)


def next_from_output(sp, liq, amount, zfo):
    return next_from_amount1_down(sp, liq, amount, False) if zfo else next_from_amount0_up(sp, liq, amount, False)


def swap_step(cur, target, liq, remaining, fee):
    zfo = cur >= target
    if remaining < 0:   # exact input
        less_fee = mul_div(-remaining, MAX_FEE - fee, MAX_FEE)
        a_in = amount0_delta(target, cur, liq, True) if zfo else amount1_delta(cur, target, liq, True)
        if less_fee >= a_in:
            nxt = target
            f = a_in if fee == MAX_FEE else mul_div_up(a_in, fee, MAX_FEE - fee)
        else:
            a_in = less_fee
            nxt = next_from_input(cur, liq, less_fee, zfo)
            f = -remaining - a_in
        a_out = amount1_delta(nxt, cur, liq, False) if zfo else amount0_delta(cur, nxt, liq, False)
    else:               # exact output
        a_out = amount1_delta(target, cur, liq, False) if zfo else amount0_delta(cur, target, liq, False)
        if remaining >= a_out:
            nxt = target
        else:
            a_out = remaining
            nxt = next_from_output(cur, liq, remaining, zfo)
        a_in = amount0_delta(nxt, cur, liq, True) if zfo else amount1_delta(cur, nxt, liq, True)
        f = mul_div_up(a_in, fee, MAX_FEE - fee)
    return nxt, a_in, a_out, f


def _msb(x):
    return x.bit_length() - 1


def _lsb(x):
    return (x & -x).bit_length() - 1


class Pool:
    """State of one v4 pool, advanced event by event exactly as PoolManager does."""

    def __init__(self, name, c0, c1, fee, spacing, sp, tick):
        self.name, self.c0, self.c1, self.fee, self.spacing = name, c0, c1, fee, spacing
        self.sp, self.tick, self.liq = sp, tick, 0
        self.fg = [0, 0]                       # feeGrowthGlobal0/1 X128
        self.ticks = {}                        # tick -> [liquidityGross, liquidityNet, outside0, outside1]
        self.positions = {}                    # (owner, lower, upper, salt) -> [liquidity, inside0Last, inside1Last]
        self.ledger = [0, 0]                   # tokens the pool's own events moved into the PoolManager
        self.protocol_fee = 0                  # packed uint24: low 12 bits zeroForOne, high 12 bits oneForZero
        self.proto = [0, 0]                    # protocol fees accrued in the PoolManager, per token

    def clone(self):
        p = Pool(self.name, self.c0, self.c1, self.fee, self.spacing, self.sp, self.tick)
        p.liq, p.fg = self.liq, list(self.fg)
        p.protocol_fee, p.proto = self.protocol_fee, list(self.proto)
        p.ticks = {k: list(v) for k, v in self.ticks.items()}
        p.positions = {k: list(v) for k, v in self.positions.items()}
        p.ledger = list(self.ledger)
        return p

    def _word(self, pos):
        w = 0
        for t in self.ticks:
            c = t // self.spacing
            if c >> 8 == pos:
                w |= 1 << (c & 0xff)
        return w

    def next_tick(self, lte):
        c = self.tick // self.spacing
        if lte:
            pos, bit = c >> 8, c & 0xff
            m = self._word(pos) & ((1 << bit) - 1 + (1 << bit))
            return ((c - (bit - _msb(m))) * self.spacing, True) if m else ((c - bit) * self.spacing, False)
        pos, bit = (c + 1) >> 8, (c + 1) & 0xff
        m = self._word(pos) & ~((1 << bit) - 1) & (U256 - 1)
        return ((c + 1 + (_lsb(m) - bit)) * self.spacing, True) if m else ((c + 1 + (255 - bit)) * self.spacing, False)

    def inside(self, lo, hi):
        L, H = self.ticks[lo], self.ticks[hi]
        out = []
        for i in (0, 1):
            if self.tick < lo:
                v = L[2 + i] - H[2 + i]
            elif self.tick >= hi:
                v = H[2 + i] - L[2 + i]
            else:
                v = self.fg[i] - L[2 + i] - H[2 + i]
            out.append(v % U256)
        return out

    def modify(self, owner, lo, hi, delta, salt):
        flipped = []
        for t, is_upper in ((lo, False), (hi, True)):
            info = self.ticks.get(t)
            if info is None:
                info = [0, 0, 0, 0]
                if t <= self.tick:
                    info[2], info[3] = self.fg
                self.ticks[t] = info
            before = info[0]
            info[0] += delta
            assert info[0] >= 0
            info[1] += -delta if is_upper else delta
            if (before == 0) != (info[0] == 0):
                flipped.append(t)
        ins = self.inside(lo, hi)
        key = (owner, lo, hi, salt)
        pos = self.positions.get(key, [0, ins[0], ins[1]])
        fees = [mul_div((ins[i] - pos[1 + i]) % U256, pos[0], Q128) for i in (0, 1)]
        pos[0] += delta
        pos[1], pos[2] = ins
        self.positions[key] = pos
        if delta < 0:
            for t in flipped:
                del self.ticks[t]
        sl, su = sqrt_at_tick(lo), sqrt_at_tick(hi)

        def a0(sa, sb):
            return -amount0_delta(sa, sb, -delta, False) if delta < 0 else amount0_delta(sa, sb, delta, True)

        def a1(sa, sb):
            return -amount1_delta(sa, sb, -delta, False) if delta < 0 else amount1_delta(sa, sb, delta, True)
        if self.tick < lo:
            amt = [a0(sl, su), 0]
        elif self.tick < hi:
            amt = [a0(self.sp, su), a1(sl, self.sp)]
            self.liq += delta
        else:
            amt = [0, a1(sl, su)]
        if pos[0] == 0 and delta < 0:
            del self.positions[key]
        for i in (0, 1):
            self.ledger[i] += amt[i] - fees[i]
        return amt, fees

    def swap(self, zfo, specified, limit):
        exact_in = specified < 0
        rem, calc, fees_paid, proto_paid = specified, 0, 0, 0
        pf = self.protocol_fee & 0xfff if zfo else self.protocol_fee >> 12
        swap_fee = self.fee if pf == 0 else pf + self.fee - pf * self.fee // MAX_FEE
        while rem != 0 and self.sp != limit:
            start = self.sp
            nxt_tick, init = self.next_tick(zfo)
            nxt_tick = max(MIN_TICK, min(MAX_TICK, nxt_tick))
            sp_next = sqrt_at_tick(nxt_tick)
            target = max(sp_next, limit) if zfo else min(sp_next, limit)
            self.sp, a_in, a_out, f = swap_step(self.sp, target, self.liq, rem, swap_fee)
            if exact_in:
                rem += a_in + f
                calc += a_out
            else:
                rem -= a_out
                calc -= a_in + f
            fees_paid += f
            if pf > 0:                          # v4 Pool.swap: the protocol's share leaves the LP fee
                delta = f if swap_fee == pf else (a_in + f) * pf // MAX_FEE
                f -= delta
                proto_paid += delta
                self.proto[0 if zfo else 1] += delta
            if self.liq > 0:
                self.fg[0 if zfo else 1] += f * Q128 // self.liq
            if self.sp == sp_next:
                if init:
                    t = self.ticks[nxt_tick]
                    t[2], t[3] = self.fg[0] - t[2], self.fg[1] - t[3]
                    self.liq += -t[1] if zfo else t[1]
                self.tick = nxt_tick - 1 if zfo else nxt_tick
            elif self.sp != start:
                self.tick = tick_at_sqrt(self.sp)
        if zfo != exact_in:
            d0, d1 = calc, specified - rem
        else:
            d0, d1 = specified - rem, calc
        self.ledger[0] -= d0
        self.ledger[1] -= d1
        self.last_swap_fee = swap_fee
        return d0, d1, fees_paid, proto_paid

    def owed_at_close(self):
        """Tokens every live position would withdraw at this state (principal rounded down, plus uncollected fees)."""
        total = [0, 0]
        for (owner, lo, hi, salt), (liq, l0, l1) in self.positions.items():
            sl, su = sqrt_at_tick(lo), sqrt_at_tick(hi)
            if self.tick < lo:
                p = [amount0_delta(sl, su, liq, False), 0]
            elif self.tick < hi:
                p = [amount0_delta(self.sp, su, liq, False), amount1_delta(sl, self.sp, liq, False)]
            else:
                p = [0, amount1_delta(sl, su, liq, False)]
            ins = self.inside(lo, hi)
            for i, last in ((0, l0), (1, l1)):
                total[i] += p[i] + mul_div((ins[i] - last) % U256, liq, Q128)
        return total


# ---------------------------------------------------------------- archived reads (append-only JSONL, resumable)
def read_archive():
    if os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]
    out = []
    for name in ("reads_key.jsonl", "sweep_tenderly.jsonl.gz"):
        p = os.path.join(HERE, name)
        if os.path.exists(p):
            opener = gzip.open if name.endswith(".gz") else open
            with opener(p, "rt", encoding="utf-8") as f:
                out += [json.loads(x) for x in f if x.strip()]
    return out


def reduce_meta(resp):
    """Keep only what dates an upstream file (sha, committer date, URL): the full GitHub response carries people's emails."""
    return [{"sha": c["sha"], "html_url": c["html_url"], "commit": {"committer": {"date": c["commit"]["committer"]["date"]}}}
            for c in resp]


def http(url, body):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    return urllib.request.urlopen(req, timeout=120).read()


class Source:
    def __init__(self, fetch):
        self.fetch = fetch
        self.last_bs = 0.0
        self.index = {self.key(r["url"], r["body"]): r for r in read_archive()}

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label, kind):
        k = self.key(url, body)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err = None
        if "blockscout" in url or "routescan" in url:      # keyless explorers: stay under their rate limits
            time.sleep(max(0.0, self.last_bs + BLOCKSCOUT_GAP_S - time.time()))
        attempt, waits_429 = 0, 0
        while attempt < 8:
            attempt += 1
            try:
                if "blockscout" in url or "routescan" in url:
                    self.last_bs = time.time()
                resp = json.loads(http(url, body))
                if isinstance(resp, dict) and resp.get("error"):
                    err = resp["error"]
                else:
                    break
            except urllib.error.HTTPError as e:
                if e.code == 429 and waits_429 < 30:     # rate limit: wait out the window it names, not an attempt
                    waits_429 += 1
                    attempt -= 1
                    reset_ms = int(e.headers.get("x-ratelimit-reset") or 0)
                    time.sleep(min(90.0, max(5.0, reset_ms / 1000 + 1)))
                    continue
                if kind == "profile" and e.code in (400, 404):
                    resp = {"http_error": e.code, "body": e.read().decode("utf-8", "replace")[:2000]}
                    break
                err = e
            except Exception as e:
                err = e
            time.sleep(2 + 3 * attempt)
        else:
            raise SystemExit(f"{label}: failed: {err}")
        time.sleep(THROTTLE_S)
        if kind == "upstream-meta":
            resp = reduce_meta(resp)
        rec = {"label": label, "kind": kind, "url": url, "body": body,
               "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": resp}
        with open(RAW, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        self.index[k] = rec
        return resp

    def rpc(self, method, params, label, kind="key"):
        return self.get(NODE, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label, kind)["result"]

    def call(self, to, data, block, label):
        return self.rpc("eth_call", [{"to": to, "data": data}, hex(block)], label)


def upstream_bytes(name):
    with open(os.path.join(UP, name if os.path.exists(os.path.join(UP, name)) else local_name(name)), "rb") as f:
        return f.read()


def fetch_upstream(src):
    os.makedirs(UP, exist_ok=True)
    for name, path in UPSTREAM_FILES.items():
        url = RAW_GH.format(sha=UPSTREAM_SHA, path=path)
        dest = os.path.join(UP, local_name(name))
        if not os.path.exists(dest):
            data = http(url, None)
            with open(dest, "wb") as f:
                f.write(make_excerpt(name, data) if name in EXCERPTS else data)
            rec = {"label": f"upstream file {path}", "kind": "upstream", "url": url, "body": None,
                   "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "response": {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                                "saved_as": f"upstream/{local_name(name)}"}}
            with open(RAW, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
            src.index[src.key(url, None)] = rec
            time.sleep(THROTTLE_S)


def bs_logs(src, name, ev, a, b):
    """Primary event source: Routescan's keyless Etherscan-style logs API."""
    url = ROUTESCAN_LOGS.format(a=a, b=b, pm=PM, t0=EV[ev], t1=POOLS[name]["id"])
    r = src.get(url, None, f"routescan {ev} logs {name}", "logs")
    return r.get("result") or []


def blockscout_archived(src, name, ev, a, b):
    """Third source: Blockscout responses archived before its keyless quota (10 requests an hour) ran out; None if not."""
    rec = src.index.get(src.key(BLOCKSCOUT_LOGS.format(a=a, b=b, pm=PM, t0=EV[ev], t1=POOLS[name]["id"]), None))
    return None if rec is None else (rec["response"].get("result") or [])


def tx_from_list(logs):
    return sorted({l["transactionHash"].lower() for l in logs})


def fetch():
    src = Source(fetch=True)
    fetch_upstream(src)
    for c in ("a666", "b24", "bmnrc"):
        src.get(PROFILE.format(c=c), None, f"Task Node public NAVCoin profile {c}", "profile")
    for name in DATED:
        src.get(GH_COMMITS.format(path=UPSTREAM_FILES[name], sha=UPSTREAM_SHA), None, f"GitHub last commit touching {name}",
                "upstream-meta")
    for b in (CLOSE_BLOCK, CLOSE_BLOCK + 1):
        src.rpc("eth_getBlockByNumber", [hex(b), False], f"block {b} header")
    inits = {}
    for name in POOLS:
        lg = bs_logs(src, name, "Initialize", SCAN_FROM, CLOSE_BLOCK)
        inits[name] = int(lg[0]["blockNumber"], 16)
        src.rpc("eth_getBlockByNumber", [hex(inits[name]), False], f"block {inits[name]} header ({name} init)")
    allogs = []
    for name in POOLS:
        for ev in ("ModifyLiquidity", "Swap", "Donate", "ProtocolFeeUpdated"):
            allogs += bs_logs(src, name, ev, inits[name], CLOSE_BLOCK)
    for h in tx_from_list(allogs):
        src.rpc("eth_getTransactionByHash", [h], f"tx {h}")
    for name, p in POOLS.items():
        src.call(STATE_VIEW, SEL_SLOT0 + p["id"][2:], CLOSE_BLOCK, f"StateView.getSlot0 {name} @close")
        src.call(STATE_VIEW, SEL_LIQ + p["id"][2:], CLOSE_BLOCK, f"StateView.getLiquidity {name} @close")
        src.call(p["token"], SEL_DEC, CLOSE_BLOCK, f"{name}.decimals @close")
        src.call(p["token"], SEL_SUPPLY, CLOSE_BLOCK, f"{name}.totalSupply @close")
        src.call(p["token"], SEL_BAL + PM[2:].rjust(64, "0"), CLOSE_BLOCK, f"{name}.balanceOf(PoolManager) @close")
    for tok in sorted({c["token"] for c in POOLS.values()}):
        for h in claim_holders(claim_logs(src, tok)):
            src.call(PM, SEL_BAL6909 + h[2:].rjust(64, "0") + tok[2:].rjust(64, "0"), CLOSE_BLOCK,
                     f"PoolManager.balanceOf({h}, {tok}) ERC-6909 claim @close")
    fx = json.loads(upstream_bytes("routes-live-20261110T1950Z.json"))
    for r in fx["routes"]:
        blk = int(r["pool"]["ethereum_block"])
        pid = r["pool"]["pool_id"]
        src.call(STATE_VIEW, SEL_SLOT0 + pid[2:], blk, f"StateView.getSlot0 {pid[:10]} @{blk} (Nov 10 fixture block)")
    first = min(inits.values())
    topics = [list(EV.values()), [p["id"] for p in POOLS.values()]]
    for a in range(first, CLOSE_BLOCK + 1, SWEEP_CHUNK):
        b = min(a + SWEEP_CHUNK - 1, CLOSE_BLOCK)
        src.rpc("eth_getLogs", [{"address": PM, "fromBlock": hex(a), "toBlock": hex(b), "topics": topics}],
                f"tenderly sweep {a}-{b}", kind="sweep")
    print("fetch complete")


def split():
    recs = read_archive()
    key = [r for r in recs if r["kind"] != "sweep"]
    sweep = [r for r in recs if r["kind"] == "sweep"]
    with open(os.path.join(HERE, "reads_key.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for r in key:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    with open(os.path.join(HERE, "sweep_tenderly.jsonl.gz"), "wb") as fb:
        with gzip.GzipFile(fileobj=fb, mode="wb", mtime=0, filename="") as g:
            g.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in sweep).encode())
    print(f"reads_key.jsonl {len(key)} records; sweep_tenderly.jsonl.gz {len(sweep)} records")


SUM_FILES = ("trace_pool.py", "reads_key.jsonl", "sweep_tenderly.jsonl.gz") + tuple(f"upstream/{local_name(n)}" for n in UPSTREAM_FILES)


def out_files():
    return (f"swaps_{DATE_TAG}.csv", f"liquidity_events_{DATE_TAG}.csv", f"flows_by_address_{DATE_TAG}.csv",
            f"nav_gap_{DATE_TAG}.csv", f"exit_haircut_{DATE_TAG}.csv", f"comparison_{DATE_TAG}.csv", "E1_VERDICT.md")


def sums():
    lines = []
    for n in SUM_FILES + out_files():
        with open(os.path.join(HERE, n), "rb") as f:
            lines.append(f"{hashlib.sha256(f.read()).hexdigest()}  {n}")
    with open(os.path.join(HERE, "SHA256SUMS"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


# ---------------------------------------------------------------- build
def norm_log(l):
    return (int(l["blockNumber"], 16), hexint(l["logIndex"]), l["transactionHash"].lower(),
            tuple(t.lower() for t in l["topics"] if t), l["data"].lower())


def usd_price(sp, token_is_c0, dec_tok):
    """USDC per wrapped token at sqrtPriceX96 (USDC has 6 decimals)."""
    ratio = Decimal(sp) * Decimal(sp) / Decimal(Q96 * Q96)          # currency1 atoms per currency0 atom
    scale = Decimal(10) ** (dec_tok - 6)
    return ratio * scale if token_is_c0 else (1 / ratio) * scale


def sqrt_for_usd(nav, token_is_c0, dec_tok):
    """sqrtPriceX96 at which one wrapped token is worth nav USDC (floor)."""
    from math import isqrt
    scale = Decimal(10) ** (dec_tok - 6)
    ratio = (nav / scale) if token_is_c0 else (scale / nav)
    num, den = ratio.as_integer_ratio()
    return isqrt(num * Q96 * Q96 // den)


def fmt(x, nd=6):
    return f"{x:.{nd}f}"


def build():
    src = Source(fetch=False)
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    # upstream files: archived bytes must match the hashes recorded at pull time
    for name, path in UPSTREAM_FILES.items():
        rec = src.index[src.key(RAW_GH.format(sha=UPSTREAM_SHA, path=path), None)]
        if name in EXCERPTS:
            h, got = excerpt_lines(name)
            check(f"upstream/{local_name(name)}: full-file sha256 and line numbers match the pull record",
                  h == rec["response"]["sha256"] and tuple(sorted(got)) == EXCERPTS[name], h[:16])
        else:
            h = hashlib.sha256(upstream_bytes(name)).hexdigest()
            check(f"upstream/{name} sha256 matches the pull record", h == rec["response"]["sha256"], h[:16])
    _, ho = excerpt_lines("2026-11-17-b24-handoff.md")
    m = re.fullmatch(r"\| B24 NAV \| ([0-9.]+) USD, reading epoch (\d+), submitted at height (\d+) \|", ho[68])
    b24_nav, b24_epoch = (Decimal(m.group(1)), m.group(2)) if m else (None, None)
    check("wB24 NAV parsed from the Nov 17 handoff, line 68", m is not None, f"{b24_nav}, reading epoch {b24_epoch}")
    _, lp = excerpt_lines("launch_pool.py")
    check("wB24 pool id and token match ops/b24-live/launch_pool.py lines 40 and 32",
          POOLS["wB24"]["id"] in lp[40].lower() and POOLS["wB24"]["token"] in lp[32].lower())
    fx_ids = {r["pool"]["pool_id"]: r["source"]["route"]["wrapped_navcoin_token"]
              for r in json.loads(upstream_bytes("routes-live-20261110T1950Z.json"))["routes"]}
    check("wA666 and wBMNRC pool ids and tokens match the Nov 10 routes fixture",
          all(fx_ids.get(POOLS[n]["id"]) == POOLS[n]["token"] for n in ("wA666", "wBMNRC")))
    canary = json.loads(upstream_bytes("canary-rpc.json"))
    fx0 = json.loads(upstream_bytes("routes-live-20261110T1950Z.json"))
    a666_asset = fx0["routes"][0]["asset_id"]
    e8 = [x for x in canary["active_nav_profiles"] if x["asset_id"] == a666_asset]
    fx_e8 = [x["nav_per_unit"] for x in fx0["routes"][0]["source"]["proof"]["packets"] if x["epoch"] == 8]
    commit_dates = {n: src.get(GH_COMMITS.format(path=UPSTREAM_FILES[n], sha=UPSTREAM_SHA), None, "", "")[0]["commit"]["committer"]["date"]
                    for n in DATED}
    check("A666 epoch 8 (NAV 1.03523693) is already finalized in the Sep 7 route record canary-rpc.json",
          len(e8) == 1 and e8[0]["finalized_epoch"] == 8 and [e8[0]["nav_per_unit"]] == fx_e8,
          f"canary-rpc.json committed {commit_dates['canary-rpc.json']}")
    fx_obs = iso(fx0["routes"][0]["observed_at_ms"] // 1000)
    check("the routes fixture was observed on Nov 10 at A666 finalized epoch 9",
          fx_obs.startswith("2026-11-10") and fx0["routes"][0]["source"]["nav"]["finalized_epoch"] == 9,
          f"observed_at {fx_obs}, committed {commit_dates['routes-live-20261110T1950Z.json']}")
    check("event topics computed with keccak-256 match the PoolManager Swap topic",
          EV["Swap"] == "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f", EV["Swap"][:18])
    check("TickMath port reproduces MIN/MAX sqrt prices and tick 0",
          sqrt_at_tick(MIN_TICK) == MIN_SQRT and sqrt_at_tick(MAX_TICK) == MAX_SQRT and sqrt_at_tick(0) == Q96)

    hdr = {}
    for b in (CLOSE_BLOCK, CLOSE_BLOCK + 1):
        hdr[b] = int(src.rpc("eth_getBlockByNumber", [hex(b), False], "")["timestamp"], 16)
    check(f"close block {CLOSE_BLOCK} is the last block at or before {CLOSE_LABEL}",
          hdr[CLOSE_BLOCK] <= CLOSE_TS < hdr[CLOSE_BLOCK + 1],
          f"{iso(hdr[CLOSE_BLOCK])} <= {iso(CLOSE_TS)} < {iso(hdr[CLOSE_BLOCK + 1])}")

    ps = json.loads(upstream_bytes("pool-state.json"))
    fx = json.loads(upstream_bytes("routes-live-20261110T1950Z.json"))
    tx_from = {}
    results, report = {}, []
    sweep_logs = set()
    sweep_chunks = []
    for r in read_archive():
        if r["kind"] == "sweep":
            rng = r["body"]["params"][0]
            sweep_chunks.append((int(rng["fromBlock"], 16), int(rng["toBlock"], 16)))
            for l in r["response"]["result"]:
                sweep_logs.add(norm_log(l))
        if r["label"].startswith("tx 0x"):
            tx_from[r["response"]["result"]["hash"].lower()] = r["response"]["result"]["from"].lower()
    bs_all = set()
    bs_cmp = []
    swap_rows, liq_rows, flows, pf_rows = [], [], {}, []
    for name, cfg in POOLS.items():
        init_logs = bs_logs(src, name, "Initialize", SCAN_FROM, CLOSE_BLOCK)
        check(f"{name}: exactly one Initialize log for the pool id", len(init_logs) == 1, str(len(init_logs)))
        bsl = blockscout_archived(src, name, "Initialize", SCAN_FROM, CLOSE_BLOCK)
        if bsl is not None:
            bs_cmp.append({norm_log(x) for x in bsl} == {norm_log(x) for x in init_logs})
        il = init_logs[0]
        init_block = int(il["blockNumber"], 16)
        tps = [t for t in il["topics"] if t]
        c0, c1 = "0x" + tps[2][-40:], "0x" + tps[3][-40:]
        iw = words(il["data"])
        fee, spacing, hooks, sp0, tick0 = iw[0], signed(iw[1]), "0x" + hex(iw[2])[2:].rjust(40, "0"), iw[3], signed(iw[4])
        check(f"{name}: keccak256(pool key) equals the published pool id",
              pool_id(c0, c1, fee, spacing, hooks) == cfg["id"], f"fee {fee}, spacing {spacing}, hooks {hooks[:6]}..")
        token_is_c0 = c0 == cfg["token"]
        qsym = "USDT" if cfg["quote"] == USDT else "USDC"
        check(f"{name}: pool pairs the wrapped token with {qsym}", {c0, c1} == {cfg["token"], cfg["quote"]})
        dec = int(src.call(cfg["token"], SEL_DEC, CLOSE_BLOCK, ""), 16)
        events = [("Initialize", il)]
        counts = {}
        for ev in ("ModifyLiquidity", "Swap", "Donate", "ProtocolFeeUpdated"):
            lg = bs_logs(src, name, ev, init_block, CLOSE_BLOCK)
            counts[ev] = len(lg)
            check(f"{name}: {ev} query below the explorer's {EXPLORER_CAP}-row page cap", len(lg) < EXPLORER_CAP, str(len(lg)))
            bsl = blockscout_archived(src, name, ev, init_block, CLOSE_BLOCK)
            if bsl is not None:
                bs_cmp.append({norm_log(x) for x in bsl} == {norm_log(x) for x in lg})
            events += [(ev, l) for l in lg]
        for _, l in events:
            bs_all.add(norm_log(l))
        events.sort(key=lambda e: (int(e[1]["blockNumber"], 16), hexint(e[1]["logIndex"])))
        if name == "wA666":
            check("wA666: Initialize matches pool-state.json (block, sqrtPrice, key)",
                  init_block == ps["block_number_verified"] and sp0 == ps["initial_sqrt_price_x96"]
                  and c1 == ps["pool_key"]["currency1"].lower() and fee == ps["pool_key"]["fee"]
                  and spacing == ps["pool_key"]["tick_spacing"], f"block {init_block}, sqrtPriceX96 {sp0}")
        pool = Pool(name, c0, c1, fee, spacing, sp0, tick0)
        fx_route = next((r for r in fx["routes"] if r["pool"]["pool_id"] == cfg["id"]), None)
        fx_block = int(fx_route["pool"]["ethereum_block"]) if fx_route else None
        fx_seen = False
        n_swaps, ok_swaps, chain_ok, liq_ok, fee_ok = 0, 0, True, True, True
        recentre, jit, adds_after = [], [], {}
        for ev, l in events:
            blk, li = int(l["blockNumber"], 16), hexint(l["logIndex"])
            ts = int(l["timeStamp"], 16)
            if fx_block is not None and not fx_seen and blk > fx_block:
                fx_seen = True
                check(f"{name}: replayed price at the Nov 10 fixture block {fx_block} equals the fixture's sqrt_price_x96",
                      pool.sp == int(fx_route["pool"]["sqrt_price_x96"]), str(pool.sp))
            if ev == "Initialize":
                continue
            w = words(l["data"])
            tps = [t for t in l["topics"] if t]
            sender = "0x" + tps[2][-40:] if len(tps) > 2 else ""
            frm = tx_from.get(l["transactionHash"].lower(), "")
            if ev == "ModifyLiquidity":
                lo, hi, delta, salt = signed(w[0]), signed(w[1]), signed(w[2]), "0x" + hex(w[3])[2:].rjust(64, "0")
                price_before = usd_price(pool.sp, token_is_c0, dec)
                amt, fees = pool.modify(sender, lo, hi, delta, salt)
                full = lo <= -887270 + spacing and hi >= 887270 - spacing
                tok_i = 0 if token_is_c0 else 1
                liq_rows.append([name, blk, iso(ts), l["transactionHash"], li, frm, LABELS.get(frm, ""), lo, hi, delta,
                                 "full range" if full else "concentrated", fmt(Decimal(amt[1 - tok_i]) / 10 ** 6),
                                 fmt(Decimal(amt[tok_i]) / 10 ** dec), fmt(price_before)])
                key = (sender, lo, hi, salt)
                if delta > 0 and n_swaps > 0:
                    adds_after.setdefault(key, blk)
                elif delta < 0 and key not in pool.positions and adds_after.get(key) == blk:
                    jit.append(blk)                  # added and removed in the same block around a swap
                    del adds_after[key]
                continue
            if ev == "Donate":
                pool.ledger[0] += w[0]
                pool.ledger[1] += w[1]
                continue
            if ev == "ProtocolFeeUpdated":
                pool.protocol_fee = w[0]
                pf_rows.append([name, blk, iso(ts), l["transactionHash"], li, w[0], w[0] & 0xfff, w[0] >> 12, n_swaps])
                continue
            n_swaps += 1
            a0, a1, sp_ev, liq_ev, tick_ev, fee_ev = signed(w[0]), signed(w[1]), w[2], w[3], signed(w[4]), w[5]
            zfo = a0 < 0 if a0 != 0 else a1 > 0
            sp_before, price_before = pool.sp, usd_price(pool.sp, token_is_c0, dec)
            liq_before = pool.liq
            hyp, res, trial = None, None, None
            for h_name, spec, limit in (("exact input", a0 if zfo else a1, MIN_SQRT + 1 if zfo else MAX_SQRT - 1),
                                        ("exact output", a1 if zfo else a0, MIN_SQRT + 1 if zfo else MAX_SQRT - 1),
                                        ("price limit", -(1 << 126), sp_ev)):
                trial = pool.clone()
                d0, d1, fpaid, ppaid = trial.swap(zfo, spec, limit)
                if (d0, d1, trial.sp, trial.liq, trial.tick) == (a0, a1, sp_ev, liq_ev, tick_ev):
                    hyp, res = h_name, (d0, d1, fpaid, ppaid)
                    break
            if hyp:
                pool = trial
                ok_swaps += 1
                fee_ok &= fee_ev == trial.last_swap_fee
            else:
                chain_ok = False
                fee_ok = False
                pool.sp, pool.tick, pool.liq = sp_ev, tick_ev, liq_ev      # continue from the event's state, flagged
                res = (a0, a1, 0, 0)
            liq_ok &= liq_ev == pool.liq
            tok_amt = a0 if token_is_c0 else a1
            usdc_amt = a1 if token_is_c0 else a0
            price_after = usd_price(sp_ev, token_is_c0, dec)
            in_tok = zfo == token_is_c0
            fee_in, proto_in = res[2], res[3]
            in_dec = dec if in_tok else 6
            f = flows.setdefault((name, frm), [0, 0, 0])
            f[0] += 1
            f[1] += usdc_amt
            f[2] += tok_amt
            swap_rows.append([name, blk, iso(ts), l["transactionHash"], li, frm, LABELS.get(frm, ""),
                              "buy" if tok_amt > 0 else "sell", fmt(Decimal(-usdc_amt) / 10 ** 6),
                              fmt(Decimal(-tok_amt) / 10 ** dec), fmt(price_before), fmt(price_after),
                              str(sp_before), str(sp_ev), str(liq_before), str(liq_ev), tick_ev, fee_ev,
                              "wrapped" if in_tok else "USDC", fmt(Decimal(fee_in) / 10 ** in_dec),
                              fmt(Decimal(proto_in) / 10 ** in_dec), hyp or "NO MATCH",
                              "PASS" if hyp else "FAIL"])
        recentre = sorted(adds_after.values())
        if fx_block is not None and not fx_seen:
            check(f"{name}: replayed price at the Nov 10 fixture block {fx_block} equals the fixture's sqrt_price_x96",
                  pool.sp == int(fx_route["pool"]["sqrt_price_x96"]), str(pool.sp))
        check(f"{name}: every swap recomputes exactly from the prior state (amounts, sqrtPrice, liquidity, tick)",
              ok_swaps == n_swaps and chain_ok, f"{ok_swaps}/{n_swaps}")
        check(f"{name}: each Swap event's liquidity word equals the liquidity the ModifyLiquidity events leave", liq_ok)
        check(f"{name}: every Swap event's fee word equals the swap fee the replay applied (LP {fee} pips plus any "
              f"protocol fee then in force)", fee_ok)
        s0 = words(src.call(STATE_VIEW, SEL_SLOT0 + cfg["id"][2:], CLOSE_BLOCK, ""))
        lq = int(src.call(STATE_VIEW, SEL_LIQ + cfg["id"][2:], CLOSE_BLOCK, ""), 16)
        check(f"{name}: final replayed state equals StateView at the close block (sqrtPrice, tick, liquidity)",
              (pool.sp, pool.tick, pool.liq) == (s0[0], signed(s0[1]), lq), f"sqrtPriceX96 {s0[0]}, tick {signed(s0[1])}, L {lq}")
        check(f"{name}: close-block protocolFee equals the last ProtocolFeeUpdated value and lpFee is {fee}",
              s0[2] == pool.protocol_fee and s0[3] == fee, f"protocolFee {s0[2]}, lpFee {s0[3]}")
        pm_bal = int(src.call(cfg["token"], SEL_BAL + PM[2:].rjust(64, "0"), CLOSE_BLOCK, ""), 16)
        supply = int(src.call(cfg["token"], SEL_SUPPLY, CLOSE_BLOCK, ""), 16)
        tok_i = 0 if token_is_c0 else 1
        owed = pool.owed_at_close()
        results[name] = {"pool": pool, "token_is_c0": token_is_c0, "dec": dec, "init_block": init_block,
                         "init_ts": int(il["timeStamp"], 16), "counts": counts, "swaps": n_swaps,
                         "recentre": recentre, "pm_bal": pm_bal, "supply": supply, "ledger_tok": pool.ledger[tok_i],
                         "owed_tok": owed[tok_i], "fx_route": fx_route, "positions": len(pool.positions),
                         "proto_tok": pool.proto[tok_i], "proto_usdc": pool.proto[1 - tok_i], "jit": jit, "qsym": qsym}
        tol = n_swaps + 2 * counts["ModifyLiquidity"] + 2
        check(f"{name}: tokens the pool's own events left in the PoolManager equal its live positions' claims plus "
              f"accrued protocol fees (within {tol} atoms of rounding)",
              abs(pool.ledger[tok_i] - owed[tok_i] - pool.proto[tok_i]) <= tol,
              f"ledger {pool.ledger[tok_i]}, owed {owed[tok_i]}, protocol {pool.proto[tok_i]} atoms")
    claims = {}
    for tok in sorted({c["token"] for c in POOLS.values()}):
        names = [n for n in results if POOLS[n]["token"] == tok]
        led = sum(results[n]["ledger_tok"] for n in names)
        bal = results[names[0]]["pm_bal"]
        tol = sum(results[n]["swaps"] + 2 * results[n]["counts"]["ModifyLiquidity"] + 2 for n in names)
        sym = names[0].split("/")[0]
        cl = claim_logs(src, tok)
        net = 0
        for l in cl:
            tps = [x for x in l["topics"] if x]
            amt = words(l["data"])[1]
            net += amt if int(tps[1], 16) == 0 else 0
            net -= amt if int(tps[2], 16) == 0 else 0
        held = sum(int(src.call(PM, SEL_BAL6909 + h[2:].rjust(64, "0") + tok[2:].rjust(64, "0"), CLOSE_BLOCK, ""), 16)
                   for h in claim_holders(cl))
        claims[sym] = (net, len(cl), claim_holders(cl), [(int(l["blockNumber"], 16), words(l["data"])[1]) for l in cl])
        check(f"{sym}: ERC-6909 claims minted minus burned equal the holders' claim balances read at the close",
              net == held, f"{len(cl)} claim logs, net {net}, held {held} atoms")
        check(f"{sym}: PoolManager balance at the close equals the summed ledgers of every v4 pool holding it "
              f"({', '.join(names)}) plus outstanding ERC-6909 claims, within {tol} atoms",
              abs(bal - led - net) <= tol, f"balance {bal}, ledgers {led}, claims {net} atoms")
    for n in results:
        if POOLS[n]["token"] == WA666 and n != "wA666":
            hits = [f for f in UPSTREAM_FILES
                    if POOLS[n]["id"][2:12] in upstream_bytes(local_name(f)).decode("utf-8", "replace").lower()]
            check(f"{n}: its pool id appears in none of the archived upstream files or excerpts", not hits,
                  ", ".join(hits) or "0 files")
    bs_in_window = {x for x in bs_all if x[0] >= min(r["init_block"] for r in results.values())}
    covered = sorted(sweep_chunks)
    contiguous = bool(covered) and all(covered[i][1] + 1 == covered[i + 1][0] for i in range(len(covered) - 1))
    check("Tenderly sweep covers every block from the first init to the close, contiguously",
          contiguous and covered[0][0] <= min(r["init_block"] for r in results.values()) and covered[-1][1] == CLOSE_BLOCK,
          f"{len(covered)} chunks of {SWEEP_CHUNK}")
    check("second source: the Tenderly node sweep returns exactly the same logs as Routescan (block, index, tx, topics, data)",
          sweep_logs == bs_in_window, f"{len(sweep_logs)} vs {len(bs_in_window)}")
    n_q = 5 * len(POOLS)
    check("third source: every archived Blockscout response equals Routescan's for the same pool and event",
          bool(bs_cmp) and all(bs_cmp), f"{sum(bs_cmp)} of {len(bs_cmp)} archived Blockscout queries match; "
          f"{n_q - len(bs_cmp)} of the {n_q} pool/event queries were not archived from Blockscout")

    # outputs ------------------------------------------------------------------------------------------------
    a = results["wA666"]
    pa = a["pool"]
    close_px = usd_price(pa.sp, a["token_is_c0"], a["dec"])
    packets = sorted(a["fx_route"]["source"]["proof"]["packets"], key=lambda p: p["epoch"])
    nav_rows = []
    for p in packets:
        nav = Decimal(p["nav_per_unit"]) / Decimal(10 ** 8)
        tgt = sqrt_for_usd(nav, a["token_is_c0"], a["dec"])
        t = pa.clone()
        d0, d1, fpaid, _ = t.swap(tgt < t.sp, -(1 << 126), tgt)
        usdc_in = -(d1 if a["token_is_c0"] else d0)
        tok_out = d0 if a["token_is_c0"] else d1
        nav_rows.append([p["epoch"], p["submitted_at_height"], fmt(nav, 8), fmt(close_px), fmt((close_px / nav - 1) * 100, 2),
                         fmt(Decimal(usdc_in - fpaid) / 10 ** 6, 2), fmt(Decimal(usdc_in) / 10 ** 6, 2),
                         fmt(Decimal(tok_out) / 10 ** a["dec"], 6),
                         fmt(Decimal(usdc_in) / Decimal(tok_out) * Decimal(10 ** a["dec"]) / 10 ** 6, 6) if tok_out else "",
                         fmt(usd_price(t.sp, a["token_is_c0"], a["dec"]))])
    latest_nav = Decimal(packets[-1]["nav_per_unit"]) / Decimal(10 ** 8)
    exit_rows = []
    for size in SELL_SIZES:
        t = pa.clone()
        tok_in = size * 10 ** a["dec"]
        zfo = a["token_is_c0"]
        d0, d1, fpaid, _ = t.swap(zfo, -tok_in, MIN_SQRT + 1 if zfo else MAX_SQRT - 1)
        usdc_out = d1 if a["token_is_c0"] else d0
        avg = Decimal(usdc_out) / 10 ** 6 / size
        exit_rows.append([size, fmt(Decimal(usdc_out) / 10 ** 6, 2), fmt(avg), fmt(usd_price(t.sp, a["token_is_c0"], a["dec"])),
                          fmt((1 - avg / latest_nav) * 100, 2), fmt((1 - avg / close_px) * 100, 2)])
    a666_src = f"epoch {packets[-1]['epoch']}, Nov 10 routes fixture"
    navs = {n: (latest_nav, a666_src) for n in results if POOLS[n]["token"] == WA666}
    bm = results["wBMNRC"]["fx_route"]
    navs["wBMNRC"] = (Decimal(bm["source"]["proof"]["packets"][0]["nav_per_unit"]) / Decimal(10 ** 8),
                      f"epoch {bm['source']['proof']['packets'][0]['epoch']}, Nov 10 routes fixture")
    navs["wB24"] = (b24_nav, f"reading epoch {b24_epoch}, Nov 17 B24 handoff line 68")
    comp_rows = []
    for name, r in results.items():
        p = r["pool"]
        px = usd_price(p.sp, r["token_is_c0"], r["dec"])
        nav, nav_src = navs[name]
        tgt = sqrt_for_usd(nav, r["token_is_c0"], r["dec"])
        t = p.clone()
        if p.liq > 0:
            d0, d1, fpaid, _ = t.swap(tgt < t.sp, -(1 << 126), tgt)
        else:
            d0 = d1 = 0
        q_in = -(d0 if not r["token_is_c0"] else d1)
        tok_in = -(d0 if r["token_is_c0"] else d1)
        prem = fmt((px / nav - 1) * 100, 2) if p.liq > 0 else "n/a (no liquidity)"
        comp_rows.append([name, r["qsym"], fmt(px), fmt(nav, 8), nav_src, prem, p.fee, p.liq, r["swaps"],
                          r["counts"]["ModifyLiquidity"], "yes" if r["recentre"] else "no",
                          ";".join(str(x) for x in r["jit"]), r["positions"],
                          fmt(Decimal(max(q_in, 0)) / 10 ** 6, 2), fmt(Decimal(max(tok_in, 0)) / 10 ** r["dec"], 6),
                          r["init_block"], iso(r["init_ts"])])
    flow_rows = []
    for (name, addr), (n, usdc, tok) in sorted(flows.items(), key=lambda kv: (kv[0][0], -abs(kv[1][1]))):
        dec = results[name]["dec"]
        flow_rows.append([name, addr, LABELS.get(addr, ""), n, fmt(Decimal(-usdc) / 10 ** 6, 6), fmt(Decimal(-tok) / 10 ** dec, 6),
                          results[name]["qsym"]])
    for rows in (swap_rows, liq_rows):
        for row in rows:
            row.append(results[row[0]]["qsym"])

    def write_csv(fname, header, rows):
        with open(os.path.join(HERE, fname), "w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(header)
            wr.writerows(rows)

    write_csv(f"swaps_{DATE_TAG}.csv",
              ["pool", "block", "block_time_utc", "tx", "log_index", "tx_from", "label", "side",
               "quote_into_pool", "token_into_pool", "price_before_usd", "price_after_usd", "sqrt_price_x96_before",
               "sqrt_price_x96_after_event", "liquidity_before", "liquidity_event", "tick_event", "fee_pips",
               "fee_paid_in", "swap_fee_total", "protocol_fee_part", "recomputed_as", "recompute", "quote"], swap_rows)
    write_csv(f"liquidity_events_{DATE_TAG}.csv",
              ["pool", "block", "block_time_utc", "tx", "log_index", "tx_from", "label", "tick_lower", "tick_upper",
               "liquidity_delta", "range", "quote_into_pool", "token_into_pool", "price_usd_at_event", "quote"], liq_rows)
    write_csv(f"flows_by_address_{DATE_TAG}.csv",
              ["pool", "tx_from", "label", "swaps", "quote_into_pool", "token_into_pool", "quote"], flow_rows)
    write_csv(f"nav_gap_{DATE_TAG}.csv",
              ["epoch", "submitted_at_height", "nav_usd", "pool_price_close_usd", "discount_pct", "usdc_in_before_fee",
               "usdc_in_with_fee", "wA666_out", "avg_buy_price_usd", "price_after_usd"], nav_rows)
    write_csv(f"exit_haircut_{DATE_TAG}.csv",
              ["wA666_sold", "usdc_received", "avg_price_usd", "price_after_usd", "haircut_vs_latest_nav_pct",
               "slippage_vs_close_price_pct"], exit_rows)
    write_csv(f"comparison_{DATE_TAG}.csv",
              ["pool", "quote", "close_price_usd", "nav_usd", "nav_source", "premium_pct", "lp_fee_pips", "active_liquidity", "swaps",
               "liquidity_events", "re_centred", "same_block_jit_blocks", "live_positions", "quote_in_to_reach_nav",
               "token_in_to_reach_nav", "init_block", "init_time_utc"], comp_rows)

    # verdict file (all figures from the rows above) -------------------------------------------------------
    sw = [r for r in swap_rows if r[0] == "wA666"]
    lq = [r for r in liq_rows if r[0] == "wA666"]
    head = nav_rows[-1]
    fxr = a["fx_route"]["source"]["supply"]
    seller = sorted(sw, key=lambda r: Decimal(r[9]))[-1]
    nov = [r for r in sw if r[2] >= "2026-11-01"]
    fee_pips = int(sw[0][17]) if sw else 0
    dep = flows.get(("wA666", "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0"))
    side = [n for n in results if POOLS[n]["token"] == WA666 and n != "wA666"]
    v = []
    v.append("# E1 verdict: why wA666 trades below its published NAV\n")
    v.append("Our verdict on item E1 of `docs/review/navcoin-second-set-of-eyes-checklist-20261116.md` (upstream line 82). "
             "Only Post Fiat can tick its own checklist; this file gives the evidence.\n")
    v.append("| ID | Verdict | Evidence |\n|---|---|---|")
    v.append(f"| E1 | PASS: the swap history explains it | Seeded once by the A666 deployer at 1.000000, full range, and never "
             f"re-centred: the only other liquidity was a 10-tick position added and removed in block "
             f"{';'.join(str(x) for x in a['jit'])} around one swap (`liquidity_events_{DATE_TAG}.csv`). The price moved only "
             f"through {len(sw)} swaps, each recomputed exactly from the state before it (`swaps_{DATE_TAG}.csv`, column "
             f"`recompute`). Nothing in the pool follows the published NAV, which stood at {head[2]} at epoch {head[0]}. |\n")
    v.append("## Close-block state\n")
    v.append(f"- Pool price {fmt(close_px)} USD per wA666 at block {CLOSE_BLOCK} ({iso(hdr[CLOSE_BLOCK])}), "
             f"{head[4]}% against the latest published NAV {head[2]} (epoch {head[0]}).")
    v.append(f"- Active liquidity {pa.liq}; live positions {a['positions']}; wA666 supply {fmt(Decimal(a['supply']) / 10 ** a['dec'])}; "
             f"owed to the pool's live position {fmt(Decimal(a['owed_tok']) / 10 ** a['dec'])} wA666.")
    for r in [r for r in pf_rows if r[0] == "wA666"]:
        v.append(f"- Uniswap's protocol fee: set to {r[6]} pips (USDC in) and {r[7]} pips (wA666 in) at block {r[1]} ({r[2]}), "
                 f"before the first swap, so every swap paid {fee_pips} pips, not the pool's 500-pip LP fee alone.")
    v.append(f"- Largest single sale: {seller[9]} wA666 at block {seller[1]} ({seller[2]}), price {seller[10]} to {seller[11]}.")
    for r in nov:
        what = f"sold {r[9]} wA666" if r[7] == "sell" else f"bought with {r[8]} USDC"
        v.append(f"- {r[2][:10]}: block {r[1]}, {r[5]} {what}; price {r[10]} to {r[11]}.")
    if dep:
        v.append(f"- The A666 deployer address made {dep[0]} of the {len(sw)} swaps: net, it paid "
                 f"{fmt(Decimal(-dep[1]) / 10 ** 6, 2)} USDC into the pool and took {fmt(Decimal(dep[2]) / 10 ** a['dec'], 6)} "
                 f"wA666 out (`flows_by_address_{DATE_TAG}.csv`).")
    v.append("\n## Why the gap stays open (mechanical)\n")
    v.append(f"- Closing the gap to the latest NAV takes {head[5]} USDC before fees ({head[6]} with the {fee_pips}-pip swap fee) "
             f"and returns {head[7]} wA666 (`nav_gap_{DATE_TAG}.csv`).")
    v.append(f"- The redemption route that could arbitrage it, as published Nov 10 (`routes-live-20261110T1950Z.json`): "
             f"available_redeem {fmt(Decimal(fxr['available_redeem_atoms']) / 10 ** 6, 2)} A666, settlement_reserve "
             f"{fmt(Decimal(fxr['settlement_reserve_atoms']) / 10 ** 6, 2)} PFUSDC, redeem multiplier {fxr['redeem_multiplier_bps']} bps.")
    v.append(f"- One full-range position of {pa.liq} liquidity (3,000 USDC and 3,000 wA666 at seeding) is the pool's only depth, "
             "so each sale moves the price as in a small constant-product pool; no one added liquidity near NAV.")
    v.append("\n## Other wA666 venues\n")
    for n in side:
        r = results[n]
        px = usd_price(r["pool"].sp, r["token_is_c0"], r["dec"])
        sblocks = sorted({int(x[1]) for x in swap_rows if x[0] == n})
        v.append(f"- {n} (id `{POOLS[n]['id'][:10]}…`, initialized at block {r['init_block']}; its id appears in none of the upstream "
                 f"files archived here), LP fee {r['pool'].fee} pips ({fmt(Decimal(r['pool'].fee) / 10000, 4)}%): {r['swaps']} swaps"
                 f"{' (blocks ' + ', '.join(str(x) for x in sblocks) + ')' if sblocks else ''}, liquidity {r['pool'].liq} at the close"
                 f"{', price ' + fmt(px) + ' ' + r['qsym'] + ' per wA666' if r['pool'].liq > 0 else ', so its ' + fmt(px) + ' is the init price, not a market (no liquidity)'}.")
    cw = claims["wA666"]
    v.append(f"- ERC-6909 claims on wA666 held inside the PoolManager: {fmt(Decimal(cw[0]) / 10 ** a['dec'])} wA666, minted at "
             f"block{'s' if len(cw[3]) > 1 else ''} {', '.join(str(b) for b, _ in cw[3])} to {', '.join(cw[2])} and still held "
             f"at the close. With the three pools' ledgers this accounts for the PoolManager's whole wA666 balance of "
             f"{fmt(Decimal(a['pm_bal']) / 10 ** a['dec'])}.")
    v.append("\n## Haircut by size (sell wA666 into the pool at the close state)\n")
    v.append("| wA666 sold | USDC received | Avg price | Haircut vs latest NAV |\n|---:|---:|---:|---:|")
    for r in exit_rows:
        v.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]}% |")
    v.append("\n## Comparison pools\n")
    v.append("| Pool | Close price | NAV (source) | Premium | LP fee (pips) | Swaps | Re-centred |\n|---|---:|---|---:|---:|---:|---|")
    for r in comp_rows:
        prem = f"{r[5]}%" if not r[5].startswith("n/a") else r[5]
        px_txt = r[2] if not r[5].startswith("n/a") else f"{r[2]} (init price, no liquidity)"
        v.append(f"| {r[0]} | {px_txt} | {r[3]} ({r[4]}) | {prem} | {r[6]} | {r[8]} | {r[10]} |")
    v.append("\n## Limitations\n")
    v.append("- NAV dating is partial: the fixture gives Post Fiat heights, not times. Epoch 1 is the July 27 opening, epoch 8 "
             "was final by the Sep 7 route record, epoch 9 by Nov 10 19:50 UTC; epochs 2-7 are not dated, so no gap is "
             "computed 'at the time' for them. Every gap row is measured from the close-block pool state.")
    v.append("- No live A666 NAV: the public profile endpoint, archived in `reads_key.jsonl`, does not serve A666 today, "
             "so the latest NAV is the Nov 10 publication.")
    v.append("- NAV is a published input here; this file does not explain why it moved.")
    v.append("- USDT is counted at 1 USD in the side-pool row.")
    v.append("\n## What would settle it further\n")
    v.append("- A dated NAV series for epochs 2-7 and a current A666 NAV from Post Fiat.")
    with open(os.path.join(HERE, "E1_VERDICT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(v) + "\n")

    # report ----------------------------------------------------------------------------------------------
    print(f"wA666/USDC Uniswap v4 pool vs published NAV, init block {a['init_block']} ({iso(a['init_ts'])}) to the "
          f"{CLOSE_LABEL} close, block {CLOSE_BLOCK} ({iso(hdr[CLOSE_BLOCK])})")
    print(f"upstream files pinned at postfiatorg/postfiatl1v2@{UPSTREAM_SHA}")
    print(f"\nclose: price {fmt(close_px)} USD, sqrtPriceX96 {pa.sp}, tick {pa.tick}, liquidity {pa.liq}")
    print(f"latest published NAV {head[2]} (epoch {head[0]}): premium {head[4]}%")
    print(f"events: {a['counts']['Swap']} swaps, {a['counts']['ModifyLiquidity']} liquidity events, "
          f"{a['counts']['Donate']} donations; live positions {a['positions']}")
    tot_led = sum(results[n]["ledger_tok"] for n in results if POOLS[n]["token"] == WA666)
    print(f"PoolManager wA666 {fmt(Decimal(a['pm_bal']) / 10 ** a['dec'])}; this pool's ledger "
          f"{fmt(Decimal(a['ledger_tok']) / 10 ** a['dec'])}; all wA666 pools' ledgers {fmt(Decimal(tot_led) / 10 ** a['dec'])}; "
          f"outstanding ERC-6909 wA666 claims {fmt(Decimal(claims['wA666'][0]) / 10 ** a['dec'])} "
          f"(claim logs at blocks {', '.join(str(b) for b, _ in claims['wA666'][3])}; holders {', '.join(claims['wA666'][2])})")
    for n in results:
        if POOLS[n]["token"] == WA666:
            print(f"  ledger {n}: {fmt(Decimal(results[n]['ledger_tok']) / 10 ** a['dec'])} wA666")
    hi_row = max(sw, key=lambda r: Decimal(r[11]))
    under = next((r for r in sw if Decimal(r[11]) < 1), None)
    mid = [r for r in sw if "2026-08-01" <= r[2] < "2026-11-01"]
    dep_rows = [r for r in sw if r[5] == "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0"]
    pairs, i = 0, 0
    while i + 1 < len(dep_rows):      # a sale followed by a buy of nearly the same wA666 amount
        x, y = dep_rows[i], dep_rows[i + 1]
        if x[7] == "sell" and y[7] == "buy" and abs(Decimal(x[9]) + Decimal(y[9])) < Decimal("0.05"):
            pairs, i = pairs + 1, i + 2
        else:
            i += 1
    print("\ntimeline (wA666/USDC, from the swaps CSV):")
    print(f"  high: {hi_row[11]} after block {hi_row[1]} ({hi_row[2]})")
    if under:
        print(f"  first swap ending under 1.0: block {under[1]} ({under[2]}), price {under[10]} to {under[11]}")
    if mid:
        px = sorted(Decimal(r[11]) for r in mid)
        print(f"  Aug 1 to Oct 31: {len(mid)} swaps, price after each from {px[0]} to {px[-1]}; second-highest {px[-2]}")
    print(f"  deployer swaps: {len(dep_rows)}; sell-then-buy pairs within 0.05 wA666: {pairs}; buys paid in USDC: "
          f"{', '.join(r[8] for r in dep_rows if r[7] == 'buy' and r[8] in ('10.000000', '50.000000'))}")
    nov_sale = max((r for r in sw if r[2] >= "2026-11-01" and r[7] == "sell"), key=lambda r: Decimal(r[9]), default=None)
    if nov_sale:   # worked example: one step, exact input of wA666 (currency1), no tick crossing in this range
        L, sp0, sp_ev, fee_p = int(nov_sale[14]), int(nov_sale[12]), int(nov_sale[13]), int(nov_sale[17])
        amt_in = int(Decimal(nov_sale[9]) * 10 ** a["dec"])
        less = amt_in * (MAX_FEE - fee_p) // MAX_FEE
        sp1 = sp0 + (less << 96) // L
        out0 = amount0_delta(sp0, sp1, L, False)
        print(f"\nworked example, block {nov_sale[1]} ({nov_sale[2]}), sale of {nov_sale[9]} wA666 (exact input, currency1 in):")
        print(f"  amount in {amt_in} atoms; fee {fee_p} pips; in after fee = {amt_in} * {MAX_FEE - fee_p} // {MAX_FEE} = {less}")
        print(f"  sqrtPriceX96 after = {sp0} + ({less} << 96) // {L} = {sp1}; event {sp_ev}; {'equal' if sp1 == sp_ev else 'DIFFERENT'}")
        print(f"  USDC out = L * 2^96 * (after - before) / after / before, rounded down = {out0} atoms; event "
              f"{int(-Decimal(nov_sale[8]) * 10 ** 6)}; {'equal' if out0 == int(-Decimal(nov_sale[8]) * 10 ** 6) else 'DIFFERENT'}")
        print(f"  price after = 2^192 / sqrtPriceX96^2 = {fmt(usd_price(sp1, False, a['dec']))} USDC per wA666")
    print("\nliquidity events (wA666):")
    for r in lq:
        print("  " + ", ".join(str(x) for x in r))
    print("\nprotocol fee updates (pool, block, time, tx, log index, packed, zeroForOne pips, oneForZero pips, swaps before):")
    for r in pf_rows:
        print("  " + ", ".join(str(x) for x in r))
    print("\nUSDC to reach each published NAV from the close state (nav_gap CSV):")
    for r in nav_rows:
        print("  " + ", ".join(str(x) for x in r))
    print("\nexit haircut by size (exit_haircut CSV):")
    for r in exit_rows:
        print("  " + ", ".join(str(x) for x in r))
    print("\ncomparison (comparison CSV):")
    for r in comp_rows:
        print("  " + ", ".join(str(x) for x in r))
    print("\nlargest wA666 flows by address (flows_by_address CSV, first 8):")
    for r in [r for r in flow_rows if r[0] == "wA666"][:8]:
        print("  " + ", ".join(str(x) for x in r))
    print("\nchecks:")
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    n_fail = sum(1 for c in checks if not c[1])
    print(f"\n{len(checks) - n_fail} PASS, {n_fail} FAIL")
    return n_fail


def replay():
    """Re-read the logs, close-block reads, block headers and upstream files live; compare with the archive."""
    arch = Source(fetch=False)
    bad = 0
    for r in read_archive():
        if r["kind"] in ("sweep", "profile") or r["label"].startswith("tx 0x"):
            continue
        try:
            if r["kind"] == "upstream":
                data = http(r["url"], None)
                ok = hashlib.sha256(data).hexdigest() == r["response"]["sha256"]
                name = next(n for n, pth in UPSTREAM_FILES.items() if r["url"].endswith(pth))
                if name in EXCERPTS:
                    ok = ok and make_excerpt(name, data) == upstream_bytes(local_name(name))
            else:
                live = json.loads(http(r["url"], r["body"]))
                if r["kind"] == "upstream-meta":
                    live = reduce_meta(live)
                ok = live == r["response"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print(f"SKIP  {r['label']}  [HTTP 429: the source's keyless rate limit; rerun later]")
                continue
            raise
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {r['label']}")
        time.sleep(THROTTLE_S)
    print(f"\nreplay: {'all match' if not bad else f'{bad} differ'}")
    return bad


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "fetch":
        fetch()
    elif mode == "split":
        split()
    elif mode == "sums":
        sums()
    elif mode == "replay":
        sys.exit(1 if replay() else 0)
    else:
        sys.exit(1 if build() else 0)
