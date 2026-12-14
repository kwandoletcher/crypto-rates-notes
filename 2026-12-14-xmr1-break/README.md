# XMR1 on Hyperliquid spot: what a peg-based haircut set, what the November 20, 2026 break cost, and the jump-risk term a NAVCoin profile needs

**Result.** XMR1 ("XMR - Wagyu.xyz", Hyperliquid spot pair @260, a non-canonical token) is a Monero token bridged to Hyperliquid. It held its peg for six months.

| Measure | Value |
|---|---:|
| Traded hours, May 18 to Nov 20, 03:00 UTC | 4,421 |
| Median basis to Monero | −3.8 bp |
| Haircut at the 99% tail of that basis | 0.86% |
| Haircut at the 99.9% tail | 2.90% |
| Worst hour | 8.02% |
| Loss against Monero one day after the break (the jump loss, L) | 99.83% |

At 04:00 UTC on Nov 20 the price broke:
- **The break hour** closed at $161.93 against $494.68 the hour before. It traded 34,592 XMR1 over 6,941 trades.
- **By 05:00** it closed at $1.00.
- **One day after the break hour,** XMR1 was down 99.83% against Monero.

The peg statistics set a haircut more than 30 times too small.

**Worked case: the A666 NAVCoin reserve.**
- **The holding.** Its epoch-7 and epoch-8 proofs held 23.773347 XMR1, which was 30.27% of epoch-8 gross.
- **The exit.** The owner's public fills show it sold 23.77 XMR1 on Sep 30 at a volume-weighted average of $542.30, for $12,890.51. That was 50.4 days before the break. The last 0.003347 was a dust conversion on Nov 21.
- **The counterfactual.** Had the epoch-8 holding stayed through the break, the realized price loss would have been $11,743.18. For scale only, that is 41.35% of the Aug 2 epoch-8 NAV; it is not a re-marked NAV.

**The jump-risk term.** A NAVCoin profile should carry a jump haircut for bridged collateral:

h_b = max(h_peg, J × L)

- h_peg is the peg haircut at the 99.9% tail;
- J = 1 when the token is non-canonical and no reserve can be checked from public reads, otherwise 0;
- for XMR1, h_b = max(2.90%, 99.83%) = 99.83%.

Alternatively, if the profile counts bridged collateral B at full value, cap it so a jump still passes the white paper's composition gate:

B_max = (V_liq − ρ_min·V_NAV) / ((1 − ρ_min)·L)

On the white paper's sec. 1.5 example (V_liq $8.6M, V_NAV $10M, ρ_min 0.85), B_max = $667,778, or 6.68% of NAV. A666's XMR1 was 30.27% of gross. L comes from this one event, so it is a measured case, not an estimated probability.

**Who uses this:**
- NAVCoin issuers and Post Fiat profile reviewers deciding how bridged, non-canonical collateral counts in V_liq;
- A666 holders reading the reserve's exposure history.

**What public reads cannot establish:**
- **The cause:** an exploit, a bridge halt, or the bridge abandoning XMR1.
- **Whether XMR1 holders could migrate or redeem at par.** HXMR, "Hyperliquid XMR - Wagyu.xyz", was deployed on Nov 22 by a different address, 0x429c…, than XMR1's deployer, 0x2077…. The shared label does not establish a migration. The −99.83% is a realized market price, not a proven holder loss.

## Inputs and assumptions

| Input | Observed or assumed | Source (archived raw) |
|---|---|---|
| XMR1 hourly candles, May 18 to Dec 13 (Hyperliquid serves the last 5,000 hours); daily candles from listing on Dec 17, 2025 | Observed | Hyperliquid `candleSnapshot` @260 |
| Monero reference | Assumed: KuCoin XMR-USDT hourly close ÷ KuCoin USDC-USDT close. USDC-USDT stayed between 0.9997 and 1.0018 | KuCoin public candles |
| Basis | XMR1 close ÷ reference − 1. Only traded XMR1 hours count (`n` > 0); hours with no trades carry a stale price | Computed |
| Peg haircut | Minus the 1st (99%) and 0.1st (99.9%) percentile of the pre-break basis, linear interpolation | Computed |
| Break hour | The first traded hour more than 50% below Monero | Computed |
| Jump loss L | The loss against Monero at the first traded hour 24 hours after the break hour (Nov 21, 04:00 UTC) | Computed |
| Supply, deployers, dates | Observed now: `tokenDetails` gives the current state with the deploy time, and the deployer's balance comes from `spotClearinghouseState`. Supply at the break hour is not readable | Hyperliquid `tokenDetails`, `spotClearinghouseState` |
| A666 holdings | Observed in the epoch 7 and 8 reader logs, HyperEVM blocks 42133747 and 42138107 | `eth_getBlockReceipts` |
| A666 trades and balance | Observed: the owner's fills and its current spot balances | Hyperliquid `userFillsByTime`, `spotClearinghouseState` |
| Epoch-8 NAV and gross | $28,396.94 and $28,597.89 | Post Fiat's `expected-results.json` at postfiatl1v2 db159c4, fetched and archived |

## Results

### Basis before the break (4,421 traded hours)

| Median | Mean | 0.1% | 1% | 5% | 95% | 99% | 99.9% | Min | Max |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| −3.8 bp | −2.9 bp | −290.2 bp | −86.4 bp | −49.6 bp | +45.0 bp | +108.7 bp | +226.6 bp | −802.1 bp | +299.8 bp |

The basis was beyond ±50 bp in 9.21% of hours. The longest run beyond ±50 bp was 7 hours, and the longest run below −50 bp was 4 hours.

### The break

| Hour (UTC, Nov 20) | Open | High | Low | Close | Volume (XMR1) | Trades | Monero (KuCoin, USDC) | Basis |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 03:00 | 497.90 | 504.61 | 494.65 | 494.68 | 405.56 | 157 | 494.40 | +0.06% |
| **04:00** | 496.54 | 503.21 | 85.00 | **161.93** | 34,591.54 | 6,941 | 461.04 | **−64.88%** |
| 05:00 | 161.93 | 369.62 | 0.77 | 1.00 | 244,510.16 | 3,222 | 476.52 | −99.79% |
| Nov 21 04:00 | 0.717 | 0.717 | 0.7157 | 0.7157 | 32.64 | 2 | 430.13 | −99.83% (L) |

Monero itself fell 6.8% on KuCoin in the 04:00 hour (494.95 to 461.50 USDT); the basis nets that out. Seven days later XMR1 closed at $0.0018. The hourly table from 22:00 on Nov 19 to 10:00 on Nov 20 is in `report_xmr1_break.md`.

### Monero-named tokens on Hyperliquid spot (tokenDetails, read Dec 14)

| Token | Name | Deployer | Deployed (UTC) | Mark now |
|---|---|---|---|---:|
| 404 XMR1 | XMR - Wagyu.xyz | 0x207700bd207df757825f9193ef9c648c1c65e06a | 2025-12-17 12:20 | 0.0095 |
| 851 FXMR | Freedom XMR | 0x1b7fb7709b146d74aad0b2b853bc741d8885bdb2 | 2026-07-27 11:10 | 32.6485 |
| 1333 XMR2 | XMR - Beluga | 0xc0e9995aa9b6345089a4a5455f654beb5a591f01 | 2026-11-10 04:25 | 349.86 |
| 1336 XMRN | XMR - noiho.xyz | 0x6e6f69686f119d7e5d6bd7fa1c6925ac3717647a | 2026-11-15 14:45 | 350.08 |
| 1339 HXMR | Hyperliquid XMR - Wagyu.xyz | 0x429c7679b01c8f27c4e38b2d04b176f13d2be9ba | 2026-11-22 18:03 | 353.74 |

None of the five is canonical. XMR2 and XMRN predate the break; HXMR came two days after it.

### XMR1 supply (read Dec 14)

| Read | XMR1 |
|---|---:|
| Max supply | 20,000,000 |
| Total supply | 19,999,998.32 |
| Circulating supply | 19,999,992.30 |
| Held by the deployer 0x2077… now | 13,398,825.65 |
| Outside the deployer now | 6,601,172.67 |

Public reads give no supply at the break hour, so these are current figures only. The volumes in the break hours (34,592 and 244,510 XMR1) are in the table above.

### The A666 exposure path

| Date (UTC) | Event (public read) | XMR1 |
|---|---|---:|
| Jun 11 22:10 to Jun 12 02:08 | 4 buys at $371.27 to $414.00 | +23.95 |
| Epochs 7 and 8 (to Aug 2) | Reader-log holding, priced at $364.67 and $364.078; 30.27% of epoch-8 gross | 23.773347 |
| Sep 30 18:48 | 6 sells at $542.28 to $542.49, VWAP $542.30, proceeds $12,890.51 | −23.77 |
| Nov 21 00:00 | Spot dust conversion at $0.706926 | −0.003347 |
| Now | Owner spot balances: USDC 44,433.17 and dust HYPE; no XMR1 | 0 |

The epoch-8 holding less the later sales and the dust conversion is exactly 0. The buys reconcile too:
- The first 0.16 lot had left the account before the next buy; that fill's `startPosition` is "0.0".
- The other three buys, net of their XMR1-denominated fees (0.000035, 0.007315 and 0.009303), sum to exactly 23.773347.

## Checks and tests

- **`run_output.txt`, 9 PASS, 0 FAIL:**
  - the window and the reference-price coverage;
  - USDC-USDT near par;
  - the break hour, with the hour before it at peg;
  - @260 trades XMR1 against USDC, and XMR1 is not canonical;
  - HXMR's deployer differs from XMR1's;
  - the Jun 11-12 buys, net of their fees, equal the epoch holding;
  - the holding reconciles to 0 through the later fills;
  - no XMR1 is held now;
  - the jump cap on the paper's example.
- **`test_output.txt`, 12 tests, OK:**
  - hand vectors for the quantile, the run length, the basis and the percentile interpolation;
  - the jump cap: at L = 1 it equals the paper's r_max, and losing L × B_max leaves the gate exactly at ρ_min;
  - a full replay, covering the break hour, the peg haircuts against L, the NAV read from Post Fiat's file, the supply and the A666 path.

## Reproduce

```
python xmr1_break.py                      # replay: archived reads only, no network
python -m unittest test_xmr1_break -v     # 12 reference checks, including a full replay
python xmr1_break.py --fetch              # re-read every source, keyless (api.hyperliquid.xyz, rpc.hyperliquid.xyz/evm, api.kucoin.com)
```

Python 3.9+, standard library only.
- `reads_xmr1.json` holds the token details, Post Fiat's `expected-results.json`, the reader receipts, and the owner's and deployer's balances, one read per line.
- `reads_xmr1_bulk.json` holds the hourly candles, KuCoin candles, spotMeta and the owner's fills.
- `report_xmr1_break.md` has every table.
- `RAW_PROOF.md` has the raw rows behind the headline figures, with replays.

The hourly window moves forward with time, because Hyperliquid serves only the last 5,000 hours. A later `--fetch` therefore starts later; the archived reads reproduce these figures exactly.

This analysis was built with AI assistance (Claude) and checked by hand. It reports market prices and public records. It makes no claim about the cause of the break or about any holder's actual loss, and it is not investment advice.
