# PR #826 review: raw proof (comment, fork CI run 50574236885, per-test results)
"L" means a line of the file named in that section's heading (job logs: ci_log_excerpt.txt at A, ci_log_tests.txt at B).

## The review comment: https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7904940375
"id": 7904940375, "user.login": "kwandoletcher", "created_at": "2026-12-21T07:27:58Z". sha256 of "body": b841b3df0a4c269ff578cdb2d7d9fa1a9c050d3e8d1b9d2eb6dd56901631fcd2 (5370 chars).

## Fees printed by the review tests (head job log, step 8; timestamps dropped; memo_payment L1443-L1446 print the same four min and bytes values as payment)
```
L1448 REVIEW826 fixture=payment quote=escrow scheme=MlDsa65 v1=true min=32 base=22 state=10 bytes=11170
L1449 REVIEW826 fixture=payment quote=nft scheme=MlDsa65 v1=true min=76 base=66 state=10 bytes=11209
L1450 REVIEW826 fixture=payment quote=offer scheme=MlDsa65 v1=true min=32 base=22 state=10 match=0 bytes=11227
L1451 REVIEW826 fixture=payment quote=asset scheme=MlDsa65 v1=true min=42 base=22 state=20 bytes=11203
L1453 REVIEW826 fixture=root_control quote=escrow scheme=MlDsa87 v1=true min=50 base=40 state=10 bytes=15177
L1454 REVIEW826 fixture=root_control quote=nft scheme=MlDsa87 v1=true min=94 base=84 state=10 bytes=15197
L1455 REVIEW826 fixture=root_control quote=offer scheme=MlDsa87 v1=true min=50 base=40 state=10 match=0 bytes=15191
L1456 REVIEW826 fixture=root_control quote=asset scheme=MlDsa87 v1=true min=60 base=40 state=20 bytes=15167
```
Decode, min = ceil(bytes/512) + signature fee (ML-DSA-65 0, ML-DSA-87 10) + reserve (10; asset 20), NFT adds 40 + 4: 32 = 22 + 0 + 10; 76 = 22 + 0 + 40 + 4 + 10; 42 = 22 + 0 + 20; 50 = 30 + 10 + 10; 94 = 30 + 10 + 40 + 4 + 10; 60 = 30 + 10 + 20. PR body line 47: "escrow 50, nft 94, offer 50, asset 60". `match=` is the offer quote's match_fee.

## Jobs JSON https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50574236885/jobs (step, name, conclusion; verbatim)
```
job head 156052886636 "head_sha": "6b204a53fadad6fc8448cec187d1a1e9d9f6a9a2", "conclusion": "success"
3  Check out postfiatorg/postfiatl1v2 at 976fd84125543f303c5a42fc746fb287dc47bae7 into pr/  success
4  pr/ HEAD is 976fd84125543f303c5a42fc746fb287dc47bae7 and holds no review826 test (fails otherwise)  success
5  Branch = PR head 976fd841 + c1 test-only (additions only, the PR's two test files) + c2 workflow + c3 workflow fix (fails otherwise)  success
7  PR #826's thirteen tests pass at 976fd841 in pr/: 13 passed, 0 failed (fails otherwise)  success
8  Review tests on the branch, built in their own target directory: 3 passed, 0 failed, 1366 filtered out; NFT, offer and asset quotes equal their after-cleanup quotes with a committed memo payment and a committed root control listed (fails otherwise)  success
job base 156052886960 "head_sha": "6b204a53fadad6fc8448cec187d1a1e9d9f6a9a2", "conclusion": "success"
2  Check out postfiatorg/postfiatl1v2 at 276b64cbdb77b1e8acfc6445669561dc461f0d20 into base/  success
3  base/ is 276b64cb plus only the PR's two test files and its lib_tests.rs lines, taken from 976fd841 (fails otherwise)  success
5  PR #826's thirteen tests fail at base 276b64cb with only the tests added: 0 passed, 13 failed (fails otherwise)  success
```

## Workflow .github/workflows/review-826-fee-quotes.yml at 6b204a53 (head job)
```
L28           ref: 976fd84125543f303c5a42fc746fb287dc47bae7
L29           path: pr
L34           h=$(git -C pr rev-parse HEAD); echo "REVIEW826 pr_head=$h"
L35           test "$h" = "$PR_HEAD"
L50         working-directory: pr
```

## Head job log (job 156052886636), timestamps dropped
```
L150   repository: postfiatorg/postfiatl1v2
L151   ref: 976fd84125543f303c5a42fc746fb287dc47bae7
L152   path: pr
L280 REVIEW826 pr_head=976fd84125543f303c5a42fc746fb287dc47bae7
L1043 test result: ok. 13 passed; 0 failed; 0 ignored; 0 measured; 1353 filtered out; finished in 151.88s
```
## Base job log (job 156052886960)
```
L197 test result: FAILED. 0 passed; 13 failed; 0 ignored; 0 measured; 1353 filtered out; finished in 89.98s
```

## The 13 tests
Head log L1045-L1057: the 13 PR tests, each `test tests::<file>::<name> ... ok`. Base log L184-L196: the same 13, each `... FAILED`. Every line is in ci_log_tests.txt at B, inlined below.

Derived: escrow, offer and asset creates price as transparentTransfer through the spec's fallback (fee-schedule-v1.md line 314), since no family row names them; all 12 CI fees agree with that reading.
Not obtained keyless: the job logs (download needs a GitHub sign-in); quoted with each full log's sha256.
Fresh public clone of A (clean_rerun.txt; B adds only proof files): 45 PASS, 0 FAIL, no diff.

## Replays (keyless)
```
curl -s https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50574236885/jobs | grep -E '"(name|conclusion|head_sha)"'
curl -s https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7904940375 | python3 -c "import json,sys,hashlib; print(hashlib.sha256(json.load(sys.stdin)['body'].encode()).hexdigest())"
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/a171af6e7a7d6b273eb9aa83c66eb701ab748278/2026-12-20-pr826-fee-quote-review/ci_log_excerpt.txt | grep "scheme="
curl -s https://raw.githubusercontent.com/kwandoletcher/postfiatl1v2/6b204a53fadad6fc8448cec187d1a1e9d9f6a9a2/.github/workflows/review-826-fee-quotes.yml | sed -n '28,29p;34,35p;50p'
```
