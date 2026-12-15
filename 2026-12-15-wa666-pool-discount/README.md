# Why wA666 trades 43.50% under its published NAV: every event in its Uniswap v4 pool replayed to the December 14, 2026 close (review item E1)

**Our verdict on E1: PASS. The swap history explains the gap.** Item E1 of Post Fiat's NAVCoin review checklist asks why A666's pool trades near $0.66 against a NAV near $1.167, and passes when "the swap history explains it". Only Post Fiat can tick its own checklist; this folder is the evidence.

- The A666 deployer seeded the pool once, at 1.000000, with 3,000 USDC and 3,000 wA666 spread over the full price range. Nobody re-centred it. The only other liquidity was a 10-tick position one address added and removed inside block 25627715, around a single swap.
- After that, 90 swaps set the price. `trace_pool.py` recomputes each one from the pool state before it, with an exact integer port of Uniswap v4's swap math. All 90 match the event's amounts, price, liquidity and tick, and the last one lands on the pool's state at the close block.
- At the close the pool prices wA666 at **0.659514 USDC**, **43.50% under** the latest published NAV of 1.16736912 (epoch 9). Nothing in the pool tracks NAV: the price moves only when someone trades.

**For a network treasury marking wA666: use pool exit value, not NAV, for any size the redemption route cannot take.** The route that could arbitrage the gap showed 101.00 A666 available to redeem and 140.34 PFUSDC of settlement reserve as published on Nov 10; no later route state is public. At the close state, selling 100 wA666 into the pool returns 0.641741 USDC each, 45.03% under NAV; selling 1,000 returns 0.518760 each, 55.56% under. Lifting the pool to NAV takes 805.03 USDC before fees (805.54 with the 625-pip swap fee).

Who uses this: a network treasury or route operator setting the haircut between NAV and pool exit value for wA666, and Post Fiat reviewers working through checklist item E1.

## Snapshot at the close

| | Value |
|---|---|
| Close | December 14, 2026 4:00 PM ET (21:00:00 UTC); block 26631068 at 20:59:59 UTC, next block 21:00:11 UTC |
| Pool | wA666/USDC, Uniswap v4, id `0xc5f1e4b5…6e98`, LP fee 500 pips, tick spacing 10, no hooks |
| Pool state at the close (StateView) | sqrtPriceX96 97559049861188350126961679067, tick 4162, liquidity 3,000,000,000, protocolFee 512125 (125 pips each way) |
| Price | 0.659514 USDC per wA666 |
| Latest published NAV | 1.16736912 (epoch 9, finalized by Nov 10, 19:50 UTC) |
| Premium to NAV | -43.50% |
| Events, July 27 to the close | 1 Initialize, 1 protocol-fee update, 3 liquidity events, 90 swaps, 0 donations |
| wA666 in the PoolManager | 3,738.695766 = this pool's ledger 3,697.464414 + side-pool ledgers 2.505062 and 0.000001 + ERC-6909 claims 38.726289, to the atom |

## What was not observable at the close

- **A666's NAV at the close.** Task Node's public profile endpoint answers "NAVCoin not found" for a666 (the response is archived in `reads_key.jsonl`). The latest NAV Post Fiat publishes is epoch 9, 1.16736912, in the Nov 10 routes fixture. Every gap figure here is measured against that and the other published epochs; none is backfilled.
- **When epochs 2 to 7 were set.** The fixture gives Post Fiat chain heights, not times. Epoch 1 is the July 27 opening at 1.0, epoch 8 (1.03523693) is already final in the Sep 7 route record, and epoch 9 is final by the Nov 10 observation. Epochs 2 to 7 fall between and are not dated, so no gap is computed "at the time" for them.

## Inputs

| Input | Source | Pinned at |
|---|---|---|
| Pool events (Initialize, ModifyLiquidity, Swap, Donate, ProtocolFeeUpdated) for five pools | [Routescan keyless logs API](https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api) on the [PoolManager](https://etherscan.io/address/0x000000000004444c5dc75cB358380D2e3dE08A90) | blocks from each pool's Initialize to 26631068 |
| The same events, second source | [Tenderly public node](https://gateway.tenderly.co/public/mainnet) `eth_getLogs`, every 1,500-block range from 25626970 to 26631068 | same |
| Third source for 13 of the 25 pool/event queries | [Blockscout keyless logs API](https://eth.blockscout.com/api) (its keyless quota ran out after 13; the rest come from the two sources above) | same |
| ERC-6909 claims on each token held inside the PoolManager | Routescan logs (`Transfer(address,address,address,uint256,uint256)`, id = token), then each holder's `balanceOf` at the close | 26631068 |
| Pool state at the close and at the Nov 10 fixture block | [StateView](https://etherscan.io/address/0x7fFE42C4a5DEeA5b0feC41C94C136Cf115597227) `getSlot0`, `getLiquidity` | 26631068; 26386714 and 26386715 |
| Token balances, supplies, ERC-6909 claims | [wA666](https://etherscan.io/address/0xeE4C92eDB03efdD9B519339edc19ad70C69A9bE5), [wBMNRC](https://etherscan.io/address/0x8804b6f3a842acf291e57235efda1812e515174b), [wB24](https://etherscan.io/address/0x540FDa223a2198690d31920a921A0b9DfF335dbF), PoolManager `balanceOf(address,uint256)` | 26631068 |
| Swap senders | `eth_getTransactionByHash` for every event transaction | n/a |
| A666 NAV per epoch, redemption route state | [`tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json`](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json) | upstream `2449b30` |
| Pool key, seed block, deployer | [`deployments/a666-mainnet-20260727/ethereum/pool-state.json`](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/deployments/a666-mainnet-20260727/ethereum/pool-state.json) | upstream `2449b30` |
| Epoch 8 dating | [`deployments/a666-source-route-20260907/canary-rpc.json`](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/deployments/a666-source-route-20260907/canary-rpc.json) | upstream `2449b30` |
| wB24 NAV, pool and operator | [Nov 17 B24 handoff](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md), [`ops/b24-live/launch_pool.py`](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/ops/b24-live/launch_pool.py) | upstream `2449b30` |
| The E1 item | [`docs/review/navcoin-second-set-of-eyes-checklist-20261116.md`](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/docs/review/navcoin-second-set-of-eyes-checklist-20261116.md#L82) line 82 | upstream `2449b30` |

`upstream/` holds byte-for-byte copies of `pool-state.json`, the routes fixture and `canary-rpc.json`, with the repository's LICENSE (MIT OR Apache-2.0, Copyright (c) PostFiat contributors). The checklist, the B24 handoff and `launch_pool.py` also carry Post Fiat's internal operations details, so for those it keeps only the numbered lines this note uses, with each full file's SHA-256. The build checks every copy and excerpt against the hash recorded at pull time; `python trace_pool.py replay` refetches the full files and checks the hashes and lines again. Every node and API response is archived raw in `reads_key.jsonl` and `sweep_tenderly.jsonl.gz`, with its URL, request body and pull time.

## Terms as published

- Checklist line 82, item E1: the question is A666's pool at $0.66 against a NAV of $1.167; it passes when "The swap history explains it".
- `pool-state.json`: currency0 USDC, currency1 wA666, fee 500, tick spacing 10, hooks zero; initialized in block 25626970 at sqrtPriceX96 2^96 (price 1.0); deployer `0x1455Bd7FBfBF92a171eF36025E13959E3b0ad8c0`.
- Nov 17 B24 handoff, lines 137-139: wB24 returns are paused, so "Someone who buys wB24 in the pool can only sell it back to the pool."

## Method

1. **Find every event.** For each pool, pull Initialize, ModifyLiquidity, Swap, Donate and ProtocolFeeUpdated logs from Routescan, and separately sweep the Tenderly node in 1,500-block ranges for the same five topics and pool ids. The two sets must be identical, log for log.
2. **Replay.** Start from the Initialize price and apply each event in block and log order with an exact port of v4's TickMath, SqrtPriceMath, SwapMath and TickBitmap, including fee growth, tick crossings and the protocol-fee split. For each Swap, try exact input, exact output and a price-limited swap; one must reproduce the event's amounts, sqrtPrice, liquidity and tick exactly.
3. **Reconcile.** The final state must equal StateView at the close block. The tokens each pool's events moved into the PoolManager must equal its live positions' claims plus accrued protocol fees. The PoolManager's balance of each token at the close must equal the ledgers of every v4 pool holding it plus outstanding ERC-6909 claims. For wA666 that means two side pools found by searching Initialize logs for wA666, and one claim mint of 38.726289 wA666 in block 25627692.
4. **Price the gap.** From the close state, simulate the USDC swap that lifts the price to each published NAV, and the sales of 10 to 2,000 wA666, with the same code.
5. **Label.** Only addresses Post Fiat's repository publishes carry a label: the A666 deployer and the B24 operator.

The Swap event's `fee` word shows 625 pips on every wA666 swap. Uniswap's protocol fee switched on for this pool in block 25627002, before the first swap, at 125 pips each way. v4 then charges 125 + 500 - 125·500/10^6 = 625 pips, so a trader pays 0.0625%, not the 0.05% LP fee alone.

## Results

### Timeline of the wA666/USDC pool

| When (UTC) | Block | What happened | Price after |
|---|---:|---|---:|
| Jul 27 21:55 | 25626970 | Initialized at 1.0 (`pool-state.json`) | 1.000000 |
| Jul 27 22:01 | 25627002 | Protocol fee set to 125 pips each way | 1.000000 |
| Jul 28 00:17 | 25627679 | Deployer seeds 3,000 USDC + 3,000 wA666, full range | 1.000000 |
| Jul 28 00:23 | 25627708 | Buyers lift the price to its high | 4.116235 |
| Jul 28 00:25 | 25627715 | One address adds and removes 592,327,558,650 liquidity in ticks -13590 to -13580 around one swap | |
| Jul 28 03:47 | 25628723 | Largest sale: 1,079.773658 wA666 | 1.070987 |
| Jul 28 09:30 | 25630430 | First swap to end under 1.0 | 0.819927 |
| Aug 1 to Oct 31 | | 23 swaps leave the price between 0.728945 and 0.768167, apart from one buy to 0.846085 that the same address sold back 84 seconds later. 20 of the pool's 90 swaps are the deployer's: nine sell/buy pairs, each matched within 0.05 wA666, and two buys of 10 and 50 USDC | 0.768161 |
| Nov 15 03:51 | 26417823 | Sale of 271.646609 wA666 | 0.659415 |
| Nov 19 07:56 | 26447772 | Last swap: a 0.183614 USDC buy | 0.659514 |
| Dec 14 21:00 | 26631068 | Close | 0.659514 |

### USDC to lift the pool to each published NAV (from the close state)

| Epoch | NAV | Discount at the close | USDC before fees | USDC with fees | wA666 out | Avg buy price |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.00000000 | -34.05% | 563.69 | 564.04 | 694.104977 | 0.812613 |
| 2 | 0.90103113 | -26.80% | 411.37 | 411.62 | 533.637273 | 0.771353 |
| 3 | 0.90115750 | -26.81% | 411.57 | 411.82 | 533.858878 | 0.771408 |
| 4 | 0.90115750 | -26.81% | 411.57 | 411.82 | 533.858878 | 0.771408 |
| 5 | 0.90234207 | -26.91% | 413.44 | 413.70 | 535.933902 | 0.771914 |
| 6 | 0.90353505 | -27.01% | 415.32 | 415.58 | 538.019531 | 0.772425 |
| 7 | 0.90248000 | -26.92% | 413.65 | 413.91 | 536.175249 | 0.771973 |
| 8 | 1.03523693 | -36.29% | 616.08 | 616.47 | 745.603316 | 0.826806 |
| 9 | 1.16736912 | -43.50% | 805.03 | 805.54 | 917.480458 | 0.877986 |

### Exit value by size (sell wA666 into the pool at the close state)

| wA666 sold | USDC received | Avg price | Haircut vs NAV 1.16736912 |
|---:|---:|---:|---:|
| 10 | 6.57 | 0.657324 | 43.69% |
| 50 | 32.52 | 0.650305 | 44.29% |
| 100 | 64.17 | 0.641741 | 45.03% |
| 250 | 154.34 | 0.617349 | 47.12% |
| 500 | 290.29 | 0.580570 | 50.27% |
| 1,000 | 518.76 | 0.518760 | 55.56% |
| 2,000 | 855.39 | 0.427693 | 63.36% |

### Comparison pools

| Pool | Close price | NAV (source) | Premium | LP fee (pips) | Swaps | Re-centred |
|---|---:|---|---:|---:|---:|---|
| wA666/USDC | 0.659514 | 1.16736912 (epoch 9, Nov 10 routes fixture) | -43.50% | 500 | 90 | no |
| wBMNRC/USDC | 1.001800 | 1.00000000 (epoch 1, Nov 10 routes fixture) | +0.18% | 500 | 4 | no |
| wB24/USDC | 1.000011 | 0.99992200 (reading epoch 6, Nov 17 B24 handoff) | +0.01% | 500 | 2 | no |
| wA666/USDT side pool | 1.087260 USDT | 1.16736912 | -6.86% | 400,000 | 4 | yes |
| wA666/USDC side pool | no liquidity | 1.16736912 | n/a | 999,990 | 0 | no |

Both side pools were initialized on Jul 28, and neither pool id appears in the upstream files archived here. One charges a 40% LP fee and the other 99.999% with no liquidity, so neither is an exit. The USDT pool's last swap shares block 26447772 with the main pool's last swap.

## Measured, and our judgment

**Measured:** every number above is printed by `trace_pool.py` from the archived reads (`run_output_2026-12-14.txt` and the CSVs). All 94 checks pass, and the 90 + 4 + 2 + 4 swaps recompute exactly.

**Judgment:**
- The gap opened on the first day. Early buyers lifted the price to 4.12, and sellers took it under 1.0 by 09:30 UTC, selling into the deployer's single full-range position.
- After Aug 1 the price moved only on small trades, while the published NAV rose to 1.035 (epoch 8) and 1.167 (epoch 9). The pool had no mechanism to follow it.
- The Nov 15 sale of 271.65 wA666 took the price from 0.768 to 0.659.
- The deployer's own trades from Aug 8 to Sep 7 were matched sell/buy pairs that left the price where it was, plus the two small buys that lifted it to 0.768.

We do not say why NAV moved: it is a published input here.

## What would change the call

- A current A666 NAV from Post Fiat. The haircut table is measured against 1.16736912; the pool side holds at any NAV.
- Liquidity added near NAV, a re-centred position, or a working redemption route with more than the 101.00 A666 shown on Nov 10. Any of these would close part of the gap. The comparison rows show what pools seeded at NAV and barely traded look like: wBMNRC +0.18%, wB24 +0.01%.

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-15-wa666-pool-discount
python trace_pool.py          # rebuild every output from the archive, no network; exit 1 on any FAIL
sha256sum -c SHA256SUMS
python trace_pool.py replay   # re-read the logs, close-block state and upstream files live and compare
python trace_pool.py fetch    # in an empty copy (delete reads_key.jsonl and sweep_tenderly.jsonl.gz): pull everything again, keyless
```

Python 3.9 or later, standard library only. `run_output_2026-12-14.txt` is the build's printed output; the per-swap CSV is `swaps_2026-12-14.csv`.
