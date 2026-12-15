# Raw proof: BMNRC two-sided margin reset bands vs the one-sided gate, Sep 4 to Dec 14, 2026 close

- **Rules first:** RULES.md alone in commit 9a0c4910624dd48a152f2911a5b005caffe3eb4a; GitHub's push log records 2026-12-15T06:56:00Z (replay below) and the Wayback Machine holds the raw file: https://web.archive.org/web/20261215065612/https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/9a0c4910624dd48a152f2911a5b005caffe3eb4a/2026-12-15-bmnrc-reset-bands/RULES.md. Results commit 64d5048b3ffb5253d2b3ae17547eb40a5531a240 at 07:07:55 UTC. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt (a fresh clone of 64d5048 rerunning the build) to 64d5048.
- `python build_reset_bands.py` rebuilds everything from `inputs_*.json` with no network and prints `10 PASS, 0 FAIL`. Baseline reconciliation, verbatim from the run: `PASS 2 the one-sided case at c = 0 to 2026-12-11 reproduces the published 2x rows (both runs): 120 rows x 15 numeric columns, max abs difference 4.99e-11`.

## Result rows, verbatim (`reset_bands_summary.csv` lines 15, 16, 18, 21, 22, 24)
Source file: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/64d5048b3ffb5253d2b3ae17547eb40a5531a240/2026-12-15-bmnrc-reset-bands/reset_bands_summary.csv (header in line 1). Column 4 = stock cost bp, 15 = funding − fees − costs, 19 = net − bill, 20 = band resets, 26 = min hourly headroom; rates are annualized fractions.
```
post_launch,one-sided,,10,2026-10-01,2026-12-14,52,74,1.0139164693,1.0133793551,0.0659927649,0.0864329057,0.0042138666,0.0046747006,0.0775443385,-0.0115515736,0,0.0421423077,0.0238504572,0,0,0,0,0,0,0.3534452318,2026-10-02 13:00,,0,,0,,0.6944251549,0.4155505694,0.4632422059,0.537195948
post_launch,one-sided,,25,2026-10-01,2026-12-14,52,74,1.0129046314,1.0119458006,0.0589218541,0.08634665,0.0042096614,0.0116750888,0.0704618998,-0.0115400457,0,0.0421423077,0.0167795464,0,0,0,0,0,0,0.3534452318,2026-10-02 13:00,,0,,0,,0.6944251549,0.4155505694,0.4632422059,0.537195948
post_launch,band 10%,0.1,10,2026-10-01,2026-12-14,52,74,1.0172117568,1.0160206123,0.0790205879,0.1230756914,0.0091879895,0.0101906871,0.1036970149,-0.024676427,0,0.0421423077,0.0368782802,9,0,0,0,0,0,0.1845825082,2026-11-23 14:00,2026-10-08,0,,0,,0.960710819,0.7928943715,0.6499916039,0.3505864696
post_launch,band 20%,0.2,10,2026-10-01,2026-12-14,52,74,1.0179000566,1.0167740286,0.0827367626,0.1219109178,0.0075540679,0.0083769769,0.105979873,-0.0232431104,0,0.0421423077,0.0405944549,3,0,0,0,0,0,0.1845825082,2026-11-23 14:00,2026-10-26,0,,0,,0.9293008721,0.770588221,0.6283235496,0.3722364128
post_launch,band 20%,0.2,25,2026-10-01,2026-12-14,52,74,1.0162188673,1.0142100507,0.070090115,0.1217469082,0.0075424234,0.0209101629,0.0932943218,-0.0232042069,0,0.0421423077,0.0279478073,3,0,0,0,0,0,0.1845825082,2026-11-23 14:00,2026-10-26,0,,0,,0.9293008721,0.770588221,0.6283235496,0.3722364128
post_launch,band 40%,0.4,10,2026-10-01,2026-12-14,52,74,1.0157288548,1.0148132728,0.0730654673,0.1058604648,0.0063361996,0.0070273931,0.0924968722,-0.0194314049,0,0.0421423077,0.0309231596,1,0,0,0,0,0,0.3534452318,2026-10-02 13:00,2026-11-17,0,,0,,0.8119571329,0.5863299952,0.5469540026,0.453564676
```
Decision (post-launch, rule fixed in RULES.md): funding − fees − costs, band 20% minus one-sided, 0.105979873 − 0.0775443385 = +284.4 bp a year at 10 bp and 0.0932943218 − 0.0704618998 = +228.3 bp at 25 bp, both over the 100 bp hurdle; net − bill 0.0405944549 − 0.0238504572 = +167.4 bp and 0.0279478073 − 0.0167795464 = +111.7 bp, both higher. Recommendation printed: `band 20%`.

## The first 20% band reset (2026-10-26, post-launch, 10 bp)
`reset_bands_resets.csv` line 83: `post_launch,band 20%,10,2026-10-26,band,20.95,20.997,0.5208064765,0.6676630046,0.8307975476,0.0249144986,0.0249144986,0.0319309755,0.4825021256,0.3352273466`
Columns: run, case, cost, date, kind, S, P, r before, r*, distance before, perp shares before, stock shares before, shares after, margin before, margin after. r* = P / (S + P/2) = 20.997 / (20.95 + 10.4985) = 0.6676630046; r / r* = 0.7800 < 0.80, so the 20% band fires.

Raw inputs for that close (`inputs_nasdaq.json`, `inputs_hl_candles.json`; JSON rows are quoted from each archive's unescaped `body` field):
`{"date":"10/26/2026","close":"$20.95","volume":"34,104,460","open":"$21.76","high":"$22.03","low":"$20.93"}`
`{"t":1793041200000,"T":1793044799999,"s":"xyz:BMNR","i":"1h","o":"21.203","c":"20.997","h":"21.273","l":"20.97","v":"960.82","n":35}` (the candle ending at the 20:00 UTC close)

The closest hour, 2026-11-23 14:00 UTC (min headroom 18.46% for the 10% and 20% bands): `{"t":1795442400000,"T":1795445999999,"s":"xyz:BMNR","i":"1h","o":"15.092","c":"14.965","h":"15.612","l":"14.824","v":"76160.06","n":601}`

Replays (keyless), run 07:01 UTC Dec 15, same rows:
```
curl -s -A 'Mozilla/5.0' 'https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks&fromdate=2026-09-01&todate=2026-12-15&limit=200' | grep -o '{"date":"10/26/2026"[^}]*}'
curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"candleSnapshot","req":{"coin":"xyz:BMNR","interval":"1h","startTime":1793041200000,"endTime":1793044799999}}'
curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"candleSnapshot","req":{"coin":"xyz:BMNR","interval":"1h","startTime":1795442400000,"endTime":1795445999999}}'
curl -s 'https://api.github.com/repos/kwandoletcher/crypto-rates-notes/activity?per_page=100' | python3 -c "import json,sys;[print(a['timestamp'],a['after'][:7]) for a in json.load(sys.stdin) if a['after'][:7]=='9a0c491']"
```
