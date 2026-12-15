# Shorting BMNR, MSTR, COIN, HOOD and CRCL: implied stock borrow from option parity vs Hyperliquid xyz perp funding (Dec 14, 2026 close)

Rules for this study were committed before any borrow, band or carry figure was computed: [RULES.md](RULES.md), commit 53ef74d. Every figure below is printed by `implied_borrow.py` from the archived inputs in this folder.

## Decision

**For a network treasury or NAVCoin hedging an equity position, choosing the short venue and the borrow haircut:**

- **At the band's upper edge, the perp short paid more than the stock short on all five names.** Over a 30-day hold of a $1M short, the realized perp funding was $3,182 to $17,706. The stock short at the upper edge ranged from paying $5,185 (BMNR) to earning $578 (COIN). The perp also leads at the forward rate read at 23:24 UTC ($4,500 to $6,662).
- **The bands cannot rank the venues.** At the lower edge the stock short earns more than the perp on every name ($12,982 to $23,466). The two sides also cover different 30 days: stock carry is implied for the next 30 days, perp funding is realized over the last 30. They are not like for like.
- **No perp has room for $1M.** At 23:24 UTC, $1M was 2.10% (CRCL) to 45.20% (BMNR) of each perp's open interest. Every name is "thin" under the rules' 1% cut. The 1% sizes are BMNR $22,122, MSTR $206,388, COIN $70,548, HOOD $69,941 and CRCL $476,609.
- **Borrow bounds.** MSTR's 3.74% and COIN's 3.48% sit below the bill rate (r_c 4.175% at 30 days), so the rules call them upper bounds. Both are fragile. Each interpolates a January 8 band that is itself flagged (6.55%, 5.58%), and at spot +0.1% both are flagged (5.66%, 4.71%). The unflagged January 15 edges are 2.61% (MSTR) and 2.64% (COIN). Book 3.74% and 3.48% as haircuts.
- **BMNR, HOOD and CRCL.** The upper edge (10.45%, 4.86%, 4.78%) sits above the bill rate, so under the rules it is no upper bound. Book no less than the upper edge. It is not a cap, because the true borrow may be higher, so the stock carry may be worse than shown. It is not a measured floor either: the band runs below zero, and the unflagged January 15 edges are HOOD 2.50% and CRCL 3.04%.

**Who uses this:** a network treasury or NAVCoin issuer hedging equity exposure in these names, deciding where to short and what borrow cost to assume.

## Snapshot and spot

- Close: 4:00 PM ET, Monday, December 14, 2026 = 21:00 UTC.
- Spot (rule level 1): Nasdaq's official December 14 close from its daily history, pulled 03:14 UTC December 15: BMNR 11.31, MSTR 59.05, COIN 94.69, HOOD 66.95, CRCL 43.35. Yahoo's regular-session prints stamped 16:00:01 to 16:00:02 ET, archived earlier as the fallback, are identical for all five.
- **Spot sensitivity is large.** Moving spot by +0.1% raises the 30-day upper edge by 1.2 to 1.9 points (MSTR 3.74% to 5.66%; COIN 3.48% to 4.71%). A 0.1% spot move shifts the implied financing rate by 0.1% divided by T, so the short expiries move most. For MSTR the 10% window also picks up the $65 strike at 59.1090 (Jan 8 and Jan 15 strikes go from 55, 60 to 55, 60, 65). For BMNR, 0.1% is about one cent; for the other four it is 4.3 to 9.5 cents.
- **Correction to RULES.md.** Its "already known" section calls BMNR's 11.2985 "an after-hours trade". Nasdaq's archived intraday chart shows it is the 3:59 PM ET print, the last trade on Nasdaq's feed before the close, and the script checks this for all five names. The rule itself is unchanged: that field is never used as spot.

## Not observable at the close, flagged and not filled in

- **Option quote time.** Nasdaq gives no quote timestamp. The chains were pulled at 23:18 UTC and again at 01:07 UTC, and matched the Wayback copies of 23:19 to 23:21 UTC byte for byte. That shows the quotes were stable after the close, not that they carry a 4:00 PM stamp.
- **Open interest.** Live-only; read at 23:24:09 UTC, 2h24m after the close.
- **Stock borrow availability.** No public source; the stock side has no capacity figure, so a split across venues is not shown to fit either.
- **MSTR's February 19 expiry** is not listed in its chain and is not interpolated.
- **Declared dividends not yet ex.** Yahoo's dividend events list past ex-dates only. A dividend declared and not yet ex would not show there. None of MSTR, COIN, HOOD or CRCL lists any dividend in Yahoo's ten-year history (CRCL's starts at its June 2025 listing).

## Inputs

| Input | Source | At |
| --- | --- | --- |
| Option chains, five names | Nasdaq option-chain API, e.g. `https://api.nasdaq.com/api/quote/COIN/option-chain?assetclass=stocks&callput=callput&money=all&type=all&limit=5000&fromdate=2027-01-08&todate=2027-03-20` | pulled 23:18 UTC Dec 14; re-pulled 01:07 UTC; Wayback copies 23:19-23:21 UTC |
| Spot | Nasdaq daily history, `https://api.nasdaq.com/api/quote/{T}/historical?assetclass=stocks&fromdate=2026-12-10&todate=2026-12-15&limit=10` (rule level 1). Fallback: Yahoo chart API `regularMarketPrice` / `regularMarketTime`, archived raw (Wayback refused it) | Nasdaq 03:14 UTC Dec 15; Yahoo 01:11 UTC Dec 15 |
| Nasdaq intraday chart (the 3:59 PM correction) | `https://api.nasdaq.com/api/quote/{T}/chart?assetclass=stocks`, direct pulls, live-only, archived raw | 01:29-01:31 UTC Dec 15 |
| Bills | Treasury Daily Treasury Bill Rates CSV, December 11 row (latest published before the close) | 4-, 6-, 8-, 13-, 17-week coupon-equivalent |
| SOFR | NY Fed, December 11 rate (published December 14, 8:00 AM ET): 4.13% | |
| Perp funding | Hyperliquid `fundingHistory`, `xyz:{T}`, 720 hours to 21:00 UTC Dec 14 | historical |
| Perp close price | Hyperliquid `candleSnapshot`, 1h candle 20:00-21:00 UTC | historical |
| Open interest, mark, live funding | Hyperliquid `metaAndAssetCtxs`, dex xyz | 23:24:09 UTC Dec 14 |
| Dividends | BMNR 8-K 0001493152-26-054131 EX-99.1 (Wayback copy): $0.01, record December 8, 2026. Yahoo dividend events, ten years, `https://query1.finance.yahoo.com/v8/finance/chart/{T}?range=10y&interval=1mo&events=div`, live-only, archived raw: BMNR ex 2025-12-08 and 2026-12-08 at $0.01; none for the other four | Yahoo 04:27 UTC Dec 15; none inside any expiry |

## Method

Fixed in [RULES.md](RULES.md). In short: for each expiry 25 to 95 days out, take the strike nearest spot and one on each side, all within 10% of spot, with two-sided call and put quotes. Parity bounds the forward between K + (C_bid − P_ask)·e^(rT) and K + (C_ask − P_bid)·e^(rT). The financing rate f = ln(F/S)/T, and the implied borrow b = r − f, where r is the bill at matched tenor (continuous). The expiry band is the median across strikes. The 30-day band interpolates the January 8 and January 15 bands. When the upper edge exceeds r, the American call's early exercise can push the true borrow above it, so the band is flagged.

## Results

**30-day borrow band and carry of a $1M short** (`borrow_carry_2026-12-14.csv`)

| Name | 30-day borrow band | Upper edge a bound? | Stock carry, 30 days (at upper edge / lower edge) | Perp funding, 30 days realized / forward | Funding, annualized | $1M as share of OI |
| --- | --- | --- | --- | --- | --- | --- |
| BMNR | −24.61% to 10.45% | no (flagged) | −$5,185 / $23,466 | $17,706 / $4,500 | 21.54% | 45.20% |
| MSTR | −13.28% to 3.74% | yes, fragile | $366 / $14,293 | $3,182 / $4,500 | 3.87% | 4.85% |
| COIN | −11.66% to 3.48% | yes, fragile | $578 / $12,982 | $6,844 / $6,662 | 8.33% | 14.17% |
| HOOD | −17.78% to 4.86% | no (flagged) | −$560 / $17,952 | $4,549 / $4,500 | 5.53% | 14.30% |
| CRCL | −23.13% to 4.78% | no (flagged) | −$491 / $22,274 | $5,108 / $4,500 | 6.21% | 2.10% |

The lower edges are negative for every name: the quoted spreads are too wide to bound the borrow from below beyond zero. Every strike and expiry band is in `borrow_strikes_2026-12-14.csv` and in the run output, with the January 8 and January 15 strikes behind each 30-day upper edge.

- **Perp margin:** a 2x isolated $1M perp short posts $500K that earns nothing on Hyperliquid; at SOFR that is $1,721 forgone over 30 days, shown on its own row and not netted.
- **Modal funding rate:** the most common hourly rate was 0.00000625 (× 8,760 = 5.475% a year), for 112 (BMNR) to 401 (HOOD) of the 720 hours. Rates also went negative: 89 (COIN) to 173 (MSTR) hours. MSTR's mean, 3.87% a year, sits below the modal rate.
- **Perp vs stock at the close:** the perps' last trade at 21:00 UTC was within 0.04% of spot for MSTR, COIN, HOOD and CRCL, and 0.681% above it for BMNR.

## Measured, then judgment

- *Measured:* bands, funding, open interest at 23:24 UTC, perp close prices. *Assumed:* full rebate at SOFR on stock proceeds; no margin, fee or prime-broker spread on either venue.
- *Judgment:* for MSTR and COIN, the stock short looks cheap to hold if the 3.74% and 3.48% edges hold, and they break at a 0.1% spot move. A hedger can put only $22,122 (BMNR) to $476,609 (CRCL) on a perp before reaching 1% of its open interest; stock capacity is unknown. On BMNR, longs paid shorts over the 30 days (21.54% a year) and the perp closed 0.681% above spot. Its forward rate at the read was back at the modal 0.00000625, so the realized figure overstates what a new short would earn.

## What would change the call

- A spot pin 0.1% higher flags MSTR and COIN.
- Funding leaving the modal rate, or open interest growing past $100M on a name (where $1M reaches the 1% cut).
- A dividend declared with an ex-date before March 19, 2027.

## Reproduce

```
python implied_borrow.py
```
Rebuilds every number from `archive/` and `reads_raw.jsonl` with no network, checks SHA256SUMS, writes `borrow_strikes_2026-12-14.csv`, `borrow_carry_2026-12-14.csv` and `results_2026-12-14.json`, and prints 177 PASS / 0 FAIL checks. Those include RULES.md's last two: the CSV recompute (each strike row's quotes against the archived chain row and its r_c, f and b from the parity formulas; each carry row's band, stock carry, realized funding and capacity share from the strike rows and its own columns; the other columns are covered only by the rebuild), and a second build from the archive gives byte-identical outputs. `clean_clone_rerun.txt` repeats the run from a fresh clone. `python implied_borrow.py proof` prints one worked strike per name. `python implied_borrow.py fetch` reads only the sources missing from `reads_raw.jsonl`. Python 3.9+, standard library only.
