"use strict";
// node states.js < CASES.json     The page's answer for each case addresses.py made up or replayed, and its spelling of each address. Prints JSON, for addresses.py only.
const H = require("./check.js");
const { cases, texts } = JSON.parse(require("node:fs").readFileSync(0, "utf8"));

const answer = ({ evidence, probes, nodes, key, old, now }) => {
  const checks = H.checks({ evidence: { validators: evidence }, probes, nodes: { nodes }, frozen: "2026-12-29T16:03:53Z" });
  const said = H.tell({ round: 38, validators: [], list: [], checks }, key, old, now);
  return [said.state, said.headline, Boolean(said.letter)];
};
process.stdout.write(JSON.stringify({ cases: cases.map(answer), texts: texts.map(H.address) }));
