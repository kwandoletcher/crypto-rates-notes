# crypto-rates-notes

Credit and rates notes on crypto-linked instruments: stablecoin fixed rates, tokenized Treasury funds, crypto-linked preferreds and converts.

Each folder is one dated snapshot at a stated close. It holds the note (`README.md`), the script that rebuilds every number from public data, and the raw inputs it fetched.

| Date | Note |
|---|---|
| 2026-12-08 | [Pendle stablecoin fixed-rate curve vs Treasury bills and SOFR](2026-12-08-pendle-stablecoin-curve/) |
| 2026-12-08 | [Tokenized T-bill funds vs Aave and Compound dollar lending, net of fees, with a treasury decision](2026-12-08-tbill-funds-vs-lending/) |
| 2026-12-08 | [Sky stUSDS withdrawal gate: stUSDS and sUSDS vs the 3-month bill, and what frees stUSDS cash](2026-12-08-sky-stusds-withdrawal-gate/) |
| 2026-12-09 | [Which published dollar yields a network treasury can mark from: marks, haircuts and rejects for 14 instruments](2026-12-09-treasury-yield-marks/) |
| 2026-12-09 | [Joint USDC exit from Morpho's Steakhouse Prime USDC and Gauntlet USDC Prime vaults: shared markets counted once](2026-12-09-morpho-joint-exit-liquidity/) |
| 2026-12-10 | [Aave v3 USDC, Spark Lend USDC and Sky sUSDS net of Nexus Mutual cover vs the 3-month bill, and what a withdrawal freeze gets](2026-12-10-nexus-cover-net-yields/) |
| 2026-12-10 | [Coinbase (COIN) and Interactive Brokers (IBKR) default hazard from deep puts: bounds, gate counts and BTC/ETH netting](2026-12-10-coin-ibkr-put-hazard-bounds/) |
| 2026-12-11 | [xyz:BMNR as BMNRC's hedge leg: funding carry vs MSTR and COIN, displayed depth at the close, the 15 bp basis gate and keeper costs](2026-12-11-bmnr-hedge-carry-depth/) |
| 2026-12-11 | [BMNRC pro-forma replay, Sep 4 to Dec 11: carry vs the bill and the 25% liquidation gate at 1.5x, 2x and 3x, rules committed first](2026-12-11-bmnrc-replay/) |
| 2026-12-11 | [Treasury NAVCoin instant-redemption sleeve vs OUSG, USTB, USYC and BUIDL: what the white paper's 10-25 bp spread band covers](2026-12-11-navcoin-sleeve-carry/) |
| 2026-12-11 | [The free option in Post Fiat's NAVCoin reserve-redemption facility: price age, reservation windows and Hi/Ho haircuts for BTC, ETH, XRP and USDT](2026-12-11-navcoin-facility-option/) |
| 2026-12-11 | [A666's Aave v3 Arbitrum leg: USDC financing cost vs the bill, ETH liquidation distance over 127 closes, and a $1M/$10M/$50M size curve](2026-12-11-a666-aave-leg/) |
| 2026-12-14 | [NAVCoin reserve checker: a rerunnable epoch check of leverage, the white paper's composition gate and the facility timing option, reconciled to A666 epoch 8](2026-12-14-navcoin-reserve-checker/) |
| 2026-12-14 | [A666 NAVCoin counterparty-exposure split, epochs 7 and 8: 99.80% of the proven reserve reproduced from keyless public reads, 62.80% in one Hyperliquid account](2026-12-14-a666-counterparty-split/) |
| 2026-12-14 | [A666 hedge-book carry at epoch-8 sizes: Hyperliquid funding on five shorts, NEAR staking and Aave vs the bill, 1,170 bp of NAV a year over 30 days, matched to the account's own funding ledger](2026-12-14-a666-hedge-carry/) |
| 2026-12-14 | [XMR1, the bridged Monero token on Hyperliquid spot: a 0.86-2.90% peg-based haircut against the 99.83% price loss of the Nov 20 break, A666's exposure path, and a jump-risk term for NAVCoin profiles](2026-12-14-xmr1-break/) |
| 2026-12-11 | [Deribit BTC and ETH futures carry against Treasury bills by tenor: after fees no tenor beats the bill (best BTC-24SEP27 at -145 bp), with liquidation rallies for a $1M coin-margined short](2026-12-11-deribit-carry/) |
| 2026-12-11 | [Hyperliquid bridged-token peg haircut screen: rules fixed first (c3825e7); UBTC, UETH, USOL Tier A at 1.0%, XMR2 Tier B at 10.5%, and the pre-break XMR1 control not flagged (Tier B, 6.0%)](2026-12-11-bridged-haircut/) |
| 2026-12-11 | [Pendle dollar-stablecoin PT spreads over bills by issuer: sUSDe +13 bp but under the bill after a $250K buy; sUSDfr +1702 bp, +532 bp above realized yield; reUSDe cannot fill $250K](2026-12-11-pendle-spreads/) |
| 2026-12-15 | [Post Fiat's basis NAVCoin policy counted a Solana stake account twice: fix and tests in postfiatl1v2#757, with a before/after replay on a mainnet stake account (staked leg 11.79 to 5.89 SOL; a 1:1 hedge now passes its band)](2026-12-15-basis-policy-fix/) |
| 2026-12-14 | [Maple syrupUSDC and syrupUSDT over bills, 90 days to the close block: +99.7 bp and +84.4 bp, no losses, no first-loss cover, median exit 3.4 minutes, and the 30-day liquidity haircut if 25% of assets leave first](2026-12-14-maple-credit/) |
| 2026-12-14 | [Shorting BMNR, MSTR, COIN, HOOD or CRCL: option-implied stock borrow bands vs Hyperliquid xyz perp funding at the close; MSTR and COIN bounded at 3.74% and 3.48% but flagged at spot +0.1%, and no perp has room for $1M](2026-12-14-implied-borrow/) |
| 2026-12-14 | [What the white paper's 50/5 bp primary spread earns at real bill-fund turnover on Ethereum, 365 days: OUSG 84.75 bp, BUIDL 39.35 bp, USTB 33.72 bp and USYC 14.27 bp of assets a year on holder flows (upper bounds 384.02 and 108.36 bp, about 76% unclassified), and the assets needed to cover $36K to $500K of yearly costs](2026-12-14-navcoin-spread-turnover/) |
| 2026-12-15 | [BMNRC with two-sided margin reset bands vs the one-sided gate, Sep 4 to Dec 14: under rules fixed first, the 20% band recovers +284.4 bp a year of funding after fees and stock costs, but came within 18.46% of liquidation](2026-12-15-bmnrc-reset-bands/) |
| 2026-12-15 | [Post Fiat NAV reserve-proof kit: a guard so Aave v3 and Hyperliquid legs, valued in USD at 1e8, are refused under any other valuation_scale (at 1e6, $2 of collateral would count as $200); tests and CI transcript](2026-12-15-nav-valuation-scale-guard/) |
| 2026-12-15 | [wA666's Uniswap v4 pool 43.50% under its published NAV at the Dec 14 close: all 90 swaps recomputed exactly from the pool's logs, our PASS verdict on review item E1, and the exit haircut by size (45.03% at 100 wA666)](2026-12-15-wa666-pool-discount/) |
| 2026-12-16 | [pfUSDC exit check: a gate that fails when Circle has blacklisted the vault or paused USDC (Post Fiat nav-proof-watch, issue #774, PR #777), with tests, fork CI and pinned mainnet reads](2026-12-16-pfusdc-freeze-gate/) |
| 2026-12-16 | [WS10 issuer haircuts and concentration limits as numbers: a calculator using the chain's counted-value formula; if WS10 applied to it, the pfUSDC vault alone would count at a 5025 bp haircut on a single pass of the limits and at 0 at the fixed point, with tier fixtures and four reserve cases](2026-12-16-ws10-haircut-calculator/) |
| 2026-12-16 | [wA666 under Post Fiat's market policy (what-if, example parameters): market_policy.rs ported to Python and checked against its seven pure tests, run on each 14-day window of the pool to the Dec 14 close; under the replay's 100 bps slippage gate there is no automatic cap, and on the node's recompute path the response sits at its 2,500 bps cap in all 10 windows with depth binding ($368.56 to $756.51 on Dec 14 at our v4 depth input)](2026-12-16-wa666-market-policy-windows/) |
| 2026-12-16 | [NAV reserve proof check through arkworks instead of sp1-verifier's substrate-bn: Post Fiat's own fee benchmark puts nav_reserve at 184.25 -> 1.354 ms on a desktop and 333.37 -> 2.414 ms on a GitHub runner, with a canonical-encoding guard that matched sp1-verifier on every differential case; patch, logs, CI copy and the dependency cost (23 crates, one new cargo-deny error)](2026-12-16-nav-reserve-groth16-arkworks/) |
| 2026-12-17 | [pfUSDC exit check, follow-up: a vault the USDC issuer has frozen now counts 0% as exit backing, with its on-chain balance kept and labelled (PR #777 commit 6866f78), plus the review's test gaps; fork CI before and after, the tool's own output before and after, and pinned reads of the vault and a blacklisted control holding 62,019 USDC](2026-12-17-counted-exit-backing/) |

Built with AI assistance and checked by hand. Not trade recommendations.
