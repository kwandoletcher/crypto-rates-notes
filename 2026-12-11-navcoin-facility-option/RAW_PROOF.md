# Raw proof: BTC redeem option 2.64 bp (5 min age), 13.07 bp (1 h age), 13.68-22.37 bp (1 h window) and Ho 1.0139 at the spec's pfBTC terms

Inputs are Coinbase 5-minute closes for the 365 days to the Dec 11, 2026 4:00 PM ET close (bar end 2026-12-11T21:00:00Z), archived in this folder. The terms are the spec's sec. 11.5 pfBTC example (postfiatl1v2 db159c4, `docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md` L958-L981): issue Ai 10050, redeem Br 9995, Hi = Ho = 10000. The spec is marked "Deferred" (L7). The 1-hour move quantiles were seen in a data check before the card; nothing is pre-registered.

**1. Spec example through the integer rules** (sec. 11.2-11.3; NAVCoin 6 dp assumed, USD_1E8 prices, BTC 8 dp). Q = 100,000 NAVCoin = 100,000,000,000 atoms, N = $1.00 = 100,000,000, P = $100,000 = 10,000,000,000,000.
- Issue: nav_value = ceil(Q·N/1e6) = 10,000,000,000,000; issue_value = ceil(× 10050/10000) = 10,050,000,000,000; incoming price = floor(P·10000/10000) = 10,000,000,000,000; settlement_in = ceil(10,050,000,000,000 × 1e8 / 10,000,000,000,000) = **100,500,000 sats = 1.00500000 pfBTC**.
- Redeem: redeem_value = floor(10,000,000,000,000 × 9995/10000) = 9,995,000,000,000; outgoing price = ceil(P·10000/10000) = 10,000,000,000,000; settlement_out = floor(9,995,000,000,000 × 1e8 / 10,000,000,000,000) = **99,950,000 sats = 0.99950000 pfBTC**.

Both match the spec's example at L975 and L979 (row 1 of `reference_vectors_2026-12-11.csv`).

**2. Raw candles.** `candles_btc_2026-12-11.csv.gz` (sha256 `38190c89c4523782c73b70e9ed902dd3ac253eec6405549f060fa7cc88031018`, 105,121 rows, 0 gaps). Its first two and last three rows, verbatim:
```
bar_end_unix,bar_end_utc,close
1765486800,2025-12-11T21:00:00Z,91808.02
1765487100,2025-12-11T21:05:00Z,91920.0
1797022200,2026-12-11T20:50:00Z,46548.37
1797022500,2026-12-11T20:55:00Z,46521.5
1797022800,2026-12-11T21:00:00Z,46476.25
```
Coinbase's own row for the pin bar (start 20:55 = end 21:00), `[time, low, high, open, close, volume]`:
```
curl -s "https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=300&start=2026-12-11T20:55:00Z&end=2026-12-11T20:55:00Z"
[[1797022500,46468.31,46572,46521.51,46476.25,84.67203022]]
```

**3. The option.** A redeemer gets NAVCoin value V × Br/(P0·Ho) of BTC, worth V × Br·R/Ho at the live price (R = P/P0), and executes only if that beats keeping the NAVCoin. Payoff = V × max(Br/Ho × R − 1, 0), net of the 5 bp spread.
- One order: P0 = 91808.02 at 2025-12-11T21:00Z, live price 5 minutes later 91920.0. R = 1.0012197, so the payoff = 0.9995 × 1.0012197 − 1 = **7.19 bp**, exercised.
- The 5-minute-age figure is the mean of that payoff over all 105,120 starts; the 1-hour figure uses the close 12 bars later (105,109 starts).
- With a 1-hour reservation window on a 5-minute-old price, the floor decides at the window's end (close 13 bars later, no foresight): **13.68 bp**. The upper bound takes the best of closes 1-13 in hindsight: **22.37 bp**.
- Ho covering 99% of 1-hour orders = 0.9995 × the 99th percentile of R = **1.0139**. Its honest-redeemer cost is 1 − 1/Ho = **137.3 bp**.

**4. Replay from the archive** (no keys; the archive never changes after this commit and its sha256 is above). Prints `age5m 2.64 age1h 13.07 floor5m+1h 13.68`, `Ho 1.0139 cost_bp 137.3` and `upper5m+1h 22.37`:
```
curl -sL https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/main/2026-12-11-navcoin-facility-option/candles_btc_2026-12-11.csv.gz | gunzip | python3 -c "import sys,csv; p=[float(r[2]) for r in list(csv.reader(sys.stdin))[1:]]; n=len(p); f=lambda a: round(sum(max(0.9995*p[k+a]/p[k]-1,0) for k in range(n-a))/(n-a)*1e4,2); print('age5m',f(1),'age1h',f(12),'floor5m+1h',f(13)); r=sorted(p[k+12]/p[k] for k in range(n-12)); ho=0.9995*r[int(0.99*(len(r)-1))]; print('Ho',round(ho,4),'cost_bp',round((1-1/ho)*1e4,1)); m=n-13; print('upper5m+1h',round(sum(max(0.9995*max(p[k+1:k+14])/p[k]-1,0) for k in range(m))/m*1e4,2))"
```
The script prints the same values in `run_output_2026-12-11.txt`. `python build_facility_option.py --offline` rebuilds every table from the archives, and the output checksums are printed at the end of the run output.

**5. Scope.** The NAVCoin's NAV is held fixed. Value is per order and one-sided (no round trip). 5-minute closes miss intrabar moves, so the option is understated. Ages are in time because the spec gives no block interval. The grid uses the closed-form payoff; integer rounding moves an order by at most 2 atoms (vector row 5).
