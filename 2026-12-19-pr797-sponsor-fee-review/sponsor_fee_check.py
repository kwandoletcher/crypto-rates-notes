#!/usr/bin/env python3
"""Review of postfiatorg/postfiatl1v2 PR #797: does the FastLane sponsor-fee command sign the fee-schedule-v1 minimum?

Standard library only. The minimum fee is recomputed from fee-schedule-v1 itself, never from the PR's Rust:
the Section 3.4 table of docs/specs/fee-schedule-v1.md and the `fastLaneCertificate` case of the Lean model
(Schedule.lean, parameters from Types.lean `v1Params`), both at upstream main 73e34beb. It is checked against the
spec's own worked example, then against each filing the PR's command signs in the review fork's tests
(review_output.txt, the lines the fork CI prints). It also locates every source line the review comment cites in
the PR head f5f0a3e5: the four filing types' shared signing path, the three refusal categories and their tests,
and the execution-level fee check that already exists.

  python3 sponsor_fee_check.py          offline, from reads_sources.jsonl.gz (upstream files at pinned commits)
  python3 sponsor_fee_check.py --live   re-fetch the upstream files and rewrite the archive

Writes fee_table.csv. Prints the checks; run_output.txt is this output.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "replaykit"))
import replaykit  # noqa: E402

MAIN = "73e34bebbc17c9bea4621129bb97e158ed1d95f4"        # upstream main when the review started (spec, Lean)
HEAD = "f5f0a3e5b1b5ade7da5cd16cb48529bc0c39e508"        # PR #797 head
RAW = "https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{sha}/{path}"
SOURCES = {
    "spec": (MAIN, "docs/specs/fee-schedule-v1.md"),
    "lean_types": (MAIN, "formal/lean/fee-schedule-v1/FeeScheduleV1/Types.lean"),
    "lean_schedule": (MAIN, "formal/lean/fee-schedule-v1/FeeScheduleV1/Schedule.lean"),
    "command": (HEAD, "crates/node/src/fastswap_control_signing.rs"),
    "signer": (HEAD, "crates/node/src/fee_schedule_v1.rs"),
    "floor": (HEAD, "crates/execution/src/fastlane_primary.rs"),
    "rust_schedule": (HEAD, "crates/execution/src/fee_schedule_v1.rs"),
    "exec_test": (HEAD, "crates/execution/tests/root_profile_fastlane.rs"),
    "types": (HEAD, "crates/types/src/fastswap_types.rs"),
}
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)"}
SIG = {"ML-DSA-87": "mlDsa87", "SLH-DSA": "slhDsaRoot", "SLH-DSA with everyday approval": "slhDsaRootWithEveryday"}


class Source(replaykit.Source):
    headers = HEADERS
    attempts = 6
    pause = 0.3
    check_error = False


def line_of(text, needle, after=1):
    for n, ln in enumerate(text.split("\n"), 1):
        if n >= after and needle in ln:
            return n
    raise SystemExit(f"source check: {needle!r} not found")


def block(text, start, end_pat):
    i = text.index(start)
    j = re.compile(end_pat).search(text, i + len(start)).start()
    return text[i:j]


def ceil_div(n, q):
    return 0 if n == 0 else (n + q - 1) // q


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    path = os.path.join(HERE, "reads_sources.jsonl.gz")
    arch = {"reads": []} if args.live else replaykit.read_reads(path)
    src = Source(arch, args.live)
    checks = []

    def check(name, ok, detail=""):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))

    text = {}
    for k, (sha, p) in SOURCES.items():
        lines = src.get(RAW.format(sha=sha, path=p), None, f"S {k}", text=True)
        text[k] = "\n".join(lines)
        print(f"{k:<14} {sha[:8]} {p}  sha256 {hashlib.sha256(text[k].encode()).hexdigest()[:16]}…")

    # ---- the schedule, from the spec and the Lean model
    spec, sched = text["spec"], text["lean_schedule"]
    params = {k: int(v) for k, v in re.findall(r"(\w+) := (\d+)", block(text["lean_types"], "def v1Params : FeeParams :=", r"\n  \}"))}
    lean_case = line_of(sched, "  | .fastLaneCertificate =>", line_of(sched, "def minimumFee"))
    lean_rhs = sched.split("\n")[lean_case].strip()
    check("Lean fastLaneCertificate = baseTxFee + bytes + 16 per vote + signature fee + creation reserve",
          lean_rhs == "p.baseTxFee + bFee + p.fastPayVoteVerifyFee * m.quorumVotes + vFee + m.creationReserve",
          f"Schedule.lean L{lean_case + 1}: {lean_rhs}")
    print(f"Lean v1Params: baseTxFee {params['baseTxFee']}, payloadByteQuantum {params['payloadByteQuantum']}, "
          f"fastPayVoteVerifyFee {params['fastPayVoteVerifyFee']}, mlDsa65VerifyFee {params['mlDsa65VerifyFee']}, "
          f"mlDsa87VerifyFee {params['mlDsa87VerifyFee']}, slhDsaVerifyFee {params['slhDsaVerifyFee']}, "
          f"everydayApprovalFee {params['everydayApprovalFee']}")
    rows = {}
    for op in ("Redeem", "AnchorCheckpoint", "Control", "IssuerControl"):
        n = line_of(spec, f"| `{op}` | `1 + B + 16 × V + 10")
        rows[op] = (n, spec.split("\n")[n - 1])
    check("spec Section 3.4 gives each of the four operations a minimum submission fee", len(rows) == 4,
          ", ".join(f"{op} L{n}" for op, (n, _) in rows.items()))
    check("IssuerControl alone adds the issuer signature fee", "sig_fee(issuer)" in rows["IssuerControl"][1]
          and all("sig_fee" not in rows[o][1] for o in ("Redeem", "AnchorCheckpoint", "Control")))
    unit = line_of(spec, "| Operation | Minimum submission fee in native atoms |")
    print(f"Units: spec L{unit} prices the fee in native atoms; the command signs `fee_pft` with the same number, "
          f"and the receipts report minimum_fee and fee_burned in the same unit (review_output.txt).")

    def minimum(bytes_, votes, sig="mlDsa65"):
        sigfee = {"mlDsa65": params["mlDsa65VerifyFee"], "mlDsa87": params["mlDsa87VerifyFee"],
                  "slhDsaRoot": params["slhDsaVerifyFee"],
                  "slhDsaRootWithEveryday": params["slhDsaVerifyFee"] + params["everydayApprovalFee"]}[sig]
        return (params["baseTxFee"] + ceil_div(bytes_, params["payloadByteQuantum"])
                + params["fastPayVoteVerifyFee"] * votes + sigfee + 10)

    ex = line_of(spec, "For a synthetic 65,536-byte filing with five votes the minimum is 219 atoms, or 348 with dual issuer approval")
    check("the calculator reproduces the spec's worked example: 65,536 bytes, 5 votes = 219; with dual issuer approval 348",
          minimum(65536, 5) == 219 and minimum(65536, 5, "slhDsaRootWithEveryday") == 348, f"spec L{ex}")

    # ---- the filings the command signs in the review fork's tests
    out = open(os.path.join(HERE, "review_output.txt"), encoding="utf-8").read()
    signed = re.findall(r"REVIEW797 (\S+) bytes=(\d+) votes=(\d+) signed_fee=(\d+) formula=(\d+) "
                        r"minimum_fee=(\d+) fee_burned=(\d+) accepted=(true|false)$", out, re.M)
    check("review_output.txt has the three filings the PR's tests sign", sorted(s[0] for s in signed) ==
          ["AnchorCheckpoint", "Control(ActivateCommittee)", "Control(StopPrepare)"], f"{len(signed)} lines")
    table = []
    for label, b, v, fee, formula, mn, burned, acc in signed:
        b, v, fee, mn, burned = int(b), int(v), int(fee), int(mn), int(burned)
        calc = minimum(b, v)
        check(f"{label}: signed fee {fee} = schedule minimum {calc} = receipt minimum_fee {mn} = fee_burned {burned}",
              fee == calc == mn == burned and acc == "true",
              f"1 + ceil({b}/512) + 16*{v} + 10 = 1 + {ceil_div(b, 512)} + {16 * v} + 10")
        table.append([label.split("(")[0], label, b, v, "ML-DSA-65 sponsor (no issuer)", calc, fee,
                      "PR test fixture, signed through fastlane_submission_fee_sign on the review fork"])
    for op in ("Redeem", "IssuerControl"):
        for sig_name, sig in ([("ML-DSA-65 sponsor (no issuer)", "mlDsa65")] if op == "Redeem" else
                              [(f"issuer {k}", s) for k, s in SIG.items()]):
            table.append([op, f"{op}, spec example 65,536 bytes", 65536, 5, sig_name, minimum(65536, 5, sig), "",
                          "not signed through the command in any PR test"])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["operation", "case", "payload_bytes", "votes", "signature_fee_basis", "schedule_minimum_atoms",
                "signed_fee_pft", "source"])
    w.writerows(table)
    with open(os.path.join(HERE, "fee_table.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(buf.getvalue())
    print("\n" + buf.getvalue().rstrip())

    # ---- source lines the review cites (PR head f5f0a3e5)
    cmd, signer, floor = text["command"], text["signer"], text["floor"]
    fn = line_of(cmd, "pub fn fastlane_submission_fee_sign(")
    arms = [line_of(cmd, f"{op} {{ ", fn) for op in ("Redeem", "AnchorCheckpoint", "Control")]
    check("the command accepts all four types and checks each one's chain binding",
          "IssuerControl { certificate, .. }" in cmd.split("\n")[arms[2] - 1], f"fastswap_control_signing.rs L{fn}, L{arms[0]}-L{arms[2] + 3}")
    call = line_of(cmd, "sign_fastlane_submission_fee(&genesis, &mut transaction, sequence, &public, &secret)", fn)
    s_fn = line_of(signer, "pub fn sign_fastlane_submission_fee(")
    s_ph = line_of(signer, 'signature_hex: "00".repeat(ML_DSA_65_SIGNATURE_BYTES),', s_fn)
    s_loop = line_of(signer, "let amount = loop {", s_fn)
    s_floor = line_of(signer, "postfiat_execution::fastlane_primary::certificate_floor_v1(&candidate)", s_fn)
    s_eq = line_of(signer, "if fee.fee_pft == floor {", s_fn)
    check("one signing path for all four: the fee is the floor of the filing with its fee fields and a full-size placeholder signature, iterated to a fixed point",
          s_fn < s_ph < s_loop < s_floor < s_eq,
          f"command L{call} calls fee_schedule_v1.rs L{s_fn}; placeholder L{s_ph}; loop L{s_loop}-L{s_eq + 4}")
    f_fn = line_of(floor, "pub fn certificate_floor_v1(")
    f_red = line_of(floor, "FastLanePrimaryOperationV1::Redeem { signed, .. } => signed.exit_effects_qc.votes.len(),", f_fn)
    f_iss = line_of(floor, "if let FastLanePrimaryOperationV1::IssuerControl { approval, .. } = &transaction.operation {", f_fn)
    check("certificate_floor_v1 counts Redeem's exit-effects votes and adds the issuer scheme for IssuerControl",
          f_fn < f_red < f_iss, f"fastlane_primary.rs L{f_fn}, L{f_red}, L{f_iss}")
    tl = text["types"].split("\n")
    feat = next(n for n in range(1, len(tl)) if tl[n - 1].strip() == '#[cfg_attr(not(feature = "new-devnet-accounts"), serde(skip))]'
                and tl[n].strip() == "IssuerControl {")
    check("IssuerControl serializes only in builds with the new-devnet-accounts feature", feat > 0,
          f"fastswap_types.rs L{feat}-L{feat + 1}")
    refusals = [("sequence", "sponsor sequence exhausted", "sequence exhausted"),
                ("payer address", "sponsor key does not match an eligible fee account", "sponsor key does not match"),
                ("payer address", "invalid sponsor key", "key mismatch"),
                ("balance with reserve", "insufficient sponsor balance for fee and account reserve", "insufficient sponsor balance"),
                ("balance with reserve", "sponsor account is unfunded", "unfunded")]
    t_fn = line_of(cmd, "fn fastlane_submission_fee_sign_refuses_invalid_sponsors_and_foreign_filings()")
    for cat, code_msg, test_msg in refusals:
        c = line_of(cmd, code_msg, fn)
        t = line_of(cmd, f'check("{test_msg}");', t_fn)
        check(f"refusal ({cat}): \"{code_msg}\" is coded and tested", c < t, f"code L{c}, test L{t}")
    seq = line_of(cmd, "assert_eq!(fee.sequence, sequence);")
    print(f"The sponsor helper asserts the signed sequence equals the ledger's next sequence: L{seq}.")
    for extra in ("different chain", "operation does not take a FastLane submission fee", "fee schedule v1 is not active for the next block",
                  "filing already has a submission fee"):
        print(f"Also refused: \"{extra}\" at L{line_of(cmd, extra, fn)}")
    e_fn = line_of(text["exec_test"], "fn check_certificate_fee(")
    e_q = line_of(text["exec_test"], "1 + 16 * 5 + 10 + issuer_fee + (serde_json::to_vec(tx).unwrap().len() as u64).div_ceil(512)", e_fn)
    e_low = line_of(text["exec_test"], 'assert_eq!(r.code, "fee_too_low");', e_fn)
    e_bad = line_of(text["exec_test"], '"bad_signature"', e_fn)
    check("execution-level test already checks the formula: exact floor accepted, 0 and floor-1 refused, tampered fee refused",
          e_fn < e_q < e_low < e_bad, f"root_profile_fastlane.rs L{e_fn}, quote L{e_q}, fee_too_low L{e_low}, bad_signature L{e_bad}")
    body = line_of(text["command"], "pub fn fastlane_submission_fee_sign(")
    print(f"\nPR body: \"All four filing types passed execution with the fee.\" The PR's own tests sign AnchorCheckpoint "
          f"and Control through the command (fastswap_control_signing.rs L{line_of(cmd, 'fn rpc_finality_reports_five_vote_anchor_then_activate_committee_as_success')}, "
          f"L{line_of(cmd, 'fn rpc_finality_reports_stop_prepare_as_success')}); Redeem and IssuerControl are not signed through it in any test "
          f"(command at L{body}).")
    for n in ("fee_table.csv",):
        print(f"sha256 {hashlib.sha256(open(os.path.join(HERE, n), 'rb').read()).hexdigest()}  {n}")
    if args.live:
        replaykit.write_reads(path, replaykit.used_reads(arch, src.used))
    passed = sum(checks)
    print(f"\n{passed} PASS / {len(checks) - passed} FAIL")
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
