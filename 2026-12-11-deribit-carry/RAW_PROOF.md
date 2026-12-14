# Raw proof: after Deribit's fees no BTC or ETH future beats the bill at the 2026-12-11 close; best BTC-24SEP27 at -145 bp; a $1M short at 25% posted margin liquidates on a +29.78% rally

"L" means a line of `reads_deribit_carry.json`; "B" means a line of `reads_deribit_carry_bulk.json`. Close = 21:00 UTC = 1797022800000 ms.

**1. Top-ranked row, BTC-24SEP27** (L17, verbatim): `"index_price": 46487.73, "instrument_name": "BTC-24SEP27", "mark_price": 47729.76, "price": 47735.0, "timestamp": 1797022743675, "trade_id": "487249741"` (20:59:03 UTC, 1 min before the close).
- basis = 47735.0 / 46487.73 − 1 = 0.02683009; days to the 2027-09-24 08:00 expiry = 286.458985; × 365 / days = 3.418634%.
- fees = 5 + 3.5 + 2.5 + 5 = 16.0 bp (spot buy, futures short, delivery, spot sell) → 0.203869% a year; net 3.214765%.
- bill (from the Treasury row in section 4) = 4.562604% + (4.746614% − 4.562604%) × (286.458985 − 182) / 182 = 4.668217%.
- **net − bill = −145.3 bp.** Matching the bill needs a basis of +382.4 bp.

**2. Worst row, BTC-25DEC26** (L5): `"index_price": 46496.75, "mark_price": 46464.56, "price": 46457.5, "timestamp": 1797022796166, "trade_id": "487250345"`. basis −0.00084415 over 13.458378 days = −2.289376%; fees 16.0 bp = 4.339305% a year; bill flat at the 4-week 4.180447%. Net − bill = −1,080.9 bp.

**3. All 14 trade records** (generated from the archive: line, instrument, trade_id, timestamp ms, price, mark_price, index_price):
```
L5 BTC-25DEC26 487250345 1797022796166 46457.5 46464.56 46496.75
L7 BTC-1JAN27 487247895 1797022523195 46532.5 46546.81 46567.15
L9 BTC-29JAN27 487248921 1797022650862 46507.5 46501.09 46477.88
L11 BTC-26FEB27 487232709 1797020665034 46610.0 46613.2 46495.71
L13 BTC-26MAR27 487247891 1797022523067 46867.5 46875.1 46567.15
L15 BTC-25JUN27 487250360 1797022796390 47240.0 47240.35 46491.71
L17 BTC-24SEP27 487249741 1797022743675 47735.0 47729.76 46487.73
L21 ETH-25DEC26 ETH-324478769 1797022707214 1436.5 1436.47 1437.06
L23 ETH-1JAN27 ETH-324474218 1797020160534 1435.5 1435.49 1435.82
L25 ETH-29JAN27 ETH-324478887 1797022757311 1438.0 1437.81 1436.42
L27 ETH-26FEB27 ETH-324363298 1796954988257 1451.75 1451.46 1446.5  STALE 1130 min, unranked
L29 ETH-26MAR27 ETH-324478816 1797022730578 1446.25 1446.62 1437.54
L31 ETH-25JUN27 ETH-324466926 1797015485486 1465.0 1465.03 1443.98  STALE 122 min, unranked
L33 ETH-24SEP27 ETH-324478819 1797022731570 1472.5 1472.34 1437.62
```

Replay of row 1 (prints `487249741 1797022743675 47735.0 47729.76 46487.73`):
```
curl -s "https://history.deribit.com/api/v2/public/get_last_trades_by_instrument_and_time?instrument_name=BTC-24SEP27&start_timestamp=1796936400000&end_timestamp=1797022800000&count=1&sorting=desc" | python3 -c "import json,sys;t=json.load(sys.stdin)['result']['trades'][0];print(t['trade_id'],t['timestamp'],t['price'],t['mark_price'],t['index_price'])"
```

**4. Bills** (B13, Treasury CSV row, verbatim): `12/11/2026,4.11,4.18,4.11,4.19,4.19,4.28,4.26,4.36,4.33,4.45,4.40,4.56,4.47,4.68`. The 26-week discount 4.40 over 182 days and the 52-week 4.47 over 364 days convert to simple act/365 as (1/(1 − d·t/360) − 1) × 365/t = 4.562604% and 4.746614%.
```
curl -s "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv" | grep '^12/11/2026'
```

**5. Fees and margin** (B3-B5, Deribit help-centre JSON; text verbatim after stripping tags):
- Fees, updated `2026-12-11T05:52:45Z`: `Standard None 1.5 / 3.5 3 / 3 12.5 0 / 3 2 / 5`, and `BTC/ETH Weekly Futures 0% BTC/ETH Futures 0.025%`. The futures taker 3.5 bp equals `"taker_commission": 0.00035` in each spec (L16).
- Standard Margin: `Tier 4 25 4 3% 0.35`, futures Tier 4 includes BTC and ETH, and MM = 2/3 · IM.
- Inverse Futures: `Max Amount (USD) 75,000,000 75,000,000`.
- $1M / $75M = 1.333% < C3 3%, so L(N) = 25, IM 4.000% and MM 2.667%. At 25% posted, (1 − 0.026667) / (1 − 0.25) − 1 = **+29.78%**. At 10% it is +8.15%, and at 50% +94.67%.
```
curl -s https://support.deribit.com/api/v2/help_center/en-us/articles/25944746248989.json | python3 -c "import json,sys,re,html;a=json.load(sys.stdin)['article'];t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',a['body'])));print(a['updated_at']);print(re.search(r'Standard None [\d./ ]+',t).group(0))"
```

**6. Aave v3 USDC, 30-day realized** (`getReserveNormalizedIncome(USDC)`, selector 0xd15e0053):
- L39, block 0x1960775, B14 `"timestamp": "0x6b1c644f"`: `0x...03de108312a965fbd13284f6` = 1196914537150400549201544438.
- L40, block 0x192be79, B16 `"timestamp": "0x6af4d74f"`: `0x...03db2fbee77e8fe52e33295d` = 1193435256746636157887129949.
- (ratio − 1) × 365 / 30 days = **3.547%**, 33 bp above the best net carry. The replay below reads the close block; the same call at block 0x192be79 returns the second value.
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'content-type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2","data":"0xd15e0053000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"},"0x1960775"]}'
```

**7. Runs.** The offline replay prints "76 PASS, 0 FAIL"; the tests print "Ran 11 tests" and "OK". `clean_clone_rerun.txt` is a fresh LF clone of 2342e3e: hashes check, tests pass, both closes replay to identical output, and `git status --porcelain` is empty. The pinned commit adds only that transcript and this file.
