# Pendle dollar-stablecoin PT spreads over Treasury bills, by issuer (close of December 11, 2026)

**Decision for a network treasury holding idle dollars:**
- **A high fixed yield here is not a recommendation.** Seven Pendle principal tokens pass the screen: a dollar asset, at least $2M of on-chain liquidity, and more than 30 days to maturity at the Ethereum close block. Their spreads over the matched bill run from +13 bp (sUSDe) to +1702 bp (sUSDfr). In five of the seven, the underlying's own realized yield explains almost all of the spread. The PT market is pricing the issuer's current payout, and that payout is what the spread is paying for.
- **Size changes the answer.** After a $250,000 purchase at the same block:
  - sUSDe's fixed yield falls to 3.803% and reUSD's to 3.850%. Both are below their bills (4.325% and 4.523%).
  - reUSDe can't fill $250,000 at all: Pendle's RouterStatic reverts with "Slippage: APPROX_EXHAUSTED". $100,000 fills at 10.021%.
- **Only sUSDfr carries a large unexplained residual** (+532 bp above its realized 30-day yield), with apyUSD next at +165 bp. The residual is unexplained, not credit: it mixes points, expected rate changes and credit.

Constraints: one block (26609525, 2026-12-11 20:59:59 UTC); simple actual/365 on every rate; held to maturity; recovery 0% and 50% for the loss reading.

**Who uses this:** a network treasury or reserve manager deciding which synthetic-dollar fixed yields to hold against bills, and in what size. The script reruns at another close with `--date`.

## Ranked by spread over the bill (measured; `report_pendle_spreads_2026-12-11.md`)

| Rank | PT market | Asset | Days | Liquidity | Fixed | Bill | **Spread** | Loss prob. R=0 / R=50% | Fixed after $250K |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | sUSDfr (2027-01-28) | USDfr | 47.1 | $6,377,281 | 21.242% | 4.220% | **+1702 bp** | 17.02% / 34.04% | 19.541% (170 bp lower) |
| 2 | apyUSD (2027-02-11) | apxUSD | 61.1 | $2,859,914 | 15.127% | 4.289% | **+1084 bp** | 10.84% / 21.67% | 13.608% (152 bp lower) |
| 3 | sUSDx (2027-03-25) | USDx | 103.1 | $2,954,778 | 12.487% | 4.404% | **+808 bp** | 8.08% / 16.17% | 9.249% (324 bp lower) |
| 4 | reUSDe (2027-05-20) | USDe | 159.1 | $2,118,725 | 12.248% | 4.523% | **+773 bp** | 7.73% / 15.45% | does not fill; $100,000 fills at 10.021% |
| 5 | strUSD (2027-02-25) | trUSD | 75.1 | $3,234,433 | 10.238% | 4.325% | **+591 bp** | 5.91% / 11.82% | 9.506% (73 bp lower) |
| 6 | reUSD (2027-05-20) | USDC-scaled18 | 159.1 | $2,715,379 | 7.246% | 4.523% | **+272 bp** | 2.72% / 5.45% | 3.850% (340 bp lower) |
| 7 | sUSDe (2027-02-25) | USDe | 75.1 | $3,769,396 | 4.456% | 4.325% | **+13 bp** | 0.13% / 0.26% | 3.803% (65 bp lower) |

## Ranked by residual (fixed minus realized underlying yield; unexplained, not credit)

| Rank | PT market | Fixed | Realized (window) | Realized - bill | **Residual** |
|---:|---|---:|---:|---:|---:|
| 1 | sUSDfr | 21.242% | 15.920% (30.0 d) | +1170 bp | **+532 bp** |
| 2 | apyUSD | 15.127% | 13.474% (30.0 d) | +918 bp | **+165 bp** |
| 3 | reUSD | 7.246% | 6.847% (14.0 d, SY younger than 30 d) | +232 bp | **+40 bp** |
| 4 | reUSDe | 12.248% | 11.887% (14.0 d, SY younger than 30 d) | +736 bp | **+36 bp** |
| 5 | strUSD | 10.238% | 10.060% (30.0 d) | +573 bp | **+18 bp** |
| 6 | sUSDx | 12.487% | 12.352% (30.0 d) | +795 bp | **+14 bp** |
| 7 | sUSDe | 4.456% | 5.017% (30.0 d) | +69 bp | **-56 bp** |

reUSD's and reUSDe's SYs return no exchange rate 30 or 21 days before the close, so their realized yield uses the 14 days back to the first read that returns one. This is flagged in the table.

## Universe and exclusions

All 48 markets Pendle lists as active on Ethereum were read on-chain at the close block; `report_pendle_spreads_2026-12-11.md` lists each with its reason. Among the exclusions:
- **siUSD,** the largest pool ($16,981,377), at 26.1 days.
- **USD3, sUSD3, sUSDf and WOUSD,** at 5.1 days.
- **Every other dollar market,** for liquidity under $2M.

The dollar test is the asset's on-chain `symbol()` containing "USD". Six markets fail it (STRCx, fxSP, AID, USN, WETH, stETH). Each of them also fails on liquidity, so the symbol test decides no outcome.

## Inputs

| Input | Source (keyless) | Pinned to |
|---|---|---|
| Market state (`_storage`: totalPt, totalSy, lastLnImpliedRate), `readTokens`, `expiry` | each market contract via a public Ethereum node, e.g. [sUSDe market](https://etherscan.io/address/0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2) | block 26609525 |
| SY `exchangeRate`, `assetInfo`; asset `symbol`, `decimals` | SY and asset contracts | blocks 26609525 and the window start |
| $250,000 quote | Pendle RouterStatic [0x263833d47eA3fA4a30f269323aba6a107f9eB14C](https://etherscan.io/address/0x263833d47ea3fa4a30f269323aba6a107f9eb14c) `swapExactSyForPtStatic`, address from Pendle's [deployments file at commit 82e69f0](https://raw.githubusercontent.com/pendle-finance/pendle-core-v2-public/82e69f0b2279c85f250a87cb0fe16a2b432ebb72/deployments/1-core.json) (2026-11-16) | block 26609525 |
| Market list | [Pendle active markets API](https://api-v2.pendle.finance/core/v1/1/markets/active) (candidates only; every screen value is on-chain) | pulled with the run |
| Cross-check | Pendle API hourly record at the close (implied APY) | 2026-12-11T21:00:00Z |
| Treasury bills | [Treasury daily bill rates CSV, 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv) | row 12/11/2026 |

Every raw response is archived: on-chain reads and API records in `reads_pendle_spreads.json`, and the market list, deployments file, bill CSV and block headers in `reads_pendle_spreads_bulk.json`.

## Method

1. **PT price** = exp(−lastLnImpliedRate / 1e18 × days / 365). Pendle stores ln(1 + implied APY). **Fixed yield** = (1 / price − 1) × 365 / days.
2. **Bill:** Treasury's bank discount d for each bill, converted to simple actual/365 as (1 / (1 − d·t/360) − 1) × 365 / t, then interpolated linearly by days. **Spread** = fixed − bill.
3. **Realized** = (SY rate at the close / SY rate at the window start − 1) × 365 / window days. The window is 30 days, or 21, 14 or 7 when the SY is younger. **Residual** = fixed − realized.
4. **Loss probability** = spread / (1 − recovery): the annual default probability the spread would just compensate, at 0% and 50% recovery. It is a reading of the price, not a forecast.
5. **Size:** RouterStatic `swapExactSyForPtStatic(market, SY in)` with SY in = $250,000 of the asset at the SY rate. The fixed yield after the trade uses the average price, $250,000 / PT out. If $250,000 reverts, the largest of $100,000, $50,000 and $25,000 that fills is quoted.
6. **Liquidity** = totalSy at the SY rate + totalPt at the PT price, in asset units, which are taken as dollars.

## Results and judgment

- *Measured:* the spread over bills is mostly the underlying's realized yield. Five of seven residuals sit between −56 and +40 bp; sUSDfr (+532 bp) and apyUSD (+165 bp) are the exceptions.
- *Measured:* the loss probability the spreads would compensate runs from 0.13% (sUSDe, at 0% recovery) to 34.04% a year (sUSDfr, at 50% recovery).
- *Measured:* a $250,000 ticket costs between 65 bp (sUSDe) and 340 bp (reUSD) of fixed yield. reUSDe's pool can't fill it.
- *Judgment:* for a treasury comparing against bills at size, sUSDe and reUSD don't pay. The higher spreads compensate the risk of the issuers' own strategies, which these reads don't measure. Sizing them belongs in a credit limit, not a yield ranking.

## What would change the call

- sUSDe's fixed yield after size rising above its 4.325% bill, or bills falling.
- Deeper pools: the $250,000 cost falls as liquidity grows.
- A public reserve or strategy disclosure for an issuer, which would let the residual be split further.

## Hashes

`SHA256SUMS.txt` (check with `sha256sum -c SHA256SUMS.txt`):

```
d9634f2d799bc2cf9c348929bd9353a9fadf769c1f82f5374e2d3bb648a4bdd5  pendle_spreads.py
24694cb3803360db453265bfaa4a173e0a55d51eb781b68e5ef6239dcdc31545  test_pendle_spreads.py
76ea3c2bb0f533356d01774201748210536316dcaf45582683b22cc4a11a0c3c  pendle_spreads_2026-12-11.csv
fb9e04475472fc7e11b4146c664379a732cfa010d882f7998ed164d292dc8138  reads_pendle_spreads.json
d260ebba45ba2c2a92f2c913f306b68ba84e476bd324a4942b9b8e39be645da8  reads_pendle_spreads_bulk.json
```

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-11-pendle-spreads
sha256sum -c SHA256SUMS.txt
python pendle_spreads.py                 # replays from the archives, no network; prints the report and "N PASS, 0 FAIL"
python -m unittest -v test_pendle_spreads
python pendle_spreads.py --fetch         # re-reads every public source, keyless
```

Python 3.9+, standard library only. Outputs: `pendle_spreads_2026-12-11.csv`, `report_pendle_spreads_2026-12-11.md`.

Since 2026-12-18 the script reads through the shared module [`../replaykit/replaykit.py`](../replaykit/replaykit.py), so run it from a clone of this repository, not as a single downloaded file. The archives and result CSVs are unchanged: [`.github/workflows/replay-notes.yml`](../.github/workflows/replay-notes.yml) reruns them offline and checks each CSV's sha256. The script hash above is the current one; the earlier single-file script is in the git history.

AI assistance: an AI coding assistant drafted the script, tests and this memo under the author's direction. Every figure above is printed by the script from the archived public reads.
