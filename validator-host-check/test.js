"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { execFileSync, spawnSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const H = require("./check.js");
const { ROUNDS, cases, raw } = require("./helpers.js");
const { page } = require("./build.js");

const [r37, r36, r34] = ROUNDS, P = r37.settings.diversity, copy = (x) => structuredClone(x);
const tool = (...args) => spawnSync(process.execPath, [join(__dirname, "check.js"), ...args], { encoding: "utf8" });

for (const r of ROUNDS) test(`round ${r.round}: every published score and the list come out the same`, () => {
  assert.deepEqual(H.verify(r), { ok: true, scores: r.validators.length, of: r.validators.length, same: true });
});

test("round 37: 8 of the 22 visible validators without a seat win one by provider alone, all the same seat", () => {
  assert.deepEqual(H.reach(r37), { without: 33, seen: 22, win: 8, seats: 1 });
});
test("round 36: none of 21 does", () => assert.deepEqual(H.reach(r36), { without: 33, seen: 21, win: 0, seats: 0 }));
test("round 34: 10 of 19, all the same seat", () => assert.deepEqual(H.reach(r34), { without: 40, seen: 19, win: 10, seats: 1 }));

test("changing provider and country: 13 of 22 for one seat, 7 of 21 for two, 13 of 19 for one", () => {
  assert.deepEqual(ROUNDS.map((r) => { const { win, seen, seats } = H.reach(r, true); return [win, seen, seats]; }), [[13, 22, 1], [7, 21, 2], [13, 19, 1]]);
});
test("Hetzner in Germany would have cost 13, 13 and 11 of the 25 holders their seat, Hetzner in their own country 2, 1 and 4", () => {
  assert.deepEqual(ROUNDS.map((r) => [cases(r).losing.length, cases(r).losingAtHome.length]), [[13, 2], [13, 1], [11, 4]]);
  assert.deepEqual(ROUNDS.map((r) => { const o = H.options(r); return [o.provider.filter((x) => x.value)[0].value, r.list.length]; }), [["hetzner", 25], ["hetzner", 25], ["hetzner", 25]]);
});

test("proposed caps: up to 37 of 58, 36 of 58 and 31 of 65 fit", () => {
  assert.deepEqual(ROUNDS.map((r) => H.fit(r)), [{ largest: 37, of: 58, hidden: 11 }, { largest: 36, of: 58, hidden: 12 }, { largest: 31, of: 65, hidden: 21 }]);
});
test("caps at 12 seats are the document's: 2 per provider, 4 per country, 4 countries", () => assert.deepEqual(H.caps(12), { provider: 2, country: 4, countries: 4 }));
test("the caps grow with the list: 5 and 8 at 25 seats", () => assert.deepEqual(H.caps(25), { provider: 5, country: 8, countries: 4 }));
test("the caps count providers and countries together", () => {
  const pairs = [["a", "X"], ["a", "Y"], ["a", "Z"], ["b", "X"], ["c", "X"]];
  assert.equal(H.most(pairs, { provider: 2, country: 2 }), 4); // two of a in Y and Z, then b and c in X
  assert.equal(H.most(pairs, { provider: 1, country: 1 }), 2); // a in Y or Z, one of b and c in X
});

test("hosting score: the worked examples in the team's DeterministicDiversity.md, 44 visible validators", () => {
  const examples = [[1, 1, 100], [1, 10, 75], [2, 1, 97], [9, 14, 42], [15, 14, 25], [3, null, 54], [null, null, 20]];
  for (const [country, provider, score] of examples) assert.equal(H.hosting(country, provider, 44, P), score, `${country}, ${provider}`);
});
test("hosting score: a crowded provider costs its half of the points and no more", () => {
  assert.equal(H.hosting(1, 30, 44, P), 50);
  assert.equal(H.hosting(30, 30, 44, P), 0);
});
test("hosting score: one visible validator gets full marks for what is known", () => {
  assert.equal(H.hosting(1, 1, 1, P), 100);
  assert.equal(H.hosting(null, 1, 1, P), 60);
});
test("final score: rounded down, and never more than 25 above agreement", () => {
  const s = r37.settings.score;
  assert.equal(H.final({ consensus: 99, reliability: 95, software: 95, identity: 80 }, 99, s), 95); // 49.5 + 19 + 9.5 + 9.9 + 8 = 95.9
  assert.equal(H.final({ consensus: 10, reliability: 100, software: 100, identity: 100 }, 100, s), 35);
});

test("provider names: one company under several names is one family", () => {
  assert.equal(H.family("AS-VULTR - The Constant Company, LLC, US"), "vultr");
  assert.equal(H.family("CONTABO, DE"), H.family("CONTABO-40021 - Contabo Inc., US"));
  assert.equal(H.family("LINODE-AP Linode, LLC, US"), "akamai");
  assert.notEqual(H.family("Constantine Hosting, GR"), "vultr");
  assert.equal(H.family("AS12876"), "as12876");
  assert.equal(H.family(null), null);
});

const S = { score_cutoff: 40, max_size: 2, min_score_gap: 3 }, votes = (o) => Object.entries(o).map(([key, score]) => ({ key, score }));
test("seats: 3 points above the weakest seat takes it, 2 points does not", () => {
  assert.deepEqual(H.select(votes({ a: 90, b: 80, c: 83 }), ["a", "b"], S), ["a", "c"]);
  assert.deepEqual(H.select(votes({ a: 90, b: 80, c: 82 }), ["a", "b"], S), ["a", "b"]);
});
test("seats: an empty seat needs no margin, and a score under 40 gets none", () => {
  assert.deepEqual(H.select(votes({ a: 90, c: 41 }), ["a", "b"], S), ["a", "c"]);
  assert.deepEqual(H.select(votes({ a: 90, c: 39 }), ["a", "b"], S), ["a"]);
});
test("seats: equal scores go to the lower key, and too many holders are cut to size", () => {
  assert.deepEqual(H.select(votes({ c: 80, b: 80, a: 80 }), ["a", "b", "c"], S), ["a", "b"]);
  assert.deepEqual(H.select(votes({ b: 80, a: 80, c: 80 }), [], S), ["a", "b"]);
});

test("a move changes what the others share too", () => {
  const { wins } = cases(r37), before = H.run(r37), was = before.rows.get(wins);
  const after = H.run(r37, { key: wins, provider: "x", country: was.country });
  const neighbour = r37.validators.find((v) => v.key !== wins && before.rows.get(v.key).provider === was.provider).key;
  assert.equal(after.rows.get(neighbour).sharing.provider, was.sharing.provider - 1);
  assert.equal(after.located, before.located);
});
test("staying put changes nothing, and says so", () => {
  const { wins } = cases(r37), p = H.preview(r37, wins, { provider: "stay" });
  assert.deepEqual([p.moved, p.is], [false, p.was]);
  assert.match(H.explain(r37, wins, { provider: "stay" }).headline, /^That is where it is now/);
});
test("no visible host: told to become visible, with the guide, and never shown a win", () => {
  const said = H.explain(r37, cases(r37).hidden, { provider: "new", country: "new" });
  assert.equal(said.headline, "Become visible first.");
  assert.deepEqual(said.table, []);
  assert.ok(said.notes.some((n) => n.includes(H.GUIDE)));
});
test("every preview warns about others, the next round, downtime and relays", () => {
  const { wins, stays, seated } = cases(r37);
  for (const key of [wins, stays, seated]) {
    const text = H.explain(r37, key).notes.join("\n");
    for (const part of ["8 of the 22 visible validators", "the same single seat", "The next round is scored fresh", "Downtime during a move", "a relay stands in front"]) assert.ok(text.includes(part), part);
  }
  assert.match(H.explain(r36, cases(r36).stays).notes.join("\n"), /none of the 21 visible validators .* provider alone\.\n/);
});
test("the same move is shown in the earlier rounds", () => {
  const notes = H.explain(r37, cases(r37).wins, {}, [r36, r34]).notes.filter((n) => n.startsWith("The same move in round"));
  assert.equal(notes.length, 2);
});
test("losing a seat is called that", () => {
  // A list of one seat: the holder moves next to the others, and the validator behind it takes over.
  const r = copy(r37), [a, b, c] = r.validators, home = (v, provider, country) => Object.assign(v, { provider, asn: 1, country, consensus: 100, reliability: 100, software: 100, identity: 100 });
  home(a, "Alone", "X"), home(b, "Crowd", "Y"), home(c, "Crowd", "Y");
  Object.assign(r, { validators: [a, b, c], previous: [a.key], list: [a.key], settings: { ...r.settings, selector: { score_cutoff: 40, max_size: 1, min_score_gap: 0 } } });
  const said = H.explain(r, a.key, { provider: "crowd", country: "X" });
  assert.equal(said.headline, "It had a seat in round 37 and would have kept it."); // still alone in its country
  b.provider = "Other";
  assert.equal(H.explain(r, a.key, { provider: "crowd", country: "Y" }).headline, "This move would have cost it the seat it had in round 37.");
});

test("reading a round: domains, addresses and written reasons are dropped, the rest is kept", () => {
  const files = raw(r37), names = Object.fromEntries(Object.entries(H.FILES).map(([k, f]) => [k, files[f]]));
  const got = H.cut({ ...names, round: 37, finished: r37.finished, bundle: r37.bundle });
  assert.deepEqual(got, r37);
  assert.doesNotMatch(JSON.stringify(got), /192\.0\.2|operator\.example|written by/);
});
test("reading a round: a network registered under a person's name keeps only its number", () => {
  const files = raw(r37), names = Object.fromEntries(Object.entries(H.FILES).map(([k, f]) => [k, files[f]]));
  const [a, b] = files[H.FILES.evidence].validators.filter((v) => v.asn);
  a.asn = { asn: 64500, as_name: "x - Jo Example trading as Example Hosting, DE" };
  b.asn = { asn: 58087, as_name: "x - Jo Example, DE" };
  assert.doesNotMatch(JSON.stringify(H.cut({ ...names, round: 37 })), /Example/);
});
test("the two networks registered under a person's name are saved as their number only", () => {
  const found = ROUNDS.flatMap((r) => r.validators.filter((v) => [58087, 207695].includes(v.asn)).map((v) => v.provider));
  assert.deepEqual([...new Set(found)].sort(), ["AS207695", "AS58087"]);
});
test("a round from before the formula is refused in words", () => {
  const files = raw(r37), names = Object.fromEntries(Object.entries(H.FILES).map(([k, f]) => [k, files[f]]));
  delete names.manifest.code.diversity_formula;
  assert.throws(() => H.cut({ ...names, round: 12 }), /older than the scoring formula/);
});
test("the note on the weakest seat is for those who still have none", () => {
  const { loses, stays, crowd } = cases(r37);
  const lost = H.explain(r37, loses, crowd).notes.join(), none = H.explain(r37, stays).notes.join();
  assert.ok(lost.includes("Another validator would have taken the seat.") && !lost.includes("weakest seat had"));
  assert.ok(none.includes("needs at least 3 points more than the weakest one, unless a seat is empty"));
});
test("the saved rounds hold no domain, address or written reason", () => {
  for (const r of ROUNDS) for (const v of r.validators) assert.deepEqual(Object.keys(v), ["key", "provider", "asn", "country", "consensus", "reliability", "software", "identity", "diversity", "final"]);
});
test("a round that does not come out as published gives no preview", async () => {
  const files = raw(r37);
  files[H.FILES.finals].scores[0].final_score -= 1;
  const real = globalThis.fetch;
  globalThis.fetch = async (url) => ({ ok: true, json: async () => files[String(url).split(`${r37.bundle}/`)[1]] });
  try { await assert.rejects(H.bundle(r37.bundle), /does not come out as published/); } finally { globalThis.fetch = real; }
  await assert.rejects(H.bundle("https://example.com"), /not a bundle ID/);
});

test("command: the answer, and exit codes 0, 1 and 2", () => {
  const { wins, hidden } = cases(r37), yes = tool(wins);
  assert.equal(yes.status, 0);
  assert.match(yes.stdout, /would have won a seat in round 37/);
  assert.equal(tool(hidden).status, 1);
  assert.equal(tool("nHnobody").status, 1);
  assert.equal(tool().status, 2);
  assert.equal(tool(wins, "--round", "35").status, 2);
});
test("command: a provider name that is unclear or unlisted is refused, never taken as unused", () => {
  const { wins } = cases(r37);
  assert.match(tool(wins, "--provider", "cloud").stderr, /fits more than one provider/);
  assert.match(tool(wins, "--provider", "aws").stderr, /"aws" matches no provider name in round 37\. It may be listed under another name/);
  assert.match(tool(wins, "--country", "US").stderr, /"US" matches no country name/);
  assert.match(tool(wins, "--provider", "HETZNER", "--country", "germany").stdout, /Move to: Hetzner, Germany/);
});
test("no saved text or page names a domain of an operator", () => {
  assert.doesNotMatch(execFileSync(process.execPath, [join(__dirname, "check.js"), "--list"], { encoding: "utf8" }), /https?:|\.xyz|\.io\b/);
});
test("index.html is page.html with this check.js and these rounds", () => assert.equal(readFileSync(join(__dirname, "index.html"), "utf8"), page()));
