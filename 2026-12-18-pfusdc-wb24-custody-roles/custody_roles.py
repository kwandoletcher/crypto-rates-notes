#!/usr/bin/env python3
"""Custody roles of the live Ethereum contracts behind pfUSDC and wB24 (postfiatl1v2 checklist rows A3 and A9).

Standard library only, keyless. For each of the six mainnet addresses that postfiatorg/postfiatl1v2 states at
commit 42300fb, it:
  - matches the deployed dispatcher (the function selectors the runtime code compares against) to repo source,
    giving deployed / source / both counts for every candidate file;
  - lists every function gated by a stored role (a modifier or an inline msg.sender check), with file and line;
  - reads each role holder at one pinned finalized block and whether it is a wallet (no code) or a contract;
  - checks for EIP-1967 proxy slots and DELEGATECALL / SELFDESTRUCT / CALLCODE opcodes.
The SP1 gateway is Succinct's code and is not in the repo: code hash and owner only.

  python3 custody_roles.py            offline: rebuild every table from reads_custody.jsonl and code_reads.jsonl
                                      (sources are fetched by raw URL at pinned commits; no node is contacted)
  python3 custody_roles.py --live     re-read every value from keyless Ethereum nodes at the pinned block and
                                      rewrite the two reads files, then rebuild the tables
Output: the tables on stdout (saved as run_output.txt). Exit 0 when every expected match and read is present.
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
READS = HERE / "reads_custody.jsonl"
CODES = HERE / "code_reads.jsonl"
NODES = ["https://gateway.tenderly.co/public/mainnet", "https://ethereum-rpc.publicnode.com"]
UA = {"User-Agent": "custody-roles/1 (read-only)", "Content-Type": "application/json"}
MAIN = "42300fb44c0d43daab14cf15c049b11df18eb5e3"
RAW = "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/"
CR = "crates/ethereum-contracts/src/"
B24 = "ops/b24-replacement/contracts/src/"
HANDOFF = "docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md"
AUDIT_MAP = "docs/status/bridge-audit-map.md"
CHECKLIST = "docs/review/navcoin-second-set-of-eyes-checklist-20261116.md"
PROVENANCE = "ops/b24-replacement/contracts/source-provenance.json"
# Source groups: (commit, directory, files). Every file a matched contract needs for its types is in its group.
GROUPS = {
    "crates@main": (MAIN, CR, ["ERC20BridgeVaultL1.sol", "ERC20BridgeVaultV2.sol", "PFTLUniswapHandoffController.sol",
                               "PFTLReceiptFinalityVerifierV2.sol", "PFTLUniswapPrimaryMarketV2.sol", "PFTLFinalityVerifierV1.sol"]),
    "crates@f4a5e31": ("f4a5e316b7e91509618414384e1b479276b60985", CR, ["PFTLFinalityVerifierV1.sol", "ERC20BridgeVaultV2.sol"]),
    "b24-replacement@main": (MAIN, B24, ["PFTLUniswapPrimaryMarketV2.sol", "PFTLUniswapPrimaryMarketV3.sol", "PFTLReturnRouteV3.sol",
                                         "PFTLReceiptFinalityVerifierV2.sol", "PFTLUniswapHandoffController.sol"]),
}
# key, label, address, the repo doc that states it, candidates [(group, file, contract, note)], getters
CONTRACTS = [
    ("vault", "USDC vault", "0xE7A432a28b20621A70E845C7F202004Cf98e7A2C", HANDOFF,
     [("crates@main", "ERC20BridgeVaultL1.sol", "ERC20BridgeVaultL1", "named by A3")],
     ["owner()", "paused()", "finalityVerifier()", "token()"]),
    ("vault_verifier", "Vault finality verifier", "0xc398a26bd997168c3c966763b0a97829d14db655", AUDIT_MAP,
     [("crates@f4a5e31", "PFTLFinalityVerifierV1.sol", "PFTLFinalityVerifierV1", "file at f4a5e31 (2026-07-17)"),
      ("crates@main", "PFTLFinalityVerifierV1.sol", "PFTLFinalityVerifierV1", "file at main")],
     ["sp1Verifier()", "token()"]),
    ("wb24", "wB24 token", "0x540FDa223a2198690d31920a921A0b9DfF335dbF", HANDOFF,
     [("crates@main", "PFTLUniswapHandoffController.sol", "WrappedVenueNAVCoin", "")],
     ["owner()", "controller()", "controller_locked()"]),
    ("controller", "Handoff controller", "0x2C7DB4C2fF8514334F62e6630226E95e72Fa6056", HANDOFF,
     [("b24-replacement@main", "PFTLUniswapPrimaryMarketV2.sol", "PFTLUniswapPrimaryMarketV2", ""),
      ("crates@main", "PFTLUniswapHandoffController.sol", "PFTLUniswapHandoffController", "named by A9"),
      ("crates@main", "PFTLUniswapPrimaryMarketV2.sol", "PFTLUniswapPrimaryMarketV2", "crates copy")],
     ["governance()", "mintPaused()", "returnPaused()", "receiptVerifier()", "wrappedToken()"]),
    ("receipt_verifier", "Handoff verifier", "0x01d3A6032dF5f892dFa8a1Fc11F04f1c123C985F", HANDOFF,
     [("b24-replacement@main", "PFTLReceiptFinalityVerifierV2.sol", "PFTLReceiptFinalityVerifierV2", ""),
      ("crates@main", "PFTLReceiptFinalityVerifierV2.sol", "PFTLReceiptFinalityVerifierV2", "named by A9")],
     ["controller()", "sp1Verifier()", "wrappedToken()"]),
    ("gateway", "SP1 gateway", "0x397a5f7f3dbd538f23de225b51f532c34448da9b", AUDIT_MAP, [], ["owner()"]),
]
ROLE_GETTER = {"owner": "owner()", "governance": "governance()", "controller": "controller()"}
SLOTS = {"eip1967.implementation": "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc",
         "eip1967.admin": "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103",
         "eip1967.beacon": "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"}

# ---- keccak-256 (selectors and code hashes)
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
    return keccak256(sig.encode()).hex()[:8]


# ---- network
def fetch(url):
    for attempt in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def rpc(method, params):
    last = None
    for attempt in range(5):
        for node in NODES:
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            try:
                r = json.loads(urllib.request.urlopen(urllib.request.Request(node, data=body, headers=UA), timeout=40).read())
                if "result" in r:
                    return r["result"], node
                last = r.get("error")
            except Exception as e:  # noqa: BLE001
                last = repr(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{method} {params}: {last}")


# ---- bytecode
def strip_metadata(code):
    n = int.from_bytes(code[-2:], "big") + 2 if len(code) > 2 else 0
    return code[:-n] if 0 < n < len(code) else code


def opcodes(code):
    i, out = 0, []
    while i < len(code):
        op = code[i]
        n = op - 0x5F if 0x60 <= op <= 0x7F else 0
        out.append((op, code[i + 1:i + 1 + n]))
        i += 1 + n
    return out


def dispatcher(code):
    """PUSH4 <selector> followed within two opcodes by EQ. PUSH4 0xffffffff is skipped: in these contracts it is
    always a uint32 mask (PUSH4 0xffffffff ... AND), never a dispatcher entry."""
    ops = opcodes(strip_metadata(code))
    found = set()
    for k, (op, data) in enumerate(ops):
        if op == 0x63 and len(data) == 4 and data != b"\xff\xff\xff\xff" and 0x14 in [o for o, _ in ops[k + 1:k + 3]]:
            found.add(data.hex())
    return found


# ---- Solidity source (selectors of external/public functions and public state variables)
def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def canon(t, structs, aliases):
    t = re.sub(r"\b(memory|calldata|storage|payable)\b", "", t).strip()
    arr = ""
    m = re.match(r"^(.*?)((\[\d*\])+)$", t)
    if m:
        t, arr = m.group(1).strip(), m.group(2)
    t = t.split(".")[-1]
    if t in structs:
        return "(" + ",".join(canon(x, structs, aliases) for x in structs[t]) + ")" + arr
    if t in aliases:
        return aliases[t] + arr
    return {"uint": "uint256", "int": "int256", "byte": "bytes1"}.get(t, t) + arr


def split_params(p):
    out, depth, cur = [], 0, ""
    for ch in p:
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        depth += {"(": 1, ")": -1}.get(ch, 0)
        cur += ch
    if cur.strip():
        out.append(cur)
    return [x.strip() for x in out]


def contract_span(src, name):
    m = re.search(r"\b(?:contract|abstract contract)\s+" + name + r"\b[^{]*\{", src)
    i, depth = m.end(), 1
    while depth:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    return m.start(), i


def source_functions(texts, fname, cname):
    """{selector: (signature, gate, line)}; gate is 'onlyX' / 'msg.sender==X' / ''."""
    alltext = "\n".join(texts.values())
    structs = {m.group(1): [" ".join(f.split()[:-1]) for f in m.group(2).split(";") if f.strip()]
               for m in re.finditer(r"\bstruct\s+(\w+)\s*\{([^}]*)\}", alltext)}
    aliases = {n: "address" for n in re.findall(r"\b(?:interface|contract|abstract contract)\s+(\w+)", alltext)}
    aliases.update({n: "uint8" for n in re.findall(r"\benum\s+(\w+)", alltext)})
    src = texts[fname]
    a, b = contract_span(src, cname)
    body = src[a:b]
    line0 = src[:a].count("\n") + 1
    funcs = {}
    for m in re.finditer(r"\bfunction\s+(\w+)\s*\(([^)]*)\)([^{;]*)", body):
        name, params, attrs = m.groups()
        if not re.search(r"\b(external|public)\b", attrs):
            continue
        types = [canon(" ".join(p.split()[:-1]) if len(p.split()) > 1 else p, structs, aliases) for p in split_params(params)]
        gates = re.findall(r"\b(only[A-Z]\w*)\b", attrs)
        k = body.find("{", m.end())
        if k != -1 and ";" not in body[m.end():k]:
            depth, j = 1, k + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(body[j], 0)
                j += 1
            for r in re.findall(r"msg\.sender\s*!=\s*(\w+)|(\w+)\s*!=\s*msg\.sender", body[k:j]):
                gates.append("msg.sender==" + (r[0] or r[1]))
        funcs[sel(f"{name}({','.join(types)})")] = (f"{name}({','.join(types)})", ",".join(gates), line0 + body[:m.start()].count("\n"))
    for m in re.finditer(r"^\s*([\w.\[\]]+(?:\s*\([^;]*?\))?)\s+public\s+(?:immutable\s+|constant\s+)?(\w+)\s*[;=]", body, flags=re.M):
        typ, name = m.groups()
        keys = re.findall(r"mapping\s*\(\s*([\w.]+)\s*=>", typ) if typ.startswith("mapping") else []
        sig = f"{name}({','.join(canon(k, structs, aliases) for k in keys)})"
        funcs[sel(sig)] = (sig, "", line0 + body[:m.start()].count("\n") + 1)
    base = re.match(r"[^{]*\bis\s+([^{]+)\{", body)
    for bname in ([x.strip().split("(")[0].strip() for x in base.group(1).split(",")] if base else []):
        for f2, t2 in texts.items():
            if re.search(r"\b(?:contract|abstract contract)\s+" + bname + r"\b", t2):
                for kk, vv in source_functions(texts, f2, bname).items():
                    funcs.setdefault(kk, vv)
    return funcs


# ---- reads
def live_reads(block_tag):
    reads, codes = [], []
    head, node = rpc("eth_getBlockByNumber", [block_tag, False])
    block = head["number"]
    pulled = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    reads.append({"id": "B0", "label": "pinned finalized block header", "method": "eth_getBlockByNumber", "params": [block_tag, False],
                  "result": {"number": head["number"], "hash": head["hash"], "timestamp": head["timestamp"]}, "node": node, "pulled_utc": pulled})
    n = 0
    holders = {}
    for key, label, address, _, _, getters in CONTRACTS:
        code, node = rpc("eth_getCode", [address, block])
        codes.append({"id": f"CODE-{key}", "address": address, "block": block, "result": code, "node": node})
        if key == "gateway":
            slots = {}
        else:
            slots = SLOTS
        for sname, slot in slots.items():
            n += 1
            v, node = rpc("eth_getStorageAt", [address, slot, block])
            reads.append({"id": f"R{n}", "label": f"{label} {sname}", "method": "eth_getStorageAt", "params": [address, slot, block], "result": v, "node": node})
        for g in getters:
            n += 1
            data = "0x" + sel(g)
            v, node = rpc("eth_call", [{"to": address, "data": data}, block])
            reads.append({"id": f"R{n}", "label": f"{label} {g}", "method": "eth_call", "params": [{"to": address, "data": data}, block], "result": v, "node": node})
            if len(v) == 66 and v[2:26] == "0" * 24 and int(v, 16) > 1:
                holders.setdefault("0x" + v[-40:], []).append(f"R{n}")
    six = {c[2].lower(): c[0] for c in CONTRACTS}
    archived = {c["address"].lower(): c for c in codes}
    for h in sorted(holders):
        n += 1
        if h in six:  # one of the six: its code was read above at the same block
            c = archived[h]
            reads.append({"id": f"R{n}", "label": f"holder {h} code", "method": "eth_getCode", "params": [h, block],
                          "result_in": f"code_reads.jsonl {c['id']}", "result_bytes": (len(c["result"]) - 2) // 2,
                          "result_keccak": "0x" + keccak256(bytes.fromhex(c["result"][2:])).hex()})
            continue
        v, node = rpc("eth_getCode", [h, block])
        entry = {"id": f"R{n}", "label": f"holder {h} code", "method": "eth_getCode", "params": [h, block], "node": node}
        if len(v) > 2 + 2 * 256:
            codes.append({"id": f"CODE-{h}", "address": h, "block": block, "result": v, "node": node})
            entry["result_bytes"] = (len(v) - 2) // 2
            entry["result_keccak"] = "0x" + keccak256(bytes.fromhex(v[2:])).hex()
            entry["result_in"] = f"code_reads.jsonl CODE-{h}"
        else:
            entry["result"] = v
        reads.append(entry)
        if v in ("0x", "0x0"):
            n += 1
            t, node = rpc("eth_getTransactionCount", [h, block])
            reads.append({"id": f"R{n}", "label": f"holder {h} nonce", "method": "eth_getTransactionCount", "params": [h, block], "result": t, "node": node})
    with open(READS, "w", encoding="utf-8", newline="\n") as f:
        for r in reads:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    with open(CODES, "w", encoding="utf-8", newline="\n") as f:
        for r in codes:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"live: wrote {len(reads)} reads and {len(codes)} code reads at block {int(block, 16)}")


def load(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if "--live" in sys.argv:
        tag = sys.argv[sys.argv.index("--live") + 1] if len(sys.argv) > sys.argv.index("--live") + 1 else "finalized"
        live_reads(tag)
    reads, codes = load(READS), load(CODES)
    rid = {r["id"]: r for r in reads}
    code_by_addr = {}
    for c in codes:
        code_by_addr.setdefault(c["address"].lower(), c)
    head = reads[0]["result"]
    out = []
    p = out.append
    fails = []
    p(f"Pinned block {int(head['number'], 16)} hash {head['hash']} time {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(int(head['timestamp'], 16)))} (read B0)")
    p(f"Reads: {READS.name} {len(reads)} entries, sha256 {hashlib.sha256(READS.read_bytes()).hexdigest()}; "
      f"{CODES.name} {len(codes)} entries, sha256 {hashlib.sha256(CODES.read_bytes()).hexdigest()}")

    # Sources
    texts, raws = {}, {}
    p("\n== Sources (raw URLs at pinned commits)")
    for g, (commit, d, files) in GROUPS.items():
        texts[g], raws[g] = {}, {}
        for f in files:
            raw = fetch(RAW + commit + "/" + d + f)
            raws[g][f] = raw.decode("utf-8")
            texts[g][f] = strip_comments(raws[g][f])
            p(f"  {g:<21} {d}{f} sha256 {hashlib.sha256(raw).hexdigest()}")
    docs = {}
    for d in (HANDOFF, AUDIT_MAP, CHECKLIST, PROVENANCE):
        raw = fetch(RAW + MAIN + "/" + d)
        docs[d] = raw.decode("utf-8").split("\n")
        p(f"  doc@main              {d} sha256 {hashlib.sha256(raw).hexdigest()}")
    row = {k: next(i + 1 for i, l in enumerate(docs[CHECKLIST]) if re.match(rf"\|\s*\S+\s*\|\s*{k}\s*\|", l)) for k in ("A3", "A9")}
    for k in ("A3", "A9"):
        p(f"  {CHECKLIST} L{row[k]}: {docs[CHECKLIST][row[k] - 1].strip()}")
    for i, l in enumerate(docs[PROVENANCE]):
        if "local_change" in l:
            p(f"  {PROVENANCE} L{i + 1}: {l.strip()}")

    # Per contract
    p("\n== Contracts: stated address, code, upgrade paths, source match")
    matched = {}
    for key, label, address, doc, cands, getters in CONTRACTS:
        lines = [i + 1 for i, l in enumerate(docs[doc]) if address.lower()[2:] in l.lower()]
        c = code_by_addr[address.lower()]
        code = bytes.fromhex(c["result"][2:])
        stripped = strip_metadata(code)
        ops = [o for o, _ in opcodes(stripped)]
        slots = {r["label"].split()[-1]: r for r in reads if r["method"] == "eth_getStorageAt" and r["params"][0].lower() == address.lower()}
        disp = dispatcher(code)
        p(f"\n{label} {address}")
        p(f"  stated: {doc} L{','.join(map(str, lines))}")
        p(f"  code ({c['id']}): {len(code)} bytes, keccak 0x{keccak256(code).hex()}; dispatcher {len(disp)} selectors")
        if not lines:
            fails.append(f"{label}: address not stated in {doc}")
        if key == "gateway":
            p("  outside the dispatcher match by the card's limit: Succinct's code, not in this repo; code hash and owner only")
            continue
        p(f"  DELEGATECALL {ops.count(0xF4)}, SELFDESTRUCT {ops.count(0xFF)}, CALLCODE {ops.count(0xF2)} (metadata trailer excluded); "
          + ", ".join(f"{k} {int(v['result'], 16)} ({v['id']})" for k, v in slots.items()))
        for g, f, cname, note in cands:
            funcs = source_functions(texts[g], f, cname)
            both = disp & set(funcs)
            ok = both == disp == set(funcs)
            p(f"  {'MATCH  ' if ok else 'differs'} {g}:{GROUPS[g][1]}{f} {cname}{' (' + note + ')' if note else ''}: "
              f"deployed {len(disp)}, source {len(funcs)}, both {len(both)}")
            if ok and key not in matched:
                matched[key] = (g, f, cname, funcs)
        if key not in matched:
            fails.append(f"{label}: no exact source match")
    p("\nA match means the deployed dispatcher's selector set equals the source's set of external and public functions "
      "(state-variable getters included). Function bodies were not compiled or compared.")

    # Vault source: every line that moves the token, makes a low-level call, or checks the pause flag
    vsrc = raws["crates@main"]["ERC20BridgeVaultL1.sol"].split("\n")
    p(f"\n== Vault source ({CR}ERC20BridgeVaultL1.sol at {MAIN[:7]}): token-moving and low-level-call lines, and pause checks")
    moving = [(i + 1, l.strip()) for i, l in enumerate(vsrc) if re.search(r"\.(transfer|transferFrom|approve|safeTransfer\w*)\s*\(", l)]
    lowlevel = [(i + 1, l.strip()) for i, l in enumerate(vsrc) if re.search(r"\.(call|delegatecall|staticcall|send)\s*[({]|selfdestruct\s*\(", l)]
    pause = [(i + 1, l.strip()) for i, l in enumerate(vsrc) if re.search(r"\bif\s*\(\s*paused\s*\)", l)]
    for n_, l in moving:
        p(f"  token call L{n_}: {l}")
    p(f"  low-level calls: {len(lowlevel)}" + "".join(f"\n  low-level L{n_}: {l}" for n_, l in lowlevel))
    for n_, l in pause:
        fn = next(vsrc[j].strip() for j in range(n_ - 1, -1, -1) if re.match(r"\s*function\s", vsrc[j]))
        p(f"  pause check L{n_}: {l}   (in: {fn})")
    if [n_ for n_, _ in moving] != [154, 216] or lowlevel or len(pause) != 2:
        fails.append("vault token-moving / pause lines differ from the verdict's citations")

    # Privileged functions
    p("\n== Functions gated by a stored role (matched source), with the role holder at the pinned block")
    p("contract | function | gate (file:line) | holder | wallet or contract | reads")
    for key, label, address, doc, cands, getters in CONTRACTS:
        if key not in matched:
            continue
        g, f, cname, funcs = matched[key]
        gated = sorted((v for v in funcs.values() if v[1]), key=lambda v: v[2])
        if not gated:
            p(f"{label} | (none) | no function is gated by a stored role | - | - | -")
        for sig, gate, line in gated:
            role = gate.split("==")[-1] if "==" in gate else gate[4:].lower()
            getter = ROLE_GETTER.get(role)
            r = next((x for x in reads if x["method"] == "eth_call" and x["params"][0]["to"].lower() == address.lower()
                      and x["label"].endswith(" " + getter)), None) if getter else None
            if r is None:
                fails.append(f"{label}.{sig}: no read for role {role}")
                continue
            holder = "0x" + r["result"][-40:]
            hc = next(x for x in reads if x["method"] == "eth_getCode" and x["params"][0].lower() == holder)
            kind = "wallet (no code)" if hc.get("result") in ("0x", "0x0") else f"contract ({hc.get('result_bytes', (len(hc.get('result', '0x')) - 2) // 2)} bytes)"
            p(f"{label} | {sig} | {gate} ({GROUPS[g][1]}{f}:{line}) | {holder} | {kind} | {r['id']}, {hc['id']}")
    p("\n== State and role reads")
    for r in reads:
        if r["method"] == "eth_call":
            v = r["result"]
            dec = "0x" + v[-40:] if len(v) == 66 and v[2:26] == "0" * 24 and int(v, 16) > 1 else str(int(v, 16))
            p(f"{r['id']:<4} {r['label']:<36} -> {dec}")
    p("\n== Holders")
    for r in reads:
        if r["method"] == "eth_getCode":
            res = r.get("result")
            what = "no code (wallet)" if res in ("0x", "0x0") else (f"contract, {r['result_bytes']} bytes, keccak {r['result_keccak']}" if "result_bytes" in r
                                                                   else f"contract, {(len(res) - 2) // 2} bytes, keccak 0x{keccak256(bytes.fromhex(res[2:])).hex()}")
            nonce = next((x for x in reads if x["method"] == "eth_getTransactionCount" and x["params"][0] == r["params"][0]), None)
            p(f"{r['id']:<4} {r['params'][0]} {what}" + (f"; nonce {int(nonce['result'], 16)} ({nonce['id']})" if nonce else ""))
            for d in (HANDOFF, AUDIT_MAP):
                for i, l in enumerate(docs[d]):
                    if r["params"][0][2:].lower() in l.lower():
                        p(f"       repo label: {d} L{i + 1}: {l.strip()[:220]}")
    lock = re.search(r"function setController\(address controller_\) external onlyOwner \{\s*if \(controller_locked\) \{\s*revert ControllerLocked\(\);",
                     texts["crates@main"]["PFTLUniswapHandoffController.sol"])
    if lock:
        ln = texts["crates@main"]["PFTLUniswapHandoffController.sol"][:lock.start()].count("\n") + 1
        p(f"\nwB24 setController: {CR}PFTLUniswapHandoffController.sol L{ln}-L{ln + 3} reverts with ControllerLocked() while controller_locked is true.")
    else:
        fails.append("setController lock check not found")
    for f_ in fails:
        p(f"FAIL {f_}")
    p(f"\n{len(fails)} checks failed")
    text = "\n".join(out) + "\n"
    print(text, end="")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
