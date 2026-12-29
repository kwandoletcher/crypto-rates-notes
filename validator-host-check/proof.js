"use strict";
// node proof.js COMPARE.TXT [CHANNEL]     Prints RAW_PROOF.md. Everything in it is produced here, from rounds/ and from what compare.py printed.
// node proof.js key                       Prints the full key of the validator in the example, for the command line
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { execFileSync } = require("node:child_process");
const { join } = require("node:path");
const H = require("./check.js");
const { ROUNDS: [r37], label, cases } = require("./helpers.js");
const sources = require("./rounds/SOURCES.json");
const key = cases(r37).wins, hash = (list) => createHash("sha256").update(list.join()).digest("hex").slice(0, 16);

async function main() {
  const compared = readFileSync(process.argv[2], "utf8").trim().split("\n");
  const shown = (await require("./browser.js").browser(process.argv[3])).split("\n");
  const v = r37.validators.find((x) => x.key === key), before = H.run(r37), p = H.preview(r37, key), after = H.run(r37, { key, provider: "(unused)", country: v.country });
  const gone = before.list.filter((k) => !after.list.includes(k)), sum = (d) => `50*${v.consensus} + 20*${v.reliability} + 10*${v.software} + 10*${d} + 10*${v.identity}`;
  const evidence = { asn: { asn: v.asn, as_name: v.provider }, geolocation: { country: v.country } };
  const file = (f) => `${f}  sha256 ${sources[37].sha256[f]}`;
  const start = shown.indexOf(shown.find((l) => l.startsWith("No seat, wins one")));
  console.log([
    "# Raw proof: one validator, before and after a move", "",
    "- Page: https://kwandoletcher.github.io/crypto-rates-notes/validators/",
    "- Source: https://github.com/kwandoletcher/crypto-rates-notes/tree/main/validator-host-check",
    "- Public runs: https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml", "",
    `Printed by \`proof.js\` and compared byte for byte in the public run. Validators appear as labels: v_ and 10 digits of the key's SHA-256. This one is ${label(key)}, picked by code: the first by key without a seat in round 37 that a move helps.`, "",
    "## 1. Its raw round 37 input, from the scoring service", "", "```",
    `${sources[37].from}`, file("inputs/validator_evidence.json"), `  ${JSON.stringify(evidence)}`,
    file("outputs/validator_scores.json"), `  ${JSON.stringify({ consensus: v.consensus, reliability: v.reliability, software: v.software, identity: v.identity })}`, "```", "",
    `Read it again without a key: \`curl -s ${sources[37].from}inputs/validator_evidence.json | sha256sum\``, "",
    "## 2. Its score, before and after", "",
    `${before.located} of ${r37.validators.length} validators had a visible host. Hosting = (country part + provider part) / 46, each part 50*46 - 119 per other validator sharing it, and never under 0.`, "", "```",
    `before  provider shared with ${p.was.sharing.provider - 1}, country with ${p.was.sharing.country - 1}: hosting ${p.was.diversity}. (${sum(p.was.diversity)}) / 100, rounded down = ${p.was.score}. Published: ${v.diversity} and ${v.final}`,
    `after   provider shared with ${p.is.sharing.provider - 1}, country with ${p.is.sharing.country - 1}: hosting ${p.is.diversity}. (${sum(p.is.diversity)}) / 100, rounded down = ${p.is.score}`, "```", "",
    "## 3. The seat rules' output for both", "", "```",
    `before  25 seats, sha256 of the list ${hash(before.list)}. ${label(key)} is not on it`,
    `        published list, outputs/selected_unl.json: 25 seats, sha256 ${hash(r37.list)}. Same order, same keys: ${hash(before.list) === hash(r37.list) ? "yes" : "NO"}`,
    `after   25 seats, sha256 of the list ${hash(after.list)}. In: ${label(key)}, place ${p.seatIs}, with ${p.is.score}. Out: ${gone.map((k) => `${label(k)}, with ${after.rows.get(k).score}`).join("; ")}`, "```", "",
    "## 4. The team's own code on every possible move", "", "`compare.py` runs postfiatorg/dynamic-unl-scoring at bac3cb64, unedited, against `check.js`:", "", "```", ...compared, "```", "",
    "## 5. What a real browser showed for it", "", "```", ...shown.slice(start, start + 8), "...", shown.at(-1), "```", "",
    "Command for the same answer: `node check.js $(node proof.js key)`", "",
    "## Limits", "",
    "- One validator moves and all others stay. In round 37 the 8 winners all take the same seat, so one seat was in reach, not 8. Validators with no visible host are left out, because the round does not say where they start.",
    "- The next round is scored fresh. The caps are a proposal of 1 September 2026, not adopted, and say nothing about shared owners.",
  ].join("\n"));
}

if (process.argv[2] === "key") console.log(key);
else main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
