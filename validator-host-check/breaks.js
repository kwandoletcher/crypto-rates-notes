"use strict";
// node breaks.js                       Breaks one rule in a copy of check.js, runs the tests, and expects one to fail. Then the next rule.
// node breaks.js page CHANNEL FILES    The same for the page's own rules in page.html, with the browser check as the test.
const { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } = require("node:fs");
const { execFile, execFileSync } = require("node:child_process");
const { availableParallelism, tmpdir } = require("node:os");
const { join } = require("node:path");

const BREAKS = [
  // the round that does not see the validator, and the one after
  ["start the second round from the published list", "run({ ...round, previous: unseen.list }, { key, ...home })", "run(round, { key, ...home })"],
  ["see the validator in the first round", "const unseen = run(round, { key, provider: null, country: null });", "const unseen = run(round, { key, ...home });"],
  ["call a new server at the same place no move", "seatNot: seat(unseen)", "seatNot: seat(home.provider === was.provider && home.country === was.country ? before : unseen)"],
  ["say nothing about the same place", "if (!p.moved) notes.push", "if (false) notes.push"],
  ["call a seat won back a seat kept", "p.seatWas ? (p.seatNot ?", "p.seatWas ? (true ?"],
  ["show the weakest seat of the published round", "weakest: Math.min(...unseen.list.map((k) => after.rows.get(k).score))", "weakest: Math.min(...round.previous.map((k) => after.rows.get(k)?.score ?? 100))"],
  ["forget that an earlier round saw the validator", "if (before || named) return", "if (named) return"],
  ["forget that addresses named the validator's key", "if (before || named) return", "if (before) return"],
  ["leave the rule out of the command", '...(said.table.length ? ["", `Before you move: ${HostCheck.RULE}`] : [])', ""],
  // after a move
  ["take the old address for the new one", 'at === now ? "seen" : at === old ? "old"', 'at === now || at === old ? "seen" : at === "" ? "old"'],
  ["take a third address for the new one", ': at === old ? "old" : "neither"', ': at === old ? "old" : "seen"'],
  ["take two answers for one", 'if (named.length > 1) return { state: "several", ...more };', ""],
  ["call any lone answer a move", "if (named.length === 1 && named[0] === now) return", "if (named.length === 1) return"],
  ["offer the note while the old address is still listed", "const ready = d.onFile && !d.listed;", "const ready = d.onFile;"],
  ["miss the old address on the list when it is spelled another way", "nodes.map((n) => address(n.ip))", "nodes.map((n) => n.ip)"],
  ["give exit code 0 while the old address is the one seen", 'said.state === "seen" ? 0 : 1', '["seen", "old"].includes(said.state) ? 0 : 1'],
  ["offer the note for an old address the scoring did not ask", "const ready = d.onFile && !d.listed;", "const ready = !d.listed;"],
  ["say the new address was asked when it was not", "asked: asked.has(now)", "asked: true"],
  ["say seen without asking about a swap", "`That is the address you typed as the new one. ${SWAPPED}`, ", ""],
  ["say not yet without asking about a swap", "`That is the address you typed as the old one. ${SWAPPED}`, ", ""],
  ["offer the note without saying where it can go", 'ready && "I found no place', 'false && "I found no place'],
  ["answer from a saved round", "if (!round.checks) return", "round = { ...round, checks: round.checks || { asked: new Map(), seen: new Map(round.validators.map((v) => [v.key, null])), listed: new Set(), at: `${round.finished}T00:00` } }; if (false) return"],
  ["answer from a round loaded by hand", "async function bundle(cid, all = FILES)", "async function bundle(cid, all = { ...FILES, ...CHECKS })"],
  ["hide that a newer round may exist", "...(failed ? [`${failed} So I could not", "...(false ? [`${failed} So I could not"],
  ["put the new address in the note", "I can send both addresses privately. Thank you.`", "The new address is ${now}.`"],
  ["count an address twice", "m.set(p.ip, m.get(p.ip) || p.pubkey_validator || null)", "m.set(p.ip, p.pubkey_validator || null)"],
  ["take an empty check file for silence", "if (!nodes.length || ![...seen.values()].some(Boolean) || [...seen].some(([key, ip]) => ip && asked.get(ip) !== key)) throw", "if (false) throw"],
  ["take a damaged check file for silence", "if (!Array.isArray(raw.probes) || !Array.isArray(nodes)) throw new Error(\"The round's address checks are not complete. Try again in a minute.\");", ""],
  ["believe a round that found hardly any address", "if (2 * found < seen.size) throw", "if (false) throw"],
  ["take a private address", "return CLOSED.some(inside) ? null : dots;", "return dots;"],
  ["take an address in another spelling", "(0|[1-9]\\d{0,2})(\\.(0|[1-9]\\d{0,2})){3}$/", "\\d{1,3}(\\.\\d{1,3}){3}$/"],
  // the newest round
  ["believe a message someone else sent", "tx?.Account === SCORER && ", "tx && "],
  ["believe a message that is not settled", "validated === true && ", ""],
  ["believe a payment that failed", ' && meta?.TransactionResult === "tesSUCCESS"', ""],
  ["read another kind of message", 'text(Memo.MemoType) === "pf_dynamic_unl")', 'text(Memo.MemoType).startsWith("pf_dynamic_unl"))'],
  ["take the oldest round", "b.round_number - a.round_number", "a.round_number - b.round_number"],
  ["stop at the first page", "(pages += 1) === 5", "(pages += 1) === 1"],
  ["wait for the ledger for ever", 'const late = setTimeout(() => end(fail, new Error("The ledger did not answer.")), wait);', "const late = 0;"],
  ["ask the ledger only once", "await ledger().catch(() => ledger())", "await ledger()"],
  ["take a round older than the saved one", "if (!(found.round_number >= least)) throw", "if (false) throw"],
  ["take another round than the ledger names", "if (round.round !== found.round_number) throw", "if (false) throw"],
  ["take a round loaded by hand for the ledger's", "if (have?.checks && have.bundle", "if (have && have.bundle"],
  ["take another file of the same round number", "have.bundle === found.final_bundle_cid", "have.round === found.round_number"],
  ["take a refused answer for a file", "if (!answer.ok) throw", "if (false) throw"],
  ["hide why a cut file can't be read", "sent a file that is cut short or damaged", "answered"],
  ["give exit code 0 when the newest round can't be read", "failed = e.message; process.exitCode = 3;", "failed = e.message;"],
  // when to be up
  ["give the start of the round as the end", "ms(t.frozen) % DAY)) / MINUTE) * MINUTE;", "ms(t.started) % DAY)) / MINUTE) * MINUTE;"],
  ["send people to a time that is over", "|| next + to <= now) next += DAY", ") next += DAY"],
  ["say nothing about waiting when the round is near", " If that is less than 24 hours away, wait with a move or a planned stop until the round is over.", ""],
  ["call 24 of 25 all of them", "fit === times.length ?", "true ?"],
  // the team's rules and the saved rounds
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
  ["say five seats where there are two", "seats.add(unseen.list.filter((k) => !after.list.includes(k)).join());", "seats.add(key);"],
  ["save a person's name", "PERSONS.has(asn) || ", ""],
  ["save an address", "return { key: v.master_key, provider,", "return { key: v.master_key, ip: v.ip, provider,"],
  ["allow three of twelve on one provider", "provider: n - Math.ceil((4 * n) / 5)", "provider: n - Math.floor((4 * n) / 5)"],
  ["allow half a list in one country", "country: Math.floor(n / 3)", "country: Math.floor(n / 2)"],
  ["use a round that does not come out as published", "if (!verify(round).ok) throw", "if (false) throw"],
  ["take an unlisted provider for an unused one", "return usage(hits.length ?", "if (!hits.length) return HostCheck.NEW; return usage(hits.length ?"],
];

const NOTHING = "", WHOLE = ["nothing", NOTHING, NOTHING];
const PAGE = [
  ["do not look for the newest round when the page opens", "use(SAVED[0]);\nrefresh();", "use(SAVED[0]);"],
  ["hide that the newest round could not be read", "catch (e) { failed = e.message; }\n  using", "catch (e) { failed = \"\"; }\n  using"],
  ["ask about a move without looking for a newer round", "  await refresh();\n  const said", "  const said"],
  ["keep an answer worked out for the round before", '  if ($("out").firstChild) check();', "  //"],
  ["forget the picked host when a new round comes in", "$(field).value = had;\n  };", "$(field).value;\n  };"],
  ["send a typed address on unchecked", "if (!old || !now) return card", "if (false) return card"],
  ["leave the note out", "if (said.letter) {", "if (false) {"],
];

/** A copy of this folder with one rule broken, or with none. */
function copy(file, [, from, to]) {
  const dir = mkdtempSync(join(tmpdir(), "break-"));
  for (const name of ["check.js", "helpers.js", "page.html", "build.js", "test.js", "browser.js", "live.js", "rounds"]) cpSync(join(__dirname, name), join(dir, name), { recursive: true });
  const code = readFileSync(join(dir, file), "utf8");
  if (from !== NOTHING && code.split(from).length !== 2) throw new Error(`not found exactly once: ${from}`);
  writeFileSync(join(dir, file), from === NOTHING ? code : code.replace(from, () => to));
  execFileSync(process.execPath, [join(dir, "build.js")]); // so the test that compares the two files still passes
  return dir;
}

/** Runs the tests on a broken copy. Resolves to the names of the tests that failed. */
const broken = (rule) => new Promise((done) => {
  const dir = copy("check.js", rule);
  execFile(process.execPath, ["--test", "--test-reporter=tap", join(dir, "test.js")], { maxBuffer: 1 << 26 }, (_, out) => {
    rmSync(dir, { recursive: true });
    done([...out.matchAll(/^\s*not ok \d+ - (.*)$/gm)].map((m) => m[1]).filter((name) => !name.endsWith("test.js")));
  });
});

/** Runs the browser check on a page with a broken rule. Resolves to what it noticed: a failed check, or other text than browser-test/result.txt. */
const brokenPage = (channel, files) => (rule) => new Promise((done) => {
  const dir = copy("page.html", rule), want = readFileSync(join(__dirname, "browser-test", "result.txt"), "utf8").trimEnd();
  execFile(process.execPath, [join(dir, "browser.js"), channel, files], { maxBuffer: 1 << 26, timeout: 120000 }, (error, out, trouble) => {
    rmSync(dir, { recursive: true });
    if (error) return done([trouble.split("\n").find((l) => /Error/.test(l)) || "the browser check stopped"]);
    const got = out.trimEnd().split("\n"), at = got.findIndex((l, i) => l !== want.split("\n")[i]);
    done(at < 0 ? [] : [`the page says: ${got[at].trim()}`]);
  });
});

/** Runs the rules side by side, a few at a time, and keeps their order. */
async function all(rules, run, wide) {
  const found = [];
  let next = 0;
  await Promise.all(Array.from({ length: wide }, async () => { while (next < rules.length) { const i = next; next += 1; found[i] = await run(rules[i]); } }));
  return found;
}

module.exports = { BREAKS, broken };
if (require.main === module) (async () => {
  const [, , page, channel, files] = process.argv, rules = page ? PAGE : BREAKS, run = page ? brokenPage(channel, files) : broken;
  const already = await run(WHOLE); // a check that fails on the whole copy would notice anything
  if (already.length) throw new Error(`nothing is broken yet, and it fails: ${already[0]}`);
  console.log(page ? "page.html as shipped: the browser check passes. Now one page rule at a time is broken in a copy, and this is what the browser check notices:"
    : "check.js as shipped: every test passes. Now one rule at a time is broken in a copy, and this is the first test that fails there:");
  const found = await all(rules, run, page ? 3 : availableParallelism());
  found.forEach((failed, i) => console.log(`${failed.length ? "noticed" : "MISSED "} ${rules[i][0]}${failed.length ? `: "${failed[0].slice(0, 160)}"` : ""}`));
  const noticed = found.filter((f) => f.length).length;
  console.log(`${noticed} of ${rules.length} broken ${page ? "page " : ""}rules noticed`);
  process.exitCode = noticed === rules.length ? 0 : 1;
})();
