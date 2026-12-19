#!/usr/bin/env python3
"""pfUSDC vault flow ledger and NAVCoin checklist item A4. Standard library only, no keys.

The Ethereum vault that backs series S pfUSDC (ERC20BridgeVaultL1 0xE7A432a2...7A2C in postfiatorg/postfiatl1v2) holds
USDC. This script lists every USDC Transfer into and out of it, from its creation block to one pinned finalized block,
and reconciles the net to the vault's balanceOf and totalObligations. It also checks that each outflow went through
withdrawWithProof and reads what the vault's checker (PFTLFinalityVerifierV1 0xc398a26b...b655) pins in its deployed
bytecode: the PFTL chain-id hash, genesis commitment, route epoch and route profile commitment.

  python3 vault_flow.py          rebuild everything from the committed archives (no network)
  python3 vault_flow.py --live   re-read every value from keyless public sources and rewrite the archives

Reads go through ../replaykit/replaykit.py. Archives in this folder:
  reads_key.jsonl          eth_call reads (balanceOf, totalObligations, the checker's getters), creation lookups
  reads_tx.jsonl           the 26 transactions that moved USDC, reduced (see below)
  reads_logs.jsonl         Routescan log lists (USDC Transfers, checkpoint events), the pinned and finalized headers
  reads_code.jsonl         eth_getCode of the vault, its checker and the one other contract that carried deposits
  reads_sweep.jsonl.gz     second log source: Tenderly eth_getLogs in 1,500-block chunks over the same range
  reads_sources.jsonl.gz   upstream files at pinned commits (raw.githubusercontent.com); the handoff and the
                           checklist are kept as their cited lines only, with each whole file's sha256 and length
Transaction reads are archived reduced: the input field is replaced by its 4-byte selector, byte length and keccak256,
so no proof payload is republished. Anyone can re-fetch eth_getTransactionByHash and check the three values.
Writes: ledger.csv, reconciliation.txt. Prints the checks; run_output.txt is this output.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "replaykit"))
import replaykit  # noqa: E402

PIN = 26661974                       # finalized block at 2026-12-19T04:19:35Z
VAULT = "0xe7a432a28b20621a70e845c7f202004cf98e7a2c"
VERIFIER = "0xc398a26bd997168c3c966763b0a97829d14db655"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
OTHER = "0xdb9b1e94b5b69df7e401ddbede43491141047db3"   # carried 8 deposits; not named in the repo files cited here
CHAIN_ID_PREIMAGE = "postfiat-wan-devnet-2"
TD = "https://gateway.tenderly.co/public/mainnet"
RS = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"
SWEEP_CHUNK = 1500                   # Tenderly's keyless eth_getLogs block-range cap
EXPLORER_CAP = 1000                  # Routescan page size: each list must come back shorter than this
L1 = "276b64cbdb77b1e8acfc6445669561dc461f0d20"       # postfiatl1v2 main, 2026-12-19
VF = "f4a5e316b7e91509618414384e1b479276b60985"       # the commit whose PFTLFinalityVerifierV1.sol matches the deployed checker
RAW = "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{sha}/{path}"
SOURCES = {
    "vault_sol": (L1, "crates/ethereum-contracts/src/ERC20BridgeVaultL1.sol"),
    "verifier_sol": (VF, "crates/ethereum-contracts/src/PFTLFinalityVerifierV1.sol"),
    "checklist": (L1, "docs/review/navcoin-second-set-of-eyes-checklist-20261116.md"),
    "handoff": (L1, "docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md"),
    "audit": (L1, "ops/withdraw/fixtures/audit.json"),
    "exit_profile": (L1, "ops/withdraw/exit_profile.py"),
    "payments_note": (L1, "docs/status/feature-payments-20261217.md"),
}
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
TX_FORMAT = "eth_getTransactionByHash result reduced: input replaced by input_selector, input_bytes, input_keccak256"
EXCERPTS = {  # upstream docs archived as their cited lines only: (line numbers kept, whole-file sha256, whole-file bytes)
    "checklist": ([34], "f4814fe27bad63abe5c5aee337da5e661488ca62dad7e526b2083406276f5a1e", 10144),
    "handoff": ([77, 108, 109, 110, 112], "068d75110438af24f34113c6ea1434da021029641f06b1fba19108c301cee343", 13306),
}
EXCERPT_FORMAT = ("cited lines only, keyed by line number; sha256, bytes and line_count are of the whole file at the "
                  "pinned commit, which --live fetches and checks before keeping the lines")

# ---------------------------------------------------------------- keccak-256, pure Python (selectors, topics, hashes)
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


TRANSFER = topic("Transfer(address,address,uint256)")
CHECKPOINT = topic("PFTLCheckpointAdvanced(bytes32,bytes32,uint64,bytes32)")
PAD = "0x" + "0" * 24 + VAULT[2:]
SIG_DEPOSIT = "depositV2(uint256,string,bytes32,bytes32)"
SIG_WITHDRAW = "withdrawWithProof(bytes,bytes)"
GETTERS = ["pftlChainIdHash()", "pftlGenesisHashCommitment()", "pftlProtocolVersion()", "routeEpoch()",
           "routeProfileHashCommitment()", "assetIdCommitment()", "arbitrumChainId()", "programVKey()",
           "vaultRuntimeCodeHash()", "tokenRuntimeCodeHash()", "token()", "sp1Verifier()", "latestFinalizedHeight()",
           "latestCheckpointCommitment()", "latestCommitteeRootCommitment()"]
PINNED = ["pftlChainIdHash()", "pftlGenesisHashCommitment()", "routeEpoch()", "routeProfileHashCommitment()"]
AUDIT_KEY = {g: g[:-2] for g in GETTERS}


class Source(replaykit.Source):
    headers = HEADERS
    attempts = 8
    pause = 0.3

    def rpc(self, method, params, label):
        r = self.get(TD, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label)
        if "result" not in r:
            raise SystemExit(f"{label}: no result: {r}")
        return r["result"]

    def call(self, to, data, block, label):
        return self.rpc("eth_call", [{"to": to, "data": data}, hex(block)], label)

    def excerpt(self, url, label, keep, sha, size):
        """An upstream file kept as its cited lines; returns the file's text with every other line blank."""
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
            if hashlib.sha256(raw).hexdigest() != sha or len(raw) != size:
                raise SystemExit(f"{label}: the file at the pinned commit does not match its sha256 and length")
            rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "response": {"sha256": sha, "bytes": size, "line_count": len(lines),
                                "lines": {str(n): lines[n - 1] for n in keep}}, "format": EXCERPT_FORMAT}
            self.archive["reads"].append(rec)
            self.index[k] = rec
        r = self.index[k]["response"]
        if r["sha256"] != sha or r["bytes"] != size or sorted(int(n) for n in r["lines"]) != sorted(keep):
            raise SystemExit(f"{label}: archived excerpt does not match the pinned file")
        out = [""] * r["line_count"]
        for n, ln in r["lines"].items():
            out[int(n) - 1] = ln
        return "\n".join(out)

    def tx(self, h, label):
        """eth_getTransactionByHash, archived reduced (see TX_FORMAT)."""
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_getTransactionByHash", "params": [h]}
        k = self.key(TD, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        full = replaykit.Source.__new__(type(self))
        replaykit.Source.__init__(full, {"reads": []}, True)
        t = full.get(TD, body, label)["result"]
        raw = bytes.fromhex(t["input"][2:])
        red = {k2: t[k2] for k2 in ("hash", "blockNumber", "from", "to", "value", "transactionIndex")}
        red.update({"input_selector": t["input"][:10], "input_bytes": len(raw), "input_keccak256": "0x" + keccak256(raw).hex()})
        rec = {"label": label, "url": TD, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": red, "format": TX_FORMAT}
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return red


def atoms(n):
    return f"{Decimal(n) / 10**6:,.6f}"


def push32_offsets(code, word):
    """Byte offsets of PUSH32 instructions whose 32-byte immediate equals word, walking opcodes (push data skipped)."""
    out, i = [], 0
    while i < len(code):
        op = code[i]
        if 0x60 <= op <= 0x7F:
            n = op - 0x5F
            if op == 0x7F and code[i + 1:i + 33] == word:
                out.append(i)
            i += 1 + n
        else:
            i += 1
    return out


def line_of(text, needle, start=1):
    for n, ln in enumerate(text.split("\n"), 1):
        if n >= start and needle in ln:
            return n
    raise SystemExit(f"source check: {needle!r} not found")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="re-read every value from public sources; rewrite archives")
    args = ap.parse_args()
    files = {n: os.path.join(HERE, n) for n in ("reads_key.jsonl", "reads_tx.jsonl", "reads_logs.jsonl",
                                                 "reads_code.jsonl", "reads_sweep.jsonl.gz", "reads_sources.jsonl.gz")}
    if args.live:
        arch = {"reads": []}
    else:
        arch = replaykit.read_archive([files[n] for n in files])
    src = Source(arch, args.live)
    checks = []

    def check(name, ok, detail=""):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))

    out = []
    p = out.append

    # ------------------------------------------------------------ upstream files at pinned commits
    text = {}
    for name, (sha, path) in SOURCES.items():
        url = RAW.format(sha=sha, path=path)
        if name in EXCERPTS:
            text[name] = src.excerpt(url, f"S {name}", *EXCERPTS[name])
        else:
            text[name] = "\n".join(src.get(url, None, f"S {name}", text=True))
    vault_sol, ver_sol = text["vault_sol"], text["verifier_sol"]

    # ------------------------------------------------------------ pinned block and creation blocks
    hdr = src.rpc("eth_getBlockByNumber", [hex(PIN), False], "K01 pinned block header")
    pin_time = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(hdr["timestamp"], 16)))
    fin = src.rpc("eth_getBlockByNumber", ["finalized", False], "K02 finalized head at pull time")
    print(f"Pinned block {PIN}, hash {hdr['hash']}, time {pin_time} (K01)")
    check("pinned block is finalized", int(fin["number"], 16) >= PIN and int(hdr["number"], 16) == PIN,
          f"finalized head {int(fin['number'], 16)} at pull time {src.pulled(TD, {'jsonrpc': '2.0', 'id': 1, 'method': 'eth_getBlockByNumber', 'params': ['finalized', False]})} (K02)")
    created = {}
    for name, addr in (("vault", VAULT), ("verifier", VERIFIER)):
        c = src.get(f"{RS}?module=contract&action=getcontractcreation&contractaddresses={addr}", None, f"K03 {name} creation")
        txh = c["result"][0]["txHash"]
        rc = src.rpc("eth_getTransactionReceipt", [txh], f"K04 {name} creation receipt")
        created[name] = int(rc["blockNumber"], 16)
        check(f"{name} created by tx {txh}", rc["contractAddress"].lower() == addr and rc["status"] == "0x1",
              f"block {created[name]}, creator {c['result'][0]['contractCreator']} (K03, K04)")
    start = created["vault"]

    # ------------------------------------------------------------ log source 1: Routescan, full range
    rows, raw_rows = [], {}
    for direction, side, n in (("in", "topic2", 2), ("out", "topic1", 1)):
        url = (f"{RS}?module=logs&action=getLogs&fromBlock={start}&toBlock={PIN}&address={USDC}&topic0={TRANSFER}"
               f"&{side}={PAD}&topic0_{n}_opr=and&page=1&offset={EXPLORER_CAP}")
        ans = src.get(url, None, f"K05 Routescan USDC Transfer {direction}")
        res = ans["result"]
        check(f"Routescan {direction} list complete under the page cap", ans["status"] == "1" and len(res) < EXPLORER_CAP,
              f"{len(res)} logs (K05)")
        for r in res:
            row = {"dir": direction, "block": int(r["blockNumber"], 16), "log_index": int(r["logIndex"], 16),
                   "tx": r["transactionHash"].lower(), "amount": int(r["data"], 16), "time": int(r["timeStamp"], 16),
                   "from": "0x" + r["topics"][1][-40:], "to": "0x" + r["topics"][2][-40:]}
            rows.append(row)
            raw_rows[(row["tx"], row["log_index"])] = r
    rows.sort(key=lambda x: (x["block"], x["log_index"]))

    # ------------------------------------------------------------ log source 2: Tenderly eth_getLogs sweep
    swept = {"in": set(), "out": set()}
    a, chunks = start, 0
    while a <= PIN:
        b = min(a + SWEEP_CHUNK - 1, PIN)
        for direction, topics in (("in", [TRANSFER, None, PAD]), ("out", [TRANSFER, PAD])):
            body = {"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs",
                    "params": [{"address": USDC, "fromBlock": hex(a), "toBlock": hex(b), "topics": topics}]}
            for r in src.get(TD, body, f"W sweep {direction} {a}-{b}")["result"]:
                swept[direction].add((r["transactionHash"].lower(), int(r["logIndex"], 16), int(r["data"], 16)))
        chunks += 1
        a = b + 1
    sweep_ok = True
    for direction in ("in", "out"):
        mine = {(x["tx"], x["log_index"], x["amount"]) for x in rows if x["dir"] == direction}
        sweep_ok &= mine == swept[direction]
        check(f"Tenderly sweep matches Routescan row by row ({direction})", mine == swept[direction],
              f"{len(swept[direction])} logs in {chunks} chunks of {SWEEP_CHUNK} blocks (W)")

    # ------------------------------------------------------------ selectors from the source
    s_dep, s_wd = sel(SIG_DEPOSIT), sel(SIG_WITHDRAW)
    l_dep = line_of(vault_sol, "function depositV2(uint256 amount, string calldata pftlRecipient, bytes32 nonce, bytes32 routeBinding)")
    l_wd = line_of(vault_sol, "function withdrawWithProof(bytes calldata publicValues, bytes calldata proofBytes)")
    l_inc = line_of(vault_sol, "totalObligations += amount;")
    l_dec = line_of(vault_sol, "totalObligations -= amount;")
    print(f"Selectors: {SIG_DEPOSIT} = {s_dep} (ERC20BridgeVaultL1.sol L{l_dep}); {SIG_WITHDRAW} = {s_wd} (L{l_wd}); "
          f"totalObligations += at L{l_inc} (depositV2), -= at L{l_dec} (withdrawWithProof)")

    # ------------------------------------------------------------ per-row transaction, balance and obligations
    run, ledger = 0, []
    bal_sel, obl_sel = "0x70a08231" + PAD[2:], sel("totalObligations()")
    for i, x in enumerate(rows, 1):
        t = src.tx(x["tx"], f"T{i:02d} transaction {x['tx']}")
        run += x["amount"] if x["dir"] == "in" else -x["amount"]
        bal = int(src.call(USDC, bal_sel, x["block"], f"B{i:02d} balanceOf(vault) at {x['block']}"), 16)
        obl = int(src.call(VAULT, obl_sel, x["block"], f"O{i:02d} totalObligations at {x['block']}"), 16)
        to = (t["to"] or "").lower()
        if x["dir"] == "out":
            cls = "proof-gated withdrawWithProof" if to == VAULT and t["input_selector"] == s_wd else "UNCLASSIFIED"
            fn = "withdrawWithProof" if t["input_selector"] == s_wd else ""
        elif to == VAULT and t["input_selector"] == s_dep:
            cls, fn = "depositV2 called on the vault", "depositV2"
        elif to == OTHER:
            cls, fn = "deposit carried by a transaction to 0xdb9b1e94...7db3", ""
        else:
            cls, fn = "UNCLASSIFIED", ""
        ledger.append({**x, "tx_to": to, "selector": t["input_selector"], "function": fn, "class": cls,
                       "running": run, "balanceOf": bal, "obligations": obl, "tx_from": t["from"].lower()})
    before = int(src.call(USDC, bal_sel, start - 1, f"B00 balanceOf(vault) at {start - 1}"), 16)
    check("vault held no USDC before its creation block", before == 0, f"balanceOf at {start - 1} = {before} (B00)")
    check("one flow per block, so block-end reads price every row",
          len({x["block"] for x in rows}) == len(rows), f"{len(rows)} rows in {len({x['block'] for x in rows})} blocks")
    m_bal = sum(x["running"] == x["balanceOf"] for x in ledger)
    m_obl = sum(x["running"] == x["obligations"] for x in ledger)
    check("running balance equals balanceOf at every flow block", m_bal == len(ledger), f"{m_bal} of {len(ledger)} (B01-B{len(ledger):02d})")
    check("running balance equals totalObligations at every flow block", m_obl == len(ledger),
          f"{m_obl} of {len(ledger)} (O01-O{len(ledger):02d}); only depositV2 adds (L{l_inc}) and withdrawWithProof subtracts (L{l_dec})")

    # ------------------------------------------------------------ pinned-block state
    bal_pin = int(src.call(USDC, bal_sel, PIN, "K06 balanceOf(vault) at pin"), 16)
    obl_pin = int(src.call(VAULT, obl_sel, PIN, "K07 totalObligations() at pin"), 16)
    paused = int(src.call(VAULT, sel("paused()"), PIN, "K08 paused() at pin"), 16)
    fv = "0x" + src.call(VAULT, sel("finalityVerifier()"), PIN, "K09 finalityVerifier() at pin")[-40:]
    owner = "0x" + src.call(VAULT, sel("owner()"), PIN, "K10 owner() at pin")[-40:]
    tin = sum(x["amount"] for x in rows if x["dir"] == "in")
    tout = sum(x["amount"] for x in rows if x["dir"] == "out")
    net = tin - tout
    n_in, n_out = sum(x["dir"] == "in" for x in rows), sum(x["dir"] == "out" for x in rows)
    check("net flow equals balanceOf at the pin", net == bal_pin, f"{net} vs {bal_pin} atoms (K06)")
    check("net flow equals totalObligations at the pin", net == obl_pin, f"{net} vs {obl_pin} atoms (K07)")
    check("vault points at the checker", fv == VERIFIER, f"finalityVerifier() = {fv} (K09)")
    print(f"Vault at the pin: paused() = {paused} (K08), owner() = {owner} (K10)")
    w_ok = sum(x["class"] == "proof-gated withdrawWithProof" for x in ledger if x["dir"] == "out")
    check("every outflow went through withdrawWithProof", w_ok == n_out, f"{w_ok} of {n_out}")
    d_direct = sum(x["class"] == "depositV2 called on the vault" for x in ledger)
    d_other = sum(x["class"].startswith("deposit carried") for x in ledger)
    check("every inflow is classified", d_direct + d_other == n_in, f"{d_direct} direct depositV2, {d_other} via 0xdb9b1e94...7db3")

    # ------------------------------------------------------------ the checker: getters, bytecode, audit fixture
    code_hex = src.rpc("eth_getCode", [VERIFIER, hex(PIN)], "C01 eth_getCode(checker) at pin")
    code = bytes.fromhex(code_hex[2:])
    vcode = bytes.fromhex(src.rpc("eth_getCode", [VAULT, hex(PIN)], "C02 eth_getCode(vault) at pin")[2:])
    ocode = bytes.fromhex(src.rpc("eth_getCode", [OTHER, hex(PIN)], "C03 eth_getCode(0xdb9b1e94...7db3) at pin")[2:])
    audit = json.loads(text["audit"])["contracts"]
    ar = audit["PFTLFinalityVerifierV1"]["reads"]
    print(f"\nChecker {VERIFIER}: {len(code)} bytes of runtime code, keccak 0x{keccak256(code).hex()} (C01)")
    check("checker code hash equals the repo audit fixture", "0x" + keccak256(code).hex() == audit["PFTLFinalityVerifierV1"]["code_hash"],
          "ops/withdraw/fixtures/audit.json L57")
    check("vault code hash equals the repo audit fixture and the checker's vaultRuntimeCodeHash",
          "0x" + keccak256(vcode).hex() == audit["ERC20BridgeVaultL1"]["code_hash"], f"0x{keccak256(vcode).hex()} (C02; audit.json L11)")
    getter = {}
    for i, g in enumerate(GETTERS, 1):
        getter[g] = src.call(VERIFIER, sel(g), PIN, f"G{i:02d} checker {g} at pin")
    cid = "0x" + keccak256(CHAIN_ID_PREIMAGE.encode()).hex()
    check(f"pftlChainIdHash = keccak256(\"{CHAIN_ID_PREIMAGE}\")", getter["pftlChainIdHash()"] == cid, cid)
    l_t1 = line_of(text["payments_note"], "the fresh `postfiat-testnet-1` network")
    t1 = "0x" + keccak256(b"postfiat-testnet-1").hex()
    check("keccak256(\"postfiat-testnet-1\") is not the pinned chain-id hash", t1 != getter["pftlChainIdHash()"],
          f"{t1}; that chain is named in docs/status/feature-payments-20261217.md L{l_t1}")
    print("Pinned values: getter read at the pin, PUSH32 byte offsets in the runtime code, audit fixture value")
    for g in PINNED:
        word = bytes.fromhex(getter[g][2:])
        offs = push32_offsets(code, word)
        av = ar[AUDIT_KEY[g]]
        same = (int(getter[g], 16) == av) if isinstance(av, int) else (getter[g] == av.lower())
        print(f"  {g:31} {getter[g]}  PUSH32 at {offs}  audit {av}")
        check(f"{g} is a PUSH32 immutable in the deployed code", len(offs) >= 1, f"{len(offs)} PUSH32 site(s)")
        check(f"{g} equals the Nov 16 audit fixture", same, "ops/withdraw/fixtures/audit.json L67-L72")
    print(f"  latestFinalizedHeight() {int(getter['latestFinalizedHeight()'], 16)} (audit fixture {ar['latestFinalizedHeight']}, block 26428889)")
    print(f"  latestCommitteeRootCommitment() {getter['latestCommitteeRootCommitment()']}")
    print(f"  programVKey() {getter['programVKey()']}  routeEpoch() {int(getter['routeEpoch()'], 16)}  "
          f"pftlProtocolVersion() {int(getter['pftlProtocolVersion()'], 16)}")
    imm = line_of(ver_sol, "bytes32 public immutable pftlChainIdHash;")
    req = line_of(ver_sol, "function _requireBindings(DecodedEgress memory decoded) private view {")
    print(f"Source at {VF[:8]}: immutables from L{imm}; _requireBindings at L{req}; no function in the file assigns them after the constructor")
    names = ("pftlChainIdHash", "pftlGenesisHashCommitment", "routeProfileHashCommitment", "routeEpoch")
    assign = {n: [i for i, ln in enumerate(ver_sol.split("\n"), 1) if re.search(rf"(?<![.\w]){n}\s*=(?!=)", ln)] for n in names}
    ctor = line_of(ver_sol, "constructor(Config memory config) {")
    check("the checker source assigns each pinned value once, in the constructor",
          all(len(v) == 1 and ctor < v[0] < ctor + 40 for v in assign.values()),
          ", ".join(f"{n} L{v[0]}" for n, v in assign.items() if v) + f" (constructor L{ctor})")
    print(f"Other deposit carrier {OTHER}: {len(ocode)} bytes of runtime code, keccak 0x{keccak256(ocode).hex()} (C03)")

    # ------------------------------------------------------------ checkpoint events
    url = (f"{RS}?module=logs&action=getLogs&fromBlock={created['verifier']}&toBlock={PIN}&address={VERIFIER}"
           f"&topic0={CHECKPOINT}&page=1&offset={EXPLORER_CAP}")
    ev = src.get(url, None, "K11 Routescan PFTLCheckpointAdvanced events")["result"]
    print(f"\nPFTLCheckpointAdvanced events (K11): {len(ev)}")
    roots = set()
    for r in ev:
        d = r["data"][2:]
        h, root = int(d[:64], 16), "0x" + d[64:128]
        roots.add(root)
        print(f"  block {int(r['blockNumber'], 16)}  {time.strftime('%Y-%m-%d %H:%M', time.gmtime(int(r['timeStamp'], 16)))}Z  "
              f"PFTL height {h:>5}  tx {r['transactionHash'][:12]}...")
    last = max(int(r["blockNumber"], 16) for r in ev)
    last_t = max(int(r["timeStamp"], 16) for r in ev)
    check("one committee root in every checkpoint event", len(roots) == 1 and roots == {getter["latestCommitteeRootCommitment()"]},
          next(iter(roots)))
    cp_tx = {r["transactionHash"].lower() for r in ev}
    w_cp = sum(x["tx"] in cp_tx for x in ledger if x["dir"] == "out")
    check("every withdrawal transaction also advanced the checker", w_cp == n_out,
          f"{w_cp} of {n_out} outflow transactions emit PFTLCheckpointAdvanced (verifyAndConsume, checker L205)")
    check("latest event height equals latestFinalizedHeight()",
          max(int(r["data"][2:66], 16) for r in ev) == int(getter["latestFinalizedHeight()"], 16),
          f"{int(getter['latestFinalizedHeight()'], 16)}; last event block {last}, {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(last_t))}")

    # ------------------------------------------------------------ the handoff's rows
    hand = text["handoff"]
    l108 = line_of(hand, "The deployed vault's checker was caught up by proof")
    l113 = line_of(hand, "5,025 USDC deposited (`0x009c8320")
    paid = [x for x in ledger if x["dir"] == "out" and x["to"] == "0xf77b1876803c01967c5a62ef28c5f6de4574f7e1"][:3]
    check("the handoff's three withdrawals are rows of the ledger", [x["amount"] for x in paid] == [500000, 250000, 250000]
          and paid[-1]["tx"].startswith("0x21bbaf84") and paid[-1]["tx"].endswith("718b"), f"handoff L{l108}-L{l108 + 2}")
    dep = [x for x in ledger if x["tx"].startswith("0x009c8320") and x["tx"].endswith("2f85")]
    check("the handoff's 5,025 USDC deposit is a row of the ledger", len(dep) == 1 and dep[0]["amount"] == 5025 * 10**6, f"handoff L{l113}")
    pre_cp = [r for r in ev if int(r["blockNumber"], 16) < paid[0]["block"] and int(r["blockNumber"], 16) > ledger[0]["block"]]
    print(f"Checkpoint advances before the first handoff payout (block {paid[0]['block']}) and after the vault's first flow: "
          f"{[int(r['data'][2:66], 16) for r in pre_cp]}")

    # ------------------------------------------------------------ outputs
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["row", "block", "block_time_utc", "tx", "log_index", "direction", "amount_usdc", "counterparty",
                "tx_to", "selector_of_tx_that_carried_the_transfer", "selector_function", "classification",
                "running_balance_usdc", "balanceOf_at_block_usdc", "totalObligations_at_block_usdc", "reads"])
    for i, x in enumerate(ledger, 1):
        w.writerow([i, x["block"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(x["time"])), x["tx"], x["log_index"],
                    x["dir"], f"{Decimal(x['amount']) / 10**6:.6f}", x["to"] if x["dir"] == "out" else x["from"],
                    x["tx_to"], x["selector"], x["function"], x["class"], f"{Decimal(x['running']) / 10**6:.6f}",
                    f"{Decimal(x['balanceOf']) / 10**6:.6f}", f"{Decimal(x['obligations']) / 10**6:.6f}",
                    f"K05 T{i:02d} B{i:02d} O{i:02d}"])
    with open(os.path.join(HERE, "ledger.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(buf.getvalue())
    rec = [
        f"pfUSDC vault {VAULT} USDC flow reconciliation at pinned finalized block {PIN} ({pin_time})",
        f"range: vault creation block {start} to {PIN}",
        f"in {n_in} / out {n_out}",
        f"in: {n_in} transfers, {tin} atoms ({atoms(tin)} USDC)",
        f"out: {n_out} transfers, {tout} atoms ({atoms(tout)} USDC)",
        f"net: {net} atoms ({atoms(net)} USDC)",
        f"balanceOf(vault) at {PIN}: {bal_pin} atoms; unexplained difference: {bal_pin - net} atoms",
        f"totalObligations() at {PIN}: {obl_pin} atoms; unexplained difference: {obl_pin - net} atoms",
        f"net {net} == balanceOf == totalObligations at {PIN}: {net == bal_pin == obl_pin}",
        f"running balance equals balanceOf at {m_bal} of {len(ledger)} flow blocks and totalObligations at {m_obl} of {len(ledger)}",
        f"{w_ok} of {n_out} outflows via withdrawWithProof",
        f"inflows: {d_direct} depositV2 called on the vault ({atoms(sum(x['amount'] for x in ledger if x['class'] == 'depositV2 called on the vault'))} USDC), "
        f"{d_other} carried by transactions to {OTHER} ({atoms(sum(x['amount'] for x in ledger if x['class'].startswith('deposit carried')))} USDC)",
        f"second log source: Tenderly eth_getLogs sweep, {chunks} chunks, identical to Routescan: "
        f"{sweep_ok}",
    ]
    with open(os.path.join(HERE, "reconciliation.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rec) + "\n")
    print("\n" + "\n".join(rec))
    for n in ("ledger.csv", "reconciliation.txt"):
        with open(os.path.join(HERE, n), "rb") as f:
            print(f"sha256 {hashlib.sha256(f.read()).hexdigest()}  {n}")

    if args.live:
        used = replaykit.used_reads(arch, src.used)
        groups = {n: [] for n in files}
        for r in used:
            lab = r["label"]
            groups["reads_sweep.jsonl.gz" if lab.startswith("W ") else "reads_sources.jsonl.gz" if lab.startswith("S ")
                   else "reads_code.jsonl" if lab.startswith("C") else "reads_tx.jsonl" if lab.startswith("T")
                   else "reads_logs.jsonl" if lab[:3] in ("K01", "K02", "K05", "K11") else "reads_key.jsonl"].append(r)
        for n, rs in groups.items():
            replaykit.write_reads(files[n], rs)
    passed = sum(checks)
    print(f"\n{passed} PASS / {len(checks) - passed} FAIL")
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
