# Raw proof: A666's hedge book at epoch-8 sizes earned 1,170.0 bp of NAV a year over the 30 days to Aug 2, 2026 (788.2 bp over the bill); its funding matches the account's own Hyperliquid ledger to 0.09%

"L" means a line of `reads_hedge_carry.json`; "H" means a line of `reads_hourly_and_csv.json`.

**1. Thirty-day total: $273.08 / NAV $28,396.94 = 96.16 bp in 30.00 days = 1,170.0 bp a year.**
- Funding $240.52: XMR 116.06, NEAR 80.86, HYPE 34.42, SOL 4.93, ETH 4.24.
- NEAR staking $32.72.
- Aave WETH supply $0.43, less USDC borrow $0.59.
- Bill $89.10. Excess over the bill: 788.2 bp a year. Excluding HYPE: 1,022.5 bp a year.

NAV is 2839694289118 USD e8, the `verified_net_assets` of epoch 8 in Post Fiat's `expected-results.json` (postfiatl1v2 db159c4, archived in H).

**2. Funding: one verbatim hour, then the account's ledger.**
- XMR at 00:00 UTC Jul 4. H28 `{"coin": "XMR", "fundingRate": "0.0000389579", …, "time": 1783123200014}` and the H30 candle `"o": "324.92"`. The short receives 23.773 × 324.92 × 0.0000389579 = $0.3009.
- 720 such hours per perp make the 30 days.
- The ledger is H31, `userFunding` for owner 0x1455bd7f…d8c0, 262 entries:
  - 7 build-up entries on Jun 11-12 (e.g. HYPE `szi -10.0` then `-67.7583333333`, XMR `-22.113`);
  - then 51 per perp from Jun 13 00:00 UTC, every one at the epoch-8 size (−0.3, −14.5, −4852.5, −71.28, −23.773).

Over the 30 days' 29 full days, Jul 4 to Aug 1:

| | ETH | SOL | NEAR | HYPE | XMR | Total |
|---|---:|---:|---:|---:|---:|---:|
| Ledger | 4.16 | 4.84 | 78.33 | 33.49 | 114.04 | **234.86** |
| Replay | 4.16 | 4.84 | 78.34 | 33.49 | 114.25 | **235.07** (+0.09%) |

Over the 50 full days Jun 13 to Aug 1: 461.53 against 461.97 (+0.10%). Replay, which prints `{'ETH': 4.16, 'HYPE': 33.49, 'NEAR': 78.33, 'SOL': 4.84, 'XMR': 114.04} 234.86`:
```
curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"userFunding","user":"0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0","startTime":1783123200000,"endTime":1785628799999}' | python3 -c "import json,sys;from collections import defaultdict;t=defaultdict(float);[t.__setitem__(e['delta']['coin'],t[e['delta']['coin']]+float(e['delta']['usdc'])) for e in json.load(sys.stdin)];print({k:round(v,2) for k,v in sorted(t.items())},round(sum(t.values()),2))"
```

**3. NEAR stake: archival `get_account`, `staked_balance` verbatim.**

| Line | Block | staked_balance |
|---|---|---|
| L9 / L10 | 202324665 / 202324666 (book opens Jun 12 01:31:45) | "0" / "2999999999999999999999998" |
| L12 / L13 | 202327468 / 202327469 (main deposit, 02:00:48) | "2999999999999999999999998" / "4852455299999999736252727292" |
| L105 | 205422155 (30-day start) | "4866506051995755352311076250" |
| L8 | 209654573 (epoch 8) | "4885632639079020712717133038" |

- Growth: 0.3930%, which is 4.781% a year, against 4.820% since the main deposit.
- Reward = 0.3930% × 4,885.6326 × $1.70400910 = **$32.72**. The price is L7 word 1, 0xa281c8e.

**4. Aave.**
- L6 `getUserAccountData` at 0x1d3b90ed: words 0 and 1 are `…0d25a6458c` = 56,466,228,620 (collateral) and `…04adc0d853` = 20,094,965,843 (debt), in USD e8.
- 30-day start, `getReserveData`: L101 WETH word 5 = 0x8562d7022e955c665c351, 1.0078% supply APR. L102 USDC word 6 = 0x1ced82d74fc10a2f29bcd3, 3.4972% borrow APR.

**5. Bill.** Treasury 13-week coupon equivalent; the rows 07/02 (3.76%) to 07/31 (3.77%) time-weight to 3.8177%. So 28,396.94 × 3.8177% × 30/365 = **$89.10**. Replay, which prints `3.8177 89.1`:
```
curl -s "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv" | python3 -c "import csv,sys,calendar,time;R=sorted((calendar.timegm(time.strptime(r['Date'],'%m/%d/%Y'))+75600,float(r['13 WEEKS COUPON EQUIVALENT'])) for r in csv.DictReader(sys.stdin));s,e=1783110900,1785702900;u=[[x for x in R if x[0]<=s][-1]]+[x for x in R if s<x[0]<e];t=[s]+[x[0] for x in u[1:]]+[e];a=sum(u[i][1]*(t[i+1]-t[i]) for i in range(len(u)))/(e-s);print(round(a,4),round(28396.94289118*a/100*(e-s)/31536000,2))"
```

**6. Runs.** The offline replay prints "31 PASS, 0 FAIL", and the tests give "Ran 13 tests", "OK". `clean_clone_rerun.txt` records a fresh LF clone of 6f01546 running both with exit code 0, printing "same 13 tests, same results", `report identical`, `run output identical` and "31 PASS, 0 FAIL", and leaving the clone unchanged.
