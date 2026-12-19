# PR #797 review: raw proof for the comment, the fork CI run and the three fees

## The review comment (the deliverable): https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7874095929
Fields verbatim from that JSON: "id": 7874095929, "user.login": "kwandoletcher", "created_at": "2026-12-19T20:22:24Z", "html_url": "https://github.com/postfiatorg/postfiatl1v2/pull/797#issuecomment-7874095929". sha256 of "body": b9346fd1bcbf8254cd362bc5682e3c1b351981a210762eeac17cec736bc90343 (4368 chars). Its fee table rows, verbatim:
```
| `AnchorCheckpoint`, 5 votes, 71,608 B | 1 + 140 + 80 + 10 = **231** | 231 = `minimum_fee` = `fee_burned` | PR fixture, L994 |
| `Control` StopPrepare, 5 votes, 73,593 B | 1 + 144 + 80 + 10 = **235** | 235, same | PR fixture, L1036 |
| `Control` ActivateCommittee, 5 + 5 nested votes, 177,206 B | 1 + 347 + 160 + 10 = **518** | 518, same | PR fixture, L994 |
| `Redeem` | 1 + B + 16 × V + 10 | not signed through the command in any test | — |
| `IssuerControl` | the same + issuer signature fee 10 / 128 / 129 | not signed through the command in any test | — |
```

## Review fork run 50534526322: step names and conclusions verbatim from the jobs JSON, layout condensed (steps 3-9)
https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50534526322/jobs
```
"head_sha": "4c110d19a10b5fbc1877c99bde6b20a471060106", "conclusion": "success", "completed_at": "2026-12-19T20:18:25Z"
3  "Branch = PR head f5f0a3e5 + one test-only commit (additions only, one file) + this workflow"  success
4  "Toolchain (rust-toolchain.toml pins 1.95.0)"  success
5  "PR #797's four tests pass on the PR head's own source (4 passed)"  success
6  "Review tests (2 passed; each prints a REVIEW797 line per filing)"  success
7  "AnchorCheckpoint (5 votes): signed fee == 1 + ceil(bytes/512) + 16*5 + 10 == receipt minimum_fee == fee_burned"  success
8  "Control(StopPrepare) (5 votes): signed fee == 1 + ceil(bytes/512) + 16*5 + 10 == receipt minimum_fee == fee_burned"  success
9  "Control(ActivateCommittee) (5 + 5 nested votes): signed fee == 1 + ceil(bytes/512) + 16*10 + 10 == receipt minimum_fee == fee_burned"  success
```

## What the fork adds to the PR head: compare f5f0a3e5...4c110d19
"status": "ahead", "ahead_by": 2, "behind_by": 0; files (filename, additions, deletions):
```
.github/workflows/review-797-check.sh  +16 -0
.github/workflows/review-797-sponsor-fee.yml  +59 -0
crates/node/src/fastswap_control_signing.rs  +99 -0
```

## The fees as the run's check steps 7-9 printed and recomputed them (ci_log_excerpt.txt at c45d8d1, from the job log)
```
REVIEW797 AnchorCheckpoint bytes=71608 votes=5 signed_fee=231 formula=231 minimum_fee=231 fee_burned=231 accepted=true
independent: 1 + ceil(71608/512) + 16*5 + 10 = 1 + 140 + 80 + 10 = 231
REVIEW797 Control(StopPrepare) bytes=73593 votes=5 signed_fee=235 formula=235 minimum_fee=235 fee_burned=235 accepted=true
independent: 1 + ceil(73593/512) + 16*5 + 10 = 1 + 144 + 80 + 10 = 235
REVIEW797 Control(ActivateCommittee) bytes=177206 votes=10 signed_fee=518 formula=518 minimum_fee=518 fee_burned=518 accepted=true
independent: 1 + ceil(177206/512) + 16*10 + 10 = 1 + 347 + 160 + 10 = 518
```
## The independent calculator on those lines (run_output.txt at the same commit)
```
PASS  the calculator reproduces the spec's worked example: 65,536 bytes, 5 votes = 219; with dual issuer approval 348: spec L306
PASS  AnchorCheckpoint: signed fee 231 = schedule minimum 231 = receipt minimum_fee 231 = fee_burned 231: 1 + ceil(71608/512) + 16*5 + 10 = 1 + 140 + 80 + 10
PASS  Control(ActivateCommittee): signed fee 518 = schedule minimum 518 = receipt minimum_fee 518 = fee_burned 518: 1 + ceil(177206/512) + 16*10 + 10 = 1 + 347 + 160 + 10
PASS  Control(StopPrepare): signed fee 235 = schedule minimum 235 = receipt minimum_fee 235 = fee_burned 235: 1 + ceil(73593/512) + 16*5 + 10 = 1 + 144 + 80 + 10
```

## Replays (keyless)
```
curl -s https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7874095929 | python3 -c "import json,sys,hashlib; print(hashlib.sha256(json.loads(sys.stdin.buffer.read().decode('utf-8'))['body'].encode('utf-8')).hexdigest())"
curl -s https://api.github.com/repos/kwandoletcher/postfiatl1v2/compare/f5f0a3e5b1b5ade7da5cd16cb48529bc0c39e508...4c110d19a10b5fbc1877c99bde6b20a471060106 | python3 -c "import json,sys; k=json.load(sys.stdin); print(k['ahead_by'], k['behind_by'], [(f['filename'], f['additions'], f['deletions']) for f in k['files']])"
```
