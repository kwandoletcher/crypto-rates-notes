# Sky stUSDS withdrawal gate: does the stUSDS pickup pay for cash you cannot withdraw? (Dec 8, 2026, 4:00 PM ET)

## One-page read

**Call (judgment): for cash a network treasury may need on demand, hold sUSDS (same day) or 3-month bills (next day), not stUSDS.** At the close stUSDS paid 533 bp a year more than sUSDS, but nothing could be withdrawn, and the only market exit cost 337 days of that pickup on a $10,000 sale.

**Who uses this:** a network treasury deciding where to keep dollars it may need at short notice: stUSDS, sUSDS or the 3-month bill.

**Constraint stated:** the cash must be available within one business day, in full, at $10,000 to $100,000. sUSDS meets it the same day; a bill sale settles the next day. Both Sky legs carry Sky contract and governance risk; this note does not price that risk, because both legs share it.

**Measured at the close** (Ethereum block 26588012, mined 20:59:59 UTC; every figure is printed by the script):

| Leg | Rate (annual effective) | Spread to the 3-month bill (4.442%) | Withdrawable at the close |
|---|---|---|---|
| stUSDS | 9.130% | +468.8 bp | $0 |
| sUSDS | 3.800% | -64.2 bp | full balance, no gate |
| 3-month bill | 4.442% | 0 bp | sold for next-day settlement (assumption) |

- **stUSDS was fully lent.** Holders owned $90.46M; Lockstake borrowers owed $90.46M, $2,891 more than that (utilization 100.003%). The contract's withdrawal formula gives $0, and `maxWithdraw` returned the same at the block.
- **The gate shut at 10:21 UTC that morning.** Withdrawable cash reached $0 at block 26584863 (10:21 UTC), two hours after the 08:21 UTC rate cut to 9.13%; holders withdrew $48.06M in those 120 minutes. At the Dec 7 close, $48.50M was withdrawable and a $100,000 Curve exit cost 2 bp.
- **Both debt ceilings were $0** (the stUSDS `line` and the vat ceiling for `LSEV2-SKY-A`) from the Dec 1 close on; on Nov 30 the vat ceiling was $108.99M. Nobody could borrow more, so cash can only come back.
- **The market exit is small.** Curve's pool list has two stUSDS pools; the deeper one, USDS/stUSDS, held $98,123 of USDS. Selling $10,000 of stUSDS there returned $9,508 (492 bp below the share value, 337 days of pickup); $100,000 returned $80,169 (1983 bp, 1,358 days).
- **The pickup is not locked.** The rate was changed 10 times in the 7 days, from 45.00% at the Dec 1 close to 9.13%; the 7-day realized yield was 23.58%. Over the window, 190 withdrawals took out $122.28M against 1 deposit of $7,384.
- **sUSDS has no gate.** A real holder, Pendle's SY for the PT-sUSDS market, could withdraw its whole $696,402 at the block, and Sky's LitePSM held $3,095.58M of USDC at a 0.00 bp fee for the step from USDS to USDC.

**What must happen before stUSDS cash frees up (measured amounts, contract formula):** to free X USDS, Lockstake borrowers must repay, or new depositors must add, X + $2,891, plus $6,523 for each day at the close's rates (borrowers accrue 12.04%, holders 9.13%). New deposits have $31.54M of room under the $122.00M cap and cannot be lent while both ceilings are $0, so each one becomes withdrawable. A liquidation frees cash only when its auction is paid, because USDS in auction is still subtracted. The contract has no queue: whoever withdraws first takes the freed cash.

**Does the pickup pay for the gate? (judgment)** Not for cash that may be needed on demand. The pickup earns 1.46 bp a day, so it pays back a 44 bp exit discount in 30 days; one forced $10,000 exit through Curve cost 492 bp, and sales beyond this pool's $98,123 of USDS had no buyer in Curve's pools at the close. It can pay only for cash with no need date, for as long as the rate setter keeps the rate, with the exit timed by borrowers' repayments and other holders' deposits, neither of which has a schedule.

## Snapshot

4:00 PM ET (21:00 UTC), Tuesday, December 8, 2026. Contract values are read at the last Ethereum block at or before the close, block 26588012 (20:59:59 UTC; the next block was mined at 21:00:11). The 3-month bill is Treasury's 13-week coupon-equivalent rate for December 7, 4.37%, the latest published before the close; the December 8 rate, published after the close, was also 4.37%. The history table reads the same contracts at the 21:00 UTC block of each day from November 30.

## Not observable at the close (flagged, not backfilled)

- Treasury's December 8 bill rate: quoted near 3:30 PM ET, published after the close. The December 7 rate is used; the December 8 rate is shown as a check only.
- The rate setter's plan: its operators set the rates off-chain (README of the stUSDS repository). Only past changes are observable, as `File` events.
- Lockstake borrowers' repayment plans and other holders' deposit plans: not observable before they happen.
- DefiLlama's daily prints (about 23:01 UTC) come after the close. They are used only as a cross-check, each against the contract rate at its own time.

## Assumptions

1. The treasury needs the cash within one business day, at $10,000 to $100,000; $1,000,000 is shown to mark the pool's depth.
2. A 3-month bill is sold for next-day settlement.
3. Days of pickup and the 44 bp threshold hold the pickup at 533 bp, although the rate changed 10 times in the window.
4. The $6,523 a day holds the close's borrow and stUSDS rates fixed.

## Inputs (all read at the block shown, through free public archive nodes)

| Input | Contract or source | Read |
|---|---|---|
| Sky chainlog (address registry) | [0xdA0Ab1e0017DEbCd72Be8599041a2aa3bA7e740F](https://etherscan.io/address/0xdA0Ab1e0017DEbCd72Be8599041a2aa3bA7e740F) | `getAddress` for every Sky address below |
| stUSDS | [0x99cd4ec3f88a45940936f469e4bb72a2a701eeb9](https://etherscan.io/address/0x99cd4ec3f88a45940936f469e4bb72a2a701eeb9) | `str`, `chi`, `rho`, `totalSupply`, `totalAssets`, `cap`, `line`, `maxDeposit`, `maxWithdraw`, `ilk`; `File`, `Cut`, `Deposit` and `Withdraw` events |
| sUSDS | [0xa3931d71877c0e7a3148cb7eb4463524fec27fbd](https://etherscan.io/address/0xa3931d71877c0e7a3148cb7eb4463524fec27fbd) | `ssr`, `chi`, `rho`, `totalAssets`, `maxWithdraw` |
| Vat (debt ledger) | [0x35d1b3f3d7966a1dfe207aa4514c12a259a0492b](https://etherscan.io/address/0x35d1b3f3d7966a1dfe207aa4514c12a259a0492b) | `ilks(LSEV2-SKY-A)`: debt units, rate, ceiling; global `Line` |
| Jug (borrow rate) | [0x19c0976f590d67707e62397c87829d896dc0f1f1](https://etherscan.io/address/0x19c0976f590d67707e62397c87829d896dc0f1f1) | `ilks(LSEV2-SKY-A)`: duty, rho; `base` |
| Lockstake clipper (auctions) | [0x836f56750517b1528b5078cba4ac4b94fbe4a399](https://etherscan.io/address/0x836f56750517b1528b5078cba4ac4b94fbe4a399) | `Due` |
| stUSDS rate setter | [0x30784615252b13e1dbe2bdf598627eac297bf4c5](https://etherscan.io/address/0x30784615252b13e1dbe2bdf598627eac297bf4c5) | address check only |
| LitePSM and its pocket | [0xf6e72db5454dd049d0788e411b06cfaf16853042](https://etherscan.io/address/0xf6e72db5454dd049d0788e411b06cfaf16853042), [0x37305b1cd40574e4c5ce33f8e8306be057fd7341](https://etherscan.io/address/0x37305b1cd40574e4c5ce33f8e8306be057fd7341) | `tout`; USDC `balanceOf` |
| Curve USDS/stUSDS pool | [0x2C7C98A3b1582D83c43987202aEFf638312478aE](https://etherscan.io/address/0x2C7C98A3b1582D83c43987202aEFf638312478aE) | `coins`, `balances`, `stored_rates`, `get_dy` |
| Curve pool list | https://api.curve.finance/v1/getPools/all/ethereum | every pool holding stUSDS; balances then read on-chain at the close block |
| Pendle PT-sUSDS market (holder test) | [0x50d24456ed009a1461a159a2b4dcd12adfe6a60b](https://etherscan.io/address/0x50d24456ed009a1461a159a2b4dcd12adfe6a60b) | `readTokens` (finds its SY) |
| 3-month bill | https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv | `13 WEEKS COUPON EQUIVALENT`, 12/07/2026 |
| Cross-check | https://yields.llama.fi/chart/d8c4eff5-c8a9-46fc-a888-057c4c668e72 (sUSDS), https://yields.llama.fi/chart/9f71f0fd-cfac-54b1-865e-37338f481708 (stUSDS) | daily `apyBase` |

`sky_gate_inputs_2026-12-08.json` opens with every read at the close block (label, block, block time, contract, calldata, raw return), then the other reads, every log query and every URL fetched.

## Issuer terms (stUSDS repository README, commit 486bfe3, retrieved 2026-12-09 UTC)

Source: https://github.com/sky-ecosystem/stusds/blob/486bfe342c01/README.md

> Although, from that total value, users can only redeem USDS limited by the withdrawable amount, which is determined by the current total value minus:
> * Existing stake engine debt.
> * Amount of USDS currently in auction (disregarding the liquidation penalty).

> operators of the Rate Setter (appointed by governance) can set rates in a way that all funds are borrowed

> Withdrawals could be griefed by borrowers.

## Method

1. **Close block:** the last block with timestamp at or before 21:00 UTC, found from a DefiLlama block hint and stepped on the node's own timestamps.
2. **Addresses:** each Sky address is checked against the chainlog at the close block; stUSDS's own `vat()`, `jug()` and `clip()` must equal the chainlog entries, and `ilk()` must decode to `LSEV2-SKY-A`.
3. **Rates:** stUSDS `str`, sUSDS `ssr` and the Jug `duty` are per-second rates in ray (1e27). Annual effective = (rate / 1e27)^(365 x 86400) - 1. Simple APR = (rate / 1e27 - 1) x 365 x 86400. Jug `base` is 0, so the borrow rate is `duty` alone.
4. **Withdrawable USDS:** the formula in `StUsds.sol` `maxWithdraw`, in integer math with the contract's own `_rpow`: value = totalSupply x chi grown at `str` to the block; debt = Art x rate grown at `duty` to the block; withdrawable = value - debt - clipper `Due`, floored at 0. At all 9 closes the script checks that `totalAssets()`, `maxWithdraw(Curve pool)` and `maxDeposit` equal the formula exactly. At those closes the pool's own balance or a zero result decides `maxWithdraw`, so the script also checks block 26584862, the last block with cash withdrawable, where the debt leg decides it: 0.745176 USDS, equal to the wei.
5. **Gate-shut time:** bisection over the blocks between the Dec 7 and Dec 8 closes for the first block where the formula gives 0.
6. **Flows:** `Withdraw` and `Deposit` events summed over the window; the value change must equal deposits minus withdrawals plus an accrual between 0 and 7 days at the window's opening rate. No `Cut` (loss write-down) event occurred.
7. **Spreads:** rate minus the 3-month bill, both annual effective. Bill annual effective = (1 + 4.37% x 91/365)^(365/91) - 1 = 4.442%.
8. **7-day realized yield:** the ratio of the share value (chi grown to each block) at the Dec 8 and Dec 1 closes, annualized.
9. **Market exit:** Curve `get_dy(1, 0, shares)` at the Dec 8 and Dec 7 close blocks for $10,000, $100,000 and $1,000,000 of stUSDS at the contract's share value; discount = 1 - USDS out / USD sold. Days of pickup = discount / (533.0 bp / 365).
10. **Debt minus value, per day:** debt x ln(1 + borrow rate) / 365 minus value x ln(1 + stUSDS rate) / 365.
11. **Cross-check:** each DefiLlama daily print next to the close is compared with the contract rate read at the block of that print's own time.

## Results

| Leg | Rate at close (annual effective) | Simple APR | 7-day realized | Spread to bill | Withdrawable now |
|---|---|---|---|---|---|
| stUSDS | 9.130% | 8.737% | 23.58% | +468.8 bp | $0 |
| sUSDS | 3.800% | 3.730% | 3.80% | -64.2 bp | full balance (no gate) |
| 3-month bill | 4.442% | | | 0 bp | sold for next-day settlement (assumption) |

stUSDS pickup over sUSDS: +533.0 bp a year = 1.46 bp a day; it earns back a 44 bp exit discount in 30 days. Lockstake borrow rate (duty): 12.040%.

**Withdrawal-gate table (measured at the close):**

| Withdrawal gate at the close | Reading | Effect |
|---|---|---|
| stUSDS total value (totalSupply x chi) | $90.46M | what holders own |
| Lockstake LSEV2-SKY-A debt (Art x rate) | $90.46M | lent out; not withdrawable |
| USDS in Lockstake auctions (clipper Due) | $0 | not withdrawable until the auction is paid |
| Withdrawable USDS (contract maxWithdraw formula) | $0 | utilization 100.003%; debt exceeds value by $2,891 |
| stUSDS max debt ceiling (line) | $0 | no new Lockstake borrowing |
| vat LSEV2-SKY-A debt ceiling | $0 | no new Lockstake borrowing |
| Supply cap / room for new deposits | $122.00M / $31.54M | new deposits become withdrawable cash one for one while the ceiling is 0 |
| Debt minus value, change per day at close rates | $6,523 | debt accrues at 12.04%, value at 9.13% |
| Curve USDS/stUSDS pool | $98,123 USDS and $1.22M stUSDS | the deepest stUSDS pool in Curve's list |
| sUSDS exit | full balance | Pendle SY holder can withdraw $696,402; LitePSM pocket holds $3,095.58M USDC; LitePSM fee to take USDC out: 0.00 bp |

The global vat debt ceiling (`Line`) was $13,491.64M; it does not bind. The other stUSDS pool in Curve's list, sUSDS/stUSDS, held 12 sUSDS and 194 stUSDS.

**Exit through Curve:**

| Sell stUSDS on Curve | USDS received at the close | Discount | Days of pickup to earn it back | USDS received at the 2026-12-07 close | Discount then |
|---|---|---|---|---|---|
| $10,000 | $9,508 | 492 bp | 337 | $10,001 | -1 bp |
| $100,000 | $80,169 | 1983 bp | 1,358 | $99,975 | 2 bp |
| $1.00M | $97,498 | 9025 bp | 6,180 | $822,929 | 1771 bp |

The $1,000,000 row empties the pool's USDS; read it as the pool's depth.

**History, 21:00 UTC each day (also in `sky_gate_daily_2026-12-08.csv`):**

| Close (21:00 UTC) | Block | stUSDS value | Lockstake debt | Withdrawable | Utilization | stUSDS rate | Borrow rate | Debt ceiling | sUSDS rate |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-30 | 26530644 | $108.99M | $89.86M | $19.12M | 82.45% | 50.00% | 50.00% | $108.99M | 3.80% |
| 2026-12-01 | 26537810 | $211.99M | $89.96M | $122.03M | 42.44% | 45.00% | 48.19% | $0 | 3.80% |
| 2026-12-02 | 26544984 | $212.06M | $90.06M | $122.00M | 42.47% | 40.00% | 47.03% | $0 | 3.80% |
| 2026-12-03 | 26552166 | $190.25M | $90.15M | $100.10M | 47.38% | 30.00% | 44.15% | $0 | 3.80% |
| 2026-12-04 | 26559341 | $182.03M | $90.24M | $91.80M | 49.57% | 25.00% | 41.67% | $0 | 3.80% |
| 2026-12-05 | 26566527 | $142.19M | $90.31M | $51.88M | 63.52% | 19.04% | 32.04% | $0 | 3.80% |
| 2026-12-06 | 26573709 | $141.55M | $90.38M | $51.17M | 63.85% | 18.17% | 27.04% | $0 | 3.80% |
| 2026-12-07 | 26580892 | $138.93M | $90.42M | $48.50M | 65.09% | 12.26% | 17.04% | $0 | 3.80% |
| 2026-12-08 | 26588012 | $90.46M | $90.46M | $0 | 100.00% | 9.13% | 12.04% | $0 | 3.80% |

The window opens at a peak: value doubled from $108.99M to $211.99M between the Nov 30 and Dec 1 closes while the vat ceiling went from $108.99M to $0. Over the 7-day window, 190 withdrawals took $122.28M and 1 deposit added $7,384; value changed by -$121.54M, of which interest accrual was $729,189. On the last day, 14 withdrawals took $48.51M. There was no `Cut` event, so no loss was written down.

**Rate changes in the window** (`File` events for `str`; the window also had 10 `line` filings, all $0, and 10 `cap` filings): 40.00% (Dec 2, 06:37 UTC), 35.00% (Dec 2, 22:58), 30.00% (Dec 3, 15:02), 25.00% (Dec 4, 07:12), 20.00% (Dec 4, 23:49), 19.04% (Dec 5, 16:01), 18.17% (Dec 6, 08:04), 15.43% (Dec 7, 00:17), 12.26% (Dec 7, 16:18), 9.13% (Dec 8, 08:21). Block numbers are in the run output.

**Cross-check:** DefiLlama's daily prints match the contract rate at each print's own block: sUSDS 3.8% vs 3.800% (Dec 7 and Dec 8, 23:01 UTC); stUSDS 12.26% vs 12.260% (Dec 7) and 9.13% vs 9.130% (Dec 8). On these two prints DefiLlama's stUSDS figure is the annual effective rate; the simple APR was 8.737%.

**One day earlier:** `run_output_2026-12-07.txt` and `sky_gate_daily_2026-12-07.csv` rerun everything at the Dec 7 close: $48.50M withdrawable, stUSDS 12.26%, a $100,000 Curve exit at 2 bp, 62 of 62 checks passing.

## Measured and judgment, labelled

- *Measured:* every rate, balance, ceiling, withdrawable amount, flow total, Curve quote and history row above; the gate-shut block; the 10 rate changes; no loss write-down in the window.
- *Measured:* the contract's `totalAssets`, `maxWithdraw` and `maxDeposit` equal the reproduced formula exactly at all 9 closes and at block 26584862 (63 of 63 checks pass).
- *Judgment:* the call to hold sUSDS or bills for on-demand cash, and the reading that the pickup can pay only for cash with no need date.
- *Judgment:* the contract has no withdrawal queue, so freed cash goes to whoever withdraws first. This rests on the `StUsds.sol` source (`maxWithdraw` and `_burn` check only the free amount), not on an observed race.

## What would change the call

- **Lockstake debt is repaid** by more than the $2,891 gap plus accrual: stUSDS becomes partly withdrawable. Liquidations count only once their auctions are paid. The last day shows how fast freed cash goes: $48.06M left in two hours.
- **Curve depth grows** enough that a $100,000 exit costs under 44 bp, which the pickup earns back in 30 days.
- **The rate setter stops cutting**, or the borrow rate falls below the stUSDS rate, so debt stops outgrowing value.
- **A debt ceiling above $0** would let new borrowing absorb any freed cash and tighten the gate.
- **Bills fall below sUSDS** (3.800%): sUSDS would then beat bills as well as stUSDS for on-demand cash.

## Reproduce

```
python build_sky_withdrawal_gate.py                    # Dec 8, 2026 close; prints every table and the 63 checks
python build_sky_withdrawal_gate.py --date 2026-12-07  # any other day
```

Python 3.9+, standard library only, no API keys, about a minute on free public nodes. It writes `sky_gate_inputs_<date>.json` (every raw read, log query and URL) and `sky_gate_daily_<date>.csv`. Two runs for December 8 gave byte-identical files. `run_output_2026-12-08.txt` is the printed output of the published run.

Built with AI assistance and checked against the chain. Not investment advice.
