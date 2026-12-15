# Implied stock borrow from option parity vs xyz perp funding: rules, fixed before any borrow or carry figure is computed

These rules are committed before the script computes any borrow rate, borrow band or carry for any of the five names. The repository history shows this file first and the results commit after it.

## What was already known when the rules were written

The rules were not written blind. Before writing them we had:

- **The archived option chains.** Nasdaq's public option-chain API was pulled for BMNR, MSTR, COIN, HOOD and CRCL at 23:18 UTC on December 14, 2026, for expiries January 8 to March 20, 2027. Row counts: BMNR 200, MSTR 288, COIN 327, HOOD 277, CRCL 249. Two-sided call and put rows per expiry: BMNR 12-29, MSTR 20-58, COIN 21-41, HOOD 26-42, CRCL 14-38. Expiries: Jan 8, 15, 22 and 29, Feb 19, Mar 19. MSTR has no Feb 19 expiry.
- **Stability of those quotes after the close.** All five chains were pulled again at 01:07 UTC on December 15. The rows are byte-identical to the 23:18 pull. The Wayback Machine's copies (23:19 to 23:21 UTC) are also identical. Nasdaq gives no quote timestamp, so this shows the quotes were stable after the close, not that they carry a 4:00 PM stamp.
- **Spot prints.** The chains' `lastTrade` field and Nasdaq's quote endpoint both show BMNR 11.2985, MSTR 59.06, COIN 94.64, HOOD 66.91 and CRCL 43.37. BMNR's sub-penny print is an after-hours trade. Yahoo's chart endpoint, read at 01:11 UTC, shows a regular-session price stamped 16:00:01 or 16:00:02 ET: BMNR 11.31, MSTR 59.05, COIN 94.69, HOOD 66.95, CRCL 43.35. Nasdaq's historical endpoint had no December 14 row yet.
- **Dividends.** BMNR declared a $0.01 cash dividend on its common stock on November 25, 2026, record date December 8, paid December 29 (SEC 8-K 0001493152-26-054131, Exhibit 99.1). Its December 7 8-K declares dividends on the Series A preferred (BMNP) only. Yahoo's dividend history shows none for MSTR, COIN, HOOD or CRCL.
- **Perp state at 23:24:09 UTC, 2h24m after the close.** Hyperliquid's `metaAndAssetCtxs` for the xyz dex showed the hourly funding rate at 0.00000625 for BMNR, MSTR, HOOD and CRCL, and 0.0000092525 for COIN. Open interest (contracts): BMNR 199,839.98, MSTR 353,356.09, COIN 75,209.702, HOOD 105,092.886, CRCL 1,107,208.63.

No borrow rate, borrow band, funding average or carry figure had been computed for any name.

## Close and spot

- **Close:** 4:00 PM ET, Monday, December 14, 2026 = 21:00:00 UTC.
- **Spot S, in this order:**
  1. Nasdaq's historical row for December 14, 2026 (`/api/quote/{T}/historical`), the official close. The script fetches it; the raw response is archived.
  2. If Nasdaq has not published that row when the study is built: Yahoo's `regularMarketPrice` with `regularMarketTime` within 5 seconds after 21:00:00 UTC, from the archived response. Yahoo refused a Wayback copy (HTTP 520), so this fallback is archived raw only and is labelled self-attested.
  3. Never the after-hours `lastTrade`.

  When both 1 and 2 exist, both are reported and the gap is shown. Every borrow band is also reported with S moved by ±0.10%, so a reader sees how much the band depends on the spot pin.

  The results commit states which level of this order it used. If Nasdaq's official row appears only after the results commit, the build is rerun with it in a later commit, and that commit shows both versions of every figure that changed.

## Rates

- **Bill yield r(T):** Treasury's Daily Treasury Bill Rates, coupon-equivalent column, from the latest row published before the close: December 11, 2026. The 4-, 6-, 8-, 13- and 17-week bills count as 28, 42, 56, 91 and 119 days. Linear interpolation in calendar days between the bracketing tenors; below 28 days the 4-week rate is used flat (only January 8, d = 25, needs this). The December 14 row is published after the close and serves only as a check (reported, not used).
- **Continuous rate for discounting:** r_c = ln(1 + r × d / 365) / (d / 365), with d the calendar days to expiry.
- **SOFR:** the latest rate the NY Fed published before the close: the December 11 rate, published about 8:00 AM ET on December 14. ACT/360.

## Option quote selection

- **Days to expiry d:** calendar days from December 14, 2026 to the expiry date. Eligible expiries have 25 ≤ d ≤ 95, both ends included: January 8 (d = 25), 15 (32), 22 (39) and 29 (46), February 19 (67), March 19 (95).
- **Eligible strike:** call and put both two-sided at the same strike and expiry (bid > 0, ask > bid), and |K / S − 1| ≤ 10%.
- **Strikes used per expiry:** the eligible strike nearest S and the nearest eligible strike on each side of it, so three strikes where they exist. An expiry with fewer than two eligible strikes is reported as "not enough quotes" and gets no band.
- A missing expiry (MSTR, February 19) is reported missing. Nothing is interpolated across it.

## Parity, borrow and the American-exercise treatment

For one strike K and expiry T = d / 365:

1. The synthetic forward lies between two quote-side prices:
   - F_low = K + (C_bid − P_ask) × e^(r_c × T)
   - F_high = K + (C_ask − P_bid) × e^(r_c × T)
2. **Implied financing rate** f = ln(F / S) / T, giving f_low and f_high.
3. **Implied borrow** b = r_c − f. So b_high = r_c − f_low and b_low = r_c − f_high. The pair [b_low, b_high] is the strike's band.
4. **Dividends:** none of the five names has a declared dividend with an ex-date inside any eligible expiry. The adjustment is zero and the memo states it with the source. A dividend declared between the close and the build would be subtracted from S at its present value.
5. **American exercise.** The listed options are American, and both sides can carry an early-exercise premium. Near the money, the put's premium exceeds the call's while the borrow is below the bill rate (b < r_c).
   - **When b_high ≤ r_c:** the true European C − P is at least the quoted C − P, so the true borrow is at or below the band computed from quotes. **b_high is an upper bound.**
   - **When b_high > r_c:** the call's premium can exceed the put's, and the true borrow can sit above b_high. The band is flagged "call early exercise possible" and **b_high is not an upper bound**.
   - b_low is the low edge of the quoted band, not a bound.
   - **Model-free floor:** b ≥ −ln((K + C_ask − P_bid) / S) / T. This holds for American options whatever the exercise, and it is reported per strike as the lower bound.
6. **Per expiry:** the band is [median of b_low, median of b_high] across the strikes used. The memo shows every strike row; bands are never shown as point rates. b is the borrow implied by dealer option prices over bills. It is not a quoted borrow rate from a lender.
7. **30-day band:** the January 8 (d = 25) and January 15 (d = 32) bands, linearly interpolated in days to d = 30, edge by edge. If either is missing, the nearest eligible expiry's band is used and labelled.

## Perp funding, mark gap and capacity

- **Funding:** Hyperliquid `fundingHistory` for `xyz:{T}`, paginated. Hyperliquid stamps each row a few milliseconds after the hour, so each row is assigned to its hour by rounding its time down to the whole hour. The window is the 720 hours from 22:00 UTC on November 14 to 21:00 UTC on December 14, both included. The script asserts one row per hour, 720 per name. If a perp was listed for less than the full 30 days, the count is stated and the average uses the rows that exist.
- **30-day mean funding:** the arithmetic mean of the hourly rates, also shown annualized (× 24 × 365).
- **Hours at the floor:** hours with a rate equal to 0.00000625 to within 1e-12. That value is chosen because it is the rate four of the five perps showed at the read. If the 30-day records show a different modal floor, both counts are reported.
- **Mark gap to the close:** the close of the `candleSnapshot` hourly candle for `xyz:{T}` that ends at 21:00:00 UTC, divided by S, minus 1. This is a last-trade price, not the mark, and is labelled as such.
- **Open interest:** live-only. The 23:24:09 UTC read is reported as "2h24m after the close, not observable at the close". Capacity share = $1M / (OI × the read's mark price). **Capacity flag:** "thin" when $1M is more than 1% of that open-interest notional. No capacity figure exists for the stock borrow; that is stated as unavailable.

## Carry of a $1M short for 30 days

The two venues are measured over different 30 days, and the memo says so: the stock carry is implied for the next 30 days from the closing option prices, and the perp carry is the funding realized over the last 30 days.

- **Stock:** proceeds of $1M are assumed to earn a full rebate at SOFR. Net carry = $1M × [SOFR × 30 / 360 − (e^(b × 30 / 365) − 1)], with SOFR simple ACT/360 and b continuous ACT/365. It is computed at both edges of the 30-day band. The borrow is counted once: b is the only borrow term. The parity rate f already nets the borrow against the bill rate, and the carry uses b, not f.
- **Perp, realized:** funding received by a short = Σ hourly rates over the 720 hours × $1M, with notional held at $1M. A positive rate pays shorts.
- **Perp, forward:** the hourly rate read at 23:24:09 UTC × 720 × $1M. It is labelled as read 2h24m after the close.
- **Margin sensitivity:** a $1M perp short at 2x isolated posts $500K of USDC that earns nothing on Hyperliquid. Its forgone SOFR, $500K × SOFR × 30 / 360, is shown on its own row. It is not netted into the perp carry.
- **Excluded on both venues:** stock margin, prime-broker spreads, trading fees. The memo states this.
- **The borrow figure a hedger should use:** b_high when the band is not flagged. For a flagged band (b_high > r_c), carry is still shown at both edges, and the memo states that the true borrow may sit above b_high, so the stock carry may be worse than shown.

## Checks the script must print (PASS/FAIL), for all five names

- Every archived input's sha256 matches SHA256SUMS.
- The Wayback copy of each chain has rows identical to the archived copy.
- Each eligible expiry's days to expiry equals its calendar-day count from December 14.
- Each strike has b_high ≥ 0. This is the American upper parity bound (C − P ≤ S − K·e^(−r_c·T) at the quotes). A failure means a spot-quote mismatch or a missed dividend.
- The bands of the strikes used for each expiry overlap. If they do not, the expiry is reported with the gap.
- 720 funding rows per name, one per hour, or the shortfall stated.
- Every CSV value recomputes from the archived inputs.
- Two runs of the script produce byte-identical outputs.
