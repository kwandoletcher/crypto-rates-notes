"use strict";
// node cut.js            downloads rounds 34, 36 and 37 and writes rounds/N.json and rounds/SOURCES.json
// node cut.js --check    downloads them again and compares: same bytes as before, and the same saved copy
const { createHash } = require("node:crypto");
const { readFileSync, writeFileSync } = require("node:fs");
const { join } = require("node:path");
const { cut, verify, FILES, SERVICE } = require("./check.js");

const at = (name) => join(__dirname, "rounds", name);
const print = (round) => `${JSON.stringify(round, null, 1).replace(/\{\n\s+"key"[^}]*\}/g, (v) => JSON.stringify(JSON.parse(v)))}\n`;

async function get(url) {
  for (let tries = 1; ; tries += 1) {
    try { const r = await fetch(url, { signal: AbortSignal.timeout(30000) }); if (r.ok) return Buffer.from(await r.arrayBuffer()); if (tries === 4) throw new Error(`${url}: ${r.status}`); } catch (e) { if (tries === 4) throw e; }
    await new Promise((done) => setTimeout(done, 2000 * tries));
  }
}

async function main(check) {
  const before = check ? JSON.parse(readFileSync(at("SOURCES.json"), "utf8")) : null, sources = {};
  let same = 0, all = 0;
  await Promise.all([34, 36, 37].map(async (n) => {
    const names = Object.keys(FILES), base = `${SERVICE}/${n}`;
    const [about, ...bytes] = await Promise.all([get(`${base}/bundle.json`), ...names.map((k) => get(`${base}/${FILES[k]}`))]);
    const cid = before ? before[n].bundle : JSON.parse(await get(`${SERVICE}?limit=50`)).rounds.find((r) => r.round_number === n).final_bundle_cid;
    const files = Object.fromEntries(names.map((k, i) => [FILES[k], createHash("sha256").update(bytes[i]).digest("hex")]));
    const round = cut({ round: n, finished: JSON.parse(about).published_at.slice(0, 10), bundle: cid, ...Object.fromEntries(names.map((k, i) => [k, JSON.parse(bytes[i])])) });
    const v = verify(round);
    if (!v.ok) throw new Error(`round ${n} does not come out as published`);
    const code = JSON.parse(bytes[names.indexOf("manifest")]).code, pinned = Object.fromEntries(["selector", "score_formula", "diversity_formula"].map((k) => [code[k].module, code[k].content_sha256]));
    sources[n] = { from: `${base}/`, bundle: cid, downloaded: check ? before[n].downloaded : new Date().toISOString().slice(0, 16) + "Z", sha256: files, code: pinned };
    if (!check) return writeFileSync(at(`${n}.json`), print(round));
    all += names.length + 1;
    same += names.filter((k) => files[FILES[k]] === before[n].sha256[FILES[k]]).length + (print(round) === readFileSync(at(`${n}.json`), "utf8") ? 1 : 0);
  }));
  if (!check) return writeFileSync(at("SOURCES.json"), `${JSON.stringify({ 34: sources[34], 36: sources[36], 37: sources[37] }, null, 1)}\n`);
  console.log(`${same} of ${all} the same: 18 published files and 3 saved copies`);
  if (same !== all) process.exitCode = 1;
}
main(process.argv[2] === "--check").catch((e) => { console.error(e); process.exit(1); });
