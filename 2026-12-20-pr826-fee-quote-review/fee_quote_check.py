"""PR #826 review (postfiatorg/postfiatl1v2): recompute the fee each of the four quotes must return, from the Lean
model of fee-schedule-v1 (formal/lean/fee-schedule-v1 at the PR's base), and compare it with the fees the review
fork's CI printed and the fees the PR reports. Also checks every cited line against the pinned sources.
Python standard library only, no keys.

  python3 fee_quote_check.py                    fetch the pinned sources and check everything
  python3 fee_quote_check.py --offline          use excerpts.txt and ci_log_excerpt.txt only; source checks skipped
  python3 fee_quote_check.py --write-excerpts   rebuild excerpts.txt from the pinned sources

Online mode makes one unauthenticated GitHub API call (the pull) and fetches nine raw files at pinned commits.
Exit status 1 if any check fails.
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

REPO = "postfiatorg/postfiatl1v2"
BASE = "276b64cbdb77b1e8acfc6445669561dc461f0d20"
HEAD = "976fd84125543f303c5a42fc746fb287dc47bae7"
FORK = "kwandoletcher/postfiatl1v2"
FORK_C1 = "a2a43ba3c5c8e7c0c1625102cb7365bfaecd2812"
PULL = f"https://api.github.com/repos/{REPO}/pulls/826"
BODY_SHA = "799ae002f32cc83804d9b619c338d56c0cb44e68e8588dca2ed5e846c00a7571"
BODY_LINES = [1, 5, 47, 51]
LEAN = "formal/lean/fee-schedule-v1/FeeScheduleV1/"
TESTS = "crates/node/src/tests/"

# (repo, commit, path, whole-file sha256, cited lines as inclusive ranges)
FILES = [
    (REPO, BASE, LEAN + "Types.lean", "419e014a5c7beadcdd778395515219547f73f911d199b34aeaea3942ddab49eb", [(85, 92), (107, 107)]),
    (REPO, BASE, LEAN + "Schedule.lean", "552593eb655c0dcbd8549869459a58f508a729d63c63f5566f11136272424a28",
     [(6, 7), (10, 14), (22, 24), (37, 37), (43, 49), (85, 86)]),
    (REPO, BASE, LEAN + "Safety.lean", "622830ac7594ee3ea3e43a9d5066345d653222e58205dfee4a1e78574b167363",
     [(309, 316), (348, 349), (358, 361), (372, 372)]),
    (REPO, BASE, "docs/specs/fee-schedule-v1.md", "9f339a551bf1cd592d4f367544fbc4a98675633b2c163fc15a5b906deb340388",
     [(88, 88), (314, 314), (360, 360), (383, 383), (397, 398), (408, 408)]),
    (REPO, HEAD, "crates/node/src/lifecycle_queries.rs", "4ab6dbc0a3feadcb8a623ddd801ea739a83f0ef6a82ab379f56bbed6b057178d",
     [(3519, 3519), (3743, 3743), (3830, 3830), (3985, 3985), (4170, 4170)]),
    (REPO, HEAD, TESTS + "fee_quote_pending_committed_payment.rs", "05bc5ca683856229f902c5a8bc5670a6d179c3a2ed55eeed82cb9c884c01de72",
     [(60, 60), (80, 80), (97, 97), (117, 117), (174, 174), (187, 187), (206, 206), (232, 232), (294, 294), (305, 305), (316, 316)]),
    (REPO, HEAD, TESTS + "fee_quote_pending_committed_root_control.rs", "bffd8b19152e1f40cb898a06c68ce55d1b5e136fbd7ffbc0ac4e728824b47fdd",
     [(28, 28), (34, 34), (154, 154), (171, 171), (240, 240), (280, 280), (312, 312), (338, 338)]),
    (FORK, FORK_C1, TESTS + "fee_quote_pending_committed_payment.rs", None, [(345, 345), (358, 358)]),
    (FORK, FORK_C1, TESTS + "fee_quote_pending_committed_root_control.rs", None, [(432, 432)]),
]
SIG = {"MlDsa65": "mlDsa65", "MlDsa87": "mlDsa87"}
RESERVE = {"escrow": 10, "offer": 10, "nft": 10, "asset": 20}   # spec L88: 10 per escrow, NFT, offer; 20 per asset definition
FAMILY = {"escrow": "transparentTransfer", "offer": "transparentTransfer", "asset": "transparentTransfer", "nft": "nftMint"}

HERE = Path(__file__).resolve().parent
EXCERPTS = HERE / "excerpts.txt"
CILOG = HERE / "ci_log_excerpt.txt"
fails = []


def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-rates-notes-review", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def raw_url(repo, commit, path):
    return f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"


def key(repo, commit, path):
    return f"{repo}@{commit[:8]}:{path}"


def build_excerpts(body, raws):
    o = [f"# Cited lines for the review of {REPO} PR #826 (head {HEAD}, base {BASE}; review fork commit {FORK_C1}),",
         "# verbatim with line numbers. Built and checked by fee_quote_check.py. Lines are split on \\n.", ""]
    o.append(f"## PR #826 body ({PULL}, field body; sha256 {BODY_SHA}, {len(body)} characters)")
    bl = body.split("\n")
    o += [f"L{n} {bl[n - 1]}" for n in BODY_LINES]
    for repo, commit, path, _, ranges in FILES:
        raw = raws[key(repo, commit, path)]
        lines = raw.decode("utf-8").split("\n")
        o += ["", f"## {key(repo, commit, path)} ({raw_url(repo, commit, path)}; sha256 {hashlib.sha256(raw).hexdigest()}, {len(raw)} bytes)"]
        for a, b in ranges:
            o += [f"L{n} {lines[n - 1]}" for n in range(a, b + 1)]
    return "\n".join(o) + "\n"


def parse_excerpts(text):
    sections, cur = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            cur = line[3:].split(" (")[0]
            sections[cur] = {}
        elif cur and re.match(r"L\d+ ", line):
            n, rest = line.split(" ", 1)
            sections[cur][int(n[1:])] = rest
        elif cur and re.fullmatch(r"L\d+", line):
            sections[cur][int(line[1:])] = ""
    return sections


def ceil_div(n, q):
    return 0 if n == 0 or q == 0 else (n + q - 1) // q


def lean_minimum_fee(p, family, sig, payload, new_account, reserve):
    """Port of Schedule.lean `minimumFee` (L43-L49, L85-L86) for the two families the four quotes use."""
    b = ceil_div(payload, p["payloadByteQuantum"])
    state_bytes = (256 if new_account else 0) if family == "transparentTransfer" else 1024   # canonicalStateBytes L24, L37
    s = ceil_div(state_bytes, p["stateByteQuantum"])
    v = {"mlDsa65": p["mlDsa65VerifyFee"], "mlDsa87": p["mlDsa87VerifyFee"], "slhDsaRoot": p["slhDsaVerifyFee"],
         "slhDsaRootWithEveryday": p["slhDsaVerifyFee"] + p["everydayApprovalFee"]}[sig]   # sigVerifyFee L10-L14
    if family == "transparentTransfer":
        return max(p["baseTxFee"], b + v + s + reserve)
    return b + v + p["nftMintWorkFee"] + s + reserve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--write-excerpts", action="store_true")
    a = ap.parse_args()
    print(f"PR #826 head {HEAD}, base {BASE}; review fork commit {FORK_C1}")

    if not a.offline:
        pull = json.loads(get(PULL))
        body = pull["body"]
        print(f"pull: head {pull['head']['sha']} state {pull['state']} merged {pull.get('merged')}")
        check(pull["head"]["sha"] == HEAD, f"PR #826 head is still {HEAD[:8]}")
        check(hashlib.sha256(body.encode()).hexdigest() == BODY_SHA, f"PR body sha256 is {BODY_SHA[:12]}... ({len(body)} chars)")
        raws = {}
        for repo, commit, path, sha, _ in FILES:
            raws[key(repo, commit, path)] = get(raw_url(repo, commit, path))
            got = hashlib.sha256(raws[key(repo, commit, path)]).hexdigest()
            if sha:
                check(got == sha, f"{key(repo, commit, path)} sha256 {sha[:12]}...")
            else:
                print(f"     {key(repo, commit, path)} sha256 {got[:12]}... (review fork file, pinned by its commit)")
        built = build_excerpts(body, raws)
        if a.write_excerpts:
            EXCERPTS.write_text(built, encoding="utf-8", newline="\n")
            print(f"wrote {EXCERPTS.name} ({len(built)} chars)")
        check(EXCERPTS.read_text(encoding="utf-8") == built, "excerpts.txt is byte-identical to the lines rebuilt from the pinned sources")
    ex = parse_excerpts(EXCERPTS.read_text(encoding="utf-8"))

    print("\n# 1. The Lean model at the base")
    T = ex[key(REPO, BASE, LEAN + "Types.lean")]
    S = ex[key(REPO, BASE, LEAN + "Schedule.lean")]
    p = {k: int(v) for k, v in (re.search(r"(\w+) := (\d+)", T[n]).groups() for n in list(range(86, 93)) + [107])}
    print("  v1Params: " + ", ".join(f"{k} {v}" for k, v in p.items()))
    check(p == {"baseTxFee": 1, "payloadByteQuantum": 512, "stateByteQuantum": 256, "mlDsa65VerifyFee": 0, "mlDsa87VerifyFee": 10,
                "slhDsaVerifyFee": 128, "everydayApprovalFee": 1, "nftMintWorkFee": 40}, "Types.lean L86-L92, L107 give the v1 parameters the port uses")
    check(S[7].strip() == "if n == 0 || q == 0 then 0 else (n + q - 1) / q", "Schedule.lean L7 ceilDiv matches the port")
    check(S[24].strip() == "| .transparentTransfer => if m.createsNewAccount then 256 else 0" and S[37].strip() == "| .nftMint => 1024",
          "Schedule.lean L24, L37 canonicalStateBytes: transparent 256 if a new account else 0; nftMint 1024")
    check(S[44].strip() == "let bFee := ceilDiv m.payloadBytes p.payloadByteQuantum"
          and S[45].strip() == "let sFee := ceilDiv (canonicalStateBytes m) p.stateByteQuantum"
          and S[46].strip() == "let vFee := sigVerifyFee p m.sigScheme", "Schedule.lean L44-L46 define bFee, sFee, vFee as ported")
    check(S[49].strip() == "max p.baseTxFee (bFee + vFee + sFee + m.creationReserve)", "Schedule.lean L48-L49: transparentTransfer = max(baseTxFee, bFee + vFee + sFee + creationReserve)")
    check(S[86].strip() == "bFee + vFee + p.nftMintWorkFee + sFee + m.creationReserve", "Schedule.lean L85-L86: nftMint = bFee + vFee + nftMintWorkFee + sFee + creationReserve")

    print("\n# 2. Self-check: the port reproduces the Lean bench fixtures (Safety.lean, theorem v1_params_concrete_floors)")
    F = ex[key(REPO, BASE, LEAN + "Safety.lean")]
    benches = {}
    for n in (310, 313, 316, 349):
        m = re.fullmatch(r"\s*mkBench \.(\w+) \.(\w+) (\d+) (true|false) (\d+) .*", F[n])
        benches[F[n - 1].split()[1]] = (m.group(1), m.group(2), int(m.group(3)), m.group(4) == "true", int(m.group(5)))
    want = {}
    for n in (359, 360, 361, 372):
        m = re.search(r"minimumFee v1Params (\w+) = (\d+)", F[n])
        want[m.group(1)] = int(m.group(2))
    for name, (fam, sig, payload, new, res) in benches.items():
        got = lean_minimum_fee(p, fam, sig, payload, new, res)
        check(got == want[name], f"{name}: {fam}, {sig}, {payload} B, reserve {res} -> {got} (Lean theorem: {want[name]})")
    SP = ex[key(REPO, BASE, "docs/specs/fee-schedule-v1.md")]
    check("`10` per new account, trustline, escrow, NFT, offer" in SP[88] and "`20` per asset definition" in SP[88],
          "spec L88: creation_reserve is 10 per escrow, NFT and offer, 20 per asset definition")
    check("`transparentTransfer` is the fallback **only** for transparent and asset transaction types" in SP[314],
          "spec L314: escrow, offer and asset creates price as transparentTransfer")

    print("\n# 3. The fees the review fork's CI printed, recomputed from their printed bytes")
    ci = CILOG.read_text(encoding="utf-8")
    rows = re.findall(r"REVIEW826 fixture=(\S+) quote=(\S+) scheme=(\S+) v1=(\S+) min=(\d+) base=(\d+) state=(\d+)(?: match=\d+)? bytes=(\d+)", ci)
    check(len(rows) == 12, f"ci_log_excerpt.txt holds 12 quote lines ({len(rows)})")
    got = {}
    for fix, q, sch, v1, mn, base, state, b in rows:
        lean = lean_minimum_fee(p, FAMILY[q], SIG[sch], int(b), False, RESERVE[q])
        got[(fix, q)] = int(mn)
        check(v1 == "true" and lean == int(mn) and int(state) == RESERVE[q],
              f"{fix:12s} {q:6s} {sch} {b} B: Lean {lean} = ceil({b}/512) {ceil_div(int(b), 512)} + sig {p['mlDsa87VerifyFee'] if sch == 'MlDsa87' else 0}"
              f"{' + 40 + 4' if q == 'nft' else ''} + reserve {RESERVE[q]}; quote min {mn} (base {base} + state {state})")

    print("\n# 4. The PR's reported fees against the root-account fixture")
    B = ex["PR #826 body"]
    m = re.search(r"escrow (\d+), nft (\d+), offer (\d+), asset (\d+)\.", B[47])
    reported = dict(zip(("escrow", "nft", "offer", "asset"), map(int, m.groups())))
    print(f"  body L47: {B[47]}")
    check(all(got.get(("root_control", q)) == v for q, v in reported.items()),
          f"root-account fixture (fee schedule v1 at height 1, ML-DSA-87) returns the PR's figures {reported}")
    check(all(got.get((f, q)) == v for f in ("payment", "memo_payment") for q, v in {"escrow": 32, "nft": 76, "offer": 32, "asset": 42}.items()),
          "plain devnet fixtures (ML-DSA-65) return escrow 32, nft 76, offer 32, asset 42 in both the payment and the memo-payment fixture")

    print("\n# 5. The four quotes share quote_checkpoint (lifecycle_queries.rs at the head)")
    L = ex[key(REPO, HEAD, "crates/node/src/lifecycle_queries.rs")]
    check(L[3743].startswith("fn quote_checkpoint("), "L3743 defines quote_checkpoint")
    check(all("quote_checkpoint(" in L[n] for n in (3519, 3830, 3985, 4170)), "L3519 (asset), L3830 (escrow), L3985 (nft), L4170 (offer) call it")

    print("\n# 6. Test coverage: quote type by committed entry kind")
    P = ex[key(REPO, HEAD, TESTS + "fee_quote_pending_committed_payment.rs")]
    R = ex[key(REPO, HEAD, TESTS + "fee_quote_pending_committed_root_control.rs")]
    FP = ex[key(FORK, FORK_C1, TESTS + "fee_quote_pending_committed_payment.rs")]
    FR = ex[key(FORK, FORK_C1, TESTS + "fee_quote_pending_committed_root_control.rs")]
    pr_tests = {("escrow", "payment"): [P[n] for n in (174, 187, 206)], ("escrow", "memo"): [P[232]],
                ("nft", "payment"): [P[294]], ("offer", "payment"): [P[305]], ("asset", "payment"): [P[316]],
                ("escrow", "root"): [R[n] for n in (154, 171, 240, 280, 312, 338)]}
    check(all(t.startswith("fn ") for ts in pr_tests.values() for t in ts), "the PR's thirteen test functions sit at the cited lines")
    check(sum(len(v) for v in pr_tests.values()) == 13, "they number 13")
    check("escrow_fee_quote(" in R[34] and R[28].strip().startswith("fn escrow("), "the root-control file has one quote helper, escrow (L28, L34)")
    check(all(f"{q}_fee_quote(" in P[n] for q, n in (("escrow", 60), ("nft", 80), ("offer", 97), ("asset", 117))),
          "the payment file has a helper for each quote (L60, L80, L97, L117)")
    check(FP[345].startswith("fn review826_four_quotes_while_a_committed_payment_is_still_listed")
          and FP[358].startswith("fn review826_four_quotes_while_a_committed_memo_payment_is_still_listed")
          and FR[432].startswith("fn review826_four_quotes_while_a_committed_appointment_is_still_listed"),
          f"the review fork's three tests at {FORK_C1[:8]} (payment L345, L358; root control L432)")
    check(ci.count("during_equals_after_cleanup=escrow,nft,offer,asset") == 3, "CI printed the during-equals-cleanup line for all three fixtures")
    print("\n" + ("ALL CHECKS PASS" if not fails else f"{len(fails)} CHECK(S) FAILED"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
