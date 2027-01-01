"use strict";
// node proof.js FILES OUT     Prints RAW_PROOF.md: what the other scripts printed into OUT (cut, history, compare and addresses .txt), what the page showed
// (browser-test/result.txt), and what round 38 published about the one validator that moved. That validator's key and addresses are looked up here and never printed.
// node proof.js key           Prints the full key of the seat holder in the example, for the command line
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const H = require("./check.js");
const { ROUNDS: [r38], cases, stored, masked } = require("./helpers.js");
const sources = require("./rounds/SOURCES.json");

function main(dir, out) {
  const said = (name) => readFileSync(join(out, `${name}.txt`), "utf8").trim().split("\n"), shown = readFileSync(join(__dirname, "browser-test", "result.txt"), "utf8").split("\n");
  const pick = (lines, ...starts) => starts.map((start) => { const hits = lines.filter((l) => l.trim().startsWith(start)); assert.equal(hits.length, 1, start); return hits[0].trim(); });
  /** The line of check.js that starts with this text, with its number. */
  const line = (start) => { const code = readFileSync(join(__dirname, "check.js"), "utf8").split("\n"), at = code.findIndex((l) => l.trim().startsWith(start)); assert.ok(at >= 0, start); return `${at + 1}: ${code[at].trim().replace(/;\s*\/\/.*$/, ";")}`; };
  const block = (title, count) => { const at = shown.indexOf(title); assert.ok(at >= 0, title); return shown.slice(at, at + count).map((l) => l.replace(/^ {2}/, "")); };

  const real = block("Validator M, on the files round 38 published, with the address it had in round 37 and the one that answered", 8);
  const probes = stored(dir, 38, H.CHECKS.probes), people = stored(dir, 38, H.FILES.evidence).validators, nodes = stored(dir, 38, H.CHECKS.nodes).nodes.map((n) => n.ip);
  const named = (k) => probes.filter((p) => p.pubkey_validator === k).length, { master_key: key } = people.find((v) => v.ip === null && named(v.master_key) === 1);
  const answered = probes.filter((p) => p.pubkey_validator === key), left = stored(dir, 37, H.FILES.evidence).validators.find((v) => v.master_key === key).ip;
  const entry = (p, name) => JSON.stringify({ ...p, ip: name, pubkey_validator: p.pubkey_validator && "(key of M)" }), { ip, asn, geolocation } = people.find((v) => v.master_key === key);
  const file = (name) => `${name}  sha256 ${sources[38].sha256[name]}`, compared = said("compare"), base = compared.findIndex((l) => l.startsWith("Round 38"));
  const holders = (n) => { const at = compared.findIndex((l) => l.startsWith(`Round ${n}`)); return `Round ${n}. ${compared[at + 1].trim()}`; };
  return [
    "# Raw proof: the validator move planner", "",
    "- Page: https://kwandoletcher.github.io/crypto-rates-notes/validators/",
    "- Source: https://github.com/kwandoletcher/crypto-rates-notes/tree/main/validator-host-check (BREAKS.txt there: each rule broken on purpose, and the test that fails)",
    "- Public runs: https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/validator-host-check.yml", "",
    "Printed by `proof.js` from the published files and the other scripts' output, and compared byte for byte in the public run. \"Validator M\" is the one validator of round 38 that moved: no address, and exactly one address named its key. Its key and addresses are left out.", "",
    "## 1. Validator M: what round 38 published, and who says what", "", "```", sources[38].from,
    file(H.CHECKS.probes), `  ${entry(probes.find((p) => p.ip === left), "(its address in round 37)")}`, ...answered.map((p) => `  ${entry(p, "(the new one)")}`),
    file(H.CHECKS.nodes), `  on the list: its address in round 37 ${nodes.includes(left) ? "yes" : "no"}, the new one ${nodes.includes(answered[0].ip) ? "yes" : "no"}`,
    file(H.FILES.evidence), `  ${JSON.stringify({ ip, asn, geolocation })}`, "```", "",
    `Again without a key: \`curl -s ${sources[38].from}${H.CHECKS.probes} | sha256sum\``, "",
    "The line of `check.js` that decides, what the page showed in a real browser, and what the team's own code says of the same answers:", "", "```",
    line('if (named.length === 1 && named[0] === now) return { state: "moved"'),
    `Page: ${real[1]}`, `Page, ready to copy: ${real.find((l) => l.startsWith("Note: ")).slice(6)}`,
    ...pick(said("addresses"), "The one validator").map((l) => l.replace(/^.*'validator M': team's code/, "Team's code").replace(/ Page: .*$/s, "")), "```", "",
    "## 2. Address cases: postfiatorg/dynamic-unl-scoring at bac3cb64, unedited, against the page", "", "```",
    ...said("addresses").slice(0, 5).map((l) => l.trim()), ...pick(said("addresses"), "Five cases", "Every mix", "Rounds 36, 37 and 38 replayed", "Every validator with an address").map((l) => l.replace(/ moved 40, .*$/, "")), "```", "",
    "## 3. What a move costs: the team's formula and seat rule against the page", "", "```", holders(38), compared[base + 2].trim(), compared[base + 4].trim(), holders(37), holders(36), ...pick(compared, "Every listed move"), "```", "",
    "## 4. How often it happens: rounds 29 to 38 without 35", "", "```", ...said("history").slice(1, 7).map((l) => l.trim()), "```", "",
    "## 5. When the scoring asks", "", "```", ...pick(said("cut"), "Rounds 15 to 38"), "```", "",
    "## 6. What the page shows when a read fails", "", "```",
    ...["The ledger does not answer", "The file gateway answers 429", "A file is cut short"].flatMap((title) => { const [name, using, asked] = block(title, 3); return [`${name}: "${using.replace(/: \d+ validators, \d+ seats\.$/, ".")}"`, ...(title.startsWith("A file") ? [asked] : [])]; }), "```", "",
    "The answer about a move is the same in all three.",
  ].join("\n");
}

if (process.argv[2] === "key") console.log(cases(r38).back);
else try { console.log(main(process.argv[2], process.argv[3])); } catch (e) { console.error(masked(e.stack)); process.exitCode = 1; }
