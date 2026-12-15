# Maple syrupUSDC and syrupUSDT over Treasury bills: rules, fixed before the daily series is pulled or any result is computed

These rules are committed before the script pulls the 90 daily blocks before the close or computes any yield, spread, loss flag, queue history or uncovered share. The repository history shows this file first and the results commit after it.

## What was already known when the rules were written

The rules were not written blind. Before writing them we had read, from a keyless archive node:

- **Share price (convertToAssets of 1e6 shares, 6 decimals) at the latest block and 90 days before it** on the evening of December 14, 2026: syrupUSDC 1,198,072 and 1,183,243; syrupUSDT 1,157,209 and 1,143,322. That is roughly 5.1% and 4.9% a year over 90 days, before any bill comparison.
- **unrealizedLosses** on both pool managers: 0 at both of those blocks.
- **Pool composition at the latest block:** syrupUSDC total assets about $602.56M, of which the open-term loan manager $467.70M, the USTB strategy $95.04M, the Aave V3 strategy $37.82M, the DEX LP strategy $2.00M, and $99.99 of USDC in the pool itself. syrupUSDT about $210.52M: open-term loans $109.33M, Aave V3 strategy $85.00M, PYUSD strategy $15.00M, $1.19M of USDT in the pool. Both withdrawal queues were empty.
- **Strategy labels** from Maple's public address registry (below).
- **A test of the script's reads at the close block** (block 26631068, 20:59:59 UTC; the next block is at 21:00:11 UTC). syrupUSDC: share price 1.198055679162, exit price the same, total assets $602,585,282.22, cash in the pool $23,953.22, 7 strategies, empty queue, delegate cover $0. syrupUSDT: 1.157200833053, exit the same, $210,519,772.27, cash $1,186,873.03, 8 strategies, empty queue, delegate cover $0. Aave available liquidity: USDC $567.06M, USDT $618.07M. A second node returned the same share-price hex.

No daily series, realized yield over 7 or 30 days, bill or Aave comparison, queue history, exit time or uncovered share had been computed.

## Contracts (Ethereum mainnet)

From Maple's address registry, github.com/maple-labs/address-registry, `MapleAddressRegistryETH.md` at commit `dcfa876d95a2f2dd0158f0597f2882e324b5e876`. The archived copy is in this folder.

| | syrupUSDC | syrupUSDT |
| --- | --- | --- |
| Pool | 0x80ac24aA929eaF5013f6436cdA2a7ba190f5Cc0b | 0x356B8d89c1e1239Cbbb9dE4815c39A1474d5BA7D |
| PoolManager | 0x7aD5fFa5fdF509E30186F4609c2f6269f4B6158F | 0x0cdA32E08B48bFDDbc7eE96B44b09cf286F9E21a |
| WithdrawalManagerQueue | 0x1bc47a0Dd0FdaB96E9eF982fdf1F34DC6207cfE3 | 0x86eBDf902d800F2a82038290B6DBb2A5eE29eB8C |
| PoolDelegateCover | 0x9e62FE15d0E99cE2b30CE0D256e9Ab7b6893AfF5 | 0x610d99d86d48b385b2ed17a0063e53B5c98E15A1 |
| Asset | USDC 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | USDT 0xdAC17F958D2ee523a2206206994597C13D831ec7 |

Aave v3 Pool: 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2.

## Blocks

- **Close of day D:** 4:00 PM ET. That is 21:00 UTC from November 1, 2026 (EST) and 20:00 UTC before it (EDT).
- **Daily blocks:** for k = 0 to 90, the last Ethereum block with a timestamp at or before the close of December 14, 2026 minus k days. Weekends and holidays are included; the chain runs every day. Block k = 0 is the close block; k = 90 is the close of September 15, 2026.
- The script finds each block from a public timestamp-to-block hint, then checks on the node that the block's timestamp is at or before the close and the next block's is after it.

## Reads at every daily block

For each pool:
- `pool.convertToAssets(1e12)` and `pool.convertToExitAssets(1e12)`: the share price, and the price a withdrawing holder gets. The result divided by 1e12 is dollars per share; the large input keeps 12 decimals.
- `pool.totalSupply()`; `poolManager.totalAssets()`; `poolManager.unrealizedLosses()`.
- `asset.balanceOf(pool)`: cash in the pool.
- `poolManager.strategyListLength()`, then for each `strategyList(i)`: `assetsUnderManagement()` and `unrealizedLosses()`. A strategy address that is not in the registry is reported as "unlabelled".
- `withdrawalManager.queue()` (next and last request ids) and `withdrawalManager.totalShares()`: shares waiting to exit. Also `pool.balanceOf(withdrawalManager)` as a cross-check.
- `asset.balanceOf(PoolDelegateCover)`: the delegate's first-loss cover.

For Aave v3, for USDC and for USDT: `getReserveNormalizedIncome(asset)`; `getReserveData(asset)`, from which the reserve's aToken address is taken at that block and logged; and the asset balance of that aToken (available liquidity).

**Exit-time evidence:** the daily change in the queue's next and last request ids gives requests processed and created per day. The withdrawal manager's request-created and request-processed events over the 90 days, matched by request id, give the wait of each processed request. If those logs cannot be pulled from a keyless node, exit time is reported as not observable, with the error.

Every read is logged raw: label, block, block time, contract, calldata, raw hex. The daily reads go through Multicall3 (0xcA11bde05977b3631167028862bE2a173976CA11, `tryAggregate`), and each sub-call's returned bytes are logged as its raw hex. At the close block and at the 7-, 30- and 90-day-back blocks, the share price, `unrealizedLosses`, `totalShares` and Aave normalized income are also read as direct `eth_call`s that anyone can replay. Those reads go in a short file first; the daily bulk reads go in a separate file.

**Nodes and failures:** reads come from a keyless archive node, with a second as fallback. The close-block and 90-day-back share prices are read on both nodes. If the two differ, both values are reported and the check fails. A read that still fails after retries on both nodes stops the build and names the read. No value is filled in.

## Definitions

- **Share price p_k** = convertToAssets(1e12) / 1e12 at block k, in dollars.
- **Realized simple yield over n days** (n = 7, 30, 90) = (p_0 / p_n − 1) × 365 / n. This is share price only: SYRUP token rewards, Drips points and any other incentives are not included.
- **Loss flag:** any day where p_k is lower than p_(k+1), the day before. Also every block where `unrealizedLosses` is above 0 on the pool manager or on any strategy, or where the exit price is below the share price. **Loss record** = the count of flagged days and blocks in the 90 days, and the largest single-day decline.
- **Bill at matched tenor:** Treasury's Daily Treasury Bill Rates, coupon-equivalent, from the latest row dated before the window's start date (a row is published after its own day's close). The 7- and 30-day windows use the 4-week bill; the 7-day window's tenor mismatch is flagged. The 90-day window uses the 13-week bill. **Spread** = realized yield minus that bill, in basis points.
- **Aave v3 realized supply yield** over the same window = (I_0 / I_n − 1) × 365 / n, with I the normalized income. syrupUSDC is compared with Aave USDC and syrupUSDT with Aave USDT. Aave USDC is also shown for syrupUSDT, as the card asks.
- **Cash share** = asset.balanceOf(pool) / totalAssets. It is reported at the close and as the minimum and median over the 91 blocks.
- **Queue depth** = withdrawalManager.totalShares() × the exit price, in dollars and as a share of totalAssets. **Deepest exit queue** = the largest across the 91 blocks, with its date. Pending requests = last − next + 1 when last ≥ next, else 0. One block a day can miss a queue that builds and clears within the day; the memo says so.
- **Requests per day:** the change in the last request id from one daily block to the next is the number created; the change in the next request id is the number processed.
- **Exit time:** for each request processed in the 90 days, the time from its created event to its processed event. Reported as the median and the maximum, with the count.
- **First-loss cover** = the PoolDelegateCover balance, in dollars and as a share of totalAssets. If it is near zero, the memo says depositors stand first in line for any loss.

## Liquidity tiers, from the registry labels

- **T0, cash:** asset.balanceOf(pool).
- **T1, Aave V3 strategy:** its assetsUnderManagement, capped at Aave's available liquidity for the asset at that block.
- **T2, cash-equivalent strategies:** USTB, PYUSD and USDtb. Counting these as redeemable within 30 days is an assumption about issuer terms. It was not tested on-chain.
- **T3, market strategies:** DEX LP, Basis, DeFi. Not counted as 30-day liquidity.
- **T4, loans:** the open-term loan manager. Not counted. Loan notice periods were not read; calling loans could free more cash than this rule assumes.

## The 30-day uncovered share (an assumption, labelled as one)

This measures delay, not a price loss: the part of a claim that the pool's liquid tiers would not cover within 30 days if loans are not called. A price loss would show as the exit price falling below the share price, and that gap is reported separately.

At the close block, for each pool:

- **Tier ladder:** T0, T0 + T1 and T0 + T1 + T2, each in dollars and as a share of totalAssets. L = T0 + T1 + T2.
- **Ahead in line, Q,** in four cases:
  - the queue at the close;
  - the deepest queue in the 91 days;
  - 10% of totalAssets exiting first;
  - 25% of totalAssets exiting first.
- **Holder size E** = $1M, $10M, $50M and $100M.
- **Covered fraction** c = min(1, max(0, (L − Q) / E)). **Uncovered share = 1 − c,** for every Q case and E, under each rung of the ladder.

The memo keeps three things apart:
1. what was observed: losses, queues, requests per day, exit times, cash, cover;
2. what is assumed: T2 redeemable within 30 days, loans not called;
3. the uncovered shares those assumptions produce.

The memo states the card's 30-day haircut as this uncovered share: a treasury that counts the holding as cash available within 30 days excludes that share. It is a liquidity haircut, not a price haircut. The memo's headline gives two figures side by side: the queue at the close with the full ladder (L), and 25% of totalAssets exiting first with T0 + T1 only. The other cases are shown beside them.

## Checks the script must print (PASS/FAIL)

- Each daily block is the last block at or before its close: its timestamp is at or before the close and the next block's is after it.
- Total assets reconcile: the sum of the strategies' AUM plus pool cash equals poolManager.totalAssets within $1 at the close block.
- pool.balanceOf(withdrawalManager) is at least totalShares at every block. The difference is reported: processed manual-withdrawal shares can stay in the manager.
- The 90-day yield recomputes from the two logged raw reads.
- A second keyless archive node returns the same raw hex for the close-block and 90-day-back share-price reads.
- Every input file's sha256 matches SHA256SUMS.
- Two runs from the archive produce byte-identical outputs.
