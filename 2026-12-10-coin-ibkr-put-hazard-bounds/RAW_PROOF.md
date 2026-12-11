# Raw proof: COIN and IBKR put-implied hazard bounds, close of 2026-12-10
Archive `vcs_quotes_2026-12-10.json` sha256 `c80e72997b327721a049772e5a3ebaac3fbb7dcba358077dec56ba48d31f8180` (Deribit 21:00:02 UTC; Nasdaq 21:20 and 21:40 UTC, 15-min delay). `L<n>` = line n of `vcs_inputs_2026-12-10.json`: a Nasdaq `raw` is the archive row verbatim at its `path`; Deribit lines quote its fields. Hazard = -ln(1 - Q)/(T/365), Q = U/DF, U = put/K; DF = 1.04432^(-T/365) (bill `12/10/2026,4.11,4.18,4.12,4.20,4.19,4.28,4.25,4.36,4.33,4.45,4.39,4.55,4.47,4.69`: 13-wk 4.36% -> 4.432%).

## 1. Dec 10 closing quotes
- COIN: headers `LAST TRADE: $100.54 (AS OF DEC 9, 2026)` / `LAST TRADE: $100.54 (AS OF DEC 10, 2026)`; quote record "$100.54", netChange "-6.85", "Closed at Dec 10, 2026 4:00 PM ET": 100.54 - (-6.85) = 107.39 = history's Dec 9 close; history Dec 10 $100.59.
- IBKR: headers `LAST TRADE: $77.33 (AS OF DEC 9, 2026)` / `LAST TRADE: $77.33 (AS OF DEC 10, 2026)`; quote record "$77.33", netChange "-2.40", "Closed at Dec 10, 2026 4:00 PM ET": 77.33 - (-2.40) = 79.73 = history's Dec 9 close; history Dec 10 $77.33.
- COIN 2026-12-11 parity: K105 0.56 - 5.15 + 105xDF = 100.40 <= S <= K97 4.55 - 0.73 + 97 = 100.82: holds $100.59, excludes $107.39.
- IBKR 2026-12-11 parity: K77 0.90 - 1.00 + 77xDF = 76.89 <= S <= K77 1.45 - 0.40 + 77 = 78.05: holds $77.33, excludes $79.73.

## 2. COIN 50% barrier, single put, 90 days: 7.18-10.44%/yr (quotes only)
L36: `{"label": "COIN 2027-02-19 50 put", "source": "nasdaq.read_1_close_plus_20min.COIN_puts body data.table", "path": "rows[623]", "id": "COIN  270219P00050000", "raw": {"expirygroup": "", "expiryDate": "Feb 19", "c_Last": "50.02", "c_Change": "--", "c_Bid": "48.20", "c_Ask": "54.00", "c_Volume": "--", "c_Openinterest": "5", "c_colour": true, "strike": "50.00", "p_Last": "0.76", "p_Change": "0.08", "p_Bid": "0.48", "p_Ask": "1.06", "p_Volume": "16", "p_Openinterest": "319", "p_colour": false, "drillDownURL": "/market-activity/stocks/coin/option-chain/call-put-options/coin--270219c00050000"}}`
- T 71.000 d, DF 0.99160: U = [0.48, 1.06]/50 = [0.0096, 0.0212] -> 5.00-11.11%; main gate: K50: width 75% > 50%.
L46: `{"label": "COIN 2027-03-19 50 put", "source": "nasdaq.read_1_close_plus_20min.COIN_puts body data.table", "path": "rows[686]", "id": "COIN  270319P00050000", "raw": {"expirygroup": "", "expiryDate": "Mar 19", "c_Last": "56.20", "c_Change": "--", "c_Bid": "50.15", "c_Ask": "54.90", "c_Volume": "--", "c_Openinterest": "14", "c_colour": true, "strike": "50.00", "p_Last": "1.21", "p_Change": "0.30", "p_Bid": "1.05", "p_Ask": "1.35", "p_Volume": "51", "p_Openinterest": "488", "p_colour": false, "drillDownURL": "/market-activity/stocks/coin/option-chain/call-put-options/coin--270319c00050000"}}`
- T 98.958 d, DF 0.98831: U = [1.05, 1.35]/50 = [0.0210, 0.0270] -> 7.92-10.22%; main gate: passes.
- 90 d (hazard x T linear): low (0.3204x5.00x71.000 + 0.6796x7.92x98.958)/90 = 7.18; high (0.3204x11.11x71.000 + 0.6796x10.22x98.958)/90 = 10.44; passes 2 of 9 gate cells.
- COIN 90-day spread, cells passed: 30% 0/9 (Feb 19 K25: no bid); 40% 0/9 (Feb 19 K35: no bid); 50% 0/9 (Feb 19 K45: width 106% > 100%); that leg fails the loosest cell.

## 3. BTC 50% barrier, single put, 90 days: 7.96-8.68%/yr (qualifies)
- L24 `BTC-26FEB27-20000-P` bid_price 0.007, ask_price 0.0075, open_interest 285.2; T 77.458 d, DF 0.99084: U = [0.007, 0.0075] x 47,333.11 / 20,000 -> 7.95-8.52%.
- L26 `BTC-26MAR27-20000-P` bid_price 0.0095, ask_price 0.0105, open_interest 144.8; T 105.458 d, DF 0.98755: U = [0.0095, 0.0105] x 47,333.11 / 20,000 -> 7.97-8.82%.
- 90 d (hazard x T linear): low (0.5521x7.95x77.458 + 0.4479x7.97x105.458)/90 = 7.96; high (0.5521x8.52x77.458 + 0.4479x8.82x105.458)/90 = 8.68; passes 9 of 9 gate cells.
- ETH 50% single: L47 `ETH-26FEB27-600-P` 0.006/0.007 x 1,463.82, T 77.458 d -> 7.01-8.19%; L48 `ETH-26MAR27-500-P` 0.0055/0.0065 x 1,463.82, T 105.458 d -> 5.69-6.73%; 90 d 6.32-7.43%.
- COIN net, beta 1, printed figures: BTC [max(7.18 - 8.68, 0), max(10.44 - 7.96, 0)] = [0.00, 2.48]; ETH [max(7.18 - 7.43, 0), max(10.44 - 6.32, 0)] = [0.00, 4.12] %/yr; at most these for beta >= 1. Strikes: BTC 42% of spot, COIN 50%; put/K falls with a deeper strike, so like-for-like netting leaves less.

## 4. IBKR: one strike at or below any barrier
L49: `{"label": "IBKR 2027-03-19 35 put", "source": "nasdaq.read_1_close_plus_20min.IBKR_puts body data.table", "path": "rows[390]", "id": "IBKR  270319P00035000", "raw": {"expirygroup": "", "expiryDate": "Mar 19", "c_Last": "56.23", "c_Change": "--", "c_Bid": "40.70", "c_Ask": "44.80", "c_Volume": "--", "c_Openinterest": "11", "c_colour": true, "strike": "35.00", "p_Last": "0.15", "p_Change": "--", "p_Bid": "--", "p_Ask": "0.50", "p_Volume": "--", "p_Openinterest": "25", "p_colour": false, "drillDownURL": "/market-activity/stocks/ibkr/option-chain/call-put-options/ibkr--270319c00035000"}}`
- U <= 0.50/35 = 0.01429 -> at most 5.37%/yr over 98.958 d; K35: OI 25 = $87,500 < $500,000, no bid; passes 0 of 9 cells. No Feb strike: no 90-day figure.

## Replay
`python build_vcs_hazard_bounds.py build` (21 checks). Close: `curl -s -A 'Mozilla/5.0 (rates research script)' 'https://api.nasdaq.com/api/quote/COIN/historical?assetclass=stocks&fromdate=2026-12-07&todate=2026-12-10&limit=10'`. Bill: `curl -s 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv' | grep 12/10/2026`. Archive: `sha256sum vcs_quotes_2026-12-10.json`.
