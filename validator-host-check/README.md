# Validator move planner

What does a server move cost your Post Fiat validator, which host wins its seat on the trusted list back, and has the scoring noticed the move?

**Use it: https://kwandoletcher.github.io/crypto-rates-notes/validators/** Paste your validator's master key. No account or install, and the key is not sent anywhere.

Every week Post Fiat scores the validators of its postfiatd testnet and gives 25 of them a seat. A tenth of the score is hosting: the more validators share your provider and your country, the lower it gets. The [setup guide](https://postfiat.org/validator-setup/) says to pick a provider few others use.

**Before you move:** the scoring keeps one address for each validator it has seen. Since 8 December 2026 it ignores that validator at any other address ([the team's rule](https://github.com/postfiatorg/dynamic-unl-scoring/blob/main/docs/ScoringOperations.md#known-validator-endpoints)). At a new address, including a new relay's, yours counts as having no visible host: it gets 20 of 100 for hosting and can lose its seat. That lasts until the Post Fiat team clears the old address by hand and another round has run. If no round has ever seen yours, there is no address to clear and this does not apply.

## Before a move

Pick a provider and a country. You see score and seat in the newest round, in the round that does not see you, and in the round after your old address is cleared. The last one starts from the list the round before it left, so a lost seat has to be won back: that takes 3 points more than the weakest seat. For the move itself, validatooor's [dr-inventory](https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/dr-inventory) lists what to back up or recreate on a new host.

| Each validator moved on its own | Round 36 | Round 37 | Round 38 (29 Dec 2026) |
|---|---|---|---|
| Seat holders who lose the seat while not seen | 19 of 25 | 25 of 25 | 25 of 25 |
| Of the 25, with a seat once the address is cleared: | | | |
| at a provider nobody else uses, same country | 24 | 24 | 24 |
| on a new server at the same provider and country | 17 | 16 | 20 |
| at Hetzner in Germany, the most common pair | 6 | 0 | 0 |
| Visible validators without a seat who win one at a provider nobody uses | 0 of 21 | 8 of 22 | 5 of 20 |
| Different seats in reach that way | 0 | 1 | 2 |

Moves are common. In rounds 29 to 38 (27 October to 29 December, without round 35, which located one validator) at least 8 validators changed address, each to another provider or country. The scoring followed 7, and 5 of those held a seat right after the move. Replayed with the scoring not following them, none of the 5 has one. The eighth moved after the rule came: 92 points, then 87. Seen at its new address it would have had 95 and a seat.

## After a move

Type your key, your old address and your new one. The page reads the newest round's own address checks and says which case you are in:

- **Seen** at the new address, or still at the old one.
- **Moved and not cleared:** your new address answered with your key, and the scoring has another one on file. If your old address is gone from the network's list, you get a short note for the team, ready to copy. The team's written steps ask for exactly those two things. I found no place that the team names for such notes, so the page names two that are open to operators.
- **Two addresses answer** with your key. Stop the old server. If one of them is not yours, tell the team privately.
- **None answers.** It says whether the scoring asked your new address at all. validatooor's [peerport-audit](https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/peerport-audit) checks from outside whether your server gives out its key.

No address is shown, not even the ones you typed. If the newest round can't be read, there is no answer: a failed read never looks like "not seen". The same goes for a round that found the address of fewer than half its validators, as round 35 did with 1 of 58: its own address check went wrong.

Never run one validator key on two servers. Stop the old one before the new one starts.

## When to be up

The scoring asks each address once per round. In all 24 rounds from 21 July to 29 December 2026 it did so on a Tuesday between 16:02 and 16:15 UTC. No answer then can cost the seat too. That is what happened so far, not a promise: a round can also be started by hand. If the next one is less than 24 hours away, wait with a move or a planned stop until the round is over. validatooor's [maint-window-plan](https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/maint-window-plan) came first with this rule: it checks a planned outage and says wait when the next round is less than a day away.

## Where the newest round comes from

The scoring's own account writes each round's file address to the public ledger. The page reads it there when it opens, takes the round's files from an IPFS gateway, and uses the round only if every published score and seat comes out the same with the rules in this tool. Messages to that account from anyone else are ignored. You can also load a round by hand: it serves the preview, and never answers about a move. If any of this fails, the page says so and names the saved round it uses instead. So two outside servers see that someone opened the page. They get no key and no address.

## The command

Node 18 or newer, nothing to install. `--latest`, `--old` and `--new` need Node 22:

```
node check.js KEY                                        a provider nobody else uses, same country
node check.js KEY --provider ovh --country Norway        a provider and country from the round
node check.js KEY --latest                               the same for the newest round on the ledger, instead of saved round 38
node check.js KEY --old ADDRESS --new ADDRESS            after a move: which case you are in
node check.js --when                                     when the scoring asks the addresses
node check.js --list                                     the providers and countries, with their counts
node check.js --caps                                     room under the caps proposed for the new chain
```

It refuses a provider or country name that is unclear or not in the round, so a crowded provider is never taken for an unused one.

## Room under the proposed caps

The new chain's launch document proposes caps: for a list of n validators, at most n minus its four-fifths quorum on one provider, a third in one country, and at least 4 countries. The largest list that fits is 35 of 57 validators in round 38, 37 of 58 in round 37, 36 of 58 in round 36 and 31 of 65 in round 34. Validators without a visible host (12, 11, 12 and 21) do not count.

The caps are a [proposal of 1 September 2026](https://github.com/postfiatorg/postfiatl1v2/blob/main/docs/architecture/launch-topology-thresholds.md) and have not been adopted. The document gives the country cap only for 12 seats, as 4 or one-third. Using a third at every size is my reading. The count says nothing about shared owners, software or readiness, and nothing about any one validator.

## How it is tested

[The public run](https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml) has one step for each result:

- **The team's formula and seat rule.** `compare.py` runs them from [dynamic-unl-scoring](https://github.com/postfiatorg/dynamic-unl-scoring), unedited. They give the published scores and lists of rounds 34, 36, 37 and 38, and the same score and seat as `check.js` for every listed move of every visible validator, in both rounds: 67,612 moves. They also name the same provider family for all 116,291 network names in the team's table.
- **The team's address code.** `addresses.py` runs it, unedited, on five cases of a move and on every mix of address on file, answers and network list. The page names the right case each time. Replayed on the address checks of rounds 36, 37 and 38, the team's code finds every validator as published, and each of the 138 with an address, moved there in the five cases, gets the same answer from both: 690 of 690.
- **The count of moves.** `history.py` counts them in the published files, with the team's rules for the replays, and looks up the new host of the eighth in the scoring's own provider and country files. It prints counts only.
- **The files.** `cut.js --check` downloads the published files again and compares them with the saved hashes and copies. The copies drop domains, IP addresses and written reasons. Two network names that are a person's name are saved as their number. [`rounds/SOURCES.json`](rounds/SOURCES.json) has every address, hash and download time.
- **The rest.** 79 tests, 77 rules broken on purpose ([each with the test that fails](BREAKS.txt)), and a real browser on the file and again on the live page ([what it showed](browser-test/result.txt)). The ledger and the gateway are played back there, failures included. A last step uses the real ones.

[`RAW_PROOF.md`](RAW_PROOF.md) follows the one real move of round 38 through all of it. [`NO_VISIBLE_HOST.md`](NO_VISIBLE_HOST.md) shows what happens for a validator the network could not see.

To run it all yourself, without a key or an account (Node 22 and Python 3.12, or newer):

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
git clone https://github.com/postfiatorg/dynamic-unl-scoring team
git -C team checkout bac3cb64520ce8e40d98e86a808f7fe5654931cb
python3 -m venv py && . py/bin/activate && python3 -m pip install httpx==0.29.0 maxminddb==3.3.0 pydantic==2.14.4 pydantic-settings==2.16.4 openai==3.76.1
cd crypto-rates-notes/validator-host-check
node cut.js --check ../../files               the published files again, against their saved hashes
node --test test.js                           the tests
node breaks.js                                one rule broken at a time
python3 history.py ../../team ../../files     how often validators moved, and what it cost
python3 compare.py ../../team                 every listed move, both rounds
python3 addresses.py ../../team ../../files   the cases after a move
npm i --no-save playwright-core@1.61.0 && node browser.js chrome ../../files
```

Until 31 December 2026 this was the validator host check. It showed a move in one step, as if the new address were seen at once. That version and its proof are [at commit 679cd1d](https://github.com/kwandoletcher/crypto-rates-notes/tree/679cd1d71a97bfa54b6a3aa158857ee5693776fd/validator-host-check).

## Limits

- Only the Post Fiat team can clear an address, and its written steps ask for a round with the new address first. This page knows no way around that lost round.
- It moves one validator and leaves the rest where they were. Others can move too.
- It replays a finished round. In the next one the other scores are given fresh, and they can change.
- Downtime during a move can cost more than the move gains: agreeing with the network is half the score.
- Your host is the address the network sees. With a relay in front, that is the relay's.
- It covers the postfiatd testnet, not the new chain.

Not made by the Post Fiat team. To check that past rounds were worked out correctly, and how many points each validator is from a seat, use validatooor's [unl-round-verify](https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/unl-round-verify), which came first.
