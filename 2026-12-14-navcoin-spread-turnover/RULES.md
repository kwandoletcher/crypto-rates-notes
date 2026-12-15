# What the white paper's 50/5 bp primary spread earns at real bill-fund turnover: rules, fixed before the year of logs is pulled or any turnover is computed

These rules are committed before the script pulls the 365 days of logs or computes any turnover, income or break-even size. The repository history shows this file first and the results commit after it.

## What was already known when the rules were written

The rules were not written blind. Before writing them we had:

- **A 28-day test read** (December 15, 2026, 02:01 UTC; `probe2.py` and `probe2_out.txt` in this folder). It covered blocks 26431068 to 26631068.
  - Supply at the close: OUSG 1,090,412.88; USTB 49,353,308.90; USYC 15,602,144.12; BUIDL 165,351,609.05.
  - Raw mint / burn totals: OUSG 99,208.31 / 97,505.84; USTB 23,423,806.58 / 14,693,889.01; USYC 450,019,729.10 / 465,675,630.54; BUIDL 455,713.79 / 5,428,093.26.
  - The top counterparties of each.
- **Pre-rules lookups** (02:10:50 to 02:12:07 UTC; all 39 responses archived with pull times in `prerules_lookups.json.gz`; the same Blockscout names were first viewed at about 02:09 UTC):
  - Blockscout names for 17 counterparties. Among them: USYC's 0x231d…3f12 `CrossChainTeller` and 0xfd78…f002 `TokenMinterV2`; OUSG's 0x9335…643a `OUSG_InstantManager`; USTB's 0x4c21…54cf `RedemptionIdle` and 0x569d…c4f0ec `RedemptionVaultWithUSTB`. Also 0x72be…b63d `GnosisSafe`, 0xb1a6…629b `Safe`, and 0x44ce…3988, a delegated account with a code name.
  - Plain addresses with no name: OUSG 0x4b50…1eb3; USTB 0x1fcc…03a7, 0xb32d…f0fb, 0x0a49…cf0d, 0xd886…f0e7; USYC 0xed96…59d5, 0x5310…6924; BUIDL 0x8780…4200, 0xed71…cf72.
  - The verified ABIs and sources of the four tokens. USTB's token emits `Mint` on every mint, `Subscribe`/`SubscribeV2` on on-chain subscriptions, `Bridge` from `bridge()`, `OffchainRedeem` on holder redemptions and `AdminBurn` from `adminBurn()`. OUSG's, USYC's and BUIDL's tokens declare no events that classify a mint or burn.
  - Both USTB NAV feeds at the close block and 365 days back (see below).
- **The white paper**, `postfiatorg/postfiatl1v2` `docs/whitepaper.md` at commit 8d03798fd546d5fcd052090fb5f49a7bc3597436 (`whitepaper_8d03798.md`). Line 211: "A simple illustrative spread schedule charges 50 basis points on subscription and five on redemption … It predicts neither demand nor net income." Line 213: "Consider a validator spending $3,000 per month on operations".

No turnover, income or break-even figure had been computed for any window.

## Funds and NAV sources (Ethereum mainnet)

| Fund | Token | Decimals | NAV at each daily block |
| --- | --- | --- | --- |
| OUSG | 0x1b19c19393e2d034d8ff31ff34c81252fcbbee92 | 18 | Ondo oracle 0x9cad45a8bf0ed41ff33074449b357c7a1fab4094, `getAssetPrice(OUSG)`, 18 decimals |
| USTB | 0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e | 6 | `SuperstateOracle` 0xe4fa682f94610ccd170680cc3b045d77d9e528a8 ("Realtime USTB Net Asset Value per Share (NAV/S) Oracle"), `latestRoundData`, 6 decimals. This is the feed RedemptionIdle read on December 11. The Chainlink "USTB NAV per Share" proxy 0x289b5036cd942e619e1ee48670f98d214e745aac is read too, as a printed cross-check. |
| USYC | 0x136471a34f6ef19fe571effc1ca711fdb8e49f2b | 6 | USYC oracle 0x74f2199aeb743f68f05943e5715a33eaf2b61f53, `latestRoundData`, 18 decimals |
| BUIDL | 0x7712c34205737192402172409a8f7ccef8aa2aec | 6 | $1.00 by design |

If a NAV read fails at a block, the latest earlier daily value is used and the day is flagged. If there is none, that day's flows are left unvalued and counted.

## Blocks and windows

- **Close:** 4:00 PM ET, December 14, 2026 = 21:00 UTC; close block 26631068.
- **Daily blocks:** the last block at or before 4:00 PM New York time on each of the 365 calendar days ending December 14, 2026. Weekends are included and early closes ignored. That is 21:00 UTC under EST (to March 7, 2026, and from November 1, 2026) and 20:00 UTC under EDT (March 8 to October 31, 2026). Supply and NAV are read at each.
- **Windows:** 30, 90 and 365 days. A window runs from the block after its start-day block to the close block, inclusive.

## Logs

Two pulls per token, each from the 365-day-back block (with an extra 30-day lead for the churn rule) to the close block, using `eth_getLogs` in fixed block chunks:
- every `Transfer` log from the zero address (mint) or to the zero address (burn);
- every log the token contract itself emits in the same span. These are matched to the mint and burn logs by transaction hash.

The counterparty is the recipient of a mint and the sender of a burn. Amounts stay in integer raw units until valued. Each counterparty's code at the close block (`eth_getCode`; code that is only an EIP-7702 delegation designator, `0xef0100` plus an address, counts as no code) and its Blockscout name are archived. Each contract classed as a bridge is also cross-checked on Sourcify.

## Classification, applied in this order

Each log gets exactly one class, and the per-log CSV carries it.

1. **Bridge leg.** Either:
   - the token's own event in the same transaction is a bridge event (USTB `Bridge`); or
   - the counterparty's verified contract name, or its proxy's implementation name, contains `CrossChain`, `TokenMinter`, `TokenMessenger`, `Bridge`, `TokenPool`, `Wormhole`, `LayerZero`, `CCIP` or `Teleport` (case-insensitive), or the whole word `OFT` (case-sensitive).

   "Bridge" is inferred from names and events; net bridge flow is reported per fund.
2. **Issuer-internal.** The token's own admin event in the same transaction (USTB `AdminBurn`), or a mint to or burn from the token contract's own address in a transaction that carries no `Subscribe`, `SubscribeV2` or `OffchainRedeem`.
3. **Dividend mint** (BUIDL only, which pays its yield as new tokens). A BUIDL mint in a transaction that holds 5 or more BUIDL mint logs.
4. **Same-size churn.** A mint and a burn of the same fund with exactly the same raw amount, either in the same transaction or with the same counterparty within 7,200 blocks (about one day). Matched greedily in block and log order; both legs are churn. Exact matches between different counterparties within 7,200 blocks are flagged in the CSV and stay in their class. USYC's paired leg is carried by rule 1, not this one: its amounts differ.
5. **Unclassified.** Any of:
   - a USTB mint whose transaction carries `Mint` but no `Subscribe` or `SubscribeV2` (an off-chain-settled subscription or a bridge-in; the token does not say which);
   - any remaining log whose counterparty has no code at the close block (code that is only an EIP-7702 delegation designator, `0xef0100` plus an address, counts as no code) and both received mints and sent burns of this fund in the 365 days.
6. **Holder subscription / redemption.** Every remaining mint is a subscription and every remaining burn a redemption. This includes flows through the issuers' subscription and redemption contracts (OUSG_InstantManager, RedemptionIdle, the USYC Teller), third-party vaults, and USTB's `Subscribe` and `OffchainRedeem`.

**Direction of the bias.** A real holder who both subscribes and redeems within the year falls into class 5. So the lower bound (holder flows only) leaves out some of the most active real holders and understates turnover. The upper bound (holder plus unclassified) overstates it if those addresses are issuer or bridge operations. For OUSG, USYC and BUIDL, a bridge that burns straight from a holder's address without a named contract cannot be seen; it stays in holder flows.

## Measures

- **Value** of a log = raw amount / 10^decimals × the fund's NAV at the latest daily block at or before the log's block.
- **Supply denominator** for a window = the mean, over the window's days, of daily `totalSupply` × NAV (Ethereum only).
- **Primary turnover per dollar of supply** = (subscriptions + redemptions) / supply denominator. Shown per window, annualized (× 365 / days), and split into subscriptions and redemptions.
- **Bounds.** The lower bound counts holder flows; the upper bound adds unclassified flows. The headline gives both, side by side.
- **Spread income** at the paper's schedule = 0.0050 × subscriptions + 0.0005 × redemptions per window, annualized and divided by the supply denominator, in basis points of assets a year.
- **Break-even assets** for a yearly cost C = C / (annualized spread income per dollar of assets). C = $36,000 (the paper's $3,000 a month), $100,000, $250,000 and $500,000, for each fund, window and bound. Where income is zero, break-even is "not defined".
- **USYC reconciliation.** The same pull over the probe's 200,000 blocks reproduces its raw totals exactly (450,019,729.10 minted, 465,675,630.54 burned), then shows the raw-to-classified bridge.

## Checks the script must print (PASS/FAIL)

- Each daily block is the last at or before its close.
- For each fund, the mints minus burns over the 365 days equal the change in `totalSupply` between the 365-day-back block and the close block, in raw units.
- Every log has exactly one class, and the class totals add up to the raw totals.
- The probe's 200,000-block raw totals are reproduced exactly.
- BUIDL dividend mints over 365 days, divided by mean supply, lie between 2% and 6% (a yield near the bill).
- The USTB SuperstateOracle and Chainlink values are within 0.1% of each other at the close block.
- Every archived input matches SHA256SUMS. Two runs produce byte-identical outputs, the per-log CSV included.

## Limits stated in the memo

Ethereum supply only; funds that also live on other chains have more assets and flows than counted here. Classification rests on public contract names, the tokens' own events and amount matching. The unclassified share is reported for every fund and window. The paper's schedule is illustrative; this study prices it, it does not recommend it.
