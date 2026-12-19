# PR #832: why the first BMNRC reading was refused, and when one can pass

A review of the BMNRC reading in [postfiatorg/postfiatl1v2 PR #832](https://github.com/postfiatorg/postfiatl1v2/pull/832) (draft, `ops/b24-live`). It works from public text only.

**Who uses it:** maintainers finishing the draft, and the operator deciding when to run the first BMNRC reading.

**Pins**
- PR head `fd4a1ead5b7d8bb339680f8cc50b39b83f15da75`, on base `73e34bebbc17c9bea4621129bb97e158ed1d95f4` (main). The compare API reports ahead 4, behind 0, 12 files.
- PR body as served by `GET /repos/postfiatorg/postfiatl1v2/pulls/832`, field `body`: sha256 `f2e5c7e36dce74d8a81116ace8b47b13c9b0fc9b25e6976909d082dc5de200fb`, 7,783 characters. A draft's description can change. `excerpts.txt` keeps the cited lines as pinned.
- Felix's spot-equities page, https://usefelix.gitbook.io/docs/trading-products/spot-equities.md, fetched 2026-12-19T21:46:44Z: 7,901 bytes, sha256 `41dae063b8a3cd83d29a099c53904dadaec4c0d9d091135df8cdfb21e7342711`. Only its line numbers are cited here; its text is not archived.

## Findings

### Shown by the PR's own run
- The reading was refused because the price was 60,898,342 ms old against a 120-second limit.
  - The PR body prints `Felix age_ms 60898342 limit_s 120` (L82), then `ValueError: stale or future token price` (L83).
  - L15 says a fresh GET and a cache revalidation both returned the BMNRon timestamp 00:59:59.243 UTC, under the L13 heading "Live result on 19 December 2026 UTC".
- The limit is applied in `ops/b24-live/bmnrc_reading.py` `price_check` (L75-L86).
  - L77 reads `/v1/market/prices/BMNRon`, L83 prints `max_price_age_seconds`, and L86 passes it to `te.price_row`.
  - `te` is `stakehub.tokenized_equity` (L12), a package that is not in the repository.
  - The 120-second value comes from a policy template under `nav.BASE` (L15; `nav_issuer.py` L15 sets `nav.BASE` under the operator's home directory). The key max_price_age_seconds appears nowhere else in the repository at this head (a repository-wide grep finds only L83 and L86), so the 120-second value is not set under that name in any repository file.
- The daily timer does not run the BMNRC price check.
  - `b24-tee-nav-daily.timer` fires at `17:55:00 UTC` every day (L5) and starts `b24-tee-nav-daily.service` (L9).
  - The service runs `daily.py --execute` (L11). With the r14 marker present, `daily.py` execs `r14_daily.py` (L19-L20, L26-L27), and `r14_daily.py` names neither BMNRC nor Felix.
  - The BMNRC check was the manual command `python ops/b24-live/bmnrc_reading.py price` (body L25). The runbook gives it as a separate step: "then `price` to check Felix freshness" (L68).

### Derived by arithmetic
- **Price time:** 2026-12-19T00:59:59.243Z is 19:59:59.243 US Eastern on Friday 18 December. The offset is UTC-05:00, because US daylight time in 2026 ran from 8 March to 1 November.
- **Check time:** 00:59:59.243Z plus 60,898.342 s is 2026-12-19T17:54:57.585Z, which is 12:54:57.585 ET on Saturday. That date agrees with the L13 heading.
- **Against the venue's hours:**
  - Felix's page gives spot-equity trading as 24/5, from Sunday 8:05:00pm ET to Friday 7:59:00pm ET (L24). It lists Friday 7:59:01pm ET to Sunday 8:04:59pm ET as outside trading hours (L40).
  - The price time is 59.243 s after the documented Friday end. The check time falls inside the documented closed window.
- **When a check can pass:**
  - A check at time T passes the 120-second limit only with a price stamped at or after T minus 120 s.
  - No documented session runs between the price time and the next documented open: Sunday 20 December 8:05:00pm ET, which is **2026-12-21T01:05:00Z**. By then the 00:59:59.243Z price would be 173,100.757 s old.
  - So a check can first pass at or after 2026-12-21T01:05:00Z, and only if the feed publishes a new price then. Maintainers can check this prediction on Monday.
- **The documented daily pauses:** the page lists four (L28, L30, L32, L34). Two last 6 minutes (03:55-04:01 and 19:59-20:05 ET), longer than 120 s. Two last 2 minutes (09:29-09:31 and 15:59-16:01 ET), equal to it. Whether the feed stops publishing during a pause was not observed.

### The calendar source the spec names
- The spec's BMNRC timing table (`docs/navcoins/navcoin-create-and-swap-spec.md` §3.2, heading L298) gives one calendar source in its Calendar row (L305): Felix `GET /v1/market/status/{sym}`. The row says this source covers sessions, DST, NYSE holidays and weekend availability, and that the route pauses when the stock stays non-open for more than 15 minutes.
- The spec's BMNRC mandate record (§8.2) has `"stock_weekend_trading": false` and `"calendar": "felix /v1/market/status"` (L596). It gives the stock price as Felix `primaryMarket.price` (L587).
- `price_check` reads only the prices route (L77). No line the PR adds references market status (0 of 2,138 added lines).
- The spec's row describes the route's pause. Whether the reading path is meant to use the same source is for the maintainers to say.

### Refusal coverage

| Stated refusal | Code at fd4a1ead | Test at fd4a1ead |
|---|---|---|
| Stale price (runbook L71; body L3) | `bmnrc_reading.py` L75-L86; the check runs in `te.price_row`, outside the repository | coverage absent: no test file names `bmnrc_reading`, `price_check`, `max_price_age_seconds`, `price_row` or `BMNRon` |
| Unresolved intent (body L10) | `nav_issuer.py` L207 `"outstanding intent, reconcile before retry"` | `test_nav_issuer.py` L58-L62 |
| Conflicting profile or halt | `nav_issuer.py` L107-L109 `"halted or ambiguous NAV"` | `test_nav_issuer.py` L69-L73 |
| Old packet (runbook L71; body L15) | `nav_issuer.py` L300-L302 `"unexpected epoch"` | `test_nav_issuer.py` L121-L128 |

The PR's other tests cover:
- in `test_nav_issuer.py`: wrong genesis or one mixed validator, no unrelated operations, header height and receipt index, and never rebinding an existing NAV asset;
- in `test_r14_limits.py`: five tests, of rounded-up costs, open rentals and the GPU limit, read-only retries, the timer's bootstrap and spend limit, and the circuit manifest path.

### Not obtained
- The price feed's own timestamps. Its endpoint (`te.FELIX`) is not publicly documented, and no feed was read.
- The source of `stakehub.tokenized_equity`, so `te.price_row` was not read.
- Any observation that the feed stops at the Friday cutoff or resumes at the Sunday open.

The link between the stale price and the venue's hours is therefore consistent with the public record, not observed.

## Tests

- **Offline run:** the PR's two new test files, `test_nav_issuer.py` (7 tests) and `test_r14_limits.py` (5), pass with no network and no secrets.
- **CI:** they run in public CI on fork branch `ci/review-832-bmnrc-reading`. That branch is the PR head plus one workflow commit, and the tests run in a separate checkout of `fd4a1ead` itself.
- **`test_daily.py`:** this file was in the repository before the PR, and the PR's body runs it under `.venv-ops`. It does not import with the system Python alone: `ModuleNotFoundError: No module named 'web3'`.

## Reproduce

```
python3 bmnrc_price_age_check.py            # fetches the pinned sources; exit 0 = ALL CHECKS PASS
python3 bmnrc_price_age_check.py --offline  # arithmetic and line checks from excerpts.txt only
```

`run_output.txt` is the online run, made twice under Linux with byte-identical output. Online mode makes three unauthenticated GitHub API calls. It fetches ten raw files at the pinned head, and it checks each file's sha256 and that `excerpts.txt` is byte-identical to the lines rebuilt from them.

## Limitations

- Everything in "Not obtained" above.
- The venue's hours come from its own documentation as fetched on 19 December. The page lists holidays, maintenance, dividend and earnings pauses as further non-trading times, and none of these is modelled.
- A later edit to the PR's description changes its sha256. The script then reports a FAIL for that check, and `excerpts.txt` keeps the lines as pinned.
- `test_daily.py` needs `web3`, and no package was installed to run it.
