# Raw proof: implied stock borrow vs Hyperliquid xyz funding, BMNR MSTR COIN HOOD CRCL, Dec 14, 2026 close

- **Rules first:** RULES.md was committed in 53ef74d at 01:22:05 UTC Dec 15, before any borrow, band or carry figure. Results commit a6f1153256c3d50d31dd4eb95d05916ba1922f2d, folder `2026-12-14-implied-borrow/`. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt (a fresh clone of a6f1153 rerunning the build) to a6f1153.
- `python implied_borrow.py` rebuilds everything from `archive/` and `reads_raw.jsonl` with no network and prints `177 PASS, 0 FAIL`. The checks include RULES.md's CSV recompute (each strike row against its archived chain row) and a byte-identical second build. `python implied_borrow.py proof` prints the worked strikes below.

## Spot: Nasdaq official close (rule level 1), pulled 03:14 UTC Dec 15 (`reads_raw.jsonl`)
COIN `{"date":"12/14/2026","close":"$94.69","volume":"7,021,172","open":"$97.73","high":"$99.605","low":"$94.00"}`; closes BMNR `"$11.31"`, MSTR `"$59.05"`, HOOD `"$66.95"`, CRCL `"$43.35"`. Yahoo's 16:00:01-02 ET prints, archived earlier, are identical. Replayed 04:30 UTC Dec 15:

```
curl -s -A 'Mozilla/5.0' 'https://api.nasdaq.com/api/quote/COIN/historical?assetclass=stocks&fromdate=2026-12-10&todate=2026-12-15&limit=10'
```

## Option quotes
`archive/chain_COIN.json` (pulled 23:18:47 UTC Dec 14, sha256 037465164474f403…), `data.table.rows[54]`: `{'expiryDate': 'Jan 15', 'strike': '95.00', 'c_Bid': '8.30', 'c_Ask': '9.20', 'p_Bid': '8.40', 'p_Ask': '8.90'}`. Nasdaq gives no quote timestamp; the 23:18 pull, the Wayback copy and the 01:07 UTC re-pull are identical. Wayback replay:

```
python3 -c "import gzip,json,urllib.request as u;b=u.urlopen(u.Request('https://web.archive.org/web/20261214232041id_/https://api.nasdaq.com/api/quote/COIN/option-chain?assetclass=stocks&callput=callput&money=all&type=all&limit=5000&fromdate=2027-01-08&todate=2027-03-20',headers={'User-Agent':'x'})).read();b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b;r=json.loads(b)['data']['table']['rows'];print(r[13],r[53],r[54])"
```

## Worked strikes (Jan 15, T = 32/365; bill 4.1829% from Treasury's 12/11/2026 row, r_c = 0.041752)
F_low = K + (c_bid − p_ask)·e^(r_c·T); f_low = ln(F_low/S)/T; b_high = r_c − f_low.

| Name | rows[] | K | c_bid | p_ask | S | F_low | b_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BMNR | 33 | 11 | 1.37 | 1.10 | 11.31 | 11.270990 | 8.12% |
| MSTR | 41 | 60 | 6.55 | 7.40 | 59.05 | 59.146883 | 2.31% |
| COIN | 54 | 95 | 8.30 | 8.90 | 94.69 | 94.397800 | 7.70% |
| HOOD | 70 | 65 | 6.55 | 4.50 | 66.95 | 67.057518 | 2.34% |
| CRCL | 47 | 45 | 3.45 | 5.10 | 43.35 | 43.343949 | 4.33% |

## From strikes to the 30-day edge
Each expiry's edge is the median of its strikes; the 30-day edge lies 5/7 of the way from Jan 8 (d = 25) to Jan 15 (d = 32).
- MSTR (rows[], K, c_bid, p_ask → b_high): Jan 8 (T = 25/365, r_c 0.041740) [10] 55, 8.20, 4.35 → 8.85%; [11] 60, 5.65, 6.60 → 4.24%; median 6.55% (above r_c, flagged). Jan 15 [40] 55, 9.10, 5.00 → 2.92%; [41] 60, 6.55, 7.40 → 2.31%; median 2.61%. 6.55 + (2.61 − 6.55) × 5/7 = 3.74%.
- COIN: Jan 8 [12] 90, 10.00, 5.45 → 6.13%; [13] 95, 7.35, 7.75 → 5.58%; [14] 100, 5.30, 10.65 → 5.03%; median 5.58% (flagged). Jan 15 [53] 90, 11.20, 6.40 → 2.64%; [54] 95, 8.30, 8.90 → 7.70%; [55] 100, 6.40, 11.50 → 1.87%; median 2.64%. 5.58 + (2.64 − 5.58) × 5/7 = 3.48%.
- 30-day upper edges: BMNR 10.45%, HOOD 4.86%, CRCL 4.78%, all above r_c 4.175% and so flagged, not bounds.

## Funding: 720 hourly prints, close − 719h to the close
Last COIN row: `{"coin":"xyz:COIN","fundingRate":"0.00000625","premium":"0.0003086819","time":1797282000011}` (21:00:00.011 UTC). Σ of the 720 rates = 0.00684401, × $1M = $6,844. Replayed 04:30 UTC Dec 15, prints `720 0.00684401`:

```
python3 -c "import json,urllib.request as u;f=lambda s:json.loads(u.urlopen(u.Request('https://api.hyperliquid.xyz/info',json.dumps({'type':'fundingHistory','coin':'xyz:COIN','startTime':s,'endTime':1797285540000}).encode(),{'Content-Type':'application/json'})).read());a=f(1794693600000);R=a+f(a[-1]['time']+1);print(len(R),round(sum(float(x['fundingRate']) for x in R),8))"
```

## Open interest (live-only), bills, SOFR, dividends
`metaAndAssetCtxs` (dex xyz) at 23:24:09 UTC, 2h24m after the close (`archive/xyz_meta_ctxs.json`, sha256 f64c39b864d54118…). OI / mark: BMNR 199839.98 / 11.07; MSTR 353356.09 / 58.408; COIN 75209.702 / 93.802; HOOD 105092.886 / 66.552; CRCL 1107208.63 / 43.046. COIN: 1,000,000 / (75209.702 × 93.802) = 14.17% of OI notional, "thin" under the 1% rule.

Treasury `12/11/2026,4.11,4.18,…` (4-week coupon-equivalent 4.18%). NY Fed `{ "effectiveDate": "2026-12-11", "type": "SOFR" ,"percentRate": 4.13 ,…`. BMNR 8-K 0001493152-26-054131 EX-99.1: "holders of record of the Common Stock as of the close of business on December 8, 2026". Yahoo dividend events (04:27 UTC Dec 15): BMNR ex 2025-12-08 and 2026-12-08 at $0.01; none for MSTR, COIN, HOOD or CRCL.
