# Raw proof: the validator move planner

- Page: https://kwandoletcher.github.io/crypto-rates-notes/validators/
- Source: https://github.com/kwandoletcher/crypto-rates-notes/tree/main/validator-host-check (BREAKS.txt there: each rule broken on purpose, and the test that fails)
- Public runs: https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml

Printed by `proof.js` from the published files and the other scripts' output, and compared byte for byte in the public run. "Validator M" is the one validator of round 38 that moved: no address, and exactly one address named its key. Its key and addresses are left out.

## 1. Validator M: what round 38 published, and who says what

```
https://scoring-testnet.postfiat.org/api/scoring/rounds/38/
raw/crawl_probes.json  sha256 af2286c379a4be98e158e0eb013197dd7570c20af366391cd7143fd324a8840b
  {"ip":"(its address in round 37)","port":2559,"pubkey_validator":null}
  {"ip":"(the new one)","port":2559,"pubkey_validator":"(key of M)"}
raw/vhs_topology.json  sha256 467a370efa84528a22883b8eaec7931c2a279c602c3caba805b17b32c32ba2dc
  on the list: its address in round 37 no, the new one yes
inputs/validator_evidence.json  sha256 94334116e0cdf170d6321792cfedd68ba932b61f32f5a0e4568559f6d321ead4
  {"ip":null,"asn":null,"geolocation":null}
```

Again without a key: `curl -s https://scoring-testnet.postfiat.org/api/scoring/rounds/38/raw/crawl_probes.json | sha256sum`

The line of `check.js` that decides, what the page showed in a real browser, and what the team's own code says of the same answers:

```
243: if (named.length === 1 && named[0] === now) return { state: "moved", ...more, onFile: asked.has(old), listed: listed.has(old) };
Page: Moved and not cleared: round 38 got an answer from your new address and ignored it, because it has another one on file.
Page, ready to copy: Validator (key of M) has moved to a new server, and round 38 (29 December 2026) left it without an address. That round's files show both things the section "Known Validator Endpoints" of ScoringOperations.md asks for: the old address is gone from the network's list (raw/vhs_topology.json), and only the new address answers with the validator's key (raw/crawl_probes.json). Please delete its row from validator_endpoints, so that the next public round stores the new address. I can send both addresses privately. Thank you.
Team's code: not seen, and seen at the new address once its old one is cleared.
```

## 2. Address cases: postfiatorg/dynamic-unl-scoring at bac3cb64, unedited, against the page

```
before the move. Team: seen at the old one. Page: Not yet: round 38 still found your validator at the old address.
moved, address not cleared. Team: not seen. Page: Moved and not cleared: round 38 got an answer from your new address and ignored it, because it has another one on file.
moved, the old address passes traffic on, not cleared. Team: seen at the old one. Page: Not yet: round 38 still found your validator at the old address.
address cleared, both answer. Team: not seen. Page: Not seen: two addresses answered with your key in round 38.
address cleared, old one off. Team: seen at the new one. Page: Seen: round 38 found your validator at the new address.
Five cases of a move, team's address code and page: 5 of 5 the same.
Every mix of address on file, answers and network list: 864 of 864 the same.
Rounds 36, 37 and 38 replayed with their own 55, 57, 57 address checks: the team's code finds 58 of 58, 58 of 58, 57 of 57 validators as published, and asks the same addresses: yes.
Every validator with an address in them, moved in each of the five cases in that round's own files: 230 of 230, 235 of 235, 225 of 225 the same.
```

## 3. What a move costs: the team's formula and seat rule against the page

```
Round 38. One seat holder at a time not seen: 25 of 25 lose the seat, 3 to 8 points lost.
Seat held once the address is cleared: at a provider nobody uses in the same country 24 of 25, at the same provider and country 20, at Hetzner in Germany 0.
The most common host: hetzner in Germany, 8 validators.
Round 37. One seat holder at a time not seen: 25 of 25 lose the seat, 3 to 8 points lost.
Round 36. One seat holder at a time not seen: 19 of 25 lose the seat, 3 to 8 points lost.
Every listed move of every validator with an address, in both rounds: 67612 of 67612 the same.
```

## 4. How often it happens: rounds 29 to 38 without 35

```
Round 35 is left out: it located 1 of 58 validators.
Validators that changed address: 8, each to another provider or country: yes. The scoring followed 7 and missed 1.
Of the 7 followed, 5 held a seat right after the move. Replayed as not followed, 0 of those 5 have one: 85 to 88 points.
The one missed, 'validator M', round 38: 92 points in round 37, then 87 with hosting 20, seat no.
Seen at its new address: hosting 100, 95 points, seat yes. The weakest published seat has 92. Others at that provider: 0, in that country: 0.
Provider and country of that address: from the scoring's own files. They give the published ones for 45 of the 45 validators with an address in round 38.
```

## 5. When the scoring asks

```
Rounds 15 to 38: 24 rounds, 24 on a Tuesday, first start 16:02:57, last freeze 16:14:17 UTC.
```

## 6. What the page shows when a read fails

```
The ledger does not answer: "I could not read the newest round. The ledger did not answer. This uses round 38 of 2026-12-29."
The file gateway answers 429: "I could not read the newest round. gateway.pinata.cloud answered 429. Try again in a minute. This uses round 38 of 2026-12-29."
A file is cut short: "I could not read the newest round. gateway.pinata.cloud sent a file that is cut short or damaged. Try again in a minute. This uses round 38 of 2026-12-29."
Asked about a move: I could not read the newest round, so I can't say whether the scoring sees you.
```

The answer about a move is the same in all three.
