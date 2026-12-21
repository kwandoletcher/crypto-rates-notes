"""PR #833 review (postfiatorg/postfiatl1v2, ops/sol-live/sol_testnet_relay.py at the PR head): builds the refusal-to-test
coverage table from the review fork's CI trace, checks every cited line against the pinned sources, and decodes the 0.01 USDC
mainnet deposit the PR cites (slot 483505376) from the archived public RPC response. Python standard library only, no keys.

  python3 relay_review_check.py                    fetch the pull and the two pinned source files, then check everything
  python3 relay_review_check.py --offline          use excerpts.txt, ci_log_excerpt.txt and raw/ only; source checks skipped
  python3 relay_review_check.py --write            rebuild excerpts.txt and refusal_coverage.txt (online)

Online mode makes one unauthenticated GitHub API call (the pull) and fetches two raw files at the pinned head. No Solana
call is made here; the raw RPC responses in raw/ were fetched once (see raw/*_meta.txt) and can be replayed with curl.
Exit status 1 if any check fails.
"""
import argparse, gzip, hashlib, json, re, sys, urllib.request
from collections import Counter
from pathlib import Path

REPO = "postfiatorg/postfiatl1v2"
HEAD = "6c595c0814402f7c653e3f3239868d08a9665462"
PULL = f"https://api.github.com/repos/{REPO}/pulls/833"
BODY_SHA = "849236788768bea95a1ec263aaed166565b7188f3003e8f831837c6546dfd479"
BODY_LINES = [1, 7, 9, 10]
RELAY = "ops/sol-live/sol_testnet_relay.py"
TESTS = "ops/sol-live/test_sol_testnet_relay.py"
SHA = {RELAY: "bdd4acab1bee7212ce9c22926cea226dd6171b0552d35abad77ec3f14cad7370",
       TESTS: "73184d3e9ae6b0c9c526e05f56950247e5dbc8e7ecc425f43302ad13e5bb66d0"}
TEST_DEFS = {"test_solana_archive_requires_receipt_and_contiguous_tip": 73, "test_route_domain_and_activation": 173,
             "test_proof_must_include_the_same_credit": 229, "test_submission_fence_survives_restart": 257,
             "test_confirmation_requires_matching_accepted_row": 283, "test_epoch_boundary": 55,
             "test_reject_missing_or_repeated_validator": 63}
# Stage of each raise statement (by line at the head). Two raise statements are not refusals.
STAGES = [
    ("deposit tx", [189, 224, 671, 679, 682]),
    ("activation archive", [282, 293, 301, 306, 320, 323, 341, 349, 352, 372]),
    ("route", [402, 833]),
    ("proof and credit", [411, 416, 429, 433, 441, 450]),
    ("fee quote", [849]),
    ("submission readback", [470, 901]),
    ("observer and prover", [237, 494, 728, 731, 974]),
    ("transport", [142, 146, 161, 172]),
    ("decode and service", [93, 99, 487, 536]),
    ("not a refusal", [121, 1000]),
]
RELAY_CITED = sorted(set(sum((v for _, v in STAGES), [])) | set(range(56, 62)) | set(range(69, 73)) | {188, 198}
                     | set(range(205, 222)) | set(range(656, 665)) | set(range(673, 679)))
TEST_CITED = sorted(TEST_DEFS.values())
SIG = "5q3dK3r2Lgyxx6icG3LL7nf3TPgJpi4Zn5XfQmcLvXy2kn9ZMqQNjfDZXJSUkYEeA844AhqbdmefkPaxEb1Cuci4"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

HERE = Path(__file__).resolve().parent
EXCERPTS, CILOG, TABLE, RAW = HERE / "excerpts.txt", HERE / "ci_log_excerpt.txt", HERE / "refusal_coverage.txt", HERE / "raw"
fails = []
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
P25519 = 2**255 - 19
D25519 = (-121665 * pow(121666, P25519 - 2, P25519)) % P25519


def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-rates-notes-review", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def b58decode(value, size=None):   # same arithmetic as sol_testnet_relay.py b58decode (lines 88-100)
    n = 0
    for c in value:
        n = n * 58 + B58.index(c)
    raw = b"\0" * (len(value) - len(value.lstrip("1"))) + n.to_bytes((n.bit_length() + 7) // 8, "big")
    if size is not None and len(raw) != size:
        raise ValueError(f"expected {size} bytes, got {len(raw)}")
    return raw


def b58encode(raw):
    n, out = int.from_bytes(raw, "big"), ""
    while n:
        n, r = divmod(n, 58)
        out = B58[r] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def on_curve(b):
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    if y >= P25519:
        return False
    u, v = (y * y - 1) % P25519, (D25519 * y * y + 1) % P25519
    x2 = u * pow(v, P25519 - 2, P25519) % P25519
    if x2 == 0:
        return True
    x = pow(x2, (P25519 + 3) // 8, P25519)
    if (x * x - x2) % P25519:
        x = x * pow(2, (P25519 - 1) // 4, P25519) % P25519
    return (x * x - x2) % P25519 == 0


def find_program_address(seed, program):   # Solana's PDA rule: first off-curve sha256(seed || bump || program || marker)
    for bump in range(255, -1, -1):
        h = hashlib.sha256(seed + bytes([bump]) + program + b"ProgramDerivedAddress").digest()
        if not on_curve(h):
            return b58encode(h), bump
    raise ValueError("no bump")


def build_excerpts(body, raws):
    o = [f"# Cited lines for the review of {REPO} PR #833 at head {HEAD}, verbatim with line numbers.",
         "# Built and checked by relay_review_check.py. Lines are split on \\n.", ""]
    o.append(f"## PR #833 body ({PULL}, field body; sha256 {hashlib.sha256(body.encode()).hexdigest()}, {len(body)} characters)")
    bl = body.split("\n")
    o += [f"L{n} {bl[n - 1]}" for n in BODY_LINES]
    for path, cited in ((RELAY, RELAY_CITED), (TESTS, TEST_CITED)):
        raw = raws[path]
        lines = raw.decode("utf-8").split("\n")
        o += ["", f"## {path} (https://raw.githubusercontent.com/{REPO}/{HEAD}/{path}; sha256 {hashlib.sha256(raw).hexdigest()}, {len(raw)} bytes)"]
        o += [f"L{n} {lines[n - 1]}" for n in cited]
    return "\n".join(o) + "\n"


def parse_excerpts(text):
    sec, cur = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            cur = line[3:].split(" (")[0]
            sec[cur] = {}
        elif cur and re.match(r"L\d+( |$)", line):
            n, _, rest = line.partition(" ")
            sec[cur][int(n[1:])] = rest
    return sec


def build_table(trace, relay_lines):
    stage_of = {n: s for s, ns in STAGES for n in ns}
    rows = ["# Refusal-to-test coverage for ops/sol-live/sol_testnet_relay.py at postfiatorg/postfiatl1v2 " + HEAD[:8] + " (PR #833).",
            "# One row per raise statement (41, found with ast by the review CI trace in run 50755217122). Covered = a PR test",
            "# executed that raise line (traced with sys.settrace); the test is cited by its def line in",
            "# ops/sol-live/test_sol_testnet_relay.py. Messages shortened; the full lines are in excerpts.txt.",
            "# line | stage | refusal (shortened) | covering test (file line) or UNTESTED"]
    for n, (status, by) in sorted(trace.items()):
        msg = re.sub(r"^raise (ValueError|RuntimeError|SystemExit)\(f?\"?", "", relay_lines[n].strip()).rstrip('")')[:46]
        cov = "UNTESTED" if status == "UNTESTED" else " ".join(f"{t} (L{TEST_DEFS[t]})" for t in by)
        if stage_of[n] == "not a refusal":
            msg, cov = relay_lines[n].strip(), "n/a"
        rows.append(f"L{n} | {stage_of[n]} | {msg} | {cov}")
    tot = Counter(stage_of[n] for n in trace)
    cov = Counter(stage_of[n] for n, (s, _) in trace.items() if s == "covered")
    rows.append("# by stage, covered/total: " + "; ".join(f"{s} {cov[s]}/{tot[s]}" for s, _ in STAGES))
    ref = [n for n in trace if stage_of[n] != "not a refusal"]
    c = sum(trace[n][0] == "covered" for n in ref)
    rows.append(f"# refusals {len(ref)}, covered {c}, untested {len(ref) - c} (plus 2 raise statements that are not refusals)")
    return "\n".join(rows) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    print(f"PR #833 head {HEAD}")
    if not a.offline:
        pull = json.loads(get(PULL))
        body = pull["body"]
        print(f"pull: head {pull['head']['sha']} state {pull['state']} draft {pull['draft']}")
        check(pull["head"]["sha"] == HEAD, f"PR #833 head is still {HEAD[:8]}")
        check(hashlib.sha256(body.encode()).hexdigest() == BODY_SHA, f"PR body sha256 {BODY_SHA[:12]}... ({len(body)} chars)")
        raws = {}
        for path in (RELAY, TESTS):
            raws[path] = get(f"https://raw.githubusercontent.com/{REPO}/{HEAD}/{path}")
            check(hashlib.sha256(raws[path]).hexdigest() == SHA[path], f"{path} sha256 {SHA[path][:12]}...")
        built = build_excerpts(body, raws)
        if a.write:
            EXCERPTS.write_text(built, encoding="utf-8", newline="\n")
        check(EXCERPTS.read_text(encoding="utf-8") == built, "excerpts.txt is byte-identical to the lines rebuilt from the pinned sources")
    ex = parse_excerpts(EXCERPTS.read_text(encoding="utf-8"))
    R, T, Bd = ex[RELAY], ex[TESTS], ex["PR #833 body"]

    print("\n# 1. Fork CI run 50755217122 (ci_log_excerpt.txt)")
    ci = CILOG.read_text(encoding="utf-8")
    check(f"REVIEW833 pr_head={HEAD}" in ci, "the head job checked out the PR head into pr/ and printed it")
    check(re.search(r"Z   ref: " + HEAD + r"\n.*Z   path: pr\n", ci) is not None, "the checkout step's with: block is ref 6c595c08..., path pr")
    check("REVIEW833 inside_netns connect_failed errno=101" in ci and "REVIEW833 outside_netns CONNECTED" in ci,
          "a connect inside sudo unshare -n failed (errno 101) and the same connect outside succeeded")
    check(re.search(r"Z Ran 11 tests in [0-9.]+s\n", ci) is not None and re.search(r"Z OK\n", ci) is not None, "Ran 11 tests, OK")
    check("REVIEW833 split test_sol_testnet_relay=7 test_relay_service_rc2=4" in ci, "split: 7 in test_sol_testnet_relay, 4 in test_relay_service_rc2")
    check(f"REVIEW833 trace file sol_testnet_relay.py sha256 {SHA[RELAY]} raise_statements 41" in ci, "the trace ran on the pinned relay file (sha256 bdd4acab...), 41 raise statements")
    check(len(re.findall(r"REVIEW833 traced test_\w+ ok", ci)) == 7, "all 7 test_sol_testnet_relay tests passed under the trace")
    trace = {}
    for n, status, by in re.findall(r"REVIEW833 raise L(\d+) (covered|UNTESTED) (\S+) \|", ci):
        trace[int(n)] = (status, [] if by == "-" else by.split(","))
    check(len(trace) == 41 and "REVIEW833 raise_totals statements 41 covered 10 untested 31" in ci, f"41 raise rows, 10 covered, 31 untested ({len(trace)} rows)")
    check(sorted(trace) == sorted(sum((v for _, v in STAGES), [])), "every raise line has a stage, and every staged line is a traced raise line")
    check(all(R[n].strip().startswith("raise") for n in trace), "each traced line holds a raise statement in the pinned relay file")
    check(all(T[TEST_DEFS[t]].startswith(f"    def {t}(") for t in TEST_DEFS), "each covering test's def sits at the cited line of the test file")

    print("\n# 2. Coverage table")
    table = build_table(trace, R)
    if a.write:
        TABLE.write_text(table, encoding="utf-8", newline="\n")
    check(TABLE.read_text(encoding="utf-8") == table, f"refusal_coverage.txt is byte-identical to the table rebuilt from the trace ({len(table)} chars)")
    check(len(table) < 5800, "refusal_coverage.txt is under 5,800 characters")
    print("  " + table.strip().split("\n")[-2] + "\n  " + table.strip().split("\n")[-1])

    print("\n# 3. The deposit at slot 483505376 (raw/getTransaction_raw.json)")
    raw = (RAW / "getTransaction_raw.json").read_bytes()
    print(f"  raw sha256 {hashlib.sha256(raw).hexdigest()} ({len(raw)} bytes)")
    tx = json.loads(raw)["result"]
    check(tx["slot"] == 483505376 and tx["transaction"]["signatures"][0] == SIG and tx["meta"]["err"] is None,
          f"getTransaction (finalized): slot {tx['slot']}, blockTime {tx['blockTime']}, err None, signature {SIG[:8]}...")
    keys = tx["transaction"]["message"]["accountKeys"]
    receipts = []
    for call in tx["transaction"]["message"]["instructions"] + sum((g["instructions"] for g in tx["meta"].get("innerInstructions") or []), []):
        data = b58decode(call["data"]) if call.get("data") and len(call["data"]) <= 160 else b""   # relay lines 200-204
        if len(call["accounts"]) != 8 or not data or data[0] != 1 or len(data) != 73:             # relay lines 205-211
            continue
        addrs = [keys[i] for i in call["accounts"]]
        receipts.append({"program": keys[call["programIdIndex"]], "receipt_address": addrs[5], "depositor": addrs[0],
                         "amount_atoms": int.from_bytes(data[1:9], "little"), "pftl_recipient": "pf" + data[9:41].hex(),
                         "nonce": data[41:73].hex()})
    check(len(receipts) == 1, f"the relay's deposit shape (8 accounts, data[0] == 1, 73 bytes) matches exactly one instruction ({len(receipts)})")
    r = receipts[0]
    for k, v in r.items():
        print(f"  receipt {k} {v}")
    check(r["amount_atoms"] == 10000, "amount_atoms 10000 = 0.01 USDC at 6 decimals")
    pre = {b["accountIndex"]: int(b["uiTokenAmount"]["amount"]) for b in tx["meta"]["preTokenBalances"] if b["mint"] == USDC}
    post = {b["accountIndex"]: int(b["uiTokenAmount"]["amount"]) for b in tx["meta"]["postTokenBalances"] if b["mint"] == USDC}
    delta = {keys[i]: post.get(i, 0) - pre.get(i, 0) for i in set(pre) | set(post) if post.get(i, 0) != pre.get(i, 0)}
    print(f"  USDC deltas {delta}")
    custody, cb = find_program_address(b"custody", b58decode(r["program"], 32))
    config, fb = find_program_address(b"config", b58decode(r["program"], 32))
    owner = {b["accountIndex"]: b["owner"] for b in tx["meta"]["postTokenBalances"]}
    recv = [k for k, v in delta.items() if v == 10000]
    check(recv == [custody], f"the 10,000-atom credit lands in {custody}, the custody PDA of the invoked program (relay line 61's rule; bump {cb})")
    check(owner[keys.index(custody)] == config, f"that token account is owned by {config}, the program's config PDA (bump {fb})")
    check(r["depositor"] == keys[0] and tx["transaction"]["message"]["header"]["numRequiredSignatures"] == 1, "the depositor is the single signer")

    print("\n# 4. Version-1 transactions at the same slot")
    m0 = json.loads((RAW / "v1_getTransaction_max0.json").read_bytes())
    m1 = json.loads((RAW / "v1_getTransaction_max1.json").read_bytes())
    check(m0["error"]["code"] == -32015 and "Transaction version (1) is not supported" in m0["error"]["message"],
          "getTransaction with maxSupportedTransactionVersion 0 on a version-1 transaction returns error -32015")
    check(m1["result"]["version"] == 1 and m1["result"]["slot"] == 483505376, "the same request with 1 returns it (version 1, slot 483505376)")
    blk = json.loads(gzip.decompress((RAW / "getBlock_483505376.json.gz").read_bytes()))["result"]
    vers = Counter(str(t.get("version")) for t in blk["transactions"])
    print(f"  transaction versions in slot 483505376: {dict(vers)} of {len(blk['transactions'])}")
    check(vers["1"] == 143 and len(blk["transactions"]) == 275, "143 of the slot's 275 transactions are version 1")
    check('"maxSupportedTransactionVersion": 0,' in R[663], "relay line 663: the deposit fetch asks for maxSupportedTransactionVersion 0")
    check('raise RuntimeError(f"Solana {method}: {payload' in R[142], "relay line 142 turns an RPC error into RuntimeError")

    print("\n# 5. The PR body's statements quoted")
    check("Operator qualification keeps public deposits closed." in Bd[1], "body L1: operator qualification keeps public deposits closed")
    check("passed 11 tests" in Bd[7], "body L7: 11 tests")
    check("slot 483505376. The witness contained one receipt." in Bd[9], "body L9: slot 483505376, one receipt")
    check("no governed Solana exit descriptor. No withdrawal was attempted." in Bd[10], "body L10: no exit descriptor, no withdrawal")
    print("\n" + ("ALL CHECKS PASS" if not fails else f"{len(fails)} CHECK(S) FAILED"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
