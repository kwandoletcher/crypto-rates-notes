# xyz:BMNR as BMNRC's hedge: carry, displayed depth and keeper costs at the December 11, 2026 close

## Decision
- **Ticket size:** the close book holds $8,000 of bids within 25 bp of mid. A BMNRC mint whose hedge sells all of it averages 19.3 bp from mid; buying the same dollar amount back averages 9.8 bp. With the tier-0 taker fee both ways the perpetual's round trip is 47.2 bp, repaid by 10.2 days of 30-day funding (16.95%/yr) or 7.7 days of 90-day funding (22.28%/yr). The largest listed ticket whose entry averages within 25 bp is $10,000.
- **Timing:** the book 2 s after the bell was the thinnest of the 4 reads: $8,000 of bids within 25 bp, spread 18.6 bp, against $49,752, spread 2.7 bp, at close -10 min; $33,946, spread 8.8 bp, at close +10 min; $49,522, spread 7.9 bp, at close +30 min. The ticket above is sized on the close book; on this day a hedge placed away from the bell met up to 6.2x the bid depth within 25 bp (one day, measured).
- **The post's $10 million order** is 4.5x xyz:BMNR open interest ($2,206,575) and 341x the bid depth within 50 bp ($29,299). The whole displayed bid book ($53,022) covers 0.5% of it. The venue's published OI cap for xyz:BMNR is 25,000,000; if that is dollars, as its scale suggests, depth and not the cap limits a hedge of that size.
- **15 bp basis gate:** PASS at the close (see Results).
- **Public pool:** the wBMNRC/USDC Uniswap v4 pool holds $764 at the pool price (not NAV) in one position between 0.9891 and 1.0100 USDC per wBMNRC, priced 1.0018 at the close block. No listed ticket fits through it.
- **Constraints:** one close; displayed depth only (20 levels a side); public cost parts only. Bridge-proof and Felix stock-leg costs are unsourced and left out of every total.

## Who uses it
A network treasury sizing a BMNRC mint, to set the ticket size the hedge can carry and the days of carry that repay the perpetual's entry and exit. A keeper sizing inventory against the same book.

## Snapshot
| read | Hyperliquid book time (UTC) | mid | spread bp | bid <=10/25/50 bp | ask <=10/25/50 bp | displayed bid / ask |
|---|---|---|---|---|---|---|
| close -10 min | 2026-12-11 20:49:59 | 11.3145 | 2.7 | $29,816 / $49,752 / $166,020 | $3,000 / $40,540 / $156,965 | $183,657 / $177,641 |
| close +2 s | 2026-12-11 21:00:02 | 11.3075 | 18.6 | $1,000 / $8,000 / $29,299 | $5,000 / $36,078 / $37,078 | $53,022 / $55,868 |
| close +10 min | 2026-12-11 21:09:59 | 11.3750 | 8.8 | $12,000 / $33,946 / $49,963 | $16,000 / $38,551 / $55,966 | $80,071 / $76,981 |
| close +30 min | 2026-12-11 21:29:59 | 11.3585 | 7.9 | $29,982 / $49,522 / $66,939 | $4,946 / $29,246 / $48,960 | $185,151 / $159,999 |

## Not observable at the close (flagged, not filled in)
- **Bridge-proof cost:** unsourced. Not in the NAVCoin economics post, the Hyperliquid docs or the postfiatl1v2 handoffs we read.
- **Felix stock-leg cost and Felix's BMNR price:** unsourced. The Nasdaq close stands in for the stock price in the basis test.
- **BMNRC's own Hyperliquid account:** not published. This note prices the venue BMNRC uses, not BMNRC's position.
- **Depth beyond 20 displayed levels a side:** Hyperliquid's l2Book returns 20 levels; the 4-significant-figure book (coarser buckets) shows $151,483 of bids to 456 bp.

## Inputs
| input | source | when |
|---|---|---|
| xyz:BMNR book; BMNR, MSTR, COIN open interest, mark, oracle | `POST https://api.hyperliquid.xyz/info` l2Book, metaAndAssetCtxs (dex xyz) | close -10 min, +2 s, +10 min, +30 min |
| hourly funding, 1h and 1-min candles | same endpoint, fundingHistory and candleSnapshot | pulled close +32 min |
| fee schedule, HIP-3 fee formula, funding interest rate | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md, .../trading/funding.md | read before and after the close |
| dex list, funding multiplier, OI caps, every dex's markets | info perpDexs, perpDexLimits, metaAndAssetCtxs per dex | read before and after the close |
| BMNR close: Nasdaq quote record close | https://api.nasdaq.com/api/quote/BMNR/historical and /info | read after the close |
| wBMNRC/USDC pool state, wBMNRC supply, logs | Ethereum eth_call at block 26609525 (StateView https://etherscan.io/address/0x7ffe42c4a5deea5b0fec41c94c136cf115597227, wBMNRC https://etherscan.io/address/0x8804b6f3a842acf291e57235efda1812e515174b) | close block |
| ETH-USD for gas | https://api.exchange.coinbase.com/products/ETH-USD/candles (1h candle ending at the close) | close |
| BMNRC structure and entry gates | https://github.com/postfiatorg/postfiatl1v2/blob/5d522dc0f3a201e432d5efbc834754764f28c070/docs/handoffs/2026-10-01___nazgul__navcoin_create_and_swap_build_phase0_and_bmnrc_opening.md | pinned commit |
| keeper cost list, $10 million order | https://postfiat.org/blog/economics-of-the-navcoin/ | retrieved 2026-12-11 |

## Terms quoted (retrieved 2026-12-11)
- NAVCoin economics post: "Its cost includes fees, position execution, gas, a bridge proof and exposure during about 30 minutes of settlement. Those costs define the keeper's economic trading band." "A $10 million order need not pass through a $2 million public pool." "Capacity comes from the strategy's markets."
- postfiatl1v2 handoff (2026-10-01): "The first real NAVCoin, BMNRC (long BMNR stock on Felix, short `xyz:BMNR` on Hyperliquid), is being opened tonight with Post Fiat's own money." "One $400 fee-inclusive Felix ticket is hedged isolated at 2x. Entry gates: basis ≤ 15 bps and liquidation distance ≥ 25%."
- Hyperliquid fees.md: "When growth mode is activated for an HIP-3 perp, protocol fees, rebates, volume contributions, and L1 user rate limit contributions are reduced by 90%." Its feeRates() code scales an HIP-3 taker fee by `deployerFeeScale * 2` when the scale is 1 or more.
- Hyperliquid funding.md: "interest rate component is predetermined at 0.01% every 8 hours, which is 0.00125% every hour".

## Method
- **Carry:** mean of hourly fundingRate over the 720 (30-day) and 2,160 (90-day) hours ending at the close, x 8,760, simple. Positive pays the short. The interest-rate baseline is the 0.00125%/h interest rate x the xyz funding multiplier; funding equals it when the premium is small, and goes below it (even negative) when it is not.
- **Depth:** mid = (best bid + best ask)/2 on the full-precision book; band notional = sum of px x sz for levels within 10, 25 or 50 bp of mid. Open interest = openInterest x oraclePx.
- **Execution:** walk the close +2 s book for each ticket (bids for the short's entry, asks for its exit); slippage = VWAP vs mid, so it includes half the spread. Round trip = entry + exit + 2 x tier-0 taker fee.
- **Fees:** tier-0 base taker from fees.md x the HIP-3 scale from feeRates() (deployerFeeScale and growthMode from the archived market list). Tier 6 shown as the low end; the keeper's own tier is unknown.
- **Gas:** close block's base fee x the median gas used by the pool's own swaps x Coinbase ETH-USD. Tip excluded.
- **30-minute exposure:** |30-minute log move| of the perp over the 24 h of 1-minute candles before the close; hourly moves since listing as the long-run check; the hourly change in Hyperliquid's funding premium as the basis risk of a hedged book.
- **Basis gate:** the handoff gives no price definition, so mark, oracle and book mid at close +2 s are each tested against each archived Nasdaq close figure. PASS if every test is within 15 bp, FAIL if none is, otherwise STRADDLES.
- **Pool:** last Ethereum block at or before the close; StateView getSlot0 and getLiquidity; the single position's range from its ModifyLiquidity log; token amounts from liquidity and range.

## Results
| perp | 30-day carry | 30-day median | 30-day hours negative | 90-day carry | 90-day median |
|---|---|---|---|---|---|
| xyz:BMNR | 16.95% | 20.41% | 15.4% | 22.28% | 23.22% |
| xyz:MSTR | 1.34% | 5.47% | 22.8% | 8.46% | 6.32% |
| xyz:COIN | 5.74% | 5.47% | 14.3% | 7.61% | 5.47% |

Interest-rate baseline: 5.475%/yr (not a floor). Open interest at close +2 s: xyz:BMNR $2,206,575, xyz:MSTR $21,106,286, xyz:COIN $8,337,451.

| ticket | entry, average bp from mid | exit, average bp from mid | perp round trip bp | days of 30-day carry | days of 90-day carry |
|---|---|---|---|---|---|
| $10,000 | 20.6 | 10.1 | 48.7 | 10.5 | 8.0 |
| $25,000 | 25.2 | 13.2 | 56.4 | 12.2 | 9.2 |
| $50,000 | 107.2 | 58.0 | 183.2 | 39.5 | 30.0 |
| $100,000 | exceeds the displayed book | | | | |
| $250,000 | exceeds the displayed book | | | | |
| $1,000,000 | exceeds the displayed book | | | | |
| $10,000,000 | exceeds the displayed book | | | | |

- **Fees:** xyz:BMNR taker 0.090% (tier 0) to 0.048% (tier 6); pool swap fee 0.0625%; gas $0.02 per Ethereum swap at 0.055 gwei and ETH $1,435.64.
- **30-minute exposure:** p50 37 bp, p95 163 bp, max 488 bp over the last 24 h; hourly p95 since listing 198 bp; realized close +2 s to +30 min +53 bp; hourly premium change p95 33.3 bp.
- **Basis gate:** mark vs Nasdaq quote record close +0.0 bp; oracle vs Nasdaq quote record close +0.0 bp; book mid vs Nasdaq quote record close +2.2 bp. Result PASS; one cent on the close is 8.8 bp.
- **Pool:** price 1.001800; liquidity 72,931,092,354; 298.169261 wBMNRC + 465.616922 USDC; wBMNRC supply 565.585238; last wBMNRC move in or out of the PoolManager at block 26107816.

## Measured and judged
- **Measured:** every figure above, printed by the script from archived reads.
- **Judged:** the 25 bp entry limit used for the ticket size; tier-0 fees as the base case; the Nasdaq close as the stand-in for Felix's BMNR price; hourly premium changes as the hedged book's 30-minute basis risk.

## Limitations
- One close and displayed depth only; hidden or off-book liquidity is not seen.
- Bridge-proof and Felix costs are unsourced, so every total here is a floor on the keeper's round trip.
- BMNRC's own account and position size are not published; the note sizes the venue, not BMNRC.

## What would change the call
- Deeper books or a second venue with BMNR open interest raises the ticket size.
- Funding turning negative for a week or more removes the carry that repays the round trip.
- A published bridge-proof or Felix cost adds to every round-trip figure.

## Reproduce
`python build_bmnr_carry_depth.py build --date 2026-12-11` rebuilds every figure offline from the archived files; `python build_bmnr_carry_depth.py chain --date 2026-12-11` re-reads the Ethereum and Coinbase inputs. Standard library only, no keys. RAW_PROOF.md gives curl replays for the pool, funding and Nasdaq reads.
