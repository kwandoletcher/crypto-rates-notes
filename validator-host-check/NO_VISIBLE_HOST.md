# A validator with no visible host: what the command and the page do

Printed by `nohost.js` and compared byte for byte in the public run. The validator is shown as a label, v_ and 10 digits of its key's SHA-256. In the commands the label stands where the full key was typed.

## Its saved round 38 input

```
{"key":"v_5045111169","provider":null,"asn":null,"country":null,"consensus":98,"reliability":85,"software":100,"identity":80,"diversity":20,"final":86}
```

## The command

```
$ node check.js v_5045111169; echo "exit code $?"
Round 38, finished 2026-12-29. Move to: a provider nobody else uses, the same country.

Become visible first.

- In round 38 the network could not see where this validator is hosted, so it got 20 of 100 for hosting. A move can't be previewed from an unknown start.
- The setup guide explains how to become visible, also without showing your own address: https://postfiat.org/validator-setup/ (section "Endpoint Visibility and Your Diversity Score").
exit code 1
```

```
$ node check.js v_5045111169 --provider hetzner --country germany; echo "exit code $?"
Round 38, finished 2026-12-29. Move to: Hetzner, Germany.

Become visible first.

- In round 38 the network could not see where this validator is hosted, so it got 20 of 100 for hosting. A move can't be previewed from an unknown start.
- The setup guide explains how to become visible, also without showing your own address: https://postfiat.org/validator-setup/ (section "Endpoint Visibility and Your Diversity Score").
exit code 1
```

All of them, three moves each: 12 of the 12 validators in round 38 without a visible host get exit code 1 and no table. 10 of them were in none of the saved rounds with a host, and are told to become visible. The other 2 had one in an earlier round, and are sent to the check for after a move.

## The page, in a real browser

```
No visible host: v_5045111169
Become visible first.
  - In round 38 the network could not see where this validator is hosted, so it got 20 of 100 for hosting. A move can't be previewed from an unknown start.
  - The setup guide explains how to become visible, also without showing your own address: postfiat.org/validator-setup (section "Endpoint Visibility and Your Diversity Score").
```

The browser check also asserts that the result holds no table row, and only the link to the setup guide.

## The branch in `check.js`

```
121: const before = run(round), was = before.rows.get(key);
122: if (was.provider === null || was.country === null) return { state: "hidden", was };
...
351: if (p.state === "hidden") return { level: "fix", headline: "Become visible first.", table: [],
352: notes: [`In ${name} the network could not see where this validator is hosted, so it got ${p.was.diversity} of 100 for hosting. A move can't be previewed from an unknown start.`,
353: `The setup guide explains how to become visible, also without showing your own address: ${guide}.`] };
...
488: process.exitCode ||= said.table.length ? 0 : 1;
```

The first branch returns before any move is worked out, so there is no "after". The second returns an empty table, so the "before" score and seat are not shown either. The command's exit code comes from that empty table.

With the first branch taken out on purpose, a test fails: "no visible host: told to become visible, with the guide, and never shown a win".

What it does show is the hosting score of 20. That is the published figure for a validator the network could not see. The round also publishes a final score for it, but not where it is hosted, so a move has no starting point.
