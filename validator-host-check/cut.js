"use strict";
// node cut.js                   downloads the published files and writes rounds/N.json, rounds/TIMES.json and rounds/SOURCES.json
// node cut.js --check [DIR]     downloads them again and compares: same bytes, same saved copies, same times. Keeps the files in DIR for history.py, addresses.py, browser.js and proof.js.
const { createHash } = require("node:crypto");
const { mkdirSync, readFileSync, writeFileSync } = require("node:fs");
const { join } = require("node:path");
const { cut, verify, FILES, CHECKS } = require("./check.js");

const SERVICE = "https://scoring-testnet.postfiat.org/api/scoring/rounds";
const SAVED = [34, 36, 37, 38], ROUNDS = [29, 30, 31, 32, 33, 35, ...SAVED]; // the rounds inside the page, and those history.py reads. addresses.py also needs the network's list, from 36 on.
const FROM = 15, TO = 38; // the first round on the weekly schedule, and the last one here. Later rounds change nothing.
const at = (name) => join(__dirname, "rounds", name);
const print = (round) => `${JSON.stringify(round, null, 1).replace(/\{\n\s+"key"[^}]*\}/g, (v) => JSON.stringify(JSON.parse(v)))}\n`;

async function get(url) {
  for (let tries = 1; ; tries += 1) {
    try { const r = await fetch(url, { signal: AbortSignal.timeout(30000) }); if (r.ok) return Buffer.from(await r.arrayBuffer()); if (tries === 4) throw new Error(`${url}: ${r.status}`); } catch (e) { if (tries === 4) throw e; }
    await new Promise((done) => setTimeout(done, 2000 * tries));
  }
}

async function main(check, dir) {
  const before = check ? JSON.parse(readFileSync(at("SOURCES.json"), "utf8")) : null, sources = {}, counts = { files: [0, 0], copies: [0, 0] };
  const same = (kind, ok) => { counts[kind][0] += ok ? 1 : 0; counts[kind][1] += 1; };
  const { rounds } = JSON.parse(await get(`${SERVICE}?limit=100`));
  await Promise.all(ROUNDS.map(async (n) => {
    const files = { ...FILES, probes: CHECKS.probes, ...(n >= 36 && { nodes: CHECKS.nodes }) }, names = Object.keys(files), base = `${SERVICE}/${n}`;
    const bytes = await Promise.all(names.map((k) => get(`${base}/${files[k]}`))), about = rounds.find((r) => r.round_number === n);
    const sha256 = Object.fromEntries(names.map((k, i) => [files[k], createHash("sha256").update(bytes[i]).digest("hex")]));
    if (dir) { mkdirSync(join(dir, String(n)), { recursive: true }); names.forEach((k, i) => writeFileSync(join(dir, String(n), files[k].replace("/", "_")), bytes[i])); }
    const raw = Object.fromEntries(names.map((k, i) => [k, JSON.parse(bytes[i])])), round = cut({ round: n, finished: about.completed_at.slice(0, 10), bundle: about.final_bundle_cid, ...raw });
    if (!verify(round).ok) throw new Error(`round ${n} does not come out as published`);
    const code = Object.fromEntries(["selector", "score_formula", "diversity_formula"].map((k) => [raw.manifest.code[k].module, raw.manifest.code[k].content_sha256]));
    sources[n] = { from: `${base}/`, bundle: round.bundle, downloaded: check ? before[n].downloaded : new Date().toISOString().slice(0, 16) + "Z", sha256, code };
    if (check) names.forEach((k) => same("files", sha256[files[k]] === before[n].sha256[files[k]]));
    if (!SAVED.includes(n)) return;
    if (check) same("copies", print(round) === readFileSync(at(`${n}.json`), "utf8")); else writeFileSync(at(`${n}.json`), print(round));
  }));
  const second = (iso) => `${iso.slice(0, 19)}Z`, weekly = rounds.filter((r) => r.round_number >= FROM && r.round_number <= TO).sort((a, b) => a.round_number - b.round_number);
  const times = `[\n${weekly.map((r) => ` ${JSON.stringify({ round: r.round_number, started: second(r.started_at), frozen: second(r.input_frozen_at) })}`).join(",\n")}\n]\n`;
  if (!check) { writeFileSync(at("TIMES.json"), times); return writeFileSync(at("SOURCES.json"), `${JSON.stringify(sources, null, 1)}\n`); }
  same("copies", times === readFileSync(at("TIMES.json"), "utf8"));
  const clock = (field) => weekly.map((r) => r[field].slice(11, 19)).sort(), tuesdays = weekly.filter((r) => new Date(r.started_at).getUTCDay() === 2).length;
  console.log(`Published files with the saved hash: ${counts.files.join(" of ")}. Saved rounds and times the same: ${counts.copies.join(" of ")}.`);
  console.log(`Rounds ${FROM} to ${TO}: ${weekly.length} rounds, ${tuesdays} on a Tuesday, first start ${clock("started_at")[0]}, last freeze ${clock("input_frozen_at").at(-1)} UTC.`);
  if (Object.values(counts).some(([a, b]) => a !== b)) process.exitCode = 1;
}
main(process.argv[2] === "--check", process.argv[3]).catch((e) => { console.error(require("./helpers.js").masked(e.stack)); process.exit(1); }); // an error can quote a file
