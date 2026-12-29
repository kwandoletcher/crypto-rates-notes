"use strict";
// node sweep.js ROUND        every single move in a saved round: each visible validator, to every provider and country of the round and to unused ones
// node sweep.js names FILE   the provider family of every network name in a JSON file
const H = require("./check.js");
const { readFileSync } = require("node:fs");
const { createHash } = require("node:crypto");
const { join } = require("node:path");
const { cases } = require("./helpers.js");

const [, , what, file] = process.argv, out = [];
if (what === "names") for (const name of JSON.parse(readFileSync(file, "utf8"))) out.push(H.family(name));
else {
  const round = JSON.parse(readFileSync(join(__dirname, "rounds", `${what}.json`), "utf8")), { rows } = H.run(round), opts = H.options(round);
  const names = (field) => [...opts[field].map((o) => o.value).filter((v) => v !== null).sort(), `unused ${field}`];
  for (const [key, r] of [...rows].sort(([a], [b]) => (a < b ? -1 : 1))) {
    if (r.provider === null || r.country === null) continue;
    for (const provider of names("provider")) for (const country of names("country")) {
      const now = H.run(round, { key, provider, country }), me = now.rows.get(key);
      out.push([key.slice(-6), provider, country, me.sharing.provider, me.sharing.country, me.diversity, me.score, now.list.indexOf(key) + 1, createHash("sha256").update(now.list.join()).digest("hex").slice(0, 12)].join("|"));
    }
  }
  const f = H.fit(round), r = H.reach(round), b = H.reach(round, true), c = cases(round);
  out.push(`fit ${f.largest} ${f.of} ${f.hidden}`, `reach ${r.win} ${r.seen} ${r.without} ${r.seats} ${b.win} ${b.seats} ${c.losing.length} ${c.losingAtHome.length}`);
}
process.stdout.write(`${out.join("\n")}\n`);
