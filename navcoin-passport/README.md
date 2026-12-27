# NAVCoin passport

**Can I lend against this NAVCoin, how much, and until when?**

You write a credit policy. The tool reads the coin's published state and prints a passport: a status, a loan limit capped by what redemption can pay, the block it expires after, and what would have to change for the coin to pass.

```
python navcoin_passport.py issue --live b24 --policy policies/lender.json
```

Python 3.9 or later, standard library only, no keys. It reads public data and never touches a wallet.

**Who it is for:** a lender or treasury deciding whether to take a NAVCoin as collateral, and an issuer who wants to see a lender's objections before opening a coin. Nobody holds B24 or BMNRC today, so its first use is the second one.

It is the read-only passport from the first step of Post Fiat's research proposal [Glass: Institutionalizing NAVCoins](https://postfiat.org/research/glass-institutionalizing-navcoins/) (15 August 2026): a "read-only passport from one existing NAVCoin's finalized reserve packet, global supply, NAV policy, bridge perimeter, and redemption status". That step also has the Post Fiat wallet reading it, which no wallet does yet. This is independent work, and Post Fiat has not reviewed it.

## What it says

| Coin | State read | Cautious lender | Network treasury |
|---|---|---|---|
| B24 | 26 December 2026, block 12,134 | STALE, no loan | STALE, no loan |
| BMNRC | 26 December 2026, block 12,134 | STALE, no loan | STALE, no loan |
| A666, old network | 11 November 2026, block 1,177 | STALE, no loan | **ACTIVE**: $0.2971 per coin, $107.13 in total, through block 1,208 |

- **B24 and BMNRC:** the price is more than 5,000 blocks old and the chain stops using one after 100. No coins exist, and there is no way to cash in.
- **A666:** $36,794.81 of net assets, but redemption could pay only $117.84 that day: 101 coins could be redeemed, against $140.34 of cash. The other 31,418 coins were wrapped on Ethereum. Without that cap, the same policy would have allowed $2,341.48. The cautious lender refuses A666 because its record does not say when the assets were read or how they were proven, and its issuer can freeze coins.

The A666 row is history. That network no longer runs: Post Fiat says [one network runs today](https://github.com/postfiatorg/postfiatl1v2/blob/81ce9a9fa9952f2d2982a76c1c32ec8e435fbb35/README.md), `postfiat-testnet-1`. Full output is in `samples/`.

## How the limit works

1. **Haircuts.** Gross assets are cut by how they were proven: `cryptographic`, `controlled`, `attested`, `overlay`, or `unclassified` where the reading does not say. A policy can refuse a class outright.
2. **Debts.** Reported debts come off in full, then the policy's allowance for unreported ones.
3. **Per coin.** What is left, divided by the coins outstanding and by the policy's minimum loan coverage. This is the proposal's sixth condition, solved for the value of one coin.
4. **In total.** What redemption can pay right now, or the policy's share of all coins, whichever is less, over the same minimum coverage.

A coin with none outstanding gets no per-coin number. Its $1.00 price is a starting value, not assets divided by coins.

Each passport keeps `observed` (what the record says) apart from `policy` (what you assume), and lists every weakness the policy chose to accept as an `exception`.

## Status and expiry

| Status | Meaning | New loan |
|---|---|---|
| ACTIVE | Every test passed | Up to the limit |
| STALE | The reading is too old, or its block is not published | No |
| CHALLENGED | The reading can still be challenged | No |
| DEFICIENT | Any other test failed | No |
| REVOKED | Task Node lists the coin as retired | No |

Repaying, adding collateral and challenging stay open in every status. A passport expires at the strictest age limit set by the chain, the proof profile, the redemption route or your policy, or when the redemption route's own terms end, if that is sooner.

**Checking someone else's passport.** Nobody signs these, and anyone can recompute an id. So the check rebuilds the passport from the evidence and policy, compares every field, then tests it at your block. With `--live COIN` in place of `--at`, it judges the coin again now, and refuses if there is a newer reading, if the coin would fail today, or if less can be lent.

```
python navcoin_passport.py check --passport samples/a666-2026-11-11-treasury.json --evidence evidence/a666-2026-11-11.json --policy policies/treasury.json --at 1209
refused: EXPIRED, good through block 1,208, now 1,209
```

Exit codes: 0 within the policy, 1 refused or hypothetical, 2 no answer. A 2 means something the decision needs is missing or unreadable, or the passport does not match its evidence and policy.

**What would it take?** `--what-if` supposes a different `reading_block`, `supply` or `redemption_pays`. The result is marked hypothetical and cannot be saved.

```
python navcoin_passport.py issue --evidence evidence/b24-2026-12-26.json --policy policies/treasury.json --what-if reading_block=12100 --what-if supply=400000 --what-if redemption_pays=50000
```

## Policy fields

| Field | Meaning |
|---|---|
| `schema` | Always `navcoin-passport.policy.v1` |
| `name`, `note` | Your own label and remark, as text. Both must be there |
| `haircut_bps` | What to cut from assets, by how they were proven. 10000 is 100%. `null` means do not count that kind |
| `unreported_debt_bps` | Share of gross assets taken off for debts nobody reported |
| `min_loan_coverage_ppm` | Collateral needed per dollar lent. 1100000 is 1.1x |
| `max_age_blocks` | Oldest reading you accept |
| `max_share_of_supply_bps` | Most of all coins you would lend against |
| `accept_missing_reading_block` | `true`: if the record does not say when assets were read, count from when the reading was submitted |
| `accept_issuer_freeze` | `true`: accept a coin whose issuer can freeze or take back coins, or whose record does not say |

## Passport fields, schema `navcoin-passport.v1`

| Field | Meaning |
|---|---|
| `observed` | What the record says: assets, debts, coins here and on other chains, price, blocks, redemption, NAV policy ids |
| `policy` | Your policy, in full |
| `result` | Status, limits, last good block, `failures` with what would fix each, `exceptions`, allowed actions |
| `evidence_root`, `policy_root`, `passport_id` | sha3-384 of the evidence file, the policy, and everything else in the passport |
| `hypothetical` | `true` for a `--what-if` run |

Amounts are whole numbers. Divide by 10 to the power `value_decimals` for dollars and `coin_decimals` for coins.

## What it does not do

- **It does not verify the reserve proof.** It trusts the chain state that Task Node's public page reports.
- **It cannot see debts nobody reported,** or borrowing inside an account that reports only its net value. B24's reading is a brokerage account's net value.
- **It cannot confirm that a lender may redeem a coin it seizes.** Task Node's own note says "Only tracked subscription holdings can cash in" and that coins bought on the book "must be sold to a market buyer". Ask before you lend.
- **It does not price a forced sale.** At the 14 December close, our [pool note](../2026-12-15-wa666-pool-discount/) had wrapped A666 43.50% under its price.
- **The two policies are examples, not advice.** Write your own.

Two earlier tools here do other jobs: the [reserve checker](../2026-12-14-navcoin-reserve-checker/) tests one reserve reading against limits you set, and the [haircut calculator](../2026-12-16-ws10-haircut-calculator/) works out what one of Post Fiat's proposed haircut policies would count. This one makes an outside lender's decision, with an expiry and a second party's check.

## Replay

```
python -m unittest test_navcoin_passport    # 43 tests, no network
python knockout.py                          # takes out each of 58 refusals; a test must fail every time
python damage.py                            # 9,594 damaged records; no crash, no refusal turned into a pass, no limit raised
bash make_samples.sh                        # rebuilds samples/, both policies on all three coins
```

## Evidence files

Saved byte for byte, sha256:

| File | Source | sha256 |
|---|---|---|
| `b24-2026-12-26.json` | https://tasknode.postfiat.org/api/l1/navcoin/profiles/b24 | `8351936627ea9156bd97de29e331f61beaea4c06c017d5a8d802fe031f199cfd` |
| `bmnrc-2026-12-26.json` | https://tasknode.postfiat.org/api/l1/navcoin/profiles/bmnrc | `6c4f73f150fd31c8131a9b8d38c6269b19de9bf4c889efedb41f93243702f04a` |
| `a666-2026-11-11.json` | [postfiatl1v2 at 81ce9a9f](https://github.com/postfiatorg/postfiatl1v2/blob/81ce9a9fa9952f2d2982a76c1c32ec8e435fbb35/docs/status/z3-g2-selected-state-20261111.json) | `4ac8453d0d6930c44c40b4ecb09dd543060ef8750c4d88d275c17cf03685b0e7` |
| `a666-bmnrc-2026-11-10.json` | [postfiatl1v2 at 81ce9a9f](https://github.com/postfiatorg/postfiatl1v2/blob/81ce9a9fa9952f2d2982a76c1c32ec8e435fbb35/tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json) | `435dab6ec4d60d8b29411b3024dc0085e9b698a22e7699fdb5982946aef05dba` |

The last one is a second record of A666, a day earlier. Both give the same reading, supply and redemption figures.

Built with AI assistance.
