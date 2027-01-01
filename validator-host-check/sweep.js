"use strict";
// node sweep.js ROUND        every listed move in a saved round: each visible validator, to every provider and country of the round and to unused ones.
//                            Each line holds both rounds: the one that does not see the validator, and the one after its old address is cleared.
// node sweep.js names FILE   the provider family of every network name in a JSON file
const H = require("./check.js");
const { readFileSync } = require("node:fs");
const { createHash } = require("node:crypto");
const { join } = require("node:path");
const { counts } = require("./helpers.js");

const [, , what, file] = process.argv, out = [], hash = (list) => createHash("sha256").update(list.join()).digest("hex").slice(0, 12);
if (what === "names") for (const name of JSON.parse(readFileSync(file, "utf8"))) out.push(H.family(name));
else {
  const round = JSON.parse(readFileSync(join(__dirname, "rounds", `${what}.json`), "utf8")), { rows } = H.run(round), opts = H.options(round);
  const names = (field) => [...opts[field].map((o) => o.value).filter((v) => v !== null).sort(), `unused ${field}`];
  const result = ({ rows: all, list }, key) => [all.get(key).diversity, all.get(key).score, list.indexOf(key) + 1, hash(list)];
  for (const [key, r] of [...rows].sort(([a], [b]) => (a < b ? -1 : 1))) {
    if (r.provider === null || r.country === null) continue;
    for (const provider of names("provider")) for (const country of names("country")) {
      const { unseen, after } = H.path(round, key, { provider, country }), { sharing } = after.rows.get(key);
      out.push([key.slice(-6), provider, country, ...result(unseen, key), sharing.provider, sharing.country, ...result(after, key)].join("|"));
    }
  }
  const f = H.fit(round), r = H.reach(round), c = counts(round);
  out.push(`fit ${f.largest} ${f.of} ${f.hidden}`, `seats ${c.lost} ${c.unused} ${c.same} ${c.crowd} ${r.win} ${r.seen} ${r.seats}`);
}
process.stdout.write(`${out.join("\n")}\n`);
