# Raw proof: one validator, before and after a move

- Page: https://kwandoletcher.github.io/crypto-rates-notes/validators/
- Source: https://github.com/kwandoletcher/crypto-rates-notes/tree/main/validator-host-check
- Public runs: https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml

Printed by `proof.js` and compared byte for byte in the public run. Validators appear as labels: v_ and 10 digits of the key's SHA-256. This one is v_5b1ba9b28d, picked by code: the first by key without a seat in round 37 that a move helps.

## 1. Its raw round 37 input, from the scoring service

```
https://scoring-testnet.postfiat.org/api/scoring/rounds/37/
inputs/validator_evidence.json  sha256 a8f80451f715a144efbdbd89daafb81eddc7d47fa8436aa76d07f4b9ef8e355f
  {"asn":{"asn":215859,"as_name":"HETZNER-CLOUD4-AS - Hetzner Online GmbH, DE"},"geolocation":{"country":"Singapore"}}
outputs/validator_scores.json  sha256 5697a27661bf4fa5d857de18e7d5c22ecd5af09d29b2d4f65f1c0e1d5ebcb5cc
  {"consensus":100,"reliability":100,"software":95,"identity":80}
```

Read it again without a key: `curl -s https://scoring-testnet.postfiat.org/api/scoring/rounds/37/inputs/validator_evidence.json | sha256sum`

## 2. Its score, before and after

47 of 58 validators had a visible host. Hosting = (country part + provider part) / 46, each part 50*46 - 119 per other validator sharing it, and never under 0.

```
before  provider shared with 13, country with 2: hosting 61. (50*100 + 20*100 + 10*95 + 10*61 + 10*80) / 100, rounded down = 93. Published: 61 and 93
after   provider shared with 0, country with 2: hosting 95. (50*100 + 20*100 + 10*95 + 10*95 + 10*80) / 100, rounded down = 97
```

## 3. The seat rules' output for both

```
before  25 seats, sha256 of the list af931d01d8fd3934. v_5b1ba9b28d is not on it
        published list, outputs/selected_unl.json: 25 seats, sha256 af931d01d8fd3934. Same order, same keys: yes
after   25 seats, sha256 of the list c5a83a1a15545755. In: v_5b1ba9b28d, place 2, with 97. Out: v_8201da2e15, with 91
```

## 4. The team's own code on every possible move

`compare.py` runs postfiatorg/dynamic-unl-scoring at bac3cb64, unedited, against `check.js`:

```
Formula and selector files with the hash that rounds 34, 36 and 37 name for themselves: 3 of 3.
Round 37: the team's code gives the published scores and list for all 58: yes. Single moves plus two totals: 18802 of 18802 the same.
  Won a seat by provider alone: 8 of 22 visible validators without one, 1 different seat. By provider and country: 13, 1 different seat.
  Lost a seat by moving to Hetzner in Germany: 13 of 25. To Hetzner in their own country: 2. Fits the proposed caps: 37 of 58, 11 with no visible host.
Round 36: the team's code gives the published scores and list for all 58: yes. Single moves plus two totals: 18402 of 18402 the same.
  Won a seat by provider alone: 0 of 21 visible validators without one, 0 different seats. By provider and country: 7, 2 different seats.
  Lost a seat by moving to Hetzner in Germany: 13 of 25. To Hetzner in their own country: 1. Fits the proposed caps: 36 of 58, 12 with no visible host.
Round 34: the team's code gives the published scores and list for all 65: yes. Single moves plus two totals: 14214 of 14214 the same.
  Won a seat by provider alone: 10 of 19 visible validators without one, 1 different seat. By provider and country: 13, 1 different seat.
  Lost a seat by moving to Hetzner in Germany: 11 of 25. To Hetzner in their own country: 4. Fits the proposed caps: 31 of 65, 21 with no visible host.
Provider families of registered network names: 116291 of 116291 the same.
```

## 5. What a real browser showed for it

```
No seat, wins one: v_5b1ba9b28d
Move: One nobody else uses, Same country as now
On its own, this move would have won a seat in round 37.
  Others on the same provider: 13 -> 0
  Others in the same country: 2 -> 2
  Hosting score, out of 100: 61 -> 95
  Final score, out of 100: 93 -> 97
  Seat, out of 25: no -> yes, place 2
...
Nothing was sent before a newer round was asked for. Then 7 files were read, and no address held a validator key.
```

Command for the same answer: `node check.js $(node proof.js key)`

## Limits

- One validator moves and all others stay. In round 37 the 8 winners all take the same seat, so one seat was in reach, not 8. Validators with no visible host are left out, because the round does not say where they start.
- The next round is scored fresh. The caps are a proposal of 1 September 2026, not adopted, and say nothing about shared owners.
