# PR #833 review: raw proof (coverage totals, fork CI, the deposit read, the version-1 refusal)
"L" means a line of the file named in that section's heading. Files are in the evidence folder at A e4a86a66.

## The review comment: https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7905668264
"id": 7905668264, "user.login": "kwandoletcher", "created_at": "2026-12-21T08:03:16Z". sha256 of "body": 9fbaf0f84600dcdbe4f7cbc0e80a14578087ecfc9c101deb5fa1782a9cf00036 (8007 chars).

## Coverage totals (ci_log_excerpt.txt, run 50755217122; refusal_coverage.txt last two lines)
```
L350 REVIEW833 trace file sol_testnet_relay.py sha256 bdd4acab1bee7212ce9c22926cea226dd6171b0552d35abad77ec3f14cad7370 raise_statements 41
L399 REVIEW833 raise_totals statements 41 covered 10 untested 31
# by stage, covered/total: deposit tx 0/5; activation archive 4/10; route 1/2; proof and credit 4/6; fee quote 0/1; submission readback 1/2; observer and prover 0/5; transport 0/4; decode and service 0/4; not a refusal 0/2
# refusals 39, covered 10, untested 29 (plus 2 raise statements that are not refusals)
```
41 raise statements minus L121 (re-raise in atomic_json) and L1000 (exit status) = 39 refusals: 10 covered, 29 untested.

## Fork CI: jobs JSON https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50755217122/jobs (step, name, conclusion)
```
"head_sha": "987261e9212c9391b55dec865044cd7cd3be5c36", "conclusion": "success"
3  Check out postfiatorg/postfiatl1v2 at 6c595c0814402f7c653e3f3239868d08a9665462 into pr/  success
4  pr/ HEAD is 6c595c0814402f7c653e3f3239868d08a9665462 (fails otherwise)  success
7  The test namespace has no network: inside sudo unshare -n a connect to 140.82.112.3:443 fails, the same connect outside succeeds (fails otherwise)  success
8  PR #833's reported tests pass with no network: test_sol_testnet_relay and test_relay_service_rc2, Ran 11 tests, OK (fails otherwise)  success
9  Trace: each raise statement in sol_testnet_relay.py at 6c595c08 is listed covered (a test executed it) or UNTESTED, with no network (fails if a traced...  success
```
Job log lines (ci_log_excerpt.txt):
```
L246 REVIEW833 pr_head=6c595c0814402f7c653e3f3239868d08a9665462
L290 REVIEW833 inside_netns connect_failed errno=101
L319 Ran 11 tests in 0.081s
L321 OK
L335 REVIEW833 split test_sol_testnet_relay=7 test_relay_service_rc2=4
```

## The deposit: raw/getTransaction_raw.json (3,340 bytes, finalized, from api.mainnet-beta.solana.com)
"slot": 483505376, "blockTime": 1797705659, "err": null, "version": "legacy", signature 5q3dK3r2Lgyxx6icG3LL7nf3TPgJpi4Zn5XfQmcLvXy2kn9ZMqQNjfDZXJSUkYEeA844AhqbdmefkPaxEb1Cuci4
instruction 0: program AebTncyxHCbe5hhJjYHXfNagvKWxyfEdhyCfVAhwaPPp, 8 accounts, data (base58) 51zKsZa5xnRyEXUpdLHm9pzXpkuwCDApxuK8Wm3ac8ZLFp8LewKB8AWzEf8JuXJjHZLmtRHCwiTg8VLDDYEz5N9NTHhqiJA7DUc
data hex 0110270000000000003d22f437259605931666d961da4b525b252ab550f02f95e10d5c4685c1f64f37f583c072fefa4b57c03819962ae9cce53d8d8c7b6ef9a74ce92132d1d9661651: byte 0 = 01, bytes 1-8 = 1027000000000000 = 10000 atoms LE, 73 bytes
USDC token account BBqrfjiB9DqTw1fXxduW1EYMnfQ4C9L7vgy9SU95XvEy: pre 0, post 10000 (+10000); it equals find_program_address([b"custody"], AebTncyx...), bump 254 (relay_review_check.py).

## The version-1 refusal: raw/v1_getTransaction_max0.json, verbatim, and relay L663
```
{"jsonrpc":"2.0","error":{"code":-32015,"message":"Transaction version (1) is not supported by the requesting client. Please try the request again with the following configuration parameter: \"maxSupportedTransactionVersion\": 1"},"id":1}
L663 "maxSupportedTransactionVersion": 0,
L142 raise RuntimeError(f"Solana {method}: {payload['error']}")
```

Slot 483505376 holds 275 transactions: 62 legacy, 70 version 0, 143 version 1 (raw/getBlock_483505376.json.gz, counted by relay_review_check.py; run_output.txt: "PASS 143 of the slot's 275 transactions are version 1"). The getBlock request is in raw/SOURCES.txt. Derived, not run: with L663 at 0, L142 raises on that error, L146 raises after both RPCs, and the job fails retryably at finality_seen.

Fresh public clone of A (clean_rerun.txt; B adds only this file, clean_rerun.txt and README lines): relay_review_check.py 33 PASS, 0 FAIL, no diff to run_output.txt; offline 28 PASS.

## Replays (keyless)
```
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/e4a86a66b7bd9ceef9e9ac83b589e438c5cc3b49/2026-12-21-pr833-relay-refusal-review/raw/getTransaction_request.json | curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d @- | grep -o '"slot":[0-9]*'
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["4L7nTRxqeKL95AphWhLfCBbPqqWAj7rhVdM6K1BTdmoJDH7bFkJWJFMD9C2kg8L21r3Y8WWAB9DKpWqY5D9bCzhX",{"encoding":"json","commitment":"finalized","maxSupportedTransactionVersion":0}]}'
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/e4a86a66b7bd9ceef9e9ac83b589e438c5cc3b49/2026-12-21-pr833-relay-refusal-review/refusal_coverage.txt | tail -2
```
