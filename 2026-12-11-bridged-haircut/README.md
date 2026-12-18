# Hyperliquid bridged-token peg haircut screen (hourly history to the December 11, 2026 close)

**The peg rules did not flag XMR1, as the rules commit predicted before the run** ([`RULES.md`](RULES.md), commit c3825e7, sha256 f637c8fb865461ffa88942fa500d303cde14570c31708ea148f22e32eef9d857). They put XMR1 in Tier B at a 6.0% haircut on its data before the break, and it then lost 99.83% against Monero within a day. They give that token a smaller haircut than the live XMR2 gets (10.5%). That is the finding: hourly peg statistics price normal-hours slippage, not the failure of the bridge or issuer behind the token.

**Decision for a reserve or collateral manager holding Hyperliquid spot:**
- UBTC, UETH and USOL (Unit) pass Tier A at a 1.0% haircut, and UZEC at 2.0%.
- XMR2 is Tier B at 10.5%. The follow-up that extends the Monero reference to the close gives the same tier and haircut.
- XMRN and HXMR have too little history to tier.
- Peg rules alone don't protect against a bridge failure. Treat the haircut as a floor and add an issuer-level limit outside these rules.

**Weaknesses of the rules as written, stated with the tiers left as computed:**
- XMR2 traded in 510 of the 754 hours in its window, and only 354 of those are observed. KuCoin's XMR-USDT hourly series, which the rules fix as the Monero reference, ends at 2026-11-30 08:00 UTC: the API returns no candles after it. So no Monero token has an observed hour in December. XMR2's volume tests run on observed hours alone, so they pass. The labelled follow-up below extends the Monero reference to the close.
- XMR2's tail, and so its 10.5% haircut, comes from one hour with two trades totalling 0.06 XMR (about $32).

## Tiers (measured; `report_bridged_haircut_2026-12-11.md`)

| Token | Tier | Haircut | Observed / traded / in window | History | Median | 1st pct | 0.1st pct | Worst hour | Run >50 bp | Median hourly vol |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UBTC | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.7 bp | -3.7 bp | -9.0 bp | -15.4 bp | 1 h | $900,751 |
| UETH | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.9 bp | -8.0 bp | -14.8 bp | -21.5 bp | 1 h | $305,427 |
| USOL | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.8 bp | -11.1 bp | -18.6 bp | -23.7 bp | 1 h | $134,534 |
| UZEC | A | 2.0% | 4946 / 4946 / 4946 | 206.1 d | +2.7 bp | -39.9 bp | -166.4 bp | -461.1 bp | 9 h | $229,293 |
| XMR2 | B | 10.5% | 354 / 510 / 754 | 31.4 d | +38.8 bp | -232.0 bp | n/a | -501.8 bp | 11 h | $46,322 |
| XMRN | insufficient history | - | 244 / 456 / 621 | 25.9 d | +0.5 bp | -315.2 bp | n/a | -1161.2 bp | 4 h | $863 |
| HXMR | insufficient history | - | 162 / 437 / 438 | 18.2 d | -22.3 bp | -528.7 bp | n/a | -642.7 bp | 18 h | $36,485 |
| XMR1 (control, pre-break) | B | 6.0% | 4441 / 4441 / 4478 | >= 186.6 d | -1.4 bp | -83.7 bp | -287.7 bp | -800.2 bp | 7 h | $53,441 |

Observed = traded on Hyperliquid, with a reference close for the same hour.

UBTC, UETH and USOL traded before Hyperliquid's 5,000-hour window began, so their window starts on the first hour it serves. XMR1's figures differ slightly from the earlier study's (0.1st percentile −287.7 bp against −290.2 bp). The rules convert Monero with the Coinbase USDT-USD close; the earlier study used KuCoin USDC-USDT.

## Supply: the pre-registered float, and a labelled follow-up

**Deployer-held share** (live, read 2026-12-14 06:04-06:05 UTC): 0.0000% for UBTC, UETH, USOL, UZEC and XMRN; 99.9891% for XMR2; 0.0005% for HXMR; 66.9941% for XMR1.

**Pre-registered (RULES.md).** The float outside the genesis holder is rebuilt from that address's public ledger updates and spot fills at the close, and at the break for XMR1. It is reconciled to the holder's live balance within 0.0001% of supply; that tolerance is 21 BTC on UBTC.
- **The four Unit tokens:** the genesis holder moved the whole mint to a second address in one transfer. UBTC's 21,000,000 went to 0x574bafce69d9411f662a433896e74e4f153096fa on 2025-02-01 01:40. So the pre-registered float equals the mint: 21,000,006.6 BTC for UBTC. The 7.6 BTC above the mint is the reconciliation gap, inside tolerance. This metric says nothing about bridged supply for these four.
- **XMR2:** 2,200 XMR outside the genesis holder ($905,782).
- **XMRN:** 31.99 XMR ($13,171), minted through the HyperEVM system address 0x2000…0538.
- **HXMR:** 73,662 XMR ($30,328,044), in 8 transfers, the largest 15,000.
- The Monero USD values use the last reference hour, 2026-11-30 08:00 UTC, because KuCoin has no close at the December 11 close.
- **XMR1:** not reconstructable. The holder's whole ledger was paged: 221,850 entries from 2025-12-17 to 2026-11-23, archived. The rebuild still misses the live balance by 7,204.08 XMR1, far outside the 20 XMR1 tolerance. Hyperliquid's fills endpoint may not return a long trade history in full.

**XMR1, described after the fact, not a rule.** Before the break, XMR1's genesis holder sent 112 outbound XMR1 transfers totalling 1,408,763.74 XMR1. The largest was 100,000; seven transfers were that size, the first on 2026-01-17. Every transfer is listed in `xmr1_outbound_prebreak.txt`, with its time, amount, destination and hash. These are public ledger records. They don't establish where the tokens went next or why the token broke.

**Added after the rules commit, not pre-registered; it sets no tier.** For the four Unit tokens, the supply outside both the genesis holder and the second address, from live balances read with the run:

| Token | Second address | Supply outside both (live) | At the close reference |
|---|---|---:|---:|
| UBTC | 0x574bafce69d9411f662a433896e74e4f153096fa | 12,471.71920597 BTC | $579,638,740 |
| UETH | 0x8dafbe89302656a7df43c470e9ebcb4c540835c0 | 59,527.84569828 ETH | $85,460,556 |
| USOL | 0xa822a9ceb6d6cb5b565bd10098abcfa9cf18d748 | 554,914.04338920 SOL | $31,080,736 |
| UZEC | 0x54cd89623888e8010fdea1c62e86265a9c6da950 | 148,181.58222457 ZEC | $104,223,516 |

This is the Unit token supply in other hands on Hyperliquid. It is not a reserve check: the bridged coins on the source chains are not read here.

## Monero follow-up to the close (added after the rules commit, not pre-registered; sets no tier)

KuCoin's XMR-USDT hourly closes end at 2026-11-30 08:00 UTC. For the hours after that, up to the close, this follow-up uses the Bitfinex `tXMRUSD` hourly close ([open time ms, open, close, high, low, volume]).
- **Splice check:** 4,724 overlapping hours, with a median Bitfinex minus KuCoin × USDT-USD gap of +2.7 bp and a largest of 560.3 bp.
- **Bitfinex row for the hour ending at the close:** `[1797019200000, 321.49, 321.11, 325.74, 320.68, 49.23402484]`.

| Token | Pre-registered (hours, tier, haircut) | Extended: hours | Last observed | Median | 1st pct | Worst hour | Tier | Haircut | Float (USD at the close) |
|---|---|---:|---|---:|---:|---:|---|---:|---:|
| XMR2 | 354, B, 10.5% | 510 | 2026-12-11 19:00 | +40.2 bp | -247.7 bp | -501.8 bp | B | 10.5% | $706,442 |
| XMRN | 244, insufficient history | 456 | 2026-12-11 20:00 | -6.3 bp | -282.7 bp | -1161.2 bp | insufficient history | - | $10,273 |
| HXMR | 162, insufficient history | 437 | 2026-12-11 20:00 | +19.9 bp | -339.2 bp | -642.7 bp | insufficient history | - | $23,653,605 |

No tier or haircut changes. If they had differed, the manager should take the higher haircut, because the pre-registered window misses December. The float values at the close replace the November 30 valuations above for a reader who wants a close-dated figure. The source doesn't say why KuCoin's series ends, and this note doesn't guess.

## Inputs

| Input | Source (keyless) | Window |
|---|---|---|
| Hourly candles, token map | Hyperliquid `https://api.hyperliquid.xyz/info`: `candleSnapshot` 1h, `spotMeta` | latest 5,000 hours to 2026-12-11 21:00 UTC |
| BTC, ETH, SOL, ZEC, USDT reference | Coinbase Exchange candles, 1h, e.g. [BTC-USD](https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start=2026-12-11T16:00:00Z&end=2026-12-11T21:00:00Z) | same hours |
| Monero reference | KuCoin `XMR-USDT` 1h, [api.kucoin.com](https://api.kucoin.com/api/v1/market/candles?type=1hour&symbol=XMR-USDT&startAt=1795651200&endAt=1795680000) × Coinbase USDT-USD (KuCoin's series ends 2026-11-30 08:00 UTC) | same hours |
| Monero follow-up | Bitfinex [`tXMRUSD` 1h](https://api-pub.bitfinex.com/v2/candles/trade:1h:tXMRUSD/hist?start=1797019200000&end=1797022799999&limit=10&sort=1) | hours after 2026-11-30 08:00 to the close |
| Supply, holders, history | Hyperliquid `tokenDetails`, `spotClearinghouseState`, `userNonFundingLedgerUpdates`, `userFillsByTime` | live reads (pull times in the report) |

The archives hold every response raw:
- `reads_bridged.json`: token details and balances, 16 KB;
- `reads_bridged_bulk.json`: candles;
- `reads_bridged_ledgers.json.gz`: ledger and fill pages, gzip with a fixed mtime, so its bytes are stable.

## Method

The rules are in `RULES.md`, unchanged since c3825e7:
- Basis = Hyperliquid close / reference close − 1, over hours where the Hyperliquid candle traded.
- T = the 0.1st percentile with 2,000+ hours, else the worst hour.
- Tiers apply in order:
  1. under 30 days of history: insufficient history;
  2. ineligible if any of: |median| > 100 bp, T < −1,000 bp, a run beyond 50 bp over 168 h, or median hourly volume under $1,000;
  3. Tier A if all of: 2,000+ hours, |median| ≤ 25 bp, T ≥ −200 bp, run ≤ 24 h, median volume ≥ $10,000. Haircut max(1%, −T);
  4. Tier B otherwise. Haircut max(5%, 2 × −T).

  Haircuts round up to 0.5%. They ignore position size.

## Results and judgment

- *Measured:* the four Unit tokens hold their pegs within a few basis points in normal hours. UZEC's tail is wider: −166.4 bp at the 0.1st percentile.
- *Measured:* every Monero token runs a wider basis than the Unit majors, and three of them have less than five weeks of trading.
- *Judgment:* a haircut screen built only on peg history ranked XMR1, the token that failed, as safer than XMR2. A reserve rule needs an issuer test that peg data can't supply, such as a public reserve check or a cap per bridge operator.

## What would change the call

- A Unit token's basis widening past 25 bp at the median, or its run beyond 50 bp past a day: Tier A becomes B.
- XMRN and HXMR reaching 30 days of history: XMRN had 25.9 days at the close, HXMR 18.2.
- Any public reserve check for a bridge. That would let a rule use supply against reserves instead of peg history.

## Hashes

`SHA256SUMS.txt` (check with `sha256sum -c SHA256SUMS.txt`; RULES.md is the file committed in c3825e7):

```
5ec03bbe70258dd087d21221caf68049cf424beb5502bc3be534c588a48146fc  bridged_haircut.py
545f9068fc2188c3dc9aa9002586b620031988da619ccb968840d123e6bc14d8  test_bridged_haircut.py
dcddddb5cca340c9a4d192b38b8f2da129c293ee03c0b87de9a787dc967d4f74  bridged_haircut_2026-12-11.csv
344f1eedf3dd41f245463bcd9f47f8ad0f16fc0818118e25f2edd7dc2576cfff  xmr1_outbound_prebreak.txt
1b9c3ce9b62eadaf78bfeb2347d865cf8cec5e70d2c39e15ea74538f0f91bdeb  reads_bridged.json
a865c610bc3fd51179e80d381df885c40a77296f58fbb9a1b69ac9584d7d1e62  reads_bridged_bulk.json
785cf772e667c26951045ea21cd43e4aece4eadb916f7406e343a516b7bf8948  reads_bridged_ledgers.json.gz
f637c8fb865461ffa88942fa500d303cde14570c31708ea148f22e32eef9d857  RULES.md
```

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-11-bridged-haircut
sha256sum -c SHA256SUMS.txt
python bridged_haircut.py                 # replays from the archives, no network; prints the report and "N PASS, 0 FAIL"
python -m unittest -v test_bridged_haircut
python bridged_haircut.py --fetch         # re-reads every public source; Hyperliquid serves only the latest 5,000 hours
```

Python 3.9+, standard library only. Outputs: `bridged_haircut_2026-12-11.csv`, `report_bridged_haircut_2026-12-11.md`, `xmr1_outbound_prebreak.txt`.

Since 2026-12-18 the script reads through the shared module [`../replaykit/replaykit.py`](../replaykit/replaykit.py), so run it from a clone of this repository, not as a single downloaded file. The archives and result CSVs are unchanged: [`.github/workflows/replay-notes.yml`](../.github/workflows/replay-notes.yml) reruns them offline and checks each CSV's sha256. The script hash above is the current one; the earlier single-file script is in the git history.

AI assistance: an AI coding assistant drafted the script, tests and this memo under the author's direction. Every figure above is printed by the script from the archived public reads.
