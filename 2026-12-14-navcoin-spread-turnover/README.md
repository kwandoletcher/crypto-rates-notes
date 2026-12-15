# What the white paper's 50/5 bp primary spread earns at real bill-fund turnover: OUSG, USTB, USYC and BUIDL on Ethereum, 365 days to the Dec 14, 2026 close

Rules for this study were committed before the year of logs was pulled or any turnover was computed: [RULES.md](RULES.md), commit 0404727 at 02:15:01 UTC December 15. Every figure below is printed by `turnover.py` from the archived reads in this folder.

## Decision

**For a NAVCoin issuer or network treasury setting primary spreads and a minimum launch size:**

- **At the paper's schedule (50 bp on subscriptions, 5 bp on redemptions) and 365-day observed turnover, spread income is:** OUSG 84.75 bp of assets a year; BUIDL 39.35 bp; USTB 33.72 bp counting holder flows only; USYC 14.27 bp holder-only. Adding the unclassified flows gives upper bounds of 384.02 bp (USTB) and 108.36 bp (USYC), in which unclassified flows are 75.65% and 76.28% of the volume.
- **Assets needed to cover the paper's $3,000 a month ($36,000 a year):** OUSG $4,247,609; BUIDL $9,148,928; USTB $10,677,681 holder-only ($937,448 only if every unclassified flow is a holder's); USYC $25,227,083 holder-only ($3,322,112 on the same condition). To cover $500,000 a year: OUSG $58,994,574; BUIDL $127,068,449; USTB $148,301,125 holder-only ($13,020,113); USYC $350,376,152 holder-only ($46,140,451).
- **At 365 days subscriptions paid most of the income** (OUSG $2,070,506 of $2,573,548; BUIDL $644,038 of $710,387); in the last 30 days BUIDL and USYC (holder-only) had no subscriptions and earned only the 5 bp leg.
- **The 365-day figure is the longest sample, not a floor:** BUIDL's last 30 days annualize to 1.97 bp, where $36,000 needs $182,813,408. OUSG earned 63.59, 79.69 and 84.75 bp over 30, 90 and 365 days.

This study prices the paper's schedule; it does not recommend it.

**Who uses this:** a NAVCoin issuer or network treasury deciding what primary spread to charge and what asset base it needs before spread income covers validator or operating costs.

## Snapshot

- Close: 4:00 PM ET, Monday, December 14, 2026 = 21:00 UTC; close block 26631068.
- Windows: 30, 90 and 365 days, each from the block after its start-day block (26415770, 25985110, 24013387) to the close block. Logs were pulled from block 23797387, a 30-day lead for the churn rule.
- Daily blocks: the last block at or before 4:00 PM New York time on each of the 365 days plus the start-day block; supply and NAV are read at each. A window's supply denominator is the mean over its own days' closes.
- White paper: `postfiatorg/postfiatl1v2` `docs/whitepaper.md` at 8d03798, line 211: "A simple illustrative spread schedule charges 50 basis points on subscription and five on redemption." Line 213: "Consider a validator spending $3,000 per month on operations".

## Not observable on Ethereum, flagged and not filled in

- **Other chains.** USTB, USYC and BUIDL also live on other chains. Supply and flows here are Ethereum only.
- **Who the unclassified addresses are.** RULES.md puts a no-code address that both minted and burned a fund in the year, and every USTB mint without a `Subscribe` event, in "unclassified". The unclassified share of holder-plus-unclassified flow is USTB 79.41%, 72.02% and 75.65% (30, 90, 365 days); USYC 22.34%, 38.22% and 76.28%; OUSG 0; BUIDL under 0.001%.
- **USTB's off-chain-settled subscriptions and bridge-ins** both emit `Mint` without `Subscribe`. The token does not say which, so they stay unclassified.
- **Holders that both subscribe and redeem through a contract** stay in holder flows: rule 5 catches only no-code addresses. USYC's Safe 0xb1a6…629b subscribed $15,435,304 and redeemed $14,004,519.
- **Bridge names rest on Blockscout for the largest contract.** CrossChainTeller 0x231d…3f12, behind most of USYC's bridge volume, is not on Sourcify (HTTP 404). The other three bridge-named contracts are exact matches there: TokenMinterV2 and two CrossChainTellers, one of which (0x3372…4a63) appears only in the 30-day lead.
- **Sourcify was read for the four bridge-named contracts only.** BoringVault 0xe72f…8cb9 and the other USTB counterparties classed bridge by USTB's own `Bridge` event were not looked up; their class rests on that event.
- **Bridges that burn straight from a holder's address** without a named contract cannot be seen for OUSG, USYC or BUIDL; they stay in holder flows.

## Inputs

| Input | Source | Pulled (UTC, Dec 15) |
| --- | --- | --- |
| Daily blocks | DefiLlama block hint `https://coins.llama.fi/block/ethereum/{ts}`, then block headers by `eth_getBlockByNumber` on the keyless public node `https://gateway.tenderly.co/public/mainnet` | 02:16:14-02:38:05 |
| Supply and NAV at each daily block | Multicall3 `tryAggregate` of `totalSupply()` on [OUSG](https://etherscan.io/address/0x1b19c19393e2d034d8ff31ff34c81252fcbbee92), [USTB](https://etherscan.io/address/0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e), [USYC](https://etherscan.io/address/0x136471a34f6ef19fe571effc1ca711fdb8e49f2b), [BUIDL](https://etherscan.io/address/0x7712c34205737192402172409a8f7ccef8aa2aec); Ondo oracle [0x9cad…4094](https://etherscan.io/address/0x9cad45a8bf0ed41ff33074449b357c7a1fab4094) `getAssetPrice(OUSG)`; SuperstateOracle [0xe4fa…28a8](https://etherscan.io/address/0xe4fa682f94610ccd170680cc3b045d77d9e528a8) and Chainlink [0x289b…ac](https://etherscan.io/address/0x289b5036cd942e619e1ee48670f98d214e745aac) `latestRoundData()`; USYC oracle [0x74f2…1f53](https://etherscan.io/address/0x74f2199aeb743f68f05943e5715a33eaf2b61f53) `latestRoundData()`; BUIDL at $1.00 | 02:16:14-02:38:05; direct reads at days 0, 30, 90 and 365 in `reads_key.jsonl`, 02:16:17-02:38:11 |
| Mint and burn logs | `eth_getLogs`, `Transfer` from or to the zero address, 200,000-block chunks, same node | 02:38:12-02:43:29 |
| Token events for matching | `eth_getLogs` of every log each token emits, same spans | 02:38:12-02:43:29 |
| Counterparty labels | `eth_getCode` at the close block; Blockscout `https://eth.blockscout.com/api/v2/addresses/{a}`; Sourcify for bridge-named contracts | 02:43:29-02:51:53 |

Archive files: `reads_key.jsonl`, `reads_daily.jsonl.gz`, `logs_{OUSG,USTB,USYC,BUIDL}.jsonl.gz`, `labels.jsonl.gz`. Each record keeps the URL, request body, pull time and raw response. `reads_daily.jsonl.gz` is 11 MB because it holds the raw block headers used to pin each daily block, with their transaction lists. Hashes are in `SHA256SUMS`.

## Method

Fixed in [RULES.md](RULES.md). Each mint or burn log gets one class, in this order: bridge leg; issuer-internal; BUIDL dividend mint; same-size churn; unclassified; holder subscription or redemption. A log is valued at the fund's NAV at the latest daily block at or before it. Turnover is subscriptions plus redemptions over the mean daily supply × NAV of the window. Income is 0.0050 × subscriptions + 0.0005 × redemptions, annualized. The lower bound counts holder flows; the upper adds unclassified flows. Break-even assets = yearly cost / annual income per dollar of assets.

## Results

**365 days** (`turnover_summary_2026-12-14.csv` has every window and bound, with break-even assets for $36K, $100K, $250K and $500K)

| Fund | Mean assets | Turnover a year (subs / reds) | Income, bp of assets | Assets to cover $36K | Assets to cover $500K |
| --- | --- | --- | --- | --- | --- |
| OUSG | $303,650,794 | 1.36x / 3.31x | 84.75 | $4,247,609 | $58,994,574 |
| BUIDL | $180,535,636 | 0.71x / 0.74x | 39.35 | $9,148,928 | $127,068,449 |
| USTB, holder only | $650,020,842 | 0.37x / 3.04x | 33.72 | $10,677,681 | $148,301,125 |
| USTB, upper bound with unclassified | | 6.98x / 7.05x | 384.02 | $937,448 | $13,020,113 |
| USYC, holder only | $84,059,000 | 0.19x / 0.99x | 14.27 | $25,227,083 | $350,376,152 |
| USYC, upper bound with unclassified | | 1.86x / 3.11x | 108.36 | $3,322,112 | $46,140,451 |

**Turnover a year, by window (holder only / upper bound)**

| Fund | 30 days | 90 days | 365 days |
| --- | --- | --- | --- |
| OUSG | 2.25x | 3.21x | 4.68x |
| BUIDL | 0.39x | 1.55x | 1.45x |
| USTB | 2.26x / 10.97x | 3.38x / 12.10x | 3.41x / 14.02x |
| USYC | 6.09x / 7.85x | 2.09x / 3.38x | 1.18x / 4.97x |

**Income in bp of assets a year, by window (holder only / upper bound)**

| Fund | 30 days | 90 days | 365 days |
| --- | --- | --- | --- |
| OUSG | 63.59 | 79.69 | 84.75 |
| BUIDL | 1.97 | 18.46 | 39.35 |
| USTB | 18.77 / 361.32 | 31.33 / 335.96 | 33.72 / 384.02 |
| USYC | 30.47 / 52.56 | 10.96 / 30.74 | 14.27 / 108.36 |

**Raw vs classified, 365 days (units).** USYC minted 3,783,686,089.68 and burned 3,876,895,871.86. Of that, 3,644,519,625.75 each way is classed bridge by contract name and nets to zero on Ethereum: two CrossChainTeller contracts mint, and TokenMinterV2 and the same CrossChainTellers burn. USTB's bridge class burned 243,817.95; its churn class matched 146,785.57 each way. BUIDL's dividend mints were 5,894,482.33, which is 3.265% of mean supply, near the bill.

**The USYC reconciliation.** The 28-day probe's raw totals reproduce exactly over blocks 26431068-26631068: 450,019,729.10 minted, 465,675,630.54 burned. By class: bridge 449,441,266.76 each way, churn 1.05 each way, unclassified 578,461.29 minted and 3,138,163.11 burned, holder 0.00 minted and 13,096,199.62 burned. The probe's mints of 2,884% of supply (`probe2_out.txt`) are almost all classed bridge: 449,441,266.76 of 450,019,729.10.

**Concentration (holder class, 365 days).** OUSG: one Safe, 0x72be…b63d, redeemed $595,053,047 of $1,006,084,828, and OUSG's Ethereum supply fell from 6,247,974.35 to 1,090,412.88 units over the year. BUIDL: one address, 0x8780…4200, redeemed $132,697,916 of $132,697,941. USTB: two contracts subscribed $143,018,617 (FrxUSDCustodianWithOracle) and $92,473,116 of $240,441,042. USYC: one Safe, 0xb1a6…629b, subscribed $15,435,304 of $15,647,654.

**The largest unclassified addresses (365 days).** USTB: 0x1fcc…03a7, no code, 97 logs, $1,387,937,411 minted and $1,394,121,413 burned; 0xb677…d045, 1,101 logs, $565,286,251 and $62,282,270; 0x0a49…cf0d, 139 logs, $453,895,658 and $141,570,484. USYC: 0x60fc…f967, $82,597,757 and $83,361,216; 0x5c02…448b, $25,393,676 and $56,058,967. If these are issuer, market-maker or bridge operations, the lower bound applies; if they are holders, the upper.

## Measured, then judgment

- *Measured:* the classified flows, the mean supply denominators, income at the paper's schedule and break-even assets. *Assumed:* the paper's schedule is charged on every holder flow; a NAVCoin's holders would behave like these funds' holders.
- *Judgment:* OUSG and BUIDL have almost no unclassified flow, so 84.75 bp and 39.35 bp are the firmest reads here of what 50/5 earns on a bill fund. Both rest on a few holders, and OUSG's turnover comes from a fund whose Ethereum supply fell from 6,247,974.35 to 1,090,412.88 units. At those rates the paper's $36,000 needs $4.2M to $9.1M of assets, and a $250,000 budget needs $29,497,287 (OUSG) to $63,534,225 (BUIDL). USTB's and USYC's bounds are too wide to size on until the unclassified addresses are named.

## What would change the call

- Naming the large unclassified USTB and USYC addresses moves those funds to one bound.
- A quiet month like BUIDL's last 30 days, which earned 1.97 bp.
- One large holder leaving or arriving, given the concentration above.
- Flows on other chains, which this Ethereum-only study does not count.

## Reproduce

```
python turnover.py
```
Rebuilds every number from the archive files with no network, checks SHA256SUMS, writes `logs_classified_2026-12-14.csv` (one row per log, with its class), `turnover_summary_2026-12-14.csv` and `results_2026-12-14.json`, and prints the checks. `python turnover.py fetch` reads only the sources missing from `reads_raw.jsonl`; `split` writes the archive files from it; `sums` writes SHA256SUMS. Python 3.9+, standard library only.
