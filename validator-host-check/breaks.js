"use strict";
// node breaks.js     Breaks one rule in a copy of check.js, runs the tests, and expects one to fail. Then the next rule.
const { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } = require("node:fs");
const { execFile, execFileSync } = require("node:child_process");
const { tmpdir } = require("node:os");
const { join } = require("node:path");

const BREAKS = [
  ["count a provider's several names apart", "[\"vultr\", [\"vultr\", \"constant\"]]", "[\"vultr\", [\"vultr\"]]"],
  ["take a name inside a longer word", "words.includes(n))", "words.join(\" \").includes(n))"],
  ["give an unseen host full marks", "(n === null ? p.unknown_axis_points * others :", "(n === null ? p.axis_points * others :"],
  ["let crowding go below zero", "Math.max(0, p.axis_points", "Math.max(-1e9, p.axis_points"],
  ["round the hosting score down", "Math.floor((2 * (axis(country) + axis(provider)) + others) / (2 * others))", "Math.floor((axis(country) + axis(provider)) / others)"],
  ["round the final score up", "Math.min(Math.floor(sum / 100)", "Math.min(Math.ceil(sum / 100)"],
  ["forget the limit above agreement", "v.consensus + margin)", "1000)"],
  ["give a seat for 2 points more", "weakest.score + gap)", "weakest.score + gap - 1)"],
  ["give a seat under the cut-off", "v.score >= cutoff)", "v.score >= 0)"],
  ["break ties by the higher key", "(a.key < b.key ? -1 : a.key > b.key ? 1 : 0)", "(a.key < b.key ? 1 : a.key > b.key ? -1 : 0)"],
  ["move one validator without telling the others", "const providers = count(homes.map((h) => h.provider))", "const providers = count(round.validators.map((v) => family(v.provider)))"],
  ["preview a move from an unseen host", "if (was.provider === null || was.country === null) return", "if (false) return"],
  ["count unseen hosts among those who could win", "const seen = without.filter((v) => rows.get(v.key).provider !== null && rows.get(v.key).country !== null);", "const seen = without;"],
  ["say eight seats where there is one", "seats.add(list.filter((k) => !now.includes(k)).join());", "seats.add(key);"],
  ["save a person's name", "PERSONS.has(asn) || ", ""],
  ["allow three of twelve on one provider", "provider: n - Math.ceil((4 * n) / 5)", "provider: n - Math.floor((4 * n) / 5)"],
  ["allow half a list in one country", "country: Math.floor(n / 3)", "country: Math.floor(n / 2)"],
  ["keep domains when a round is saved", "return { key: v.master_key, provider,", "return { key: v.master_key, domain: v.domain, provider,"],
  ["preview a round that does not come out as published", "if (!verify(round).ok) throw", "if (false) throw"],
  ["take an unlisted provider for an unused one", "return usage(hits.length ?", "if (!hits.length) return HostCheck.NEW; return usage(hits.length ?"],
];

/** Runs the tests on a broken copy. Resolves to the names of the tests that failed. */
function broken([, from, to]) {
  const dir = mkdtempSync(join(tmpdir(), "break-"));
  for (const name of ["check.js", "helpers.js", "page.html", "build.js", "test.js", "rounds"]) cpSync(join(__dirname, name), join(dir, name), { recursive: true });
  const code = readFileSync(join(dir, "check.js"), "utf8");
  if (code.split(from).length !== 2) throw new Error(`not found exactly once: ${from}`);
  writeFileSync(join(dir, "check.js"), code.replace(from, () => to));
  execFileSync(process.execPath, [join(dir, "build.js")]); // so the test that compares the two files still passes
  return new Promise((done) => {
    execFile(process.execPath, ["--test", "--test-reporter=tap", join(dir, "test.js")], { maxBuffer: 1 << 26 }, (_, out) => {
      rmSync(dir, { recursive: true });
      done([...out.matchAll(/^\s*not ok \d+ - (.*)$/gm)].map((m) => m[1]).filter((name) => !name.endsWith("test.js")));
    });
  });
}

module.exports = { BREAKS, broken };
if (require.main === module) (async () => {
  const all = [];
  for (let i = 0; i < BREAKS.length; i += 5) all.push(...await Promise.all(BREAKS.slice(i, i + 5).map(broken))); // five at a time
  all.forEach((failed, i) => console.log(`${failed.length ? "noticed" : "MISSED "} ${BREAKS[i][0]}${failed.length ? `: "${failed[0]}"` : ""}`));
  const noticed = all.filter((f) => f.length).length;
  console.log(`${noticed} of ${BREAKS.length} broken rules noticed`);
  process.exitCode = noticed === BREAKS.length ? 0 : 1;
})();
