# WS10 haircut calculator: if WS10's proposed limits applied to it, the pfUSDC vault alone would count at a 5025 bp haircut on a single pass and at 0 at the fixed point

WS10 is an unsigned proposal and is not claimed to govern the pfUSDC vault. Nothing upstream was changed; no issue or PR was opened. WS10 = postfiatorg/postfiatl1v2 docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md at 2449b304.

- Calculator: `ws10_calc.py`, sha256 `855e7d3c33e056dbb28240de026b3e0d6849bb2d6d8412a6f68610bde3cafdc0`, stdlib only; its full source closes this file, byte-identical. Below, "L" means a line of `run_output_2026-12-16.txt`.

## pfUSDC vault (live), both readings (L4-L11, verbatim)
```
== pfUSDC vault (live, one leg) ==
  pfusdc-vault: circle_usdc primary, ethereum, vault 0xe7a4..7a2c, amount 452612524, readback clean (isBlacklisted=0), bps 50, counted 450349461
  post-haircut total T0 450349461; shares of T0 (bps, limit):
    issuer circle_usdc: 10000 / 7000 BREACH
    vault 0xe7a4..7a2c: 10000 / 5000 BREACH
    chain ethereum: 10000 / 8000 BREACH
  reading A, single pass vs T0: pfusdc-vault 225174730 (eff bps 5025); total 225174730
  reading B, fixed point (30 passes): pfusdc-vault 0 (eff bps 10000); total 0
```
The vault is treated here as a one-leg reserve; WS10's shares are of a NAVCoin's whole counted backing, and other legs would enter the denominator. Reading A caps each bucket once at its limit x T0. Reading B repeats against each new total; the excess is counted at 0 (WS10 line 92), so a one-vault reserve goes to 0 (WS10 lines 60 and 76). Reading A is the more natural reading of "measured on counted (post-haircut) value".

## Fixtures (one row each)
| Tier row | line | amount | implied bps | counted |
|---|---|---:|---:|---:|
| 99.5% primary, clean | L14 | 1000000000 | 50 | 995000000 |
| 98.5% secondary, clean | L15 | 1000000000 | 150 | 985000000 |
| 50%, empty answer `0x` | L16 | 1000000000 | 5000 | 500000000 |
| 50%, RPC error | L17 | 1000000000 | 5000 | 500000000 |
| 50%, no readback | L18 | 1000000000 | 5000 | 500000000 |
| 0%, isBlacklisted=1 (synthetic) | L19 | 1000000000 | 10000 | 0 |
| 0%, Circle-blacklisted control (live) | L20 | 62019000000 | 10000 | 0 |

| Reserve (synthetic legs) | reading A total | reading B total |
|---|---|---|
| R1 two issuers, counted 70/30: no breach | L34 9950000000 | L35 9950000000 |
| R2 issuer breach, Circle 8016/7000 bps | L49 8921000000 | L50 6566666660 |
| R3 vault breach, one vault 5500/5000 | L64 9452500000 | L65 7462500000 |
| R4 chain breach, Ethereum 10000/8000 | L78 7960000000 | 0 (all legs 0; line quoted below) |

L79, verbatim: `  reading B, fixed point (99 passes): r4-circle-eth-1 0 (eff bps 10000); r4-circle-eth-2 0 (eff bps 10000); r4-tether-eth 0 (eff bps 10000); total 0`

## Raw reads, block 26639680 (2026-12-16T01:45:47Z), hash 0x1c1e0adf4c109440eaf789f24e200afe223ff02317775b2d5a400525eac77fc1 (`reads_ws10.json`); each request is the replay, its response follows
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a87000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000000000000"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0x70a08231000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x000000000000000000000000000000000000000000000000000000001afa51ac"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000000000001"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0x70a082310000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000e709ed6c0"}
```
Decode: 0 = clean (50 bps); 0x1afa51ac = 452612524 atoms; 1 = frozen (10000 bps); 0xe709ed6c0 = 62019000000 atoms.

## Checks and tests
```
9 PASS, 0 FAIL
Ran 14 tests in 0.007s
OK
```

## Notes
- Ambiguities WS10 leaves open, printed as two readings: (1) single pass vs fixed point, above; (2) in a reserve holding nothing but those two issuers, a primary (<= 70 %) and a secondary (<= 30 %), both caps hold only at exactly 70/30 of counted value (R1), while the 30 % row's rationale, "keeps a second, independently controlled leg", reads like a floor.
- Mapping: WS10 never names haircut_bps; it says haircuts "are applied inside the valuation policy so that the resulting `valuation_policy_hash` binds the haircut set into the proven epoch" (WS10 lines 83-85). The implied bps per leg is our mapping onto the chain's vault-bridge receipt field; the counted value uses crates/execution/src/vault_bridge_policy.rs compute_counted_value (lines 26-40), checked at nav_vault_asset_execution.rs 4045-4052. Eff bps is the smallest bps whose chain-formula value does not exceed the counted value.
- In reading B two equal legs can end a few atoms apart (R2): leftover atoms are removed in leg order.
- Not modelled: non-stablecoin backing legs, staleness beyond max_snapshot_age_blocks, the informational >= 2 % buffer, the depeg row (WS10 line 93), USDC paused(), any third issuer.
- Inputs: reads_ws10.json (four eth_calls, request and response verbatim) and fixtures.json (synthetic legs). Rerun: python3 ws10_calc.py run; python3 -m unittest -v test_ws10_calc.

## ws10_calc.py (full source, sha256 855e7d3c33e056dbb28240de026b3e0d6849bb2d6d8412a6f68610bde3cafdc0)
```python
#!/usr/bin/env python3
"""WS10 issuer-haircut and concentration calculator for stablecoin reserve legs.

WS10 is an unsigned proposal and is not claimed to govern the pfUSDC vault.

WS10 is postfiatorg/postfiatl1v2 docs/policies/ws10-issuer-freeze-and-reserve-
concentration-policy.md at 2449b304 ("policy documentation only"; its numbers are
"a proposal requiring explicit user sign-off"). This tool turns its proposed
haircut table (lines 87-92) and concentration limits (lines 63-68) into numbers.
Nothing upstream is changed.

The counted value uses the chain's own formula, ported from
crates/execution/src/vault_bridge_policy.rs compute_counted_value:
floor(amount_atoms * (10000 - haircut_bps) / 10000), an error above 10000 bps
and on u64 overflow. WS10 never names haircut_bps; mapping its tiers to that
field ("implied haircut_bps") is this tool's reading, not WS10's.

Standard library only. Usage:
  python ws10_calc.py read [--block N]   pin the live reads (keyless, one node) -> reads_ws10.json
  python ws10_calc.py run                offline: reads_ws10.json + fixtures.json -> stdout
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NODE = "https://gateway.tenderly.co/public/mainnet"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
PFUSDC_VAULT = "0xe7a432a28b20621a70e845c7f202004cf98e7a2c"   # nav-proof-watch exit_capacity.DEFAULT_CONFIG
CONTROL = "0x2b2a970c3c9bf0b7721564abb76b324d497df448"        # USDC Blacklisted event, block 26631785
SEL_IS_BLACKLISTED = "0xfe575a87"   # isBlacklisted(address), Keccak-256 derived (card G)
SEL_BALANCE_OF = "0x70a08231"       # balanceOf(address)

# WS10 proposed numbers, with their lines in the policy file at 2449b304.
STANDING_BPS = {"primary": 50, "secondary": 150}   # WS10 line 89: 0.5 % primary issuer, 1.5 % secondary
UNAVAILABLE_BPS = 5000                             # WS10 line 90: freeze readback unavailable -> 50 %
FROZEN_BPS = 10000                                 # WS10 line 91: issuer freeze confirmed -> 0 %
ISSUER_LIMIT_BPS = {"primary": 7000, "secondary": 3000}   # WS10 line 65, WS10 line 66
VAULT_LIMIT_BPS = 5000                             # WS10 line 67
CHAIN_LIMIT_BPS = 8000                             # WS10 line 68
U64_MAX = 2 ** 64 - 1


class PolicyError(ValueError):
    pass


def compute_counted_value(amount_atoms: int, haircut_bps: int) -> int:
    """Port of vault_bridge_policy::compute_counted_value (u64, checked)."""
    if not 0 <= amount_atoms <= U64_MAX:
        raise PolicyError("amount_atoms is not a u64")
    if haircut_bps > 10_000:
        raise PolicyError("vault_bridge_haircut_bps_too_high")
    product = amount_atoms * (10_000 - haircut_bps)
    if product > U64_MAX:
        raise PolicyError("vault_bridge_policy_arithmetic_overflow")
    return product // 10_000


def decode_bool_word(raw) -> int | None:
    """One 32-byte word holding 0 or 1, else None (unreadable)."""
    if not isinstance(raw, str) or len(raw) != 66 or not raw.startswith("0x"):
        return None
    try:
        value = int(raw[2:], 16)
    except ValueError:
        return None
    return value if value in (0, 1) else None


def decode_uint_word(raw) -> int | None:
    if not isinstance(raw, str) or len(raw) != 66 or not raw.startswith("0x"):
        return None
    try:
        return int(raw[2:], 16)
    except ValueError:
        return None


def readback(response_text) -> tuple[str, str]:
    """Freeze readback from a raw JSON-RPC response text: clean, frozen or unavailable."""
    if response_text is None:
        return "unavailable", "no readback"
    try:
        payload = json.loads(response_text)
    except (TypeError, ValueError):
        return "unavailable", "response is not JSON"
    if not isinstance(payload, dict) or "error" in payload:
        return "unavailable", "eth_call error"
    flag = decode_bool_word(payload.get("result"))
    if flag is None:
        return "unavailable", f"result {payload.get('result')!r} is not one 32-byte 0/1 word"
    return ("frozen", "isBlacklisted=1") if flag else ("clean", "isBlacklisted=0")


def tier_bps(rank: str, status: str) -> int:
    if rank not in STANDING_BPS:
        raise PolicyError(f"issuer rank {rank!r}: WS10's table covers a primary and a secondary issuer only")
    return {"clean": STANDING_BPS[rank], "unavailable": UNAVAILABLE_BPS, "frozen": FROZEN_BPS}[status]


def buckets(legs):
    """WS10 lines 78-79: aggregate by issuer, then vault address, then chain."""
    for dim in ("issuer", "vault", "chain"):
        groups = {}
        for leg in legs:
            key = {"issuer": leg["issuer"], "vault": leg["vault"].lower(), "chain": leg["chain"]}[dim]
            groups.setdefault(key, []).append(leg["leg_id"])
        for key in sorted(groups):
            if dim == "issuer":
                ranks = {leg["rank"] for leg in legs if leg["issuer"] == key}
                if len(ranks) != 1:
                    raise PolicyError(f"issuer {key} has legs with ranks {sorted(ranks)}")
                limit = ISSUER_LIMIT_BPS[ranks.pop()]
            else:
                limit = VAULT_LIMIT_BPS if dim == "vault" else CHAIN_LIMIT_BPS
            yield dim, key, limit, groups[key]


def one_pass(legs, counted: dict, denominator: int) -> dict:
    """Cap every bucket at limit x denominator, in WS10's order; the excess is counted at 0 (WS10 line 92)."""
    out = dict(counted)
    for _dim, _key, limit, ids in buckets(legs):
        cap = limit * denominator // 10_000
        total = sum(out[i] for i in ids)
        if total <= cap:
            continue
        excess = total - cap
        cuts = {i: excess * out[i] // total for i in ids}
        rest = excess - sum(cuts.values())
        for i in ids:                       # leftover atoms, one each, in leg order
            if rest == 0:
                break
            if out[i] - cuts[i] > 0:
                cuts[i] += 1
                rest -= 1
        for i in ids:
            out[i] -= cuts[i]
    return out


def evaluate(legs):
    """Haircut tier per leg, breaches on post-haircut shares, and both readings."""
    counted0 = {}
    for leg in legs:
        leg["bps"] = tier_bps(leg["rank"], leg["status"])
        leg["counted"] = compute_counted_value(leg["amount"], leg["bps"])
        counted0[leg["leg_id"]] = leg["counted"]
    total0 = sum(counted0.values())
    shares = []
    for dim, key, limit, ids in buckets(legs):
        s = sum(counted0[i] for i in ids)
        share = s * 10_000 // total0 if total0 else 0
        shares.append((dim, key, share, limit, s * 10_000 > limit * total0))
    reading_a = one_pass(legs, counted0, total0)
    reading_b, passes = dict(counted0), 0
    while True:
        nxt = one_pass(legs, reading_b, sum(reading_b.values()))
        passes += 1
        if nxt == reading_b or passes > 100_000:
            break
        reading_b = nxt
    return {"total0": total0, "shares": shares, "a": reading_a, "b": reading_b, "passes": passes}


def eff_bps(amount: int, counted: int) -> int:
    """The smallest haircut_bps whose chain-formula value does not exceed the counted value."""
    if not amount:
        return 0
    b = (amount - counted) * 10_000 // amount
    return b if compute_counted_value(amount, b) <= counted else b + 1


def short(addr: str) -> str:
    return addr[:6] + ".." + addr[-4:]


def fmt_leg(leg) -> str:
    return (f"{leg['leg_id']}: {leg['issuer']} {leg['rank']}, {leg['chain']}, vault {short(leg['vault'])}, "
            f"amount {leg['amount']}, readback {leg['status']} ({leg['why']}), bps {leg['bps']}, counted {leg['counted']}")


def fmt_reserve(name, legs, res) -> list[str]:
    lines = [f"== {name} =="]
    lines += ["  " + fmt_leg(leg) for leg in legs]
    lines.append(f"  post-haircut total T0 {res['total0']}; shares of T0 (bps, limit):")
    for dim, key, share, limit, breach in res["shares"]:
        lines.append(f"    {dim} {short(key) if key.startswith('0x') else key}: {share} / {limit} {'BREACH' if breach else 'ok'}")
    for label, key, extra in (("reading A, single pass vs T0", "a", ""),
                              ("reading B, fixed point", "b",
                               f" ({res['passes']} pass{'' if res['passes'] == 1 else 'es'})")):
        vals = res[key]
        parts = [f"{leg['leg_id']} {vals[leg['leg_id']]} (eff bps {eff_bps(leg['amount'], vals[leg['leg_id']])})"
                 for leg in legs]
        lines.append(f"  {label}{extra}: " + "; ".join(parts) + f"; total {sum(vals.values())}")
    return lines


def legs_from(spec, reads_by_label):
    legs = []
    for leg in spec:
        leg = dict(leg)
        if "amount_read" in leg:
            rec = reads_by_label[leg.pop("amount_read")]
            amount = decode_uint_word(json.loads(rec["response"]).get("result"))
            if amount is None:
                raise PolicyError(f"{leg['leg_id']}: balanceOf answer is not one 32-byte word")
            leg["amount"] = amount
        if "readback_read" in leg:
            rec = reads_by_label[leg.pop("readback_read")]
            leg["status"], leg["why"] = readback(rec["response"])
        else:
            leg["status"], leg["why"] = readback(leg.pop("readback_response", None))
        legs.append(leg)
    return legs


def render() -> str:
    reads = json.loads((HERE / "reads_ws10.json").read_text(encoding="utf-8"))
    fixtures = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    by_label = {r["label"]: r for r in reads["reads"]}
    out = ["WS10 haircut calculator. WS10 is an unsigned proposal and is not claimed to govern the pfUSDC vault.",
           f"live reads: block {reads['block']} ({reads['block_time_utc']}), hash {reads['block_hash']}, node {reads['node']}",
           ""]
    checks, all_legs = [], []
    # live: the pfUSDC vault as a one-leg reserve, and the confirmed-freeze tier on the control address
    live = legs_from(fixtures["live"]["pfusdc_reserve"], by_label)
    res = evaluate(live)
    out += fmt_reserve("pfUSDC vault (live, one leg)", live, res)
    all_legs += live
    checks.append(("reading A within every cap", res))
    ctrl = legs_from(fixtures["live"]["control_tier"], by_label)
    for leg in ctrl:
        leg["bps"] = tier_bps(leg["rank"], leg["status"])
        leg["counted"] = compute_counted_value(leg["amount"], leg["bps"])
    out += ["", "== tier rows (one leg each; concentration not applied) =="]
    tier_legs = legs_from(fixtures["tiers"], by_label) + ctrl
    for leg in tier_legs:
        leg["bps"] = tier_bps(leg["rank"], leg["status"])
        leg["counted"] = compute_counted_value(leg["amount"], leg["bps"])
        out.append("  " + fmt_leg(leg))
    all_legs += tier_legs
    for name, spec in fixtures["reserves"].items():
        legs = legs_from(spec, by_label)
        r = evaluate(legs)
        out += [""] + fmt_reserve(name, legs, r)
        all_legs += legs
        checks.append(("reading A within every cap", r))
    # reconciliation
    out += ["", "Checks:"]
    passed, failed = 0, 0

    def check(ok, text):
        nonlocal passed, failed
        out.append(("PASS " if ok else "FAIL ") + text)
        passed, failed = passed + ok, failed + (not ok)

    check(all(leg["counted"] == leg["amount"] * (10_000 - leg["bps"]) // 10_000 for leg in all_legs),
          f"every leg's counted value = floor(amount x (10000 - bps) / 10000) ({len(all_legs)} legs)")
    check(all(leg["bps"] == tier_bps(leg["rank"], leg["status"]) for leg in all_legs),
          "every leg's bps is its WS10 tier: 50 primary / 150 secondary clean, 5000 unavailable, 10000 frozen")
    blocks = {r["block"] for r in reads["reads"]}
    check(blocks == {reads["block"]}, f"all {len(reads['reads'])} live reads at block {reads['block']}")
    caps_ok, fixed_ok, order_ok = True, True, True
    for _label, r in checks:
        legs_in = [leg for leg in all_legs if leg["leg_id"] in r["a"]]
        for _dim, _key, limit, ids in buckets(legs_in):
            caps_ok &= sum(r["a"][i] for i in ids) <= limit * r["total0"] // 10_000
            tb = sum(r["b"].values())
            fixed_ok &= sum(r["b"][i] for i in ids) <= limit * tb // 10_000
        fixed_ok &= one_pass(legs_in, r["b"], sum(r["b"].values())) == r["b"]
        order_ok &= sum(r["b"].values()) <= sum(r["a"].values()) <= r["total0"]
    eff_ok, n_eff = True, 0
    for _label, r in checks:
        for leg in [leg for leg in all_legs if leg["leg_id"] in r["a"]]:
            for val in (r["a"][leg["leg_id"]], r["b"][leg["leg_id"]]):
                e = eff_bps(leg["amount"], val)
                eff_ok &= compute_counted_value(leg["amount"], e) <= val
                eff_ok &= e == 0 or compute_counted_value(leg["amount"], e - 1) > val
                if val == leg["counted"]:
                    eff_ok &= e == leg["bps"]
                n_eff += 1
    check(eff_ok, f"every printed eff bps is the smallest bps whose chain-formula value does not exceed the leg's "
                  f"counted value, and equals the tier bps where no limit cut the leg ({n_eff} values)")
    check(caps_ok, "reading A: every issuer, vault and chain bucket is within its cap on T0")
    check(fixed_ok, "reading B: every bucket is within its cap on its own total, and one more pass changes nothing")
    check(order_ok, "for every reserve, reading B total <= reading A total <= T0")
    printed_ok, n_lines = True, 0
    for line in out:
        if line.startswith("  reading "):
            parts = line.split(": ", 1)[1].split("; ")
            values = [int(re.search(r" (\d+) \(eff bps \d+\)$", p).group(1)) for p in parts[:-1]]
            total = int(re.fullmatch(r"total (\d+)", parts[-1]).group(1))
            printed_ok &= sum(values) == total
            n_lines += 1
    check(printed_ok and n_lines > 0, f"each printed reading total equals the sum of its printed legs ({n_lines} lines)")
    text = "\n".join(out)
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="WS10 haircut calculator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read")
    rd.add_argument("--block", type=int, default=None)
    sub.add_parser("run")
    a = ap.parse_args(argv)
    if a.cmd == "read":
        return pin_reads(a.block)
    first, second = render(), render()
    lines = first.split("\n")
    ok = first == second
    lines.append(("PASS " if ok else "FAIL ") + "the report renders byte-identically twice in one run")
    n_pass = sum(1 for line in lines if line.startswith("PASS "))
    n_fail = sum(1 for line in lines if line.startswith("FAIL "))
    lines.append(f"{n_pass} PASS, {n_fail} FAIL")
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return 0 if n_fail == 0 else 1


# ---------------------------------------------------------------- live reads (network, keyless)

def post(body: str) -> tuple[int, str]:
    req = urllib.request.Request(NODE, data=body.encode(), headers={
        "Content-Type": "application/json", "User-Agent": "ws10-calc/1 (read-only)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8")


def rpc_body(method, params) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, separators=(",", ":"))


def pin_reads(block) -> int:
    if block is None:
        _s, text = post(rpc_body("eth_blockNumber", []))
        block = int(json.loads(text)["result"], 16)
    _s, text = post(rpc_body("eth_getBlockByNumber", [hex(block), False]))
    blk = json.loads(text)["result"]
    word = lambda a: a.lower().replace("0x", "").rjust(64, "0")
    calls = [("usdc_isBlacklisted_pfusdc_vault", SEL_IS_BLACKLISTED + word(PFUSDC_VAULT)),
             ("usdc_balanceOf_pfusdc_vault", SEL_BALANCE_OF + word(PFUSDC_VAULT)),
             ("usdc_isBlacklisted_control", SEL_IS_BLACKLISTED + word(CONTROL)),
             ("usdc_balanceOf_control", SEL_BALANCE_OF + word(CONTROL))]
    reads = []
    for label, data in calls:
        body = rpc_body("eth_call", [{"to": USDC, "data": data}, hex(block)])
        status, text = post(body)
        reads.append({"label": label, "block": block, "node": NODE, "http_status": status,
                      "request": body, "response": text.strip()})
    doc = {"schema": "ws10-calc.reads.v1", "pulled_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "block": block, "block_hash": blk["hash"],
           "block_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(blk["timestamp"], 16))),
           "node": NODE, "reads": reads}
    (HERE / "reads_ws10.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in reads:
        print(r["label"], r["response"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
