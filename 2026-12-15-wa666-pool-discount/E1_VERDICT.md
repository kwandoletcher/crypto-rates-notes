# E1 verdict: why wA666 trades below its published NAV

Our verdict on item E1 of `docs/review/navcoin-second-set-of-eyes-checklist-20261116.md` (upstream line 82). Only Post Fiat can tick its own checklist; this file gives the evidence.

| ID | Verdict | Evidence |
|---|---|---|
| E1 | PASS: the swap history explains it | Seeded once by the A666 deployer at 1.000000, full range, and never re-centred: the only other liquidity was a 10-tick position added and removed in block 25627715 around one swap (`liquidity_events_2026-12-14.csv`). The price moved only through 90 swaps, each recomputed exactly from the state before it (`swaps_2026-12-14.csv`, column `recompute`). Nothing in the pool follows the published NAV, which stood at 1.16736912 at epoch 9. |

## Close-block state

- Pool price 0.659514 USD per wA666 at block 26631068 (2026-12-14T20:59:59Z), -43.50% against the latest published NAV 1.16736912 (epoch 9).
- Active liquidity 3000000000; live positions 1; wA666 supply 31418.438511; owed to the pool's live position 3696.792526 wA666.
- Uniswap's protocol fee: set to 125 pips (USDC in) and 125 pips (wA666 in) at block 25627002 (2026-07-27T22:01:35Z), before the first swap, so every swap paid 625 pips, not the pool's 500-pip LP fee alone.
- Largest single sale: 1079.773658 wA666 at block 25628723 (2026-07-28T03:47:35Z), price 2.717739 to 1.070987.
- 2026-11-15: block 26417823, 0x9b228b4f71b3bc7e4b478251f218060d7b70dc25 sold 271.646609 wA666; price 0.768161 to 0.659415.
- 2026-11-19: block 26447772, 0x0c8c5891a41078cef36970932d5c05dc1de7288b bought with 0.183614 USDC; price 0.659415 to 0.659514.
- The A666 deployer address made 20 of the 90 swaps: net, it paid 60.00 USDC into the pool and took 79.758944 wA666 out (`flows_by_address_2026-12-14.csv`).

## Why the gap stays open (mechanical)

- Closing the gap to the latest NAV takes 805.03 USDC before fees (805.54 with the 625-pip swap fee) and returns 917.480458 wA666 (`nav_gap_2026-12-14.csv`).
- The redemption route that could arbitrage it, as published Nov 10 (`routes-live-20261110T1950Z.json`): available_redeem 101.00 A666, settlement_reserve 140.34 PFUSDC, redeem multiplier 9995 bps.
- One full-range position of 3000000000 liquidity (3,000 USDC and 3,000 wA666 at seeding) is the pool's only depth, so each sale moves the price as in a small constant-product pool; no one added liquidity near NAV.

## Other wA666 venues

- wA666/USDT side pool (id `0xba165ae8…`, initialized at block 25627780; its id appears in none of the upstream files archived here), LP fee 400000 pips (40.0000%): 4 swaps (blocks 25628090, 25634088, 25930050, 26447772), liquidity 2456868 at the close, price 1.087260 USDT per wA666.
- wA666/USDC side pool (id `0xa26e5098…`, initialized at block 25627823; its id appears in none of the upstream files archived here), LP fee 999990 pips (99.9990%): 0 swaps, liquidity 0 at the close, so its 2.424089 is the init price, not a market (no liquidity).
- ERC-6909 claims on wA666 held inside the PoolManager: 38.726289 wA666, minted at block 25627692 to 0xeee0d66a81d3013a4f5a4c1266645fb372e51eee and still held at the close. With the three pools' ledgers this accounts for the PoolManager's whole wA666 balance of 3738.695766.

## Haircut by size (sell wA666 into the pool at the close state)

| wA666 sold | USDC received | Avg price | Haircut vs latest NAV |
|---:|---:|---:|---:|
| 10 | 6.57 | 0.657324 | 43.69% |
| 50 | 32.52 | 0.650305 | 44.29% |
| 100 | 64.17 | 0.641741 | 45.03% |
| 250 | 154.34 | 0.617349 | 47.12% |
| 500 | 290.29 | 0.580570 | 50.27% |
| 1000 | 518.76 | 0.518760 | 55.56% |
| 2000 | 855.39 | 0.427693 | 63.36% |

## Comparison pools

| Pool | Close price | NAV (source) | Premium | LP fee (pips) | Swaps | Re-centred |
|---|---:|---|---:|---:|---:|---|
| wA666 | 0.659514 | 1.16736912 (epoch 9, Nov 10 routes fixture) | -43.50% | 500 | 90 | no |
| wBMNRC | 1.001800 | 1.00000000 (epoch 1, Nov 10 routes fixture) | 0.18% | 500 | 4 | no |
| wB24 | 1.000011 | 0.99992200 (reading epoch 6, Nov 17 B24 handoff line 68) | 0.01% | 500 | 2 | no |
| wA666/USDT side pool | 1.087260 | 1.16736912 (epoch 9, Nov 10 routes fixture) | -6.86% | 400000 | 4 | yes |
| wA666/USDC side pool | 2.424089 (init price, no liquidity) | 1.16736912 (epoch 9, Nov 10 routes fixture) | n/a (no liquidity) | 999990 | 0 | no |

## Limitations

- NAV dating is partial: the fixture gives Post Fiat heights, not times. Epoch 1 is the July 27 opening, epoch 8 was final by the Sep 7 route record, epoch 9 by Nov 10 19:50 UTC; epochs 2-7 are not dated, so no gap is computed 'at the time' for them. Every gap row is measured from the close-block pool state.
- No live A666 NAV: the public profile endpoint, archived in `reads_key.jsonl`, does not serve A666 today, so the latest NAV is the Nov 10 publication.
- NAV is a published input here; this file does not explain why it moved.
- USDT is counted at 1 USD in the side-pool row.

## What would settle it further

- A dated NAV series for epochs 2-7 and a current A666 NAV from Post Fiat.
