#!/usr/bin/env python3
"""Before/after replay of the basis_policy stake double count, keyless.

Loads Post Fiat's python/postfiat_rpc/basis_policy.py at two pinned commits (upstream before the fix, and the
fix branch) from raw.githubusercontent.com. Reads one mainnet Solana stake account (getBalance and getAccountInfo
jsonParsed, finalized), builds the observation the way solana.observe() does, and evaluates a 1:1-hedged book
with both versions. Then shows the fixed version refusing an observation whose delegation exceeds its balance.

  python replay_basis_fix.py            replay from the archived reads (solana_reads.json, no network for Solana)
  python replay_basis_fix.py --live     read the account again from api.mainnet-beta.solana.com first
Python 3.9+, standard library only. Writes replay_output_archived.txt, or replay_output_live.txt and solana_reads_live.json with --live.
"""
import hashlib
import json
import os
import sys
import types
import urllib.request
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ACCOUNT = "2oZ8LtZeDqRfr4f1L9BTxPP25bEXzZSVnmsZ68szqa51"
SOLANA = "https://api.mainnet-beta.solana.com"
OLD = ("upstream postfiatorg/postfiatl1v2 @ 63184dc (before)",
       "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/63184dc808215fb108003bd3d9ef7b85c7ad0b47/"
       "python/postfiat_rpc/basis_policy.py",
       "basis_policy_before.py", "24c7470c96d6da4d2bc76a1674654613fe0086e044cf4c6e90ebe181d8eca19d")
NEW = ("PR #757 commit 8c9bc27 (after)",
       "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/8c9bc2715afef59bde0275a6829edc62eede07cd/"
       "python/postfiat_rpc/basis_policy.py",
       "basis_policy_after.py", "03255de4a8420cbbcae28e00b9b07f302ab74b2710804fb225c1afe2af8a821a")
MARK = Decimal("150")
UA = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}


def get(url, body=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()


def load_policy(label, url, archived, sha):
    """Fetch the pinned file; use it only if it matches the archived copy's sha256, else use the archived copy."""
    with open(os.path.join(HERE, archived), "rb") as f:
        local = f.read()
    if hashlib.sha256(local).hexdigest() != sha:
        raise SystemExit(f"{archived} does not match its recorded sha256")
    try:
        fetched = get(url)
        src, how = (fetched, "fetched, sha256 matches the archived copy") if hashlib.sha256(fetched).hexdigest() == sha \
            else (local, "fetched copy differs; archived copy used")
    except Exception as e:
        src, how = local, f"fetch failed ({type(e).__name__}); archived copy used"
    mod = types.ModuleType("basis_policy_" + archived[:-3])
    exec(compile(src.decode("utf-8"), url, "exec"), mod.__dict__)
    return label, f"{url} ({how}; archived as {archived})", mod


def solana_reads(live):
    path = os.path.join(HERE, "solana_reads.json")
    if live:
        out = []
        for method, params in (("getBalance", [ACCOUNT, {"commitment": "finalized"}]),
                               ("getAccountInfo", [ACCOUNT, {"encoding": "jsonParsed", "commitment": "finalized"}])):
            body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
            out.append({"url": SOLANA, "body": body, "response": json.loads(get(SOLANA, body))})
        return out
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    live = "--live" in sys.argv
    reads = solana_reads(live)
    bal = reads[0]["response"]["result"]
    info = reads[1]["response"]["result"]
    parsed = info["value"]["data"]["parsed"]["info"]
    balance = int(bal["value"])
    delegated = int(parsed["stake"]["delegation"]["stake"])
    obs = {"schema": "nav-observation-solana-v1", "address": ACCOUNT, "balance_lamports": balance,
           "stake": {"delegated_lamports": delegated,
                     "rent_exempt_reserve_lamports": int(parsed["meta"]["rentExemptReserve"]),
                     "voter": parsed["stake"]["delegation"]["voter"]}}
    sol = Decimal(balance) / Decimal(10 ** 9)
    hl = {"perp": {"account_value": "5000.0", "total_margin_used": "1500.0",
                   "positions": [{"coin": "SOL", "szi": f"-{sol}", "entry_px": "150.0", "position_value": "0",
                                  "unrealized_pnl": "0.0", "margin_used": "1500.0"}]}}
    lines = [f"Account {ACCOUNT} ({'read live' if live else 'archived reads in solana_reads.json'})",
             f"getBalance: slot {bal['context']['slot']}, {balance} lamports",
             f"getAccountInfo jsonParsed: slot {info['context']['slot']}, delegation.stake {delegated}, "
             f"owner {info['value']['owner']}",
             f"Book: this one stake account, short {sol} SOL on Hyperliquid (1:1 hedge), mark {MARK}, "
             "equity 5000.0, margin used 1500.0, hedge band 500 bp",
             "(The mark and the Hyperliquid leg are illustrative inputs; the stake account is real.)", ""]
    results = []
    for label, url, mod in (load_policy(*OLD), load_policy(*NEW)):
        d = mod.policy_descriptor("SOL", solana_accounts=[ACCOUNT], hyperliquid_accounts=["0xabc"],
                                  hedge_band_bp=500, min_margin_ratio_bp=20000)
        r = mod.evaluate(d, [obs], hl, MARK)
        lines += [label, f"  source: {url}",
                  f"  staked_qty {r['staked_qty']} SOL | staked_value {r['staked_value']} | nav {r['nav']} | "
                  f"hedge_gap_bp {r['hedge_gap_bp']} | hedge_within_band {r['invariants']['hedge_within_band']} | "
                  f"strategy_pass {r['strategy_pass']}"]
        bad = dict(obs, balance_lamports=0)
        try:
            r2 = mod.evaluate(d, [bad], hl, MARK)
            lines.append(f"  balance 0 with delegation {delegated}: valued, staked_qty {r2['staked_qty']} SOL")
            refused = False
        except ValueError as e:
            lines.append(f"  balance 0 with delegation {delegated}: refused, ValueError: {e}")
            refused = True
        lines.append("")
        results.append((r, refused))
    (old_r, old_ref), (new_r, new_ref) = results
    bal_sol = Decimal(balance) / Decimal(10 ** 9)
    checks = [
        ("both reads are the same stake account (owner Stake111..., delegation <= balance)",
         info["value"]["owner"] == "Stake11111111111111111111111111111111111111" and delegated <= balance
         and int(info["value"]["lamports"]) == balance),
        (f"before: staked_qty = balance + delegation ({old_r['staked_qty']} SOL)",
         Decimal(old_r["staked_qty"]) == Decimal(balance + delegated) / Decimal(10 ** 9)),
        (f"after: staked_qty = balance once ({new_r['staked_qty']} SOL)", Decimal(new_r["staked_qty"]) == bal_sol),
        ("before: the 1:1 hedged book fails the 500 bp band; after: it passes",
         old_r["invariants"]["hedge_within_band"] is False and new_r["invariants"]["hedge_within_band"] is True),
        ("before: delegation above balance is valued; after: it is refused with ValueError",
         old_ref is False and new_ref is True),
    ]
    lines += ["Checks:"] + [f"  {'PASS' if ok else 'FAIL'}  {t}" for t, ok in checks]
    fails = sum(not ok for _, ok in checks)
    lines += ["", f"{len(checks) - fails} PASS, {fails} FAIL"]
    text = "\n".join(lines)
    print(text)
    name = "replay_output_live.txt" if live else "replay_output_archived.txt"
    if live:
        with open(os.path.join(HERE, "solana_reads_live.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(reads, f, indent=1, sort_keys=True)
            f.write("\n")
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
