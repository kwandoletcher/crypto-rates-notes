"""How much USDC can leave Morpho's two largest listed USDC vaults on Ethereum, Steakhouse Prime USDC and
Gauntlet USDC Prime (both Vault V2), in one block at a 4:00 PM ET close: per vault, and jointly when each shared
Morpho market is counted once.

Usage:  python build_morpho_joint_exit.py [--date 2026-12-09] [--out .]
Writes: morpho_close_reads_<date>.jsonl   every eth_call at the close block, one per line (label, contract, calldata, raw)
        morpho_simulations_<date>.jsonl   forceDeallocate eth_calls from a real share holder, at the exit amount and 1 unit above
        morpho_inputs_<date>.json         close block, source pins, decoded state and every figure printed
        morpho_joint_exit_<date>.csv      one row per Morpho market the two vaults supply
        RAW_PROOF.md                      the raw reads behind the headline figures (under 6,000 characters)
Python 3 standard library only; no keys. Reads come from free public archive nodes; the deployed source comes
from Sourcify. The vault choice and the simulation holders come from morpho_api_selection_2026-12-10.json (Morpho's
public API, archived raw because it serves live state only); the script re-checks the choice at the close block.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://eth-mainnet.public.blastapi.io"]
BLOCK_HINT = "https://coins.llama.fi/block/ethereum/{ts}"  # starting guess only; checked against the node
SOURCIFY = "https://sourcify.dev/server/v2/contract/1/{a}?fields=sources,compilation"
HEADERS = {"User-Agent": "Mozilla/5.0 (rates research script)", "Content-Type": "application/json"}
SELECTION_FILE = "morpho_api_selection_2026-12-10.json"

USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
MORPHO = "0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb"  # Morpho Market V1 ("Morpho Blue")
VAULTS = [  # (name, Vault V2 address, share holder used for the forceDeallocate simulations)
    ("Steakhouse Prime USDC", "0xbeef088055857739c12cd3765f20b7679def0f51", "0x087e2aac2e2457a5107700a58543e35ff63391b4"),
    ("Gauntlet USDC Prime", "0x8c106eedad96553e64287a5a6839c3cc78afa3d0", "0xf014fef41ccb703975827c8569a3f0940cfd80a4"),
]
SELECTION_MIN_USD = 10e6  # every other listed Ethereum USDC vault the API showed above this is re-read at the block
WAD = 10 ** 18
VIRTUAL_SHARES, VIRTUAL_ASSETS = 10 ** 6, 1  # Morpho SharesMathLib

SEL = {"asset()": "0x38d52e0f", "totalAssets()": "0x01e1d114", "totalSupply()": "0x18160ddd",
       "adaptersLength()": "0x5aa22bc8", "adapters(uint256)": "0x4ef501ac", "liquidityAdapter()": "0xad468d11",
       "liquidityData()": "0x2e029228", "forceDeallocatePenalty(address)": "0x99e99183",
       "receiveSharesGate()": "0x7e729ac4", "sendSharesGate()": "0x93ab2ab7", "receiveAssetsGate()": "0x54cde13e",
       "sendAssetsGate()": "0x8eede801", "performanceFee()": "0x87788782", "managementFee()": "0xa6f7f5d6",
       "balanceOf(address)": "0x70a08231", "parentVault()": "0x0fe36536", "morpho()": "0xd8fbc833",
       "adaptiveCurveIrm()": "0x399e3a50", "marketIdsLength()": "0xace48b45", "marketIds(uint256)": "0x779a9683",
       "supplyShares(bytes32)": "0x6ead54d8", "expectedSupplyAssets(bytes32)": "0x99f7e861", "realAssets()": "0x56c07573",
       "market(bytes32)": "0x5c60e39a", "idToMarketParams(bytes32)": "0x2c3c9157", "position(bytes32,address)": "0x93c52062",
       "symbol()": "0x95d89b41", "forceDeallocate(address,bytes,uint256,address)": "0xe4d38cd8"}

LOG, SIMS, FETCHED = [], [], []
_TS = {}


class Revert(Exception):
    pass


def http_json(url, body=None):
    if body is None:
        FETCHED.append(url)
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def rpc(method, params):
    last = None
    for attempt in range(6):
        for url in RPC_URLS:
            try:
                r = http_json(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
                if "result" in r:
                    return r["result"]
                err = r.get("error") or {}
                msg = str(err.get("message", ""))
                if "revert" in msg.lower():
                    raise Revert(msg)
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


def close_utc(day):
    """4:00 PM in New York on `day`, as UTC (US daylight time: 2nd Sunday of March to 1st Sunday of November)."""
    def nth_sunday(year, month, n):
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(day.year, 3, 2) <= day < nth_sunday(day.year, 11, 1)
    return dt.datetime(day.year, day.month, day.day, 20 if dst else 21, tzinfo=dt.timezone.utc)


def arg(x):
    return (x.lower().replace("0x", "") if isinstance(x, str) else hex(x)[2:]).rjust(64, "0")


def words(raw):
    h = raw[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def addr(word):
    return "0x" + hex(word)[2:].rjust(40, "0")


def call(label, to, sig, args, block):
    data = SEL[sig] + "".join(args)
    LOG.append({"label": label, "contract": to, "calldata": data, "raw": rpc("eth_call", [{"to": to, "data": data}, hex(block)])})
    return LOG[-1]["raw"]


def simulate(label, frm, to, data, block):
    entry = {"label": label, "from": frm, "contract": to, "calldata": data}
    try:
        entry["raw"] = rpc("eth_call", [{"from": frm, "to": to, "data": data}, hex(block)])
    except Revert as e:
        entry["revert"] = str(e)
    SIMS.append(entry)
    return entry


def abi_bytes(raw):
    """Payload of an ABI-encoded `bytes` return value."""
    h = raw[2:]
    n = int(h[64:128], 16)
    return h[128:128 + 2 * n]


def abi_string(raw):
    return bytes.fromhex(abi_bytes(raw)).decode()


def to_assets_down(shares, total_assets, total_shares):
    return shares * (total_assets + VIRTUAL_ASSETS) // (total_shares + VIRTUAL_SHARES)


def usd(x):
    return x / 1e6  # USDC has 6 decimals


def m_(x):
    return f"${usd(x) / 1e6:,.2f}M"


def function_body(src, name):
    i = src.index(f"function {name}(")
    return src[i:src.index("\n    }\n", i)]


def code_only(text):
    """Solidity text without // comments and with whitespace collapsed, to compare logic across source copies."""
    return re.sub(r"\s+", " ", re.sub(r"//[^\n]*", "", text)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-09", help="regular US trading day, YYYY-MM-DD")
    ap.add_argument("--out", default=".", help="output folder")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date)
    tag = day.isoformat()
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(a.out, exist_ok=True)
    checks = []

    pin = int(close_utc(day).timestamp())
    b0 = block_at(pin)
    b0_ts, b1_ts = block_ts(b0), block_ts(b0 + 1)
    checks.append((f"close block {b0} is the last at or before {utc(pin, '%H:%M')} UTC (mined {utc(b0_ts, '%H:%M:%S')}, "
                   f"next block {utc(b1_ts, '%H:%M:%S')})", b0_ts <= pin < b1_ts))

    # 1. Vault and adapter state at the close block.
    vaults = []
    for name, v, holder in VAULTS:
        s = {"name": name, "vault": v, "holder": holder}
        s["asset"] = addr(words(call(f"{name} asset()", v, "asset()", [], b0))[0])
        s["total_assets"] = words(call(f"{name} totalAssets()", v, "totalAssets()", [], b0))[0]
        s["total_supply"] = words(call(f"{name} totalSupply()", v, "totalSupply()", [], b0))[0]
        s["idle"] = words(call(f"{name} idle USDC: USDC balanceOf(vault)", USDC, "balanceOf(address)", [arg(v)], b0))[0]
        n_ad = words(call(f"{name} adaptersLength()", v, "adaptersLength()", [], b0))[0]
        s["adapters"] = [addr(words(call(f"{name} adapters({i})", v, "adapters(uint256)", [arg(i)], b0))[0]) for i in range(n_ad)]
        s["liquidity_adapter"] = addr(words(call(f"{name} liquidityAdapter()", v, "liquidityAdapter()", [], b0))[0])
        s["liquidity_data"] = abi_bytes(call(f"{name} liquidityData()", v, "liquidityData()", [], b0))
        s["penalty"] = {ad: words(call(f"{name} forceDeallocatePenalty({ad})", v, "forceDeallocatePenalty(address)", [arg(ad)], b0))[0]
                        for ad in s["adapters"]}
        s["gates"] = {g: addr(words(call(f"{name} {g}", v, g, [], b0))[0])
                      for g in ("receiveSharesGate()", "sendSharesGate()", "receiveAssetsGate()", "sendAssetsGate()")}
        s["fees"] = {f: words(call(f"{name} {f}", v, f, [], b0))[0] for f in ("performanceFee()", "managementFee()")}
        s["holder_shares"] = words(call(f"{name} simulation holder balanceOf", v, "balanceOf(address)", [arg(holder)], b0))[0]
        s["markets"] = {}
        s["real_assets"] = 0
        for ad in s["adapters"]:
            parent = addr(words(call(f"{name} adapter parentVault()", ad, "parentVault()", [], b0))[0])
            morpho = addr(words(call(f"{name} adapter morpho()", ad, "morpho()", [], b0))[0])
            irm = addr(words(call(f"{name} adapter adaptiveCurveIrm()", ad, "adaptiveCurveIrm()", [], b0))[0])
            checks.append((f"{name}: adapter {ad} reports parentVault = the vault and morpho = Morpho Market V1", parent == v and morpho == MORPHO))
            n = words(call(f"{name} adapter marketIdsLength()", ad, "marketIdsLength()", [], b0))[0]
            for i in range(n):
                mid = call(f"{name} adapter marketIds({i})", ad, "marketIds(uint256)", [arg(i)], b0)[2:]
                sh = words(call(f"{name} adapter supplyShares({mid[:8]})", ad, "supplyShares(bytes32)", [mid], b0))[0]
                ex = words(call(f"{name} adapter expectedSupplyAssets({mid[:8]})", ad, "expectedSupplyAssets(bytes32)", [mid], b0))[0]
                s["markets"][mid] = {"adapter": ad, "irm": irm, "adapter_shares": sh, "expected": ex}
            s["real_assets"] += words(call(f"{name} adapter realAssets()", ad, "realAssets()", [], b0))[0]
        vaults.append(s)

    # 2. Every Morpho market either vault supplies: totals, parameters, and both adapters' positions.
    mids = sorted({mid for s in vaults for mid in s["markets"]}, key=lambda m: -sum(s["markets"].get(m, {}).get("expected", 0) for s in vaults))
    markets, symbols = {}, {}
    for mid in mids:
        w = words(call(f"market({mid[:8]})", MORPHO, "market(bytes32)", [mid], b0))
        p = call(f"idToMarketParams({mid[:8]})", MORPHO, "idToMarketParams(bytes32)", [mid], b0)
        pw = words(p)
        mk = {"supply": w[0], "supply_shares": w[1], "borrow": w[2], "last_update": w[4], "fee": w[5],
              "params_hex": p[2:], "loan": addr(pw[0]), "collateral": addr(pw[1]), "oracle": addr(pw[2]), "irm": addr(pw[3]),
              "lltv": pw[4] / WAD, "positions": {}}
        mk["free"] = mk["supply"] - mk["borrow"]
        for s in vaults:
            ad = s["adapters"][0] if mid not in s["markets"] else s["markets"][mid]["adapter"]
            pos = words(call(f"position({mid[:8]}, {s['name']} adapter)", MORPHO, "position(bytes32,address)", [mid, arg(ad)], b0))
            mk["positions"][s["name"]] = pos[0]
        if mk["collateral"] not in symbols:
            symbols[mk["collateral"]] = abi_string(call(f"collateral symbol() {mk['collateral']}", mk["collateral"], "symbol()", [], b0))
        mk["collateral_symbol"] = symbols[mk["collateral"]]
        markets[mid] = mk

    for s in vaults:
        name = s["name"]
        checks.append((f"{name}: asset() is USDC", s["asset"] == USDC))
        checks.append((f"{name}: all four gates read address(0), so no gate can block a withdraw", all(int(g, 16) == 0 for g in s["gates"].values())))
        for mid, h in s["markets"].items():
            mk = markets[mid]
            h["stored"] = to_assets_down(mk["positions"][name], mk["supply"], mk["supply_shares"])
        checks.append((f"{name}: every market supplied lends USDC through the adapter's IRM",
                       all(markets[m]["loan"] == USDC and markets[m]["irm"] == h["irm"] for m, h in s["markets"].items())))
        checks.append((f"{name}: adapter supplyShares equal Morpho's own position ledger in all {len(s['markets'])} markets",
                       all(h["adapter_shares"] == markets[m]["positions"][name] for m, h in s["markets"].items())))
        checks.append((f"{name}: sum of expectedSupplyAssets equals adapter realAssets()", sum(h["expected"] for h in s["markets"].values()) == s["real_assets"]))
        gap = abs(s["total_assets"] - s["idle"] - s["real_assets"]) / s["total_assets"]
        checks.append((f"{name}: totalAssets() is within 0.01% of idle + realAssets ({gap * 1e6:.2f} ppm)", gap < 1e-4))
        drift = max((h["expected"] - h["stored"]) / h["expected"] for h in s["markets"].values() if h["expected"])
        checks.append((f"{name}: supply on stored market totals is within 1 bp of expectedSupplyAssets (max {drift * 1e6:.2f} ppm)", 0 <= drift < 1e-4))
        hits = [m for m in s["markets"] if markets[m]["params_hex"] == s["liquidity_data"]]
        checks.append((f"{name}: liquidityData() decodes to exactly one of its markets ({hits[0][:8] if hits else 'none'})", len(hits) == 1))
        s["liq_market"] = hits[0] if hits else None

    # 3. Deployed source: the exit rules the figures rest on.
    source = {}
    for s in vaults:
        for kind, a_ in (("vault", s["vault"]), ("adapter", s["adapters"][0])):
            d = http_json(SOURCIFY.format(a=a_))
            path = d["compilation"]["fullyQualifiedName"].split(":")[0]  # the file the deployed contract was compiled from
            src = d["sources"][path]["content"]
            source[a_] = {"kind": kind, "url": SOURCIFY.format(a=a_), "match": d.get("match"), "file": path,
                          "contract": d["compilation"]["fullyQualifiedName"], "compiler": d["compilation"].get("compilerVersion"),
                          "sha256": hashlib.sha256(src.encode()).hexdigest()}
            if kind == "vault":
                source[a_]["exit_logic"] = {f: hashlib.sha256(code_only(function_body(src, f)).encode()).hexdigest()
                                            for f in ("exit", "withdraw", "deallocateInternal", "forceDeallocate")}
                ex, fd = function_body(src, "exit"), function_body(src, "forceDeallocate")
                rule = ("deallocateInternal(liquidityAdapter, liquidityData, assets - idleAssets)" in ex
                        and ex.count("deallocateInternal") == 1 and "isAllocator" not in fd and "isSentinel" not in fd
                        and "assets.mulDivUp(forceDeallocatePenalty[adapter], WAD)" in fd)
                checks.append((f"{s['name']}: Sourcify {d.get('match')} match; exit() deallocates only from liquidityAdapter/liquidityData, "
                               "forceDeallocate has no role check and charges assets x penalty", d.get("match") in ("match", "exact_match") and rule))
            else:
                checks.append((f"{s['name']}: adapter Sourcify {d.get('match')} match", d.get("match") in ("match", "exact_match")))
    checks.append(("both vaults' exit(), withdraw(), deallocateInternal() and forceDeallocate() are identical code "
                   "(comments and whitespace stripped), and both adapters were compiled from the same source file",
                   len({json.dumps(v["exit_logic"], sort_keys=True) for v in source.values() if v["kind"] == "vault"}) == 1
                   and len({v["sha256"] for v in source.values() if v["kind"] == "adapter"}) == 1))

    # 4. Exit figures.
    per_vault = []
    for s in vaults:
        name, liq = s["name"], s["liq_market"]
        rows = {m: min(h["expected"], markets[m]["free"]) for m, h in s["markets"].items()}
        plain = s["idle"] + rows[liq]
        forced = s["idle"] + sum(rows.values())
        pen_wad = s["penalty"][s["markets"][liq]["adapter"]]
        penalty = sum(-(-x * s["penalty"][s["markets"][m]["adapter"]] // WAD) for m, x in rows.items() if m != liq)
        per_vault.append({"vault": name, "total_assets": s["total_assets"], "idle": s["idle"], "liquidity_market": liq,
                          "plain_withdraw": plain, "forced_gross": forced, "forced_by_market": rows,
                          "penalty_wad": pen_wad, "penalty_pct": pen_wad / WAD * 100, "penalty_usd": penalty, "forced_net": forced - penalty})
    names = [s["name"] for s in vaults]
    joint_rows = []
    for mid in mids:
        mk = markets[mid]
        exp = {s["name"]: s["markets"].get(mid, {}).get("expected", 0) for s in vaults}
        sto = {s["name"]: s["markets"].get(mid, {}).get("stored", 0) for s in vaults}
        others = mk["supply"] - sum(sto.values())
        ceiling = min(sum(exp.values()), mk["free"])
        floor = max(0, min(sum(exp.values()), mk["free"] - others))
        joint_rows.append({"market_id": "0x" + mid, "collateral": mk["collateral_symbol"], "collateral_token": mk["collateral"],
                           "oracle": mk["oracle"], "lltv": mk["lltv"], "supply": mk["supply"], "borrow": mk["borrow"], "free": mk["free"],
                           "utilization": mk["borrow"] / mk["supply"], "last_update_utc": utc(mk["last_update"]),
                           **{f"{n} supply": exp[n] for n in names}, "others_supply": others,
                           "vaults_share_of_supply": sum(sto.values()) / mk["supply"], "joint_ceiling": ceiling, "joint_floor": floor,
                           "liquidity_market_of": [s["name"] for s in vaults if s["liq_market"] == mid]})
    idle = sum(s["idle"] for s in vaults)
    liq_ids = sorted({s["liq_market"] for s in vaults})
    jr = {r["market_id"][2:]: r for r in joint_rows}
    joint = {"combined_assets": sum(s["total_assets"] for s in vaults),
             "standalone_plain_sum": sum(p["plain_withdraw"] for p in per_vault),
             "standalone_forced_sum": sum(p["forced_gross"] for p in per_vault),
             "plain_ceiling": idle + sum(jr[m]["joint_ceiling"] for m in liq_ids),
             "plain_floor": idle + sum(jr[m]["joint_floor"] for m in liq_ids),
             "forced_ceiling": idle + sum(r["joint_ceiling"] for r in joint_rows),
             "forced_floor": idle + sum(r["joint_floor"] for r in joint_rows),
             "shared_liquidity_market": len(liq_ids) == 1}
    joint["double_count"] = joint["standalone_forced_sum"] - joint["forced_ceiling"]

    # 5. Proof by simulation: forceDeallocate from a real holder, at each exit amount and 1 unit above.
    for s, p in zip(vaults, per_vault):
        name = s["name"]
        tot = 0
        for mid, x in p["forced_by_market"].items():
            ad = s["markets"][mid]["adapter"]
            payload = markets[mid]["params_hex"]
            pen_assets = -(-x * s["penalty"][ad] // WAD)
            cover = s["holder_shares"] * (s["total_assets"] + 1) // (s["total_supply"] + 1) >= pen_assets + 1
            if not cover:
                checks.append((f"{name}: simulation in {mid[:8]} skipped, holder's shares do not cover the penalty", False))
                continue
            res = []
            for amt in (x, x + 1):
                data = (SEL["forceDeallocate(address,bytes,uint256,address)"] + arg(ad) + arg(0x80) + arg(amt) + arg(s["holder"])
                        + arg(len(payload) // 2) + payload)
                res.append(simulate(f"{name} forceDeallocate {mid[:8]} {amt}", s["holder"], s["vault"], data, b0))
            ok = "raw" in res[0] and "revert" in res[1]
            if ok:
                tot += x
            checks.append((f"{name}: forceDeallocate in {markets[mid]['collateral_symbol']} {mid[:8]} succeeds at {usd(x):,.6f} USDC and reverts "
                           f"1 unit above ({res[1].get('revert', 'no revert')[:40]})", ok))
        p["simulated_total"] = tot + s["idle"]
        checks.append((f"{name}: simulated amounts sum to the forced-exit figure {m_(p['forced_gross'])}", p["simulated_total"] == p["forced_gross"]))

    # 6. Selection: the two vaults are the largest listed Ethereum USDC vaults at the close block.
    sel = json.load(open(os.path.join(here, SELECTION_FILE), encoding="utf-8"))
    cands = [(v["name"], v["address"].lower()) for v in sel["pulls"]["v1_usdc_vaults"]["response"]["data"]["vaults"]["items"]
             if v["listed"] and v["state"]["totalAssetsUsd"] >= SELECTION_MIN_USD]
    cands += [(v["name"], v["address"].lower()) for v in sel["pulls"]["v2_vaults"]["response"]["data"]["vaultV2s"]["items"]
              if v["listed"] and v["asset"]["symbol"] == "USDC" and v["totalAssetsUsd"] >= SELECTION_MIN_USD]
    chosen = {v for _, v, _ in VAULTS}
    others_ta = {n: words(call(f"selection: {n} totalAssets()", ad, "totalAssets()", [], b0))[0] for n, ad in cands if ad not in chosen}
    biggest_other = max(others_ta.items(), key=lambda kv: kv[1])
    checks.append((f"selection: both vaults hold more than every other listed USDC vault in the API pull at the block "
                   f"(next: {biggest_other[0]} {m_(biggest_other[1])}, {len(others_ta)} re-read)",
                   min(s["total_assets"] for s in vaults) > biggest_other[1]))

    # 7. Arithmetic on the printed (rounded) figures.
    r2 = lambda x: round(usd(x) / 1e6, 2)
    checks.append(("table: joint ceiling = idle + sum of per-market ceilings, on the rounded figures (within $0.01M per row)",
                   abs(r2(joint["forced_ceiling"]) - r2(idle) - sum(r2(r["joint_ceiling"]) for r in joint_rows)) <= 0.01 * len(joint_rows)))
    checks.append(("table: double count = standalone sum minus joint ceiling",
                   joint["double_count"] == joint["standalone_forced_sum"] - joint["forced_ceiling"]))

    # Outputs.
    with open(os.path.join(a.out, f"morpho_close_reads_{tag}.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for e in LOG:
            f.write(json.dumps(e) + "\n")
    with open(os.path.join(a.out, f"morpho_simulations_{tag}.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for e in SIMS:
            f.write(json.dumps(e) + "\n")
    inputs = {"close_utc": utc(pin), "close_label": f"4:00 PM ET, {tag}", "block": b0, "block_time_utc": utc(b0_ts),
              "next_block_time_utc": utc(b1_ts), "rpc_nodes": RPC_URLS, "morpho": MORPHO, "usdc": USDC,
              "selection_file": SELECTION_FILE, "source": source, "fetched": FETCHED,
              "vaults": [{k: v for k, v in s.items() if k != "markets"} | {"markets": {("0x" + m): h for m, h in s["markets"].items()}} for s in vaults],
              "per_vault": [{k: v for k, v in p.items() if k != "forced_by_market"} | {"forced_by_market": {("0x" + m): x for m, x in p["forced_by_market"].items()}} for p in per_vault],
              "joint": joint, "markets": joint_rows, "selection_reread": others_ta,
              "checks": [{"check": c, "pass": ok} for c, ok in checks]}
    with open(os.path.join(a.out, f"morpho_inputs_{tag}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(inputs, f, indent=1)
        f.write("\n")
    cols = ["market_id", "collateral", "lltv", "supply", "borrow", "free", "utilization"] + [f"{n} supply" for n in names] + \
           ["others_supply", "vaults_share_of_supply", "joint_ceiling", "joint_floor", "liquidity_market_of", "oracle", "last_update_utc"]
    with open(os.path.join(a.out, f"morpho_joint_exit_{tag}.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(",".join(c.replace(" ", "_").lower() for c in cols) + "\n")
        for r in joint_rows:
            vals = []
            for c in cols:
                v = r[c]
                if c in ("supply", "borrow", "free", "others_supply", "joint_ceiling", "joint_floor") or c.endswith(" supply"):
                    v = f"{usd(v):.6f}"
                elif isinstance(v, float):
                    v = f"{v:.6f}"
                elif isinstance(v, list):
                    v = "; ".join(v)
                vals.append(str(v))
            f.write(",".join(vals) + "\n")

    # Print.
    print(f"Close {utc(pin)} UTC (4:00 PM ET, {tag}) | block {b0} mined {utc(b0_ts, '%H:%M:%S')} UTC | Morpho Market V1 {MORPHO}")
    print("\n| Vault | Total assets | Idle USDC | Plain withdraw reaches | Forced exit (gross) | forceDeallocate penalty | Penalty in $ | Forced exit (net) |")
    print("|---|---|---|---|---|---|---|---|")
    for p in per_vault:
        print(f"| {p['vault']} | {m_(p['total_assets'])} | {m_(p['idle'])} | {m_(p['plain_withdraw'])} | {m_(p['forced_gross'])} | "
              f"{p['penalty_pct']:.3f}% | ${usd(p['penalty_usd']):,.0f} | {m_(p['forced_net'])} |")
    print("\n| Joint, both vaults | Ceiling (vaults exit first) | Floor (other suppliers exit first) | Sum of standalone figures | Combined assets |")
    print("|---|---|---|---|---|")
    print(f"| Plain withdraw | {m_(joint['plain_ceiling'])} | {m_(joint['plain_floor'])} | {m_(joint['standalone_plain_sum'])} | {m_(joint['combined_assets'])} |")
    print(f"| With forceDeallocate | {m_(joint['forced_ceiling'])} | {m_(joint['forced_floor'])} | {m_(joint['standalone_forced_sum'])} | {m_(joint['combined_assets'])} |")
    print(f"\nJoint ceiling, plain withdraw = {joint['plain_ceiling'] / joint['combined_assets'] * 100:.1f}% of combined assets; "
          f"with forceDeallocate = {joint['forced_ceiling'] / joint['combined_assets'] * 100:.1f}%; "
          f"the standalone sum double-counts {m_(joint['double_count'])}.")
    print("\n| Market | Collateral | LLTV | Supplied | Borrowed | Free cash | Utilization | " + " | ".join(names) +
          " | Other suppliers | Vaults' share | Joint ceiling | Joint floor |")
    print("|---|---|---|---|---|---|---|" + "---|" * (len(names) + 4))
    for r in joint_rows:
        flag = " (liquidity market)" if r["liquidity_market_of"] else ""
        print(f"| {r['market_id'][:10]}{flag} | {r['collateral']} | {r['lltv'] * 100:.1f}% | {m_(r['supply'])} | {m_(r['borrow'])} | "
              f"{m_(r['free'])} | {r['utilization'] * 100:.1f}% | " + " | ".join(m_(r[f'{n} supply']) for n in names) +
              f" | {m_(r['others_supply'])} | {r['vaults_share_of_supply'] * 100:.1f}% | {m_(r['joint_ceiling'])} | {m_(r['joint_floor'])} |")
    print("\n| Vault | Collateral mix (share of supplied USDC) |\n|---|---|")
    for s in vaults:
        mix = {}
        for mid, h in s["markets"].items():
            mix[markets[mid]["collateral_symbol"]] = mix.get(markets[mid]["collateral_symbol"], 0) + h["expected"]
        tot = sum(mix.values())
        print(f"| {s['name']} | " + ", ".join(f"{k} {v / tot * 100:.1f}%" for k, v in sorted(mix.items(), key=lambda kv: -kv[1])) + " |")
    n_pass = sum(ok for _, ok in checks)
    print("\nChecks")
    for c, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'} {c}")
    print(f"{n_pass}/{len(checks)} checks pass")

    write_raw_proof(a.out, tag, pin, b0, b0_ts, vaults, markets, per_vault, joint, joint_rows)
    sys.exit(0 if n_pass == len(checks) else 1)


def write_raw_proof(out, tag, pin, b0, b0_ts, vaults, markets, per_vault, joint, joint_rows):
    """RAW_PROOF.md: the raw reads behind the headline figures, under 6,000 characters
    (Task Node's evidence resolver keeps the first 6,000)."""
    line = {e["label"]: i + 1 for i, e in enumerate(LOG)}
    sline = {e["label"]: i + 1 for i, e in enumerate(SIMS)}
    reads, simf = f"morpho_close_reads_{tag}.jsonl", f"morpho_simulations_{tag}.jsonl"
    A, B = vaults
    liq = A["liq_market"]
    mk = markets[liq]
    lab_m = f"market({liq[:8]})"
    raw_m = LOG[line[lab_m] - 1]["raw"]
    free = mk["free"]
    node = RPC_URLS[0]
    o = [f"# Raw reads behind the joint exit figures ({tag} close)",
         f"Block {b0} (mined {utc(b0_ts, '%H:%M:%S')} UTC), the last at or before the {utc(pin, '%H:%M')} UTC close. "
         f"(n) = line n of `{reads}`, [n] = line n of `{simf}`, verbatim. USDC has 6 decimals.",
         "", "## 1. Both vaults' plain withdraw draws on the same market",
         f"- {A['name']} `{A['vault']}` and {B['name']} `{B['vault']}`: liquidityData() "
         f"({line[A['name'] + ' liquidityData()']}, {line[B['name'] + ' liquidityData()']}) payloads equal "
         f"idToMarketParams({liq[:8]}) ({line['idToMarketParams(' + liq[:8] + ')']}) word for word. Idle USDC balanceOf "
         f"({line[A['name'] + ' idle USDC: USDC balanceOf(vault)']}, {line[B['name'] + ' idle USDC: USDC balanceOf(vault)']}) = "
         f"{A['idle']} and {B['idle']}."]
    lab_ld = A["name"] + " liquidityData()"
    o += [f"- Payload words: loan USDC, collateral {mk['collateral_symbol']} {mk['collateral']}, oracle {mk['oracle']}, "
          f"IRM {mk['irm']}, LLTV {mk['lltv']:.2f}. Market id `0x{liq}`.",
          f"- Line ({line[lab_ld]}), verbatim:", "```", json.dumps(LOG[line[lab_ld] - 1]), "```",
          f"- Line ({line[lab_m]}), verbatim:", "```", json.dumps(LOG[line[lab_m] - 1]), "```",
          f"- Decode: w0 totalSupplyAssets {mk['supply']} - w2 totalBorrowAssets {mk['borrow']} = free cash **{free} = ${usd(free):,.6f}**. "
          "Accrual adds the same interest to both, so free cash is the same after accrual.",
          "", "## 2. Simulation: each vault can pull exactly that cash, and not 1 unit more"]
    for s in vaults:
        k0 = f"{s['name']} forceDeallocate {liq[:8]} {free}"
        k1 = f"{s['name']} forceDeallocate {liq[:8]} {free + 1}"
        if k0 in sline:
            e0, e1 = SIMS[sline[k0] - 1], SIMS[sline[k1] - 1]
            o.append(f"- {s['name']}, holder {s['holder']}: [{sline[k0]}] returns penalty shares "
                     f"{int(e0.get('raw', '0x0'), 16)}; +1 [{sline[k1]}] reverts `{e1.get('revert', 'none')}`.")
    o += [f"- Jointly, plain withdraw reaches {m_(joint['plain_ceiling'])}, not {m_(joint['standalone_plain_sum'])}. "
          "forceDeallocate charges a penalty in any market; a plain withdraw reaches this one without it.",
          "", "## 3. Per market ($M; vault supply = expectedSupplyAssets; others = supply - both vaults, stored totals)",
          "| Market id (market() line) | Coll. | Free | Steak. | Gaunt. | Others | Ceil. | Floor |", "|---|---|---|---|---|---|---|---|"]
    for r in joint_rows:
        mid = r["market_id"][2:]
        o.append(f"| 0x{mid} ({line['market(' + mid[:8] + ')']}) | {r['collateral']} | {usd(r['free']) / 1e6:.2f} | "
                 f"{usd(r[A['name'] + ' supply']) / 1e6:.2f} | {usd(r[B['name'] + ' supply']) / 1e6:.2f} | {usd(r['others_supply']) / 1e6:.2f} | "
                 f"{usd(r['joint_ceiling']) / 1e6:.2f} | {usd(r['joint_floor']) / 1e6:.2f} |")
    o.append(f"Ceiling {m_(joint['forced_ceiling'])} = sum of min(both vaults' supply, free); floor {m_(joint['forced_floor'])} = "
             f"sum of max(0, free - others); combined assets {m_(joint['combined_assets'])}.")
    for r in joint_rows:
        if r["joint_floor"] > 0:
            mid = r["market_id"][2:]
            mk_f = markets[mid]
            sa, sb = (s["markets"].get(mid, {}).get("stored", 0) for s in vaults)
            pl = [line[f"position({mid[:8]}, {s['name']} adapter)"] for s in vaults]
            o.append(f"- Floor {mid[:8]} ({line['market(' + mid[:8] + ')']}): free {mk_f['free']} - others {r['others_supply']} = "
                     f"{r['joint_floor']}. Others = w0 {mk_f['supply']} - {sa} - {sb}; vault amounts = position shares "
                     f"({pl[0]}, {pl[1]}) x (w0+1)/(w1+1e6).")
    for i, (s, p) in enumerate(zip(vaults, per_vault)):
        outside = sum(x for m, x in p["forced_by_market"].items() if m != s["liq_market"])
        o.append(f"- Penalty {s['name']}: {p['penalty_wad']}/1e18 ({line[s['name'] + ' forceDeallocatePenalty(' + s['adapters'][0] + ')']}) "
                 f"x {usd(outside):,.6f} forced outside the withdraw market = ${usd(p['penalty_usd']):,.2f} (rounded up per market).")
    o += ["", "## Replay (keyless)",
          f"Free cash, line {line[lab_m]}: `curl -s {node} -H 'Content-Type: application/json' --data "
          "'{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_call\",\"params\":[{\"to\":\"" + MORPHO + "\",\"data\":\"" + SEL["market(bytes32)"] + liq +
          "\"},\"" + hex(b0) + "\"]}'` returns its `raw`. Any other line: the same call with that line's `contract` and `calldata` "
          "(simulations add its `from`)."]
    text = "\n".join(o) + "\n"
    if len(text) >= 5600:  # the summary puts ~380 characters of links first, and Task Node keeps 6,000
        raise SystemExit(f"RAW_PROOF.md is {len(text)} characters; it must stay under 5,600")
    with open(os.path.join(out, "RAW_PROOF.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Wrote RAW_PROOF.md ({len(text):,} characters)")


if __name__ == "__main__":
    main()
