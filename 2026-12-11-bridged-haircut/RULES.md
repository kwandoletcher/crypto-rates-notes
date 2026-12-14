# Bridged-token peg haircut screen: rules, fixed before any token result is computed

These rules are committed before the script has been run on any token. The repository history shows this file first and the results commit after it.

## What was already known when the rules were written

- **The control, XMR1, from an earlier study in this repository (`2026-12-14-xmr1-break`):**
  - before its break: a median basis to Monero of −3.8 bp, a 1st-percentile haircut of 0.86%, a 0.1st-percentile haircut of 2.90%, and a worst hour of −802.1 bp;
  - the break: a 99.83% price loss against Monero within a day of 2026-11-20 04:00 UTC;
  - the live token details showed its deployer holding 13.40M of the 20M supply.
- **XMR1's deployer ledger.** One page of it was read: the genesis mint of 20,000,000 XMR1 to the deployer, and a 100,000 XMR1 `spotTransfer` out on 2026-03-10 with a stated `usdcValue` of 34,417,000. The deployer's live spot balance was also read: its `entryNtl` of 1,506,902 shows it has traded XMR1 as well as transferred it.
- **Listing dates,** from daily candles:
  - UBTC, UETH and USOL traded before the 5,000-hour window starts;
  - UZEC from 2026-03-09, XMR2 from 2026-11-10, XMRN from 2026-11-16 and HXMR from 2026-11-23.
- **Volume:** UBTC traded about $2.1B in the 30 days to December 14.
- **Genesis mints:**
  - UBTC 21M, UETH 100M and USOL 500M to deployer 0xf036…6155;
  - UZEC 21M and HXMR 20M to addresses other than their deployers;
  - XMRN's to a system address;
  - XMR2 20M to its deployer.
- **The UBTC deployer's ledger has 84 entries in all,** so the ledgers can be paged.

**Prediction, written before the run.** With the control's earlier figures, these rules put XMR1 in Tier B at about a 6% haircut (2 × 2.90%), so the peg rules would not have flagged it. XMRN and HXMR should fall under "insufficient history", and XMR2 should clear 30 days by about one day. The XMR1 check is one control, not a validation. Beyond the items listed above, no basis, volume or supply figure for the seven screened tokens had been computed.

## Universe

Hyperliquid spot pairs against USDC: UBTC @142, UETH @151, USOL @156, UZEC @272, XMR2 @1189, XMRN @1191 and HXMR @1193. The control is XMR1 @260, using only candles that close at or before 2026-11-20 04:00 UTC.

## Data

1. **Hyperliquid candles.** `candleSnapshot` hourly candles from the public info API. It serves only the latest 5,000 hours. The window ends with the candle that closes at the December 11, 2026 4:00 PM ET close (21:00 UTC).
2. **Reference closes for the same hour.**
   - BTC, ETH, SOL and ZEC: Coinbase Exchange `BTC-USD`, `ETH-USD`, `SOL-USD` and `ZEC-USD`.
   - Monero: the KuCoin `XMR-USDT` close times the Coinbase `USDT-USD` close.
   - USDC is taken at par to USD.
3. **Supply.**
   - Hyperliquid `tokenDetails` gives total supply, deployer and genesis holders.
   - `spotClearinghouseState` gives balances.
   - `userNonFundingLedgerUpdates` and `userFillsByTime` give the genesis holder's history.
   - Live reads carry their retrieval time.
4. **Archive.** Every response is archived raw with its URL, body and pull time. The script rebuilds every number from the archive with no network.

## Definitions

- **Hours in window** and **observed hours.** An observed hour is one where the Hyperliquid candle has traded volume above 0 and the reference has a close for the same hour. Both counts are reported, so dropped hours are visible.
- **Basis:** Hyperliquid close / reference close − 1.
- **History:** days from the token's first Hyperliquid candle in the window to the close. A token that traded before the window starts is reported as "at least" the window length.
- **Percentiles:** linear interpolation on the sorted basis, at position q × (n − 1). The 0.1st percentile is reported only with 2,000 or more observed hours.
- **Tail T:** the 0.1st percentile when there are 2,000 or more observed hours; otherwise the worst hour (the minimum basis).
- **Longest run beyond 50 bp:** the most consecutive clock hours, all observed, with |basis| above 50 bp.
- **Traded volume:** Hyperliquid candle volume times its close, in USDC. Median and total over observed hours.
- **Deployer-held share:** the deployer's spot balance / total supply, as of the read.
- **Float outside the genesis holder:**
  - Definition: the genesis mint minus the genesis holder's balance, rebuilt from that address's ledger updates and spot fills at the close (for XMR1, at 2026-11-20 04:00 UTC).
  - If the genesis mint went to more than one address, the float is the mint minus the sum of their balances, and each address is rebuilt the same way.
  - It is reported in units of the underlying and in USD at the reference close, together with the count and total size of the holder's outbound transfers and the largest single transfer.
  - The rebuild is checked against the holder's live balance at the read time. If the two differ by more than 0.0001% of supply, the float is reported as "not reconstructable", with the gap.
  - If a ledger can't be paged completely, the entries retrieved and the earliest date reached are stated.

## Tiers and haircuts, applied in this order

1. **Insufficient history:** under 30 days of history. Reported with all metrics, with no tier and no haircut. A month is the shortest record that includes several full cycles of weekend liquidity.
2. **Ineligible:** any one of:
   - |median basis| above 100 bp: the token doesn't track its underlying even in normal hours;
   - T below −1,000 bp: a 10% tail is a credit event, not a peg wobble;
   - longest run beyond 50 bp above 168 hours: a week without arbitrage closing the gap;
   - median hourly traded volume under $1,000: a typical hour can't absorb even a small exit.
3. **Tier A:** all of:
   - 2,000 or more observed hours: enough for a 0.1st percentile;
   - |median basis| at most 25 bp;
   - T at or above −200 bp;
   - longest run beyond 50 bp at most 24 hours: gaps close within a day;
   - median hourly traded volume at least $10,000.

   Haircut = max(1%, −T), rounded up to the next 0.5%.
4. **Tier B:** everything else. Haircut = max(5%, 2 × −T), rounded up to the next 0.5%. The doubling and the 5% floor price the thinner evidence.

Haircuts ignore position size: they cover peg risk on a holding that a median hour's volume can exit. Neither the deployer-held share nor the float sets a tier. The genesis holder's history is public through `userNonFundingLedgerUpdates` and `userFillsByTime`, so the float outside the genesis holder can be rebuilt at any past hour. The screen reports it as a pre-registered second question, not a rule.

## The XMR1 check

Apply steps 1-4 to XMR1's observed hours before 2026-11-20 04:00 UTC, and state plainly:
- the tier and haircut these rules would have given it;
- whether they would have flagged it before the break.

If the peg rules do not flag it, report what XMR1's rebuilt float and its genesis holder's outbound transfers showed before the break. That is description after the fact, not a rule.
