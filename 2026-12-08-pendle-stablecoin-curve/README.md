# Pendle stablecoin fixed-rate curve vs Treasury bills and SOFR (Dec 8, 2026, 4:00 PM ET)

## Summary
- **TVL screen: 2 of the 6 pools are included, 4 are excluded.** The screen sizes a $100K reference trade against pool TVL: included at $1M or more (trade at most 10% of TVL), included on the secondary screen at $250K or more (at most 40%), excluded below that. PT-sUSDe ($3.74M TVL) passes; PT-sUSDS ($0.50M) passes the secondary screen only; the four PT-USDe pools ($10K to $44K, a $100K trade is 2.3x to 10.1x their TVL) are excluded and shown as indicative only.
- **PT-sUSDe fixes at the bill.** Feb 25, 2027 maturity: 4.40% annual effective, +0.3 bp over the interpolated bill (4.39%), +35.3 bp over SOFR.
- **PT-sUSDS fixes below bills.** May 27, 2027 maturity: 3.38%, -120.1 bp to the bill, -66.1 bp to SOFR.
- **The excluded USDe quotes slope upward,** 5.25% (Feb 2027) to 6.00% (Nov 2027), +84.8 to +124.8 bp over bills. At their TVL nobody could trade size there, so they are quotes, not a curve.
- **Fixed below floating in both included pools.** PT-sUSDe fixes 83 bp under sUSDe's floating yield as Pendle reports it (5.23%); PT-sUSDS 42 bp under 3.80%.
- **Use:** a treasury or contributor holding stablecoins can lock roughly the bill rate on-chain for 78 days through PT-sUSDe, paid in USDe, earning no spread over the bill for the Ethena and Pendle risk it takes. Nothing longer was priceable at $100K on this date. `build_pendle_curve.py --date YYYY-MM-DD` reruns the snapshot for another trading day; a Dec 7 rerun gave PT-sUSDe -0.7 bp and PT-sUSDS -119.9 bp to the bill. That run takes bills from Treasury's quotes near 3:30 PM ET, which differ from the TradingView closes by up to 1 bp, so -0.7 against +0.3 is not a measured move.

**Snapshot.** 4:00 PM ET (21:00 UTC), Tuesday, December 8, 2026. Pendle values are its hourly records stamped 21:00 UTC. Each bill yield is the last TradingView print at or before 4:00 PM ET; the print time is in the bills table. SOFR is the latest rate published before the close: the December 7 rate, published by the NY Fed at about 8:00 AM ET on December 8.

## Inputs: six pools (observed, Pendle hourly record at 21:00 UTC)
| Pool | Market address (Ethereum) | Expiry | Record stamp (UTC) | Implied APY | Underlying APY | TVL |
|---|---|---|---|---|---|---|
| PT-sUSDe Feb-2027 | `0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2` | 2027-02-25 | 2026-12-08T21:00 | 4.397% | 5.230% | $3,743,456 |
| PT-USDe Feb-2027 | `0xf1f53912c156a8c06927746cb20ba11ecec526ce` | 2027-02-28 | 2026-12-08T21:00 | 5.251% | 0 (no yield) | $34,014 |
| PT-sUSDS May-2027 | `0x50d24456ed009a1461a159a2b4dcd12adfe6a60b` | 2027-05-27 | 2026-12-08T21:00 | 3.383% | 3.800% | $499,737 |
| PT-USDe May-2027 | `0x00b0d4645233b74fd84f39ea3df52bd0202a1448` | 2027-05-31 | 2026-12-08T21:00 | 5.513% | 0 (no yield) | $15,238 |
| PT-USDe Aug-2027 | `0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9` | 2027-08-31 | 2026-12-08T21:00 | 5.848% | 0 (no yield) | $9,884 |
| PT-USDe Nov-2027 | `0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b` | 2027-11-30 | 2026-12-08T21:00 | 6.000% | 0 (no yield) | $44,022 |

## Inputs: bills and SOFR (observed)
| Bill | Days (nominal term) | Coupon-equivalent | Annual effective (computed) | Source | Last print |
|---|---|---|---|---|---|
| 8-week | 56 | 4.250% | 4.327% | TradingView TVC:US02MY | 4:00 PM ET |
| 13-week | 91 | 4.361% | 4.433% | TradingView TVC:US03MY | 12:00 PM ET |
| 17-week | 119 | 4.438% | 4.505% | TradingView TVC:US04MY | 3:00 PM ET |
| 26-week | 182 | 4.552% | 4.604% | TradingView TVC:US06MY | 3:00 PM ET |
| 52-week | 364 | 4.703% | 4.758% | TradingView TVC:US01Y | 4:00 PM ET |
| SOFR | overnight | 3.91% (effective Dec 7) | 4.044% | NY Fed | published Dec 8, 8:00 AM ET |

Check: these bill yields match Treasury's own December 8 coupon-equivalent bill rates within 1 bp at every term (-1.0, -0.9, -0.2, +0.2, +0.3 bp). Treasury's rates were published after the close, so they serve only as this check.

## Sources (full URLs; the script fetches every one except the TradingView bills, which it reads from the archived raw bars)
- Pendle hourly record, per pool: `https://api-v2.pendle.finance/core/v2/1/markets/<address>/historical-data?time_frame=hour&timestamp_start=2026-12-08T21:00:00.000Z&timestamp_end=2026-12-08T21:00:00.000Z&fields=impliedApy,underlyingApy,tvl`, for example https://api-v2.pendle.finance/core/v2/1/markets/0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2/historical-data?time_frame=hour&timestamp_start=2026-12-08T21:00:00.000Z&timestamp_end=2026-12-08T21:00:00.000Z&fields=impliedApy,underlyingApy,tvl
- Pendle market terms (expiry): `https://api-v2.pendle.finance/core/v1/1/markets/<address>`
- SOFR: https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2026-11-28&endDate=2026-12-08
- Treasury daily bill rates (check): https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv
- Bill yields: TradingView symbols TVC:US02MY, TVC:US03MY, TVC:US04MY, TVC:US06MY, TVC:US01Y. TradingView has no public API, so the raw 1-hour bars for Dec 8 are archived in `tradingview_bills_2026-12-08.json` and the script reads the closes from there.
- Every URL actually requested is saved per input in `pendle_curve_inputs_2026-12-08.json`.

## Method and assumptions
1. One basis for every yield: annual effective, ACT/365. Pendle's implied APY already is. Bills up to 26 weeks: (1 + y x d/365)^(365/d) - 1; the 52-week bill: (1 + y/2)^2 - 1. SOFR (ACT/360, overnight) compounded daily for a year: (1 + r/360)^365 - 1. **Assumption:** SOFR stays at 3.91% for the year.
2. **Assumption:** bills sit at their nominal terms (56, 91, 119, 182, 364 days), not the exact days left on each on-the-run bill. The bill rate at each PT maturity is linear interpolation in days between the two bracketing bills.
3. Spread = PT implied APY minus the interpolated bill APY, and minus SOFR APY, in basis points.
4. **Assumption:** the TVL screen above. TVL is Pendle's hourly figure for the pool; it equals Pendle's pool-liquidity field (USD) for the same hour to the cent (checked Dec 9, 01:00 UTC). The screen is a proxy for executable size; the script does not simulate a swap.
5. "Floating yield" is Pendle's `underlyingApy`. Pendle does not document its averaging window.

## Curve (computed from the inputs)
| Pool | Days | PT fixed yield | Floating yield | TVL | $100K as % of TVL | Bill (interp.) | Spread to bill | Spread to SOFR | Fixed minus floating | Screen |
|---|---|---|---|---|---|---|---|---|---|---|
| PT-sUSDe Feb-2027 | 78.1 | 4.40% | 5.23% | $3,743,456 | 2.7% | 4.39% | +0.3 bp | +35.3 bp | -83 bp | included |
| PT-USDe Feb-2027 | 81.1 | 5.25% | n/a | $34,014 | 294.0% | 4.40% | +84.8 bp | +120.7 bp | n/a | excluded (indicative only) |
| PT-sUSDS May-2027 | 169.1 | 3.38% | 3.80% | $499,737 | 20.0% | 4.58% | -120.1 bp | -66.1 bp | -42 bp | included (secondary screen only) |
| PT-USDe May-2027 | 173.1 | 5.51% | n/a | $15,238 | 656.3% | 4.59% | +92.3 bp | +146.9 bp | n/a | excluded (indicative only) |
| PT-USDe Aug-2027 | 265.1 | 5.85% | n/a | $9,884 | 1011.8% | 4.67% | +117.3 bp | +180.4 bp | n/a | excluded (indicative only) |
| PT-USDe Nov-2027 | 356.1 | 6.00% | n/a | $44,022 | 227.2% | 4.75% | +124.8 bp | +195.6 bp | n/a | excluded (indicative only) |

Bills yielded 28 to 71 bp more than SOFR (annual effective) this day, so each pool's spread to SOFR is 35 to 71 bp higher than its spread to the bill. USDe pays no yield itself, so PT-USDe has no fixed-versus-floating comparison. Of these six pools, only PT-sUSDe has depth; this note does not cover Pendle's other dollar pools.

## What the spread pays for (judgment, not measurement)
The spread levels and TVLs above are measured. Splitting a spread into its causes is my judgment:
- **Redemption asset.** A PT repays USDe or USDS at maturity, not dollars. The holder carries the chance that the stablecoin is below $1 then, and the backing behind it: USDe rests on hedged derivatives positions and exchange counterparties, USDS on Sky's collateral.
- **Smart contracts.** Pendle, plus Ethena or Sky underneath.
- **Exit liquidity.** Leaving before maturity means selling into the pool. The excluded USDe pools could not absorb a $100K sale, which fits their wider quoted spreads.
- **Why the included pools sit at or below the bill.** My reading: these pools serve on-chain dollar holders, many of whom may not hold bills directly, so their alternative is an on-chain rate such as sUSDS's own 3.80%. PTs are also posted as lending collateral, and that demand raises PT prices and lowers fixed yields. Fixed sitting below floating is consistent with buyers expecting the floating yields to fall before maturity.

## What would change this
- A USDe term pool above $1M TVL would turn the indicative slope into a real curve.
- If sUSDe's floating yield falls toward the bill, today's 83 bp fixed discount was fair; if it rises, the fixed rate was cheap.
- A stablecoin trading below $1 near an expiry reprices that PT directly.

## Reproduce
`python build_pendle_curve.py` (Python 3.9+, standard library only) rebuilds every table above from the APIs listed and the archived TradingView bars, and writes `pendle_curve_inputs_2026-12-08.json` (raw inputs with each URL) and `pendle_curve_2026-12-08.csv`. It prints 24 checks, all PASS: each Pendle record stamped 21:00 UTC; each TradingView bill within 3 bp of Treasury's coupon-equivalent rate; each maturity inside the bill range; each spread recomputing from the table; SOFR dated before the snapshot. `--date YYYY-MM-DD` runs any other trading day, taking bills from Treasury's daily coupon-equivalent rates (quotes near 3:30 PM ET) instead.

Update, Dec 9: `--bills treasury` reruns this snapshot from public data only, with Treasury's Dec 8 rates in place of the TradingView closes. It passes 19 checks, and every spread moves by 1.0 bp or less (PT-sUSDe goes from +0.3 to -0.7 bp; PT-sUSDS from -120.1 to -120.0 bp). The default run reads the archived bars and reproduces the files published on Dec 8 byte for byte.

Built with AI assistance (data gathering and scripting), checked by hand. Not a trade recommendation.
