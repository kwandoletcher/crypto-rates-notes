# Raw proof: BMNRC pro-forma replay, Sep 4 to Dec 11, 2026 closes

**Order of commits.** The rules commit `f44f53ba51b43eccca97ccae98b094669c1b0ea5` (2026-12-12T02:08:51Z) holds only `RULES.md` and `replay_rules.json`. The script, inputs and outputs come in the later commit. The window's prices had been pulled before the rules commit for a data check (basis noise, run-ups), and the 2026-12-11 note in this repository had already published xyz:BMNR's 30- and 90-day funding averages. No replay NAV, carry or leverage result was computed before the rules commit. The inputs used here were fetched at 02:13Z, after it. Replay: `git log --format='%H %cI %s' -- 2026-12-11-bmnrc-replay`, or the GitHub API call below. Check 1 of `run_output.txt` matches both rules files' sha256 to that commit.

**H1. Post Fiat's 2x setting, post-launch run (Oct 1 to Dec 11, 71 days).** It nets 8.52% a year against a mean bill of 4.21%. Source: `replay_summary.csv` L6:
`post_launch,2,2026-10-01,2026-12-11,51,71,1.0168311888,1.0165781556,0.0852257295,0.0875572142,0.0043821556,0.0831750586,0.0020506709,0,0.0421078431,...`
- Decode: (1.0165781556 − 1) x 365 / 71 = 8.52%. Funding 8.76% − fees 0.44% = 8.32%, plus basis +0.21% = 8.52%. There were no liquidation losses.

**H2. Decision (rule fixed in the rules commit): 3x.** L7 shows funding minus fees 9.36% and net 9.59%, both above the 4.21% bill, with no liquidation. That compares with 8.32% for 2x and 7.49% for 1.5x.

**H3. Opening and one funding hour (2x, Oct 1 close at 20:00 UTC).**
- Nasdaq row (`inputs_nasdaq.json`): `{"date":"10/01/2026","close":"$26.73",...}`
- Candle ending 20:00 (`inputs_hl_candles.json`): `{"t":1790881200000,"T":1790884799999,"s":"xyz:BMNR","i":"1h","o":"26.806","c":"26.713","h":"26.935","l":"26.619","v":"647.43","n":95}`
- Shares Q = 1 / (26.73 + 26.713/2 + 0.0009 x 26.713) = 0.0249311018. The margin is Q x 26.713/2 = 0.3329922617 and the NAV is 0.9994006139 after the fee. This matches `replay_closes_post_launch.csv` L53.
- Funding row at 21:00 (`inputs_hl_funding.json`): `{"coin":"xyz:BMNR","fundingRate":"0.0000397422","premium":"0.0009358751","time":1790888400002}`, floored to 21:00.
- Candle ending 21:00: `{"t":1790884800000,...,"o":"26.706","c":"26.718",...}`. The short receives 0.0249311018 x 26.718 x 0.0000397422 = 0.0000264726.

**H4. Worst hourly rise: 7.32%.** Candle `{"t":1795626000000,"T":1795629599999,"s":"xyz:BMNR","i":"1h","o":"12.246","c":"13.101","h":"13.142","l":"12.196","v":"26302.67","n":511}` (Nov 25, 17:00 UTC): 13.142 / 12.246 − 1 = 7.32%. No hour after the opening came within 20.31% of the 3x liquidation price (L7 `min_headroom` 0.2031276365, Oct 2 13:00 UTC). No case was liquidated, on either test.

**H5. The gate in September (pre-launch).** `replay_closes_full.csv` L82: `full,2,2026-09-22,2026-09-22 20:00,pre-launch,28.76,28.752,...,0.2466349752,yes,reset,...`. The 2x distance fell to 24.66% at the Sep 22 close, below 25%, so the unit reset. At 3x it reset on Sep 14, 21 and 22, and its lowest headroom was 15.89%.

**H6. Why the gate never bound after launch.** BMNR fell from $26.73 (Oct 1) to $11.31 (Dec 11). L103: margin 0.734860427 out of NAV 1.0168311888 and `notional_to_nav` 0.2764943076, against 0.666 at the opening. The rules reset only below 25%, so the short's gains sat as idle margin.

**H7. Bill and basis at the end.**
- Treasury CSV row `12/11/2026,4.11,4.18,4.11,4.19,4.19,4.28,4.26,4.36,...`: 13-week coupon equivalent 4.36%.
- Dec 11 candle close 11.277 against the Nasdaq close of $11.31 gives −29.2 bp. That is a trade-price basis; the 15 bp gate needs the mark, which has no public history.

**Keyless replays (each returns the same raw value):**
```
curl -s 'https://api.github.com/repos/kwandoletcher/crypto-rates-notes/commits?path=2026-12-11-bmnrc-replay' | grep -E '^    "sha"|"date"'
curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"candleSnapshot","req":{"coin":"xyz:BMNR","interval":"1h","startTime":1795626000000,"endTime":1795626000000}}'
curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"fundingHistory","coin":"xyz:BMNR","startTime":1790888400000,"endTime":1790888401000}'
curl -s -A 'Mozilla/5.0 (rates research script)' 'https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks&fromdate=2026-09-01&todate=2026-12-12&limit=200' | grep -o '{"date":"10/01/2026"[^}]*}'
curl -s 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates' | grep '^12/11/2026'
```
To rebuild everything: `python build_bmnrc_replay.py fetch` then `python build_bmnrc_replay.py build`. The build prints 13 PASS checks.
