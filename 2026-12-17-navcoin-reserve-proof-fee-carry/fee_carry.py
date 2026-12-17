#!/usr/bin/env python3
"""NAVCoin reserve-proof fee carry under Post Fiat fee-schedule-v1.

Standard library only, keyless. Fetches, at pinned commits:
  postfiatl1v2 dcbd7e58: docs/specs/fee-schedule-v1.md, the Lean package
  formal/lean/fee-schedule-v1 (Schedule, Types, Safety, Conformance) and
  benchmarks/fee-sizing/baseline-20261215.jsonl;
  crypto-rates-notes 4da24d1: the archived wA666/USDC swap trace.

It reimplements FeeScheduleV1.minimumFee and txProofUnits (Schedule.lean),
reads the parameters (Types.lean v1Params), the bench fixtures, the floor
theorem and the calibrated fixtures (Safety.lean) and the canonical vectors
(Conformance.lean) from the Lean text, and checks every Section 4.3 floor,
every baseline payload size, the units, D-1 and the T-15 block mixes. It then
prints the PFT that NavReserveSubmit burns per year at four submit cadences
and the D-1 scales, and break-even PFT prices against an example share of NAV
and against the archived wA666 pool's annualized LP fee income (a size
reference only, not issuer revenue).

fee-schedule-v1 is calibrated, not active: the legacy NavReserveSubmit floor
is 37 atoms. Nothing upstream is changed.

Run: python fee_carry.py            (writes fee_vectors.tsv beside it)
Exit status 0 when every check passes, 1 otherwise.
"""
import calendar
import csv
import hashlib
import io
import json
import re
import sys
import time
import urllib.request
from decimal import Decimal, ROUND_HALF_EVEN
from fractions import Fraction
from pathlib import Path

PF_COMMIT = "dcbd7e583e02e30a4a2ac3398044efe25e03f71e"
NOTES_COMMIT = "4da24d1f70ad3f4e7b25e285ab8cca416e0452bb"
UP = f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{PF_COMMIT}/"
NOTES = f"https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/{NOTES_COMMIT}/2026-12-15-wa666-pool-discount/"
LEAN = "formal/lean/fee-schedule-v1/FeeScheduleV1/"
SOURCES = {
    "spec": UP + "docs/specs/fee-schedule-v1.md",
    "schedule": UP + LEAN + "Schedule.lean",
    "types": UP + LEAN + "Types.lean",
    "safety": UP + LEAN + "Safety.lean",
    "conformance": UP + LEAN + "Conformance.lean",
    "baseline": UP + "benchmarks/fee-sizing/baseline-20261215.jsonl",
    "wa666_swaps": NOTES + "swaps_2026-12-14.csv",
    "wa666_reads": NOTES + "reads_key.jsonl",
}
ATOMS_PER_PFT = 1_000_000
YEAR_DAYS = 365
CADENCES = [("every 60 s", Fraction(YEAR_DAYS * 86400, 60)), ("hourly", Fraction(YEAR_DAYS * 24)),
            ("daily", Fraction(YEAR_DAYS)), ("weekly", Fraction(YEAR_DAYS, 7))]
SCALES = [1, 10, 100]
NAV_SHARE_BPS = 10  # example share of NAV per year, stated, not sourced
NAV_SIZES_USD = [1_000_000, 10_000_000, 100_000_000]  # examples
WINDOW_END_UTC = "2026-12-14T21:00:00Z"  # Dec 14, 2026 4:00 PM ET close, the trace's end
FIELD = {"payloadBytes": "payload", "quorumVotes": "votes", "outputCount": "outs", "inputCount": "ins",
         "orchardActionCount": "orchardActs", "createsNewAccount": "newAcct",
         "creationReserve": "reserve", "proofCount": "proofs", "amendmentCount": "amends",
         "fastPayPruningActive": "pruned"}

failures = 0


def check(ok, text):
    global failures
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} {text}")


def fetch(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "fee-carry/1 (read-only)"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


# ---- Schedule.lean, ported -------------------------------------------------------------------

def ceil_div(n, q):
    return 0 if n == 0 or q == 0 else (n + q - 1) // q


def sig_fee(p, s):
    return {"mlDsa65": p["mlDsa65VerifyFee"], "mlDsa87": p["mlDsa87VerifyFee"], "slhDsaRoot": p["slhDsaVerifyFee"],
            "slhDsaRootWithEveryday": p["slhDsaVerifyFee"] + p["everydayApprovalFee"]}[s]


def canonical_state_bytes(m):
    return {"transparentTransfer": 256 if m["newAcct"] else 0, "fastPayCert": 49408, "fastPayUnwrap": 41472,
            "fastPayDeposit": 256, "fastLaneCertificate": 0, "fastSwapSettlement": 9472,
            "sp1Groth16Asset": 5120 * max(1, m["proofs"]), "navCoinMint": 4096,
            "orchardNative": 2048 * max(1, m["orchardActs"]), "assetOrchardSwap": 4096,
            "assetOrchardPrivateEgress": 256, "assetOrchardPrivatePrimary": 4096, "pqBiniusShielded": 2048,
            "nftMint": 1024, "nftOfferAccept": 0, "governanceQuorumBatch": 23296 * max(1, m["amends"]),
            "governanceRelayedBatch": 23296 * max(1, m["amends"])}[m["family"]]


def minimum_fee(p, m):
    """FeeScheduleV1.minimumFee; returns (fee, terms) with terms in formula order."""
    b = ceil_div(m["payload"], p["payloadByteQuantum"])
    s = ceil_div(canonical_state_bytes(m), p["stateByteQuantum"])
    v = sig_fee(p, m["sig"])
    f, r = m["family"], m["reserve"]
    if f == "transparentTransfer":
        return max(p["baseTxFee"], b + v + s + r), [("byte", b), ("sig", v), ("state", s), ("reserve", r)]
    if f in ("fastPayCert", "fastPayUnwrap"):
        new = (m["outs"] - m["ins"] if m["outs"] > m["ins"] else 0) if f == "fastPayCert" else 0
        fp = p["fastPayPrunableStateFee"] if m["pruned"] else s
        terms = [("base", p["fastPayBaseFee"]), ("byte", b), ("votes", p["fastPayVoteVerifyFee"] * m["votes"]),
                 ("inputs", p["fastPayInputFee"] * m["ins"])]
        if f == "fastPayCert":
            terms.append(("new objects", p["fastPayNewObjectFee"] * new))
        terms.append(("state", fp))
        return sum(t for _, t in terms), terms
    if f == "fastPayDeposit":
        return max(p["fastPayDepositMinFee"], b + v + r), [("byte", b), ("sig", v), ("reserve", r)]
    if f == "fastLaneCertificate":
        terms = [("base", p["baseTxFee"]), ("byte", b), ("votes", p["fastPayVoteVerifyFee"] * m["votes"]),
                 ("sig", v), ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f == "fastSwapSettlement":
        inner = b + p["fastPayVoteVerifyFee"] * m["votes"] + p["fastSwapExecSurcharge"] + s
        return max(p["fastSwapSettlementMinFee"], inner), [("byte", b), ("votes", p["fastPayVoteVerifyFee"] * m["votes"]),
                                                            ("exec", p["fastSwapExecSurcharge"]), ("state", s)]
    if f == "sp1Groth16Asset":
        terms = [("byte", b), ("sig", v), ("proof", p["sp1Groth16VerifyFee"] * max(1, m["proofs"])), ("state", s),
                 ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f == "navCoinMint":
        terms = [("byte", b), ("sig", v), ("work", p["navMintWorkFee"]), ("state", s), ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f == "orchardNative":
        proof = max(p["orchardActionProofFee"] * m["orchardActs"], p["orchardBundleProofMinFee"])
        terms = [("byte", b), ("proof", proof), ("state", s), ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f in ("assetOrchardSwap", "assetOrchardPrivateEgress", "assetOrchardPrivatePrimary"):
        k = 2 if f == "assetOrchardPrivatePrimary" else 1
        terms = [("byte", b), ("proof", p["assetOrchardProofFee"] * max(k, m["proofs"])), ("state", s)]
        return sum(t for _, t in terms), terms
    if f == "pqBiniusShielded":
        proof = ceil_div(p["pqBiniusProofFee"] * max(10000, m["pqBps"]), 10000)
        terms = [("proof", proof), ("byte", b), ("state", s), ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f == "nftMint":
        terms = [("byte", b), ("sig", v), ("work", p["nftMintWorkFee"]), ("state", s), ("reserve", r)]
        return sum(t for _, t in terms), terms
    if f == "nftOfferAccept":
        terms = [("byte", b), ("sig", v), ("work", p["nftOfferAcceptWorkFee"]), ("state", s)]
        return sum(t for _, t in terms), terms
    if f == "governanceQuorumBatch":
        return 0, []
    if f == "governanceRelayedBatch":
        return max(p["baseTxFee"], b + m["govWork"] + s), [("byte", b), ("work", m["govWork"]), ("state", s)]
    raise ValueError(f)


def proof_units(p, m):
    f = m["family"]
    if f == "sp1Groth16Asset":
        return p["sp1Groth16ProofUnits"] * max(1, m["proofs"])
    if f in ("assetOrchardSwap", "assetOrchardPrivateEgress"):
        return p["assetOrchardProofUnits"] * max(1, m["proofs"])
    if f == "assetOrchardPrivatePrimary":
        return p["assetOrchardProofUnits"] * max(2, m["proofs"])
    if f == "orchardNative":
        return max(p["orchardActionProofUnits"] * m["orchardActs"], p["orchardBundleProofMinUnits"])
    if f == "pqBiniusShielded":
        return p["pqBiniusProofUnits"] * max(1, m["proofs"])
    return 0


# ---- Lean text parsing -----------------------------------------------------------------------

MKBENCH = (r"mkBench \.(\w+) \.(\w+) (\d+) (true|false) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (true|false)")


def mk(g):
    return {"family": g[0], "sig": g[1], "payload": int(g[2]), "newAcct": g[3] == "true", "reserve": int(g[4]),
            "votes": int(g[5]), "ins": int(g[6]), "outs": int(g[7]), "proofs": int(g[8]),
            "orchardActs": int(g[9]), "govWork": 0, "amends": int(g[10]), "pruned": g[11] == "true",
            "pqBps": 10000}


def metrics_expr(expr, env):
    expr = expr.strip()
    m = re.fullmatch(MKBENCH, expr)
    if m:
        return mk(m.groups())
    if expr in env:
        return dict(env[expr])
    m = re.fullmatch(r"\{ (\w+) with (.+) \}", expr)
    if m:
        out = dict(env[m.group(1)])
        for k, v in re.findall(r"(\w+) := (\w+)", m.group(2)):
            out[FIELD[k]] = {"true": True, "false": False}.get(v, None) if v in ("true", "false") else int(v)
        return out
    raise ValueError(expr)


def block(text, start, end_pat):
    i = text.index(start)
    j = re.compile(end_pat).search(text, i + len(start)).start()
    return text[i:j]


def main():
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    here = Path(__file__).resolve().parent
    pulled = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    raw = {k: fetch(u) for k, u in SOURCES.items()}
    print(f"fee-schedule-v1 is calibrated, not active; the legacy NavReserveSubmit floor is 37 atoms. Nothing upstream was changed.")
    print(f"Sources pulled {pulled} (postfiatl1v2 {PF_COMMIT}, crypto-rates-notes {NOTES_COMMIT}):")
    for k, u in SOURCES.items():
        print(f"  {k:<12} {hashlib.sha256(raw[k]).hexdigest()}  {len(raw[k]):>7} B  {u}")
    text = {k: raw[k].decode("utf-8") for k in raw}

    # Parameters, fixtures, floors, calibrated fixtures and vectors, read from the Lean text.
    params = {k: int(v) for k, v in re.findall(r"(\w+) := (\d+)", block(text["types"], "def v1Params : FeeParams :=", r"\n  \}"))}
    benches = {n: mk(g[1:]) for g in re.findall(r"def (bench\w+) : TxMetrics :=\s*\n\s*" + MKBENCH, text["safety"])
               for n in [g[0]]}
    floors = re.findall(r"minimumFee v1Params (bench\w+) = (\d+)",
                        block(text["safety"], "theorem v1_params_concrete_floors", r":= by"))
    cal_block = block(text["safety"], "theorem v1_calibrated_fixtures", r":= by")
    env = dict(benches)
    for name, expr in re.findall(r"let (\w+) := (\{ \w+ with [^}]+\}|" + MKBENCH.replace("(", "(?:") + r")", cal_block):
        env[name] = metrics_expr(expr, env)
    cal = re.findall(r"price (\w+) = \((\d+), (\d+)\)", cal_block)
    vectors = re.findall(r'\{ label := "([^"]+)", metrics := (.+?), expectedFee := (\d+), expectedProofUnits := (\d+) \}',
                         text["conformance"])
    print(f"Read from Lean: {len(params)} v1Params fields, {len(benches)} bench fixtures, {len(floors)} floor equations, "
          f"{len(cal)} calibrated fixtures, {len(vectors)} canonical vectors.")

    # 0. Section 3.2 constants against Lean v1Params; Section 4.2 recorded.
    print("\n== 0. Section 3.2 constants = Lean v1Params; Section 4.2 equations recorded")
    sec32 = block(text["spec"], "### 3.2 Fee Formula Constants", r"\n### 3\.3")
    consts = re.findall(r"\| `\w+` \| `(\w+)` \| `([\d_]+)`", sec32)
    check(len(consts) == 23, f"spec Section 3.2 table rows read: {len(consts)}")
    for field, val in consts:
        v = int(val.replace("_", ""))
        check(params.get(field) == v, f"constant {field}: spec {v} = Lean v1Params {params.get(field)}")
    sec42 = block(text["spec"], "### 4.2 Per-Family Minimum Fee Equations", r"\n### 4\.3")
    print(f"Section 4.2 text: {len(sec42.encode())} B, sha256 {hashlib.sha256(sec42.encode()).hexdigest()}; equations ported from Schedule.lean minimumFee:")
    for line in sec42.splitlines():
        if re.match(r"\s*(\d+\. \*\*|- (Certificate|Unwrap|Validator-quorum batch|Relayed batch) \(|\*\*NFT offer accept|- `(byte_fee|state_fee|sig_fee|fastpay_state_fee|scale_fee_bps)\b)", line):
            print("  " + line.strip())
    nav_eq = "**SP1 Groth16 asset ops (`sp1Groth16Asset`):** `byte_fee + sig_fee + 35_000 × max(1, proof_count) + state_fee + creation_reserve`"
    check(nav_eq in sec42 and params["sp1Groth16VerifyFee"] == 35000,
          "NavReserveSubmit uses equation 5 (sp1Groth16Asset) with sp1Groth16VerifyFee 35000; the port's sp1Groth16Asset branch has the same five terms")
    nb = benches["benchNavReserve"]
    print(f"benchNavReserve inputs (Safety.lean): family {nb['family']}, sig {nb['sig']}, payload {nb['payload']} B, "
          f"reserve {nb['reserve']}, proofs {nb['proofs']}; canonical state bytes {canonical_state_bytes(nb)}")

    # 1. Section 4.3 floors against Lean and the spec table, and units.
    print("\n== 1. Section 4.3 floors (16 floor checks; the spec table has 14 rows, FastPay cert and unwrap give two floors each)")
    sec = block(text["spec"], "### 4.3 Minimum Floors", r"\*\*Notes on the table")
    rows = [r for r in sec.splitlines() if r.startswith("| ") and not r.startswith("| Family") and not r.startswith("|---")]
    spec_floor, spec_pft = [], []
    for r in rows:
        cells = [c.strip() for c in r.strip("|").split("|")]
        if cells[0].startswith("NAVCoin reserve submit"):
            nav_row = cells
        spec_floor += [int(x) for x in re.findall(r"\d+", cells[3].replace(",", ""))]
        spec_pft += [x for x in re.findall(r"\d+(?:\.\d+)?", cells[4])]
    check(len(rows) == 14 and len(spec_floor) == 16 == len(floors), f"spec table {len(rows)} rows give {len(spec_floor)} floors; Lean theorem lists {len(floors)}")
    for (bench, lean_floor), sf, sp in zip(floors, spec_floor, spec_pft):
        fee, terms = minimum_fee(params, benches[bench])
        check(fee == int(lean_floor) == sf, f"floor {bench}: computed {fee} = Lean {lean_floor} = spec {sf}  ({' + '.join(f'{n} {t}' for n, t in terms)})")
        check(Decimal(sp) == Decimal(fee) / ATOMS_PER_PFT, f"units {bench}: {fee} atoms / {ATOMS_PER_PFT:,} = {Decimal(fee) / ATOMS_PER_PFT} PFT = spec PFT column {sp}")

    fee, terms = minimum_fee(params, benches["benchNavReserve"])
    spec_terms = nav_row[1].strip("`")
    our_terms = " + ".join(str(t) for _, t in terms if t)
    check(spec_terms == our_terms and nav_row[2] == "37",
          f"Section 4.3 NAVCoin reserve submit row: terms `{spec_terms}` = computed nonzero terms `{our_terms}`; legacy floor column {nav_row[2]} (today's floor; v1 is not active)")

    # 2. Baseline payload sizes.
    print("\n== 2. Baseline payload sizes (14 rows of benchmarks/fee-sizing/baseline-20261215.jsonl against the Lean fixtures)")
    family_map = {"transparent": ["benchPlain"], "everyday": ["benchEveryday"], "root_payment": ["benchRootPayment"],
                  "fastpay_certificate": ["benchFastPayCertUnpruned", "benchFastPayCertPruned"],
                  "fastpay_unwrap": ["benchFastPayUnwrapUnpruned", "benchFastPayUnwrapPruned"],
                  "fastswap": ["benchFastSwap"], "nav_reserve": ["benchNavReserve"], "nav_mint": ["benchNavMint"],
                  "orchard": ["benchOrchardNative"], "asset_orchard_swap": ["benchAssetOrchardSwap"],
                  "asset_orchard_egress": ["benchAssetOrchardEgress"], "nft_mint": ["benchNftMint"],
                  "nft_offer": ["benchNftOffer"], "governance": ["benchGovernance"]}
    baseline = [json.loads(l) for l in text["baseline"].splitlines() if l.strip()]
    check(len(baseline) == 14, f"baseline rows: {len(baseline)}")
    for row in baseline:
        for bench in family_map[row["family"]]:
            check(row["payload_bytes"] == benches[bench]["payload"],
                  f"payload {row['family']} -> {bench}: baseline {row['payload_bytes']} = Lean {benches[bench]['payload']}")

    # 3. D-1 and the T-15 block mixes.
    print("\n== 3. D-1 and the Section 4.7 block mixes")
    nav_fee, nav_terms = minimum_fee(params, benches["benchNavReserve"])
    d1 = int(re.search(r"reference composition burns `([\d,]+)` atoms", text["spec"]).group(1).replace(",", ""))
    check(4 * nav_fee == d1, f"D-1: 4 x {nav_fee} = {4 * nav_fee} atoms = spec {d1}")
    mixes = {"4 SP1": [("benchNavReserve", 4)],
             "2 AssetOrchard swaps + 2 two-action bundles + 1 PQ + 1 SP1": [("benchAssetOrchardSwap", 2), ("benchOrchardNative", 2), ("pq", 1), ("benchNavReserve", 1)],
             "6 two-action bundles + 1 AssetOrchard swap + 1 SP1": [("benchOrchardNative", 6), ("benchAssetOrchardSwap", 1), ("benchNavReserve", 1)],
             "2 eight-action bundles + 4 PQ + 1 SP1": [("eight", 2), ("pq", 4), ("benchNavReserve", 1)],
             "4 PQ + 3 SP1": [("pq", 4), ("benchNavReserve", 3)]}
    for label, parts in mixes.items():
        m = re.search(r"\| " + re.escape(label) + r" \| ([\d,]+) \|[^|]+\|[^|]+\| ([\d,]+) \|", text["spec"])
        units = sum(proof_units(params, env[n]) * k for n, k in parts)
        cost = sum(minimum_fee(params, env[n])[0] * k for n, k in parts)
        check(m and int(m.group(1).replace(",", "")) == units and int(m.group(2).replace(",", "")) == cost,
              f"mix '{label}': {units} units, {cost} atoms = spec {m.group(1) if m else '?'} units, {m.group(2) if m else '?'} atoms")

    # 4. Calibrated fixtures and canonical vectors (extra checks), and the checkTraceLine file.
    print("\n== 4. Lean v1_calibrated_fixtures and canonicalVectors (extra checks)")
    for name, f_, u_ in cal:
        got = (minimum_fee(params, env[name])[0], proof_units(params, env[name]))
        check(got == (int(f_), int(u_)), f"calibrated {name}: {got} = Lean ({f_}, {u_})")
    tsv = []
    for label, expr, f_, u_ in vectors:
        m = metrics_expr(expr, benches)
        got = (minimum_fee(params, m)[0], proof_units(params, m))
        check(got == (int(f_), int(u_)), f"vector {label}: {got} = Lean ({f_}, {u_})")
        tsv.append(f"{label}\t{got[0]}\t{got[1]}")
    (here / "fee_vectors.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8", newline="\n")
    print("Wrote fee_vectors.tsv: label<TAB>fee<TAB>proofUnits, the format Conformance.lean checkTraceLine reads (the Lean checker was not run).")

    # 5. wA666 swap-fee income, archived trace.
    print("\n== 5. wA666/USDC pool swap fees, archived trace (size reference only, not issuer revenue)")
    swaps = [r for r in csv.DictReader(io.StringIO(text["wa666_swaps"])) if r["pool"] == "wA666"]
    lp = total = Decimal(0)
    for r in swaps:
        price = Decimal(1) if r["fee_paid_in"] == "USDC" else Decimal(r["price_before_usd"])
        total += Decimal(r["swap_fee_total"]) * price
        lp += (Decimal(r["swap_fee_total"]) - Decimal(r["protocol_fee_part"])) * price
    header = next(json.loads(l) for l in text["wa666_reads"].splitlines() if "block 25626970 header" in l)
    start = int(header["response"]["result"]["timestamp"], 16)
    end = calendar.timegm(time.strptime(WINDOW_END_UTC, "%Y-%m-%dT%H:%M:%SZ"))
    days = Decimal(end - start) / 86400
    annual_lp = lp * YEAR_DAYS / days
    print(f"swaps {len(swaps)}; fees {total.quantize(Decimal('0.000001'))} USD, of which LP {lp.quantize(Decimal('0.000001'))} USD "
          f"(protocol fee excluded); fees paid in wA666 valued at the swap's pre-trade pool price")
    print(f"window: pool initialized block 25626970 at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(start))} to {WINDOW_END_UTC}, "
          f"{days.quantize(Decimal('0.0001'))} days; LP fee income annualized x {YEAR_DAYS}/days = {annual_lp.quantize(Decimal('0.01'))} USD/yr")

    # 6. Carry and break-even.
    print(f"\n== 6. NavReserveSubmit carry: floor {nav_fee} atoms ({' + '.join(f'{n} {t}' for n, t in nav_terms)}), "
          f"year {YEAR_DAYS} days, 1 PFT = {ATOMS_PER_PFT:,} atoms")
    for name, n in CADENCES:
        check(n == {"every 60 s": 525600, "hourly": 8760, "daily": 365, "weekly": Fraction(365, 7)}[name],
              f"submits per year, {name}: {n} ({float(n):,.6f})")
    navs = ", ".join(f"${v:,}" for v in NAV_SIZES_USD)
    print(f"\nBreak-even PFT price (USD/PFT) = comparator USD per year / PFT burned per year. Comparator (a): {NAV_SHARE_BPS} bp of NAV "
          f"per year (example) at NAV {navs}. Comparator (b): wA666 LP fee income {annual_lp.quantize(Decimal('0.01'))} USD/yr (size reference only).")
    print("cadence     scale  atoms/submit  submits/yr      PFT/yr         BE vs 10bp $1M   BE vs 10bp $10M  BE vs 10bp $100M  BE vs wA666 LP fees (size ref only)")
    q = Decimal("0.000001")
    for name, n in CADENCES:
        for s in SCALES:
            fee = nav_fee * s
            pft = Decimal(fee) * Decimal(n.numerator) / Decimal(n.denominator) / ATOMS_PER_PFT
            be = [Decimal(v) * NAV_SHARE_BPS / 10000 / pft for v in NAV_SIZES_USD] + [annual_lp / pft]
            print(f"{name:<11} {s:>4}x  {fee:>11,}  {float(n):>12,.4f}  {pft.quantize(q, ROUND_HALF_EVEN):>14,}  "
                  + "  ".join(f"{x.quantize(q, ROUND_HALF_EVEN):>15}" for x in be))

    print(f"\n{failures} checks failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
