# Validator host check

Would another hosting provider win your Post Fiat validator a seat on the trusted list, or cost it one?

**Use it: https://kwandoletcher.github.io/crypto-rates-notes/validators/** Paste your validator's master key, pick a provider and a country, and press Check. No account or install. The page holds the rounds itself, so your key is not sent anywhere.

Every week Post Fiat scores its testnet validators and gives 25 of them a seat. A tenth of the score is hosting: the more validators share your provider and your country, the lower it gets. The [setup guide](https://postfiat.org/validator-setup/) says to pick a provider few others use. This shows what that would change for you, before you pay for a new server.

**Before you move:** the scoring keeps one address for each validator it has seen. Since 8 December 2026 it ignores that validator at any other address ([the team's rule](https://github.com/postfiatorg/dynamic-unl-scoring/blob/main/docs/ScoringOperations.md#known-validator-endpoints)). At a new address, including a new relay's, yours counts as having no visible host: it gets 20 of 100 for hosting and can lose its seat. That lasts until the Post Fiat team clears the old address by hand and another round has run. If no round has ever seen yours, there is no address to clear and this does not apply.

The page and the command leave that time out. They show a move as if the new address were seen at once. A seat lost in between has to be won back.

## What the last rounds show

| | Round 34 | Round 36 | Round 37 (22 Dec 2026) |
|---|---|---|---|
| Visible validators without a seat | 19 | 21 | 22 |
| Could each have won one by changing provider alone | 10 | 0 | 8 |
| Different seats in reach that way | 1 | 0 | 1 |
| Could each have won one by changing provider and country | 13 | 7 | 13 |
| Different seats in reach that way | 1 | 2 | 1 |
| Of 25 seat holders, those who would have lost theirs by moving to Hetzner in Germany | 11 | 13 | 13 |

- **Check before you move somewhere cheap.** About half the seat holders would each lose their seat by moving to Hetzner in Germany, the most common pair. The country does most of that: at Hetzner in their own country, 2 would have lost it in round 37, 1 in round 36 and 4 in round 34.
- **A move is not a sure way in.** In round 37 all 8 were after the same seat, and in round 36 no one could have won one by changing provider alone.
- "Visible" means the network could see where the validator is hosted. The others are left out, because the round does not say where they start. If yours is one of them, the tool tells you to become visible first.

## The command

Node 18 or newer, nothing to install:

```
node check.js KEY                                        a provider nobody else uses, same country
node check.js KEY --provider ovh --country Norway        a provider and country from the round
node check.js KEY --latest                               the newest finished round, read from the public scoring service
node check.js --list                                     the providers and countries, with their counts
node check.js --caps                                     room under the caps proposed for the new chain
```

It refuses a provider or country name that is unclear or not in the round, so a crowded provider is never taken for an unused one.

On the page, a newer round is loaded with its final bundle ID from the [explorer](https://explorer.testnet.postfiat.org/unl-scoring). The tests check that the three saved rounds come out as published. A newer round is checked when it is loaded: if any published score or seat comes out differently, there is no answer.

## Room under the proposed caps

The new chain's launch document proposes caps: for a list of n validators, at most n minus its four-fifths quorum on one provider, a third in one country, and at least 4 countries. The largest list that fits is 37 of 58 validators in round 37, 36 of 58 in round 36 and 31 of 65 in round 34. Validators without a visible host (11, 12 and 21) do not count.

The caps are a [proposal of 1 September 2026](https://github.com/postfiatorg/postfiatl1v2/blob/main/docs/architecture/launch-topology-thresholds.md) and have not been adopted. The document gives the country cap only for 12 seats, as 4 or one-third. Using a third at every size is my reading. The count says nothing about shared owners, software or readiness, and nothing about any one validator.

## How it is tested

[The public run](https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml) has one step for each result:

- **The team's own code.** `compare.py` runs the formula and seat selector of [dynamic-unl-scoring](https://github.com/postfiatorg/dynamic-unl-scoring), unedited, with the hashes the three rounds name for themselves. It gives the published scores and lists, and the same answer as `check.js` for every single move of every visible validator: 51,412 moves. It also names the same provider family for all 116,291 network names in the team's table.
- **The rounds.** `cut.js --check` downloads the published files again and compares them with the saved copies. The copies keep what the rules need and drop domains, IP addresses and written reasons. Two network names that are a person's name are saved as their number. [`rounds/SOURCES.json`](rounds/SOURCES.json) has every address, hash and download time.
- **The rest.** 37 tests, 20 rules broken on purpose, and a real browser on the file and again on the live page ([what it showed](browser-test/result.txt)).

[`RAW_PROOF.md`](RAW_PROOF.md) follows one validator through all of it. [`NO_VISIBLE_HOST.md`](NO_VISIBLE_HOST.md) shows what happens for one the network could not see.

## Limits

- It moves one validator and leaves the rest where they were. Others can move too.
- It replays a finished round. In the next one the other scores are given fresh, and they can change.
- Downtime during a move can cost more than the move gains: agreeing with the network is half the score.
- Your host is the address the network sees. With a relay in front, that is the relay's.

Not made by the Post Fiat team. To check that past rounds were worked out correctly, and how many points each validator is from a seat, use validatooor's [unl-round-verify](https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/unl-round-verify), which came first.
