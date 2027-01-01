"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const { readFileSync, readdirSync } = require("node:fs");
const { join } = require("node:path");
const H = require("./check.js");
const { ROUNDS, TIMES, CROWD, counts, cases, raw, OLD, NEW, THIRD, AFTER, scene, adrift, message, play, install, masked } = require("./helpers.js");
const { page } = require("./build.js");
const { verdict } = require("./live.js");

install(null); // from here on, whatever goes online without a played answer fails its test
const [r38, r37, r36, r34] = ROUNDS, P = r38.settings.diversity, copy = (x) => structuredClone(x), IPV4 = /\d{1,3}(\.\d{1,3}){3}/;
/** The command, with the network played back: "case|ledger|gateway". Without it nothing online answers. */
const online = (played, ...args) => spawnSync(process.execPath, ["-r", join(__dirname, "helpers.js"), join(__dirname, "check.js"), ...args], { encoding: "utf8", env: { ...process.env, PLAY: played } });
const tool = (...args) => online("", ...args);
const folder = (dir = __dirname) => readdirSync(dir, { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? folder(join(dir, f.name)) : [join(dir, f.name)]));

for (const r of ROUNDS) test(`round ${r.round}: every published score and the list come out the same`, () => {
  assert.deepEqual(H.verify(r), { ok: true, scores: r.validators.length, of: r.validators.length, same: true });
});

test("not seen for a round: 25, 25, 19 and 18 of 25 seat holders lose the seat, in rounds 38, 37, 36 and 34", () => {
  assert.deepEqual(ROUNDS.map((r) => [counts(r).lost, counts(r).holders]), [[25, 25], [25, 25], [19, 25], [18, 25]]);
});
test("after the address is cleared, round 38: 24 of 25 back at a provider nobody uses, 20 at the same place, none at Hetzner in Germany", () => {
  assert.deepEqual(ROUNDS.map((r) => { const { unused, same, crowd } = counts(r); return [unused, same, crowd]; }), [[24, 20, 0], [24, 16, 0], [24, 17, 6], [24, 23, 7]]);
});
test("without a seat: 5 of 20 win one in round 38 by provider alone, 8 of 22 in round 37, none of 21 in round 36, 6 of 19 in round 34", () => {
  assert.deepEqual(ROUNDS.map((r) => H.reach(r)), [{ without: 32, seen: 20, win: 5, seats: 2 }, { without: 33, seen: 22, win: 8, seats: 1 }, { without: 33, seen: 21, win: 0, seats: 0 }, { without: 40, seen: 19, win: 6, seats: 1 }]);
});
test("the second round starts from the list of the round that did not see the validator", () => {
  // Seen at once, 22 of the 25 would keep the seat at Hetzner in Germany. Through the round in between it is none.
  const { list } = H.run(r38), once = list.filter((key) => H.run({ ...r38, previous: list }, { key, ...CROWD }).list.includes(key)).length;
  assert.deepEqual([once, list.filter((key) => H.path(r38, key, CROWD).after.list.includes(key)).length], [22, 0]);
});
test("a second round without being seen changes nothing more", () => {
  for (const { key } of r38.validators) {
    const { unseen } = H.path(r38, key, CROWD), again = H.run({ ...r38, previous: unseen.list }, { key, provider: null, country: null });
    assert.deepEqual(again.list, unseen.list);
  }
});
test("not seen: hosting 20, no neighbours, and the others no longer share with it", () => {
  const { back } = cases(r38), p = H.preview(r38, back), { unseen } = H.path(r38, back, CROWD);
  assert.deepEqual([p.not.diversity, p.not.sharing, unseen.located], [20, { provider: null, country: null }, 44]);
  assert.deepEqual([Boolean(p.seatWas), Boolean(p.seatNot), Boolean(p.seatIs)], [true, false, true]);
});

test("proposed caps: up to 35 of 57, 37 of 58, 36 of 58 and 31 of 65 fit", () => {
  assert.deepEqual(ROUNDS.map((r) => H.fit(r)), [{ largest: 35, of: 57, hidden: 12 }, { largest: 37, of: 58, hidden: 11 }, { largest: 36, of: 58, hidden: 12 }, { largest: 31, of: 65, hidden: 21 }]);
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
  const s = r38.settings.score;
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
  const { wins } = cases(r38), before = H.run(r38), was = before.rows.get(wins);
  const after = H.run(r38, { key: wins, provider: "x", country: was.country });
  const neighbour = r38.validators.find((v) => v.key !== wins && before.rows.get(v.key).provider === was.provider).key;
  assert.equal(after.rows.get(neighbour).sharing.provider, was.sharing.provider - 1);
  assert.equal(after.located, before.located);
});

// --- Before a move: the words

test("a new server at the same provider and country loses the round all the same, and says why", () => {
  const p = H.preview(r38, cases(r38).back, { provider: "stay" }), said = H.explain(r38, cases(r38).back, { provider: "stay" });
  assert.deepEqual([p.moved, Boolean(p.seatNot), p.is.score], [false, false, p.was.score]);
  assert.ok(said.notes.some((n) => n.startsWith("You picked the same provider and country.")));
  assert.ok(!H.explain(r38, cases(r38).back).notes.some((n) => n.startsWith("You picked the same")));
});
test("the headline says what happens to the seat in both rounds, for all six ways it can go", () => {
  const all = new Map();
  for (const r of ROUNDS) for (const v of r.validators) for (const want of [{}, CROWD]) {
    const p = H.preview(r, v.key, want);
    if (p.state === "ok") all.set([p.seatWas, p.seatNot, p.seatIs].map(Boolean).join(), H.explain(r, v.key, want).headline);
  }
  assert.match(all.get("true,true,true"), /^You would keep the seat, also in the round that does not see you/);
  assert.match(all.get("true,false,true"), /^You would lose the seat in the round that does not see you, and win it back/);
  assert.match(all.get("true,false,false"), /^You would lose the seat .* would not win it back/);
  assert.match(all.get("false,false,true"), /^You would win a seat in the round after your old address is cleared/);
  assert.match(all.get("false,false,false"), /^This move would not win a seat/);
  assert.ok(!all.has("false,true,true") && !all.has("false,true,false"), "nobody wins a seat by not being seen");
  // Kept while not seen, lost after: a list of two seats. The holder has points to spare until it moves in with the crowd, where it falls under the cut-off.
  const r = copy(r38), [a, b, c] = r.validators, home = (v, provider, points) => Object.assign(v, { provider, asn: 1, country: "X", consensus: points, reliability: points, software: points, identity: points });
  home(a, "Alone", 50), home(b, "Crowd", 90), home(c, "Crowd", 90);
  Object.assign(r, { validators: [a, b, c], previous: [a.key], list: [a.key, b.key], settings: { ...r.settings, selector: { score_cutoff: 46, max_size: 3, min_score_gap: 3 } } });
  assert.match(H.explain(r, a.key, { provider: "crowd" }).headline, /^You would keep the seat in the round that does not see you, and lose it in the round after/);
});
test("every preview warns about the team's part, others, the next round, downtime, relays and two servers", () => {
  const { wins, stays, seated } = cases(r38);
  for (const key of [wins, stays, seated]) {
    const text = H.explain(r38, key).notes.join("\n");
    for (const part of ["until the Post Fiat team clears your old address", "knows no way around it", "5 of the 20 visible validators", "only 2 different seats", "The real rounds are scored fresh", "Downtime during a move", "a relay stands in front", "Never run one validator key on two servers"]) assert.ok(text.includes(part), part);
  }
  assert.match(H.explain(r37, cases(r37).wins).notes.join("\n"), /the same single seat for all of them/);
  assert.match(H.explain(r36, cases(r36).stays).notes.join("\n"), /none of the 21 visible validators .* provider alone\.\n/);
});
test("the same move is shown in the earlier rounds, with the round in between", () => {
  const notes = H.explain(r38, cases(r38).back, {}, [r37, r36, r34]).notes.filter((n) => n.startsWith("The same move in round"));
  assert.equal(notes.length, 3);
  assert.match(notes[0], /round 37: 95 points, 88 while not seen, then 95: seat lost, then won back\.$/);
});
test("the note on the weakest seat is for those who end up without one", () => {
  const { back } = cases(r38), won = H.explain(r38, back).notes.join(), lost = H.explain(r38, back, CROWD).notes.join();
  assert.ok(lost.includes("By then the weakest seat has 92. A validator without a seat needs at least 3 points more") && !won.includes("weakest seat"));
});
test("no visible host: told to become visible, with the guide, and never shown a win", () => {
  const said = H.explain(r38, cases(r38).hidden, { provider: "new", country: "new" });
  assert.equal(said.headline, "Become visible first.");
  assert.deepEqual(said.table, []);
  assert.ok(said.notes.some((n) => n.includes(H.GUIDE)));
});
test("no visible host now, but one in an earlier round: sent to the check for after a move, not told to become visible first", () => {
  const { gone, hidden } = cases(r38), said = H.explain(r38, gone, {}, [r37, r36, r34]);
  assert.equal(said.headline, "Round 38 did not see this validator, but an earlier round did.");
  assert.deepEqual(said.table, []);
  assert.match(said.notes[0], /^Round 37 saw its host\. In round 38 the validator got 20 of 100 for hosting and \d\d points, without a seat\./);
  assert.match(said.notes[1], /the old address is probably still on file, and becoming visible is not enough\. Use the check for after a move/);
  assert.match(said.notes[2], /If you did not move it, its server has to answer with its key/);
  assert.equal(H.explain(r38, hidden, {}, [r37, r36, r34]).headline, "Become visible first.");
});
test("no visible host, but the round's own checks name its key: the same answer, with how many addresses did", async () => {
  for (const [what, says] of [["moved and not cleared", "1 address answered"], ["both addresses answer", "2 addresses answered"]]) {
    const { key, round } = await found(AFTER[what]), said = H.explain(round, key);
    assert.equal(said.headline, `Round 38 did not see this validator, but ${says} with its key.`);
    assert.match(said.notes[0], /^The scoring did not accept that\. In round 38 the validator got 20 of 100/);
  }
  const { key, round } = await found(AFTER["none answers"]);
  assert.equal(H.explain(round, key).headline, "Become visible first.");
});

// --- After a move

/** Round 38 with one validator in one of the cases, read the way the page reads it. */
const found = async (how) => {
  const key = cases(r38)[how.at ? "wins" : "hidden"];
  install(play(r38, scene(r38, key, how)));
  try { return { key, round: await H.newest(38) }; } finally { install(null); }
};
const STATES = { "seen at the new address": "seen", "seen at the new address, old server still on": "seen", "seen at the old address": "old", "seen at the old address, both answer": "old", "seen somewhere else": "neither",
  "moved and not cleared": "moved", "moved, old address still listed": "moved", "moved, wrong old address typed": "moved", "both addresses answer": "several", "the new address and a strange one answer": "several",
  "only a strange address answers": "other", "the two addresses typed the wrong way round": "other", "none answers": "none", "none answers, the new one was not asked": "none" };
for (const [what, how] of Object.entries(AFTER)) test(`after a move, ${what}: "${STATES[what]}", with the round, its hour and no address`, async () => {
  const { key, round } = await found(how), said = H.tell(round, key, OLD, NEW);
  assert.equal(said.state, STATES[what]);
  assert.doesNotMatch(JSON.stringify([said, H.diagnose(round, key, OLD, NEW)]), IPV4);
  assert.match(said.notes.at(-1), /^Round 38 asked the addresses in the minutes before 16:03 UTC on 29 December 2026\. It can't know of a move made after that\.$/);
  assert.match(said.notes.at(-2), how.at ? /got 59 of 100 for hosting and 93 points, without a seat/ : /got 20 of 100 for hosting and 86 points, without a seat/);
  assert.equal(Boolean(said.letter), what === "moved and not cleared", "the note is ready only when both things the team asks for hold");
});
test("the note for the team names the key, the round and both findings, and no address", async () => {
  const { key, round } = await found(AFTER["moved and not cleared"]), { letter } = H.tell(round, key, OLD, NEW);
  for (const part of [`Validator ${key} has moved`, "round 38 (29 December 2026)", "gone from the network's list (raw/vhs_topology.json)", "only the new address answers with the validator's key (raw/crawl_probes.json)", "delete its row from validator_endpoints"]) assert.ok(letter.includes(part), part);
  assert.doesNotMatch(letter, IPV4);
});
test("each case says what to do next", async () => {
  const text = async (what) => { const { key, round } = await found(AFTER[what]); return H.tell(round, key, OLD, NEW).notes.join("\n"); };
  assert.match(await text("moved, old address still listed"), /still on it\. Stop the old server and check again after the next round/);
  assert.match(await text("moved, wrong old address typed"), /it did not ask the old one you typed\. So another one is on file/);
  assert.match(await text("both addresses answer"), /They include both addresses you typed\. Stop the old server.*\nNever run one validator key on two servers/);
  assert.match(await text("the new address and a strange one answer"), /Your new address is one of them\. If one is not yours, tell the Post Fiat team privately/);
  assert.match(await text("only a strange address answers"), /It is not your old one either\. Check both addresses/);
  assert.match(await text("the two addresses typed the wrong way round"), /has a different one on file\. Check that you did not swap the two/);
  assert.match(await text("none answers"), /asked your new address, and it did not name your key/);
  assert.match(await text("none answers, the new one was not asked"), /did not ask your new address: it was not on the network's list/);
  assert.ok((await text("none answers")).includes(H.AUDIT) && (await text("none answers")).includes(H.GUIDE));
  assert.match(await text("moved and not cleared"), /I found no place that the team names for such notes\. .* leave the addresses out/);
  assert.match(await text("seen at the new address, old server still on"), /If it is your old server, stop it/);
  for (const what of ["seen at the new address", "seen at the old address"]) assert.match(await text(what), /^That is the address you typed as the (new|old) one\. Check that you did not swap the two\./);
  assert.match(await text("seen at the old address, both answer"), /Your new address named your key too\. Never run one validator key on two servers/);
});
test("a key the round did not score is called that", async () => {
  const { round } = await found(AFTER["none answers"]);
  assert.equal(H.tell(round, "nHnobody", OLD, NEW).headline, "No validator with that key was scored in round 38.");
});
test("a failed read is never \"not seen\": no answer from a saved round, nor from one loaded by hand", async () => {
  const { key, round } = await found(AFTER["moved and not cleared"]);
  install(play(r38, scene(r38, key, AFTER["moved and not cleared"])));
  const hand = await H.bundle(r38.bundle);
  install(null);
  assert.ok(!hand.checks && round.checks, "only the ledger's round has address checks");
  for (const r of [r38, hand]) {
    const said = H.tell(r, key, OLD, NEW, "The ledger did not answer.");
    assert.deepEqual([said.state, said.letter], ["unread", undefined]);
    assert.match(said.headline, /^I could not read the newest round, so I can't say whether the scoring sees you/);
    assert.match(said.notes[0], /^The ledger did not answer\. This says nothing about your validator\.$/);
    assert.doesNotMatch(JSON.stringify(said), /Not seen|cleared/);
  }
  assert.match(H.tell(round, key, OLD, NEW, "The ledger did not answer.").notes.at(-1), /So I could not check whether there is a newer round/);
});

test("typed addresses: a public IPv4 address and nothing else", () => {
  for (const good of [NEW, "8.8.8.8", "100.63.255.255", "172.32.0.1", "223.255.255.255"]) assert.equal(H.address(good), good);
  assert.equal(H.address(`::ffff:${NEW}`), NEW);
  for (const bad of ["", null, "example.com", `${NEW}:2559`, "192.88.99", "192.88.99.256", "192.88.99.07", "::1", "10.0.0.4", "100.64.0.1", "127.0.0.1", "169.254.1.1", "172.16.0.1", "192.168.1.1", "198.18.0.1", "203.0.113.9", "224.0.0.1", "255.255.255.255"]) assert.equal(H.address(bad), null, String(bad));
});
test("address checks that are empty, cut or of another round are refused, not taken for silence", () => {
  const files = scene(r38, cases(r38).hidden, AFTER["none answers"]), good = { evidence: files[H.FILES.evidence], probes: files[H.CHECKS.probes], nodes: files[H.CHECKS.nodes], frozen: "2026-12-29T16:03:53Z" };
  assert.equal(H.checks(good).asked.size, 47);
  for (const bad of [{ probes: {} }, { probes: null }, { nodes: {} }, { nodes: null }]) assert.throws(() => H.checks({ ...good, ...bad }), /are not complete/);
  for (const bad of [{ probes: [] }, { probes: good.probes.slice(5) }, { nodes: { nodes: [] } }, { evidence: { validators: good.evidence.validators.map((v) => ({ ...v, ip: null })) } }]) assert.throws(() => H.checks({ ...good, ...bad }), /do not fit its list of validators/);
});
test("a round that found hardly any address is not used: it says nothing about anybody", async () => {
  try {
    install(play(r38, adrift(r38)));
    await assert.rejects(H.newest(38), /^Error: Round 38 found the address of only 1 of its 57 validators, so its own address check went wrong\.$/);
  } finally { install(null); }
  const files = raw(r38), people = files[H.FILES.evidence].validators, part = (n) => { let left = n; return { raw: { round: 38, probes: files[H.CHECKS.probes], nodes: files[H.CHECKS.nodes], evidence: { validators: people.map((v) => ({ ...v, ip: v.ip && left-- > 0 ? v.ip : null })) } } }; };
  assert.throws(() => H.checks(part(28).raw), /only 28 of its 57/);
  assert.equal([...H.checks(part(29).raw).seen.values()].filter(Boolean).length, 29);
});
test("an address that a round asked twice counts once, with the key it named", () => {
  const files = scene(r38, cases(r38).hidden, AFTER["moved and not cleared"]), key = cases(r38).hidden;
  const probes = [{ ip: NEW, pubkey_validator: null }, ...files[H.CHECKS.probes], { ip: NEW, pubkey_validator: key }, { ip: NEW, pubkey_validator: null }];
  assert.equal(H.diagnose({ checks: H.checks({ evidence: files[H.FILES.evidence], probes, nodes: files[H.CHECKS.nodes] }) }, key, OLD, NEW).state, "moved");
});
test("the old address is still on the network's list in any spelling the scoring takes, so no note is offered", () => {
  const files = scene(r38, cases(r38).hidden, AFTER["moved and not cleared"]), key = cases(r38).hidden, nodes = (...more) => ({ nodes: [...files[H.CHECKS.nodes].nodes, ...more] });
  const note = (list) => Boolean(H.tell({ ...r38, checks: H.checks({ evidence: files[H.FILES.evidence], probes: files[H.CHECKS.probes], nodes: list, frozen: "2026-12-29T16:03:53Z" }) }, key, OLD, NEW).letter);
  assert.deepEqual([nodes(), nodes({ ip: OLD }), nodes({ ip: `::ffff:${OLD}` }), nodes({ ip: null })].map(note), [true, false, false, true]);
});

// --- The newest round

test("ledger: only the newest message sent by the scoring's own account counts, of its own kind and settled", () => {
  const ours = message(38, "Qm38"), pick = (...entries) => H.announced(entries)?.round_number;
  assert.equal(pick(message(99, "x", { by: "rSomeoneElse" }), ours), 38);
  assert.equal(pick(message(99, "x", { type: "pf_dynamic_unl_round_announcement_v1" }), ours), 38);
  assert.equal(pick(message(99, "x", { type: "pf_dynamic_unl_convergence_report_v1" }), ours), 38);
  assert.equal(pick(message(99, "x", { validated: false }), ours), 38);
  assert.equal(pick(message(99, "x", { result: "tecPATH_DRY" }), ours), 38);
  assert.equal(pick(message(37, "Qm37"), ours, message(36, "Qm36")), 38);
  assert.equal(pick(message(99, "x", { by: "rSomeoneElse" }), { validated: true }), undefined);
});
test("ledger: looks on the next pages, up to five", async () => {
  const other = [message(99, "x", { by: "rSomeoneElse" })], pages = (n) => [...Array(n).fill(other), [message(38, r38.bundle)]];
  try {
    install(play(r38, raw(r38), { ledger: pages(4) }));
    assert.equal((await H.ledger()).round_number, 38);
    install(play(r38, raw(r38), { ledger: pages(5) }));
    await assert.rejects(H.ledger(), /No round of the scoring is among the newest messages/);
    install(play(r38, raw(r38), { ledger: [other] }));
    await assert.rejects(H.ledger(), /No round of the scoring/);
  } finally { install(null); }
});
test("ledger: silence, a refused connection and nonsense are errors in words", async () => {
  const quick = async () => { // a ledger() that waits for ever fails the test instead of holding it up
    let timer;
    try { return await Promise.race([H.ledger(30), new Promise((_, no) => { timer = setTimeout(() => no(new Error("still waiting")), 3000); })]); } finally { clearTimeout(timer); }
  };
  try {
    install(play(r38, raw(r38), { ledger: "silent" }));
    await assert.rejects(quick(), /^Error: The ledger did not answer\.$/);
    install(play(r38, raw(r38), { ledger: "refused" }));
    await assert.rejects(quick(), /Could not reach the ledger/);
    install({ ledger: () => "{\"status\":\"error\"}" });
    await assert.rejects(quick(), /could not be read/);
    globalThis.WebSocket = undefined;
    await assert.rejects(quick(), /needs Node 22 or newer/);
  } finally { install(null); }
});
test("newest round: read from the ledger's file address, with its address checks, and asked for once more when the first try fails", async () => {
  try {
    const played = play(r38), real = played.ledger;
    let tries = 0;
    played.ledger = (question) => ((tries += 1) === 1 ? "nonsense" : real(question));
    install(played);
    const round = await H.newest(38);
    assert.deepEqual([tries, round.round, round.finished, round.checks.at.slice(0, 16)], [2, 38, "2026-12-29", "2026-12-29T16:03"]);
    const { checks, ...rest } = round;
    assert.deepEqual(rest, r38);
    let files = 0;
    globalThis.fetch = async () => { files += 1; throw new Error("no"); };
    assert.equal(await H.newest(38, round), round);
    assert.equal(files, 0, "a round read before is not read again");
    for (const other of [r38, { ...round, checks: undefined }, { ...round, bundle: r37.bundle }]) await assert.rejects(H.newest(38, other), /Could not reach gateway/, "a saved round, one loaded by hand and another file of the same number are not the ledger's");
  } finally { install(null); }
});
test("newest round: older than the saved one, or another round than the ledger says, is refused", async () => {
  try {
    install(play(r37));
    await assert.rejects(H.newest(38), /only shows rounds older than the saved one/);
    install(play(r38, raw(r38), { ledger: [[message(39, r38.bundle)]] }));
    await assert.rejects(H.newest(38), /name different rounds/);
  } finally { install(null); }
});
test("newest round: a gateway that answers 429, a missing file and a file cut short are errors in words", async () => {
  try {
    for (const [gateway, says] of [["429", /gateway\.pinata\.cloud answered 429\. Try again in a minute/], ["gone", /answered 404/], ["cut", /sent a file that is cut short or damaged/]]) {
      install(play(r38, raw(r38), { gateway }));
      await assert.rejects(H.newest(38), says);
    }
  } finally { install(null); }
});
test("a round that does not come out as published is not used", async () => {
  const files = raw(r38);
  files[H.FILES.finals].scores[0].final_score -= 1;
  try { install(play(r38, files)); await assert.rejects(H.bundle(r38.bundle), /does not come out as published/); } finally { install(null); }
  await assert.rejects(H.bundle("https://example.com"), /not a bundle ID/);
});

test("the public run says what the live page proved: a round it found, that it could not read one, or an error for an older one", () => {
  const line = (n) => `Uses round ${n} of 2027-01-05, the newest one on the ledger: 57 validators, 25 seats.`;
  assert.equal(verdict(line(39)), "found round 39 by itself, scores and seats as published");
  assert.equal(verdict("I could not read the newest round. The ledger did not answer. This uses round 38 of 2026-12-29: 57 validators, 25 seats."), "not reachable, so not proven in this run");
  assert.throws(() => verdict(line(37)), /an older round/);
});

// --- When to be up

test("when: all 24 rounds since 21 July fell on a Tuesday between 16:02 and 16:15 UTC", () => {
  assert.deepEqual([TIMES.length, TIMES[0].round, TIMES.at(-1).round], [24, 15, 38]);
  const text = H.when(TIMES, Date.parse("2026-12-31T12:00Z"), "UTC");
  assert.match(text[0], /In all 24 rounds from 21 July 2026 to 29 December 2026 it did so on a Tuesday between 16:02 and 16:15 UTC\.$/);
  assert.equal(text[1], "By that pattern the next one is on Tuesday 5 January 2027. On your clock: Tuesday, 16:02 to 16:15. If that is less than 24 hours away, wait with a move or a planned stop until the round is over.");
  assert.match(text[2], /not a promise: a round can also be started by hand/);
  assert.match(H.when([...TIMES, { round: 39, started: "2027-01-06T16:05:00Z", frozen: "2027-01-06T16:06:00Z" }])[0], /In 24 of the 25 rounds/);
});
test("when: the next time is this Tuesday until 16:15 UTC, then the one after, and it is told in the reader's own hours", () => {
  const next = (now, zone = "UTC") => H.when(TIMES, Date.parse(now), zone)[1];
  assert.match(next("2027-01-05T16:14:59Z"), /Tuesday 5 January 2027/);
  assert.match(next("2027-01-05T16:15:00Z"), /Tuesday 12 January 2027/);
  assert.match(next("2027-01-05T00:00:00Z", "Asia/Tokyo"), /On your clock: Wednesday, 01:02 to 01:15/);
});

// --- Reading and saving a round

const named = (files) => Object.fromEntries(Object.entries({ ...H.FILES, ...H.CHECKS }).map(([k, f]) => [k, files[f]]));
test("reading a round: domains, addresses and written reasons are dropped, the rest is kept", () => {
  for (const r of ROUNDS) {
    const got = H.cut({ ...named(raw(r)), round: r.round, finished: r.finished, bundle: r.bundle });
    assert.deepEqual(got, r);
    assert.doesNotMatch(JSON.stringify(got), /\d{1,3}(\.\d{1,3}){3}|operator\.example|written by/);
  }
});
test("reading a round: a network registered under a person's name keeps only its number", () => {
  const files = raw(r38), [a, b] = files[H.FILES.evidence].validators.filter((v) => v.asn);
  a.asn = { asn: 64500, as_name: "x - Jo Example trading as Example Hosting, DE" };
  b.asn = { asn: 58087, as_name: "x - Jo Example, DE" };
  assert.doesNotMatch(JSON.stringify(H.cut({ ...named(files), round: 38 })), /Example/);
  const found = ROUNDS.flatMap((r) => r.validators.filter((v) => [58087, 207695].includes(v.asn)).map((v) => v.provider));
  assert.deepEqual([...new Set(found)].sort(), ["AS207695", "AS58087"]);
});
test("a round from before the formula is refused in words", () => {
  const files = named(raw(r38));
  delete files.manifest.code.diversity_formula;
  assert.throws(() => H.cut({ ...files, round: 12 }), /older than the scoring formula/);
});
test("the saved rounds hold no domain, address or written reason", () => {
  const fields = ["key", "provider", "asn", "country", "consensus", "reliability", "software", "identity", "diversity", "final"];
  for (const r of ROUNDS) for (const v of r.validators) assert.deepEqual(Object.keys(v), fields);
});
test("no file in this folder holds a public address but the made-up ones, and no failing script prints one", () => {
  for (const file of folder().filter((f) => !/\.tmp|node_modules/.test(f))) for (const [text] of readFileSync(file, "utf8").matchAll(/(?<![\d.])\d{1,3}(\.\d{1,3}){3}(?![\d.])/g))
    assert.ok(!H.address(text) || /^192\.88\.99\.|^8\.8\.8\.8$|^100\.63\.255\.255$|^172\.32\.0\.1$|^223\.255\.255\.255$/.test(text), file);
  assert.equal(masked(`fill("${NEW}") for ${cases(r38).back}`), 'fill("(address)") for (key)');
});

// --- The command

test("command, before a move: the answer, the team's rule, and exit codes 0, 1 and 2", () => {
  const { back, hidden, gone } = cases(r38), yes = tool(back);
  assert.equal(yes.status, 0);
  assert.match(yes.stdout, /^Round 38, finished 2026-12-29\. .*\n\nYou would lose the seat in the round that does not see you, and win it back/);
  assert.match(yes.stdout, /\n {30}Round 38 +Not seen +Address cleared\n/);
  assert.ok(yes.stdout.trimEnd().endsWith(`Before you move: ${H.RULE}`));
  assert.match(tool(back, "--round", "37").stdout, /^Round 37, /);
  assert.equal(tool(hidden).status, 1);
  assert.deepEqual([tool(gone).status, /but an earlier round did/.test(tool(gone).stdout)], [1, true]);
  assert.equal(tool("nHnobody").status, 1);
  assert.equal(tool().status, 2);
  assert.equal(tool(back, "--round", "35").status, 2);
});
test("command: a provider name that is unclear or unlisted is refused, never taken as unused", () => {
  const { wins } = cases(r38);
  assert.match(tool(wins, "--provider", "inc").stderr, /fits more than one provider/);
  assert.match(tool(wins, "--provider", "aws").stderr, /"aws" matches no provider name in round 38\. It may be listed under another name/);
  assert.match(tool(wins, "--country", "US").stderr, /"US" matches no country name/);
  assert.match(tool(wins, "--provider", "HETZNER", "--country", "germany").stdout, /Move to: Hetzner, Germany/);
});
test("command, after a move: the case, the note, and exit code 0 only when seen at the new address", () => {
  const { wins, hidden } = cases(r38), ask = (what, key) => online(what, key, "--old", OLD, "--new", ` ${NEW} `);
  const seen = ask("seen at the new address", wins), moved = ask("moved and not cleared", hidden), none = ask("none answers", hidden), still = ask("seen at the old address", wins);
  assert.deepEqual([seen, moved, none, still].map((r) => r.status), [0, 1, 1, 1]);
  assert.match(seen.stdout, /^Seen: round 38 found/);
  assert.match(moved.stdout, new RegExp(`^Moved and not cleared: .*Note for the team:\\n\\nValidator ${hidden} has moved`, "s"));
  assert.match(none.stdout, /^Not seen: no address answered/);
  assert.doesNotMatch(seen.stdout + moved.stdout + none.stdout, IPV4);
});
test("command: when the newest round can't be read it says so, exit code 3, and uses the saved round for a preview only", () => {
  const { back, hidden } = cases(r38);
  for (const played of ["moved and not cleared|refused|ok", "moved and not cleared|ok|429"]) {
    const after = online(played, hidden, "--old", OLD, "--new", NEW), before = online(played, back, "--latest");
    assert.deepEqual([after.status, before.status], [3, 3]);
    assert.match(after.stdout, /^I could not read the newest round, so I can't say whether the scoring sees you\.\n/);
    assert.match(before.stdout, /^I could not read the newest round\. .* This uses round 38 of 2026-12-29\.\n\nRound 38, .*\n\nYou would lose the seat/);
  }
  assert.equal(online("moved and not cleared", back, "--latest").status, 0);
});
test("command: a wrong address, the same one twice, or mixed questions are refused before anything is read", () => {
  const { back } = cases(r38), no = (...args) => { const r = tool(back, ...args); assert.equal(r.status, 2, args.join(" ")); assert.doesNotMatch(r.stderr, IPV4); return r.stderr; };
  assert.match(no("--old", "10.0.0.4", "--new", NEW), /^--old needs a public IPv4 address/);
  assert.match(no("--old", OLD, "--new", `${NEW}:2559`), /^--new needs a public IPv4 address/);
  assert.match(no("--old", OLD), /^--new needs a public IPv4 address/);
  assert.match(no("--old", OLD, "--new", OLD), /are the same/);
  assert.match(no("--old", OLD, "--new", NEW, "--round", "37"), /read the newest round/);
  assert.match(no("--latest", "--round", "37"), /not both/);
});
test("command: --when, --caps and --list answer without a key", () => {
  assert.match(tool("--when").stdout, /between 16:02 and 16:15 UTC\.\nBy that pattern the next one is on Tuesday.*\n.*\nThe rule to wait is from validatooor's maint-window-plan: https:/);
  assert.match(tool("--caps").stdout, /^Round 38: a list of up to 35 of the 57 validators fits\./);
  const list = tool("--list").stdout;
  assert.match(list, /^Providers in round 38\n +14 {2}Hetzner\n/);
  assert.doesNotMatch(list, /https?:|\.xyz|\.io\b/);
});

// --- The page

test("the page and the command give the team's rule in the same words", () => assert.ok(readFileSync(join(__dirname, "page.html"), "utf8").includes(`<strong>Before you move:</strong> ${H.RULE} <a `)));
test("the page links validatooor's three tools", () => { for (const link of [H.PLAN, H.AUDIT, H.PLAN.replace("maint-window-plan", "dr-inventory")]) assert.ok(page().includes(link), link); });
test("the page may speak to the ledger archive and the file gateway, and to nobody else", () => {
  const rule = page().match(/http-equiv="Content-Security-Policy" content="([^"]*)"/)[1];
  assert.equal(rule, `default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src https://gateway.pinata.cloud ${H.LEDGER}; base-uri 'none'; form-action 'none'`);
});
test("index.html is page.html with this check.js, these rounds and these times", () => assert.equal(readFileSync(join(__dirname, "index.html"), "utf8"), page()));
