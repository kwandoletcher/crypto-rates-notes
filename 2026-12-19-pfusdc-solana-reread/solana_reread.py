#!/usr/bin/env python3
"""The Solana leg of pfUSDC backing, read again. Standard library only, no keys.

postfiatorg/postfiatl1v2 docs/status/bridge-audit-map.md (at 276b64cb) records three upgradeable Solana mainnet
programs (vault, recorder, egress verifier), a vault config and a USDC custody account, read on 21 and 25 November.
This script reads them again at one finalized slot and compares each value with the map: deployed-code SHA-256, size,
last deploy slot, upgrade authority, and the config's mint and route binding. It then lists every USDC movement in
and out of the custody account since its creation and reconciles the net to the account's balance.

  python3 solana_reread.py          rebuild everything from the committed archives (no network)
  python3 solana_reread.py --live   re-read from the keyless public Solana RPC and rewrite the archives

Reads go through ../replaykit/replaykit.py. Archives in this folder, every RPC request and response raw:
  reads_key.jsonl            finalized slot, the upgrade-authority account, the custody signature list
  reads_accounts.jsonl.gz    one getMultipleAccounts call for the 8 accounts (programs, ProgramData, config, custody)
  reads_tx.jsonl.gz          getTransaction for every custody signature
  reads_sources.jsonl.gz     upstream lines cited (numbered excerpts with each whole file's sha256 and length)
Writes: programs.csv, ledger.csv, reconciliation.txt. Prints the checks; run_output.txt is this output.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
import sys
import time
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "replaykit"))
import replaykit  # noqa: E402

RPC = "https://api.mainnet-beta.solana.com"
LOADER = "BPFLoaderUpgradeab1e11111111111111111111111"
TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
SYSTEM = "11111111111111111111111111111111"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
CONFIG = "JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG"
CUSTODY = "AhmUaCijypvcbYMDxeXVbUPqjPX1tiHfLH6NWkYnQTCi"
AUTHORITY = "4JJEuaYtJvgtMVixTbXfppHJPh6tcU5g7g7UtkvxK3sB"
HEADER = 45                          # ProgramData header: 4-byte type, 8-byte slot, 1-byte option, 32-byte authority
# name: (program, ProgramData, map line, map SHA-256 of every byte after the header, map bytes, map last deploy slot)
PROGRAMS = {
    "vault": ("GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G", "ETTLit4rUBtkYdjYfV9LNAz6GwT9yPHj32PRVpWZ7szB", 43,
              "75371e9a74f6ac2b5462f9e286f11396e3dee9f9f621cba1ec5cc55fee3a95aa", 85784, 471290952),
    "recorder": ("2fWk8a86FXqGAWCuypnEuQnhuKBUUaw4vxv7FX8Haem6", "73bHxuEQUjM9EsyG61YtbbT59CfRFoS1PE3SgAAZsuBi", 44,
                 "d6400718d5e329052d72c0ee686f471427db346d32ca0124b7b35ec26d39577c", 66488, 471291424),
    "egress verifier": ("8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF", "D7YLTGrEHo3aLeREBtX5ZBXwSaWKyndPXzuJYQ5HDFmN",
                        45, "3b16fc309501814e0bba718ecadb80f02993f6f355153a13f37ae9d47d29354c", 116928, 471292217),
}
# the map's note on the egress verifier's 24 November upgrade (L15-L22): full code, its first 123,152 bytes, zero fill
VERIFIER_NOTE = {"bytes": 127168, "slot": 473433318, "sha256": "3406becc6db7ba7c250f8db55dc43965656093bb4ceb3e330d2f452edd465fdf",
                 "build_bytes": 123152, "build_sha256": "4091ee16db29154e7aae642b637320c0a0d0cdee110da88d07416ab7b1c15b21"}
MAP_BINDING = "e34b1b03a04b54eab4fbc229c3bc75051ed8ce7374939c968e44c04050370628"   # map L194
L1 = "276b64cbdb77b1e8acfc6445669561dc461f0d20"
RAW = "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{sha}/{path}"
EXCERPTS = {  # name: (path, lines kept, whole-file sha256, whole-file bytes)
    "map": ("docs/status/bridge-audit-map.md", [15, 16, 17, 18, 19, 20, 21, 22, 39, 43, 44, 45, 94, 194, 249],
            "f87a9efd7413d62214cbc0d8c7e5d457b95ab215f5f39eee99b3e7d5886e1784", 26414),
    "runbook": ("ops/sol-live/RUNBOOK-LIVE.md", [465], None, None),
    "orders": ("docs/review/solana-live-history/task-m-orders.md", [6], None, None),
}
EXCERPT_FORMAT = ("cited lines only, keyed by line number; sha256, bytes and line_count are of the whole file at the "
                  "pinned commit, which --live fetches and checks before keeping the lines")
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58(b):
    n = int.from_bytes(b, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + s


class Source(replaykit.Source):
    headers = HEADERS
    attempts = 8
    pause = 0.6

    def rpc(self, method, params, label):
        r = self.get(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label)
        if "result" not in r:
            raise SystemExit(f"{label}: no result: {r}")
        return r["result"]

    def excerpt(self, name, label):
        path, keep, sha, size = EXCERPTS[name]
        url = RAW.format(sha=L1, path=path)
        body = {"excerpt_lines": keep}
        k = self.key(url, body)
        if k not in self.used:
            self.used.append(k)
        if k not in self.index:
            if not self.fetch:
                raise SystemExit(f"replay: no archived read for {label}")
            full = replaykit.Source.__new__(type(self))
            replaykit.Source.__init__(full, {"reads": []}, True)
            lines = full.get(url, None, label, text=True)
            raw = "\n".join(lines).encode("utf-8")
            if sha and (hashlib.sha256(raw).hexdigest() != sha or len(raw) != size):
                raise SystemExit(f"{label}: the file at the pinned commit does not match its sha256 and length")
            rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "response": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "line_count": len(lines),
                                "lines": {str(n): lines[n - 1] for n in keep}}, "format": EXCERPT_FORMAT}
            self.archive["reads"].append(rec)
            self.index[k] = rec
        r = self.index[k]["response"]
        if (sha and (r["sha256"] != sha or r["bytes"] != size)) or sorted(int(n) for n in r["lines"]) != sorted(keep):
            raise SystemExit(f"{label}: archived excerpt does not match the pinned file")
        return {int(n): ln for n, ln in r["lines"].items()}, r


def usdc(n):
    return f"{Decimal(n) / 10**6:.6f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="re-read from the public RPC and rewrite the archives")
    args = ap.parse_args()
    files = {n: os.path.join(HERE, n) for n in ("reads_key.jsonl", "reads_accounts.jsonl.gz", "reads_tx.jsonl.gz",
                                                 "reads_sources.jsonl.gz")}
    arch = {"reads": []} if args.live else replaykit.read_archive([files[n] for n in files])
    src = Source(arch, args.live)
    checks = []

    def check(name, ok, detail=""):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))

    mp, map_meta = src.excerpt("map", "S map")
    runbook, _ = src.excerpt("runbook", "S runbook")
    orders, _ = src.excerpt("orders", "S orders")
    print(f"Audit map at {L1[:8]}: sha256 {map_meta['sha256']}, {map_meta['bytes']} bytes (S map)")

    # ------------------------------------------------------------ one slot for every account
    fin = src.rpc("getSlot", [{"commitment": "finalized"}], "K01 finalized slot at pull time")
    names = [(n, p[0]) for n, p in PROGRAMS.items()] + [(n + " ProgramData", p[1]) for n, p in PROGRAMS.items()] + \
            [("config", CONFIG), ("custody", CUSTODY)]
    got = src.rpc("getMultipleAccounts", [[a for _, a in names], {"encoding": "base64", "commitment": "finalized",
                                                                  "minContextSlot": fin}], "K02 getMultipleAccounts")
    PIN = got["context"]["slot"]
    bt = src.rpc("getBlockTime", [PIN], "K05 block time of the pinned slot")
    print(f"Pinned slot {PIN} ({time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(bt))}, K05): the context slot of one "
          f"finalized getMultipleAccounts call for all 8 accounts (K02)")
    check("all 8 accounts read in one call at one finalized slot", PIN >= fin and len(got["value"]) == 8 and all(got["value"]),
          f"context slot {PIN}; finalized slot just before the call {fin} (K01, K02)")
    acc = {n: (a, v) for (n, a), v in zip(names, got["value"])}

    # ------------------------------------------------------------ programs against the map
    for n, (pid, pd, line, msha, mbytes, mslot) in PROGRAMS.items():
        check(f"map L{line} names {n} {pid[:6]}... with ProgramData {pd[:6]}...", pid in mp[line] and pd in mp[line] and msha in mp[line])
    rows, auths = [], set()
    for n, (pid, pd, line, msha, mbytes, mslot) in PROGRAMS.items():
        _, pv = acc[n]
        pdata = base64.b64decode(pv["data"][0])
        _, dv = acc[n + " ProgramData"]
        d = base64.b64decode(dv["data"][0])
        code = d[HEADER:]
        last = int.from_bytes(d[4:12], "little")
        auth = b58(d[13:45]) if d[12] == 1 else None
        auths.add(auth)
        sha = hashlib.sha256(code).hexdigest()
        check(f"{n}: loader-owned executable program pointing at the map's ProgramData",
              pv["owner"] == LOADER and pv["executable"] and int.from_bytes(pdata[:4], "little") == 2 and b58(pdata[4:36]) == pd,
              f"owner {pv['owner']} (K02)")
        if n == "egress verifier":
            build = hashlib.sha256(code[:VERIFIER_NOTE["build_bytes"]]).hexdigest()
            zero = not any(code[VERIFIER_NOTE["build_bytes"]:])
            same = (len(code), last, sha) == (VERIFIER_NOTE["bytes"], VERIFIER_NOTE["slot"], VERIFIER_NOTE["sha256"])
            check(f"{n}: equals the map's 24 November upgrade note (L15-L22), not the L{line} table row", same and build ==
                  VERIFIER_NOTE["build_sha256"] and zero and sha != msha,
                  f"{len(code)} bytes, last deploy {last}, sha256 {sha}; first {VERIFIER_NOTE['build_bytes']} bytes {build}; "
                  f"rest zero {zero}; table row {mbytes} bytes, slot {mslot}, {msha[:16]}...")
            vs = "L15-L22 note"
        else:
            build = ""
            check(f"{n}: equals the map's L{line} table row", (len(code), last, sha) == (mbytes, mslot, msha),
                  f"{len(code)} bytes, last deploy {last}, sha256 {sha}")
            vs = f"L{line} table"
        rows.append([n, pid, pd, len(code), last, sha, build, auth, vs, mbytes, mslot, msha])
    check("one upgrade authority for all three programs, still set (map L39: each had one)", len(auths) == 1 and None not in auths,
          f"{AUTHORITY}")
    ar = src.rpc("getAccountInfo", [AUTHORITY, {"encoding": "base64", "commitment": "finalized", "minContextSlot": PIN}],
                 "K03 upgrade-authority account")["value"]
    check("the upgrade authority is a system-owned account with no data", ar["owner"] == SYSTEM and not ar["executable"]
          and base64.b64decode(ar["data"][0]) == b"", "K03")
    check("the repo's runbook names this address as the upgrade authority", AUTHORITY in runbook[465] and
          "Upgrade authority" in runbook[465], "ops/sol-live/RUNBOOK-LIVE.md L465")

    # ------------------------------------------------------------ config and custody
    _, cv = acc["config"]
    cfg = base64.b64decode(cv["data"][0])
    check("config is owned by the vault program", cv["owner"] == PROGRAMS["vault"][0], f"{len(cfg)} bytes (K02)")
    check("config bytes 0-31 = the USDC mint, as map L94 states", b58(cfg[0:32]) == USDC and USDC in mp[94], b58(cfg[0:32]))
    check("config bytes 32-63 = the route binding map L194 states", cfg[32:64].hex() == MAP_BINDING and MAP_BINDING in mp[194],
          "0x" + cfg[32:64].hex())
    _, tv = acc["custody"]
    tok = base64.b64decode(tv["data"][0])
    balance = int.from_bytes(tok[64:72], "little")
    check("custody is a USDC token account owned by the config PDA, as map L94 states",
          tv["owner"] == TOKEN and b58(tok[0:32]) == USDC and b58(tok[32:64]) == CONFIG and CUSTODY in mp[94],
          f"amount {balance} atoms = {usdc(balance)} USDC (K02)")

    # ------------------------------------------------------------ every custody movement since creation
    sigs, before, page = [], None, 0
    while True:
        p = {"limit": 1000, "commitment": "finalized", "minContextSlot": PIN}
        if before:
            p["before"] = before
        page += 1
        res = src.rpc("getSignaturesForAddress", [CUSTODY, p], f"K04 custody signatures page {page}")
        sigs += res
        if len(res) < 1000:
            break
        before = res[-1]["signature"]
    sigs = [s for s in sigs if s["slot"] <= PIN]
    sigs.reverse()
    vault = PROGRAMS["vault"][0]
    led, prev, breaks, failed = [], 0, [], []
    for i, s in enumerate(sigs, 1):
        tx = src.rpc("getTransaction", [s["signature"], {"encoding": "jsonParsed", "commitment": "finalized",
                                                         "maxSupportedTransactionVersion": 0}], f"T{i:02d} {s['signature']}")
        keys = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"]]
        ix = keys.index(CUSTODY)
        pre = [int(b["uiTokenAmount"]["amount"]) for b in tx["meta"]["preTokenBalances"] if b["accountIndex"] == ix]
        post = [int(b["uiTokenAmount"]["amount"]) for b in tx["meta"]["postTokenBalances"] if b["accountIndex"] == ix]
        pre_v, post_v = (pre[0] if pre else 0), (post[0] if post else (pre[0] if pre else 0))
        top = [x["programId"] for x in tx["transaction"]["message"]["instructions"]]
        inner = [x["programId"] for g in (tx["meta"].get("innerInstructions") or []) for x in g["instructions"]]
        if tx["meta"]["err"] is not None:
            failed.append((i, s["signature"], post_v - pre_v))
            continue
        if pre_v != prev:
            breaks.append((i, prev, pre_v))
        prev = post_v
        led.append({"n": i, "slot": tx["slot"], "time": tx["blockTime"], "sig": s["signature"], "pre": pre_v, "post": post_v,
                    "delta": post_v - pre_v, "top": top, "inner": inner, "created": not pre and bool(post)})
    moves = [x for x in led if x["delta"] != 0]
    ins, outs = [x for x in moves if x["delta"] > 0], [x for x in moves if x["delta"] < 0]
    net = sum(x["delta"] for x in moves)
    first = led[0]
    check("the first transaction creates the custody account at 0", first["created"] and first["pre"] == 0 and first["post"] == 0,
          f"slot {first['slot']} (T01)")
    check("every failed transaction left the custody balance unchanged", all(d == 0 for _, _, d in failed),
          f"{len(failed)} failed: " + ", ".join(f"T{i:02d}" for i, _, _ in failed))
    check("continuity: each pre balance equals the previous post balance", not breaks, f"{len(led)} successful transactions, {len(breaks)} breaks")
    check("net of all movements equals the custody balance", net == balance, f"{net} vs {balance} atoms")
    o_v = sum(vault in x["top"] + x["inner"] for x in outs)
    check("every outflow invokes the vault program", o_v == len(outs), f"{o_v} of {len(outs)}")
    i_v = sum(vault in x["top"] for x in ins)
    check("every inflow calls the vault program at the top level", i_v == len(ins), f"{i_v} of {len(ins)}")

    # ------------------------------------------------------------ outputs
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["program", "program_id", "programdata", "code_bytes", "last_deploy_slot", "code_sha256",
                "first_123152_bytes_sha256", "upgrade_authority", "compared_with", "map_table_bytes",
                "map_table_last_deploy_slot", "map_table_sha256"])
    w.writerows(rows)
    with open(os.path.join(HERE, "programs.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(buf.getvalue())
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["row", "tx_read", "slot", "block_time_utc", "signature", "direction", "amount_usdc", "pre_usdc", "post_usdc",
                "top_level_programs", "vault_invoked"])
    for k, x in enumerate(moves, 1):
        w.writerow([k, f"T{x['n']:02d}", x["slot"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(x["time"])), x["sig"],
                    "in" if x["delta"] > 0 else "out", usdc(abs(x["delta"])), usdc(x["pre"]), usdc(x["post"]),
                    " ".join(dict.fromkeys(x["top"])), "top level" if vault in x["top"] else "inner" if vault in x["inner"] else "no"])
    with open(os.path.join(HERE, "ledger.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(buf.getvalue())
    rec = [
        f"pfUSDC Solana custody {CUSTODY} at finalized slot {PIN}",
        f"signatures to the pin: {len(sigs)} ({len(led)} successful, {len(failed)} failed)",
        f"movements: {len(moves)} (in {len(ins)}, out {len(outs)})",
        f"in: {sum(x['delta'] for x in ins)} atoms ({usdc(sum(x['delta'] for x in ins))} USDC)",
        f"out: {-sum(x['delta'] for x in outs)} atoms ({usdc(-sum(x['delta'] for x in outs))} USDC)",
        f"net: {net} atoms ({usdc(net)} USDC)",
        f"custody balance at {PIN}: {balance} atoms; unexplained delta: {balance - net} atoms",
        f"continuity breaks: {len(breaks)}",
        f"{o_v} of {len(outs)} outflows invoke the vault program",
        "coverage gaps: one RPC backend (" + RPC + "); " + f"{len(failed)} failed transaction(s) read and found to move nothing",
    ]
    with open(os.path.join(HERE, "reconciliation.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rec) + "\n")
    print("\n" + "\n".join(rec))
    print("\nOther recorder address named in docs/review/solana-live-history/task-m-orders.md L6, not read here: "
          + ("present" if "GJFyKmt56fLKEVtW3xdZzRPv4ebEoRcEbu7cBsqgbMmZ" in orders[6] else "absent"))
    for n in ("programs.csv", "ledger.csv", "reconciliation.txt"):
        with open(os.path.join(HERE, n), "rb") as f:
            print(f"sha256 {hashlib.sha256(f.read()).hexdigest()}  {n}")
    if args.live:
        used = replaykit.used_reads(arch, src.used)
        groups = {n: [] for n in files}
        for r in used:
            lab = r["label"]
            groups["reads_sources.jsonl.gz" if lab.startswith("S ") else "reads_tx.jsonl.gz" if lab.startswith("T")
                   else "reads_accounts.jsonl.gz" if lab.startswith("K02") else "reads_key.jsonl"].append(r)
        for n, rs in groups.items():
            replaykit.write_reads(files[n], rs)
    passed = sum(checks)
    print(f"\n{passed} PASS / {len(checks) - passed} FAIL")
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
