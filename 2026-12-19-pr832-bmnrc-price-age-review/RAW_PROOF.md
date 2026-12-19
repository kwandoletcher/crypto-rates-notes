# PR #832 review: raw proof for the comment, the run's printed numbers, the limit's code and the fork CI run

## The review comment: https://api.github.com/repos/postfiatorg/postfiatl1v2/issues/comments/7875529147
"id": 7875529147, "user.login": "kwandoletcher", "created_at": "2026-12-19T22:05:17Z". sha256 of "body": fba9b0a17c0ba003f24772fd5dbe7f005e8cc5d1432062e5abcaa769e1f67997 (4301 chars). In that JSON "body" starts at character 1,570 and the comment's last sentence ends at 5,927.

## The run's printed numbers: field "body" of https://api.github.com/repos/postfiatorg/postfiatl1v2/pulls/832 (sha256 f2e5c7e3…, 7,783 chars), verbatim
```
L13 ## Live result on 19 December 2026 UTC
L15 …A fresh GET and a cache revalidation returned the same BMNRon timestamp of 00:59:59.243 UTC. The policy requires 120 seconds or less.
L25 python ops/b24-live/bmnrc_reading.py price
L82 Felix age_ms 60898342 limit_s 120
L83 ValueError: stale or future token price
```
2026-12-19T00:59:59.243Z + 60,898.342 s = 2026-12-19T17:54:57.585Z. US Eastern on these dates is UTC-05:00 (daylight time 2026 ran 8 March to 1 November): the price is 19:59:59.243 ET Friday 18 December, the check 12:54:57.585 ET Saturday. The venue's next documented open, Sunday 20 December 8:05:00pm ET, is 2026-12-21T01:05:00Z.
Not obtained: the price feed's own timestamps (its endpoint is not publicly documented; no feed was read), the source of stakehub.tokenized_equity, and any observation that the feed stops at the Friday cutoff or resumes at the Sunday open. The link between the stale price and the venue's hours is consistent with the public record, not observed.

## The limit's code: `ops/b24-live/bmnrc_reading.py` at fd4a1ead (sha256 be1c41e3…, 9,392 bytes), verbatim
```
L12 from stakehub import tokenized_equity as te
L77     data = Client(te.FELIX).request(te.FELIX + "/v1/market/prices/BMNRon")
L83         policy["max_price_age_seconds"],
L86     te.price_row(token, data, now, policy["max_price_age_seconds"])
```

## Fork run 50544913072 (job 155960838798): step names and conclusions verbatim from the jobs JSON (steps 3-12)
https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50544913072/jobs
```
"head_sha": "01e81f4d9164617cc53bb4acc47e646bda654f47", "conclusion": "success", "completed_at": "2026-12-19T21:58:59Z"
3  pr/ HEAD is fd4a1ead5b7d8bb339680f8cc50b39b83f15da75 and holds no review workflow (fails otherwise)  success
4  The test namespace has no network, a TCP connect to 140.82.112.3:443 fails (fails if it connects)  success
5  test_nav_issuer and test_r14_limits pass with no network, Ran 12 tests and OK (fails otherwise)  success
6  test_daily does not import with the system Python alone, No module named 'web3' (fails otherwise)  success
7  PR body L15 time 00:59:59.243 UTC on the L13 date 19 December 2026 plus the L82 age 60898342 ms is 2026-12-19T17:54:57.585Z (fails otherwise)  success
8  No line PR #832 adds (73e34beb to fd4a1ead) references market status (fails if one does)  success
9  bmnrc_reading.py reads one Felix route, /v1/market/prices/BMNRon at L77, and max_price_age_seconds only at L83 and L86 (fails otherwise)  success
10  The refusal text "stale or future token price" is in no file of fd4a1ead (fails if git grep finds it)  success
11  No test file of fd4a1ead names bmnrc_reading, price_check, max_price_age_seconds, price_row or BMNRon (fails if git grep finds one)  success
12  Refusal code and tests sit at the cited lines, nav_issuer.py L109 L207 L302 and test_nav_issuer.py L58 L69 L121 (fails otherwise)  success
```
Compare fd4a1ead...01e81f4d: "status": "ahead", "ahead_by": 1, "behind_by": 0, one file: .github/workflows/review-832-bmnrc-reading.yml +125 -0.

## The run's printed lines (ci_log_excerpt.txt, from the job log; timestamps dropped)
```
REVIEW832 pr_head=fd4a1ead5b7d8bb339680f8cc50b39b83f15da75 Python 3.12.3
REVIEW832 network=none
REVIEW832 unit Ran 12 tests in 0.065s OK
REVIEW832 test_daily exit=1 ModuleNotFoundError: No module named 'web3'
REVIEW832 price 2026-12-19T00:59:59.243+00:00 Fri 2026-12-18 19:59:59.243 -0500
REVIEW832 check 2026-12-19T17:54:57.585+00:00 Sat 2026-12-19 12:54:57.585 age_s 60898.342 limit_s 120
REVIEW832 added_lines=2138 market_status_refs=0
REVIEW832 routes=L77 max_price_age_seconds=L83,L86
REVIEW832 refusal_text_in_repo=0
REVIEW832 price_age_test_refs=0 test_files=261
REVIEW832 refusal_lines=ok
```

## Replays (keyless)
```
curl -s https://api.github.com/repos/postfiatorg/postfiatl1v2/pulls/832 | python3 -c "import json,sys,hashlib; b=json.loads(sys.stdin.buffer.read().decode('utf-8'))['body']; print(hashlib.sha256(b.encode()).hexdigest()); L=b.split('\n'); print(L[12]); print(L[81])"
curl -s https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/fd4a1ead5b7d8bb339680f8cc50b39b83f15da75/ops/b24-live/bmnrc_reading.py | awk 'NR==12||NR==77||NR==83||NR==86 {printf "L%d %s\n", NR, $0}'
python3 -c "from datetime import *; print(datetime(2026,12,19,0,59,59,243000,tzinfo=timezone.utc)+timedelta(milliseconds=60898342))"
```
