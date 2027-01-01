"use strict";
// node browser.js CHANNEL FILES [ADDRESS]     CHANNEL: chrome or msedge. FILES: the folder `node cut.js --check FILES` fills. Needs playwright-core.
// Opens index.html from disk, or the page at ADDRESS, in a real browser, and prints what it shows. The ledger and the file gateway are played back,
// so a new round changes nothing here. live.js uses the real ones. Validators are printed as labels. The result is browser-test/result.txt.
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const H = require("./check.js");
const { ROUNDS: [r38, r37, r36], TIMES, CROWD, label, cases, raw, OLD, NEW, THIRD, AFTER, scene, adrift, message, play, stored, published, masked } = require("./helpers.js");

const SOMEONE = "rMadeUpAccountOfSomeoneElse", NOON = "2026-12-31T12:00:00Z";
const FAILURES = {
  "The ledger does not answer": { ledger: "silent" },
  "The ledger can't be reached": { ledger: "refused" },
  "The ledger only shows a message someone else sent": { ledger: [[message(99, r38.bundle, { by: SOMEONE })]] },
  "The file gateway answers 429": { gateway: "429" },
  "A file is cut short": { gateway: "cut" },
  "The round found hardly any address (made up, like round 35)": { broken: true },
};

async function browser(channel, dir, address = "") {
  const { chromium } = require("playwright-core");
  const chrome = await chromium.launch({ channel, headless: true }), home = address || pathToFileURL(join(__dirname, "index.html")).href, everything = [];

  /** The page in a window of its own, with one ledger and one gateway played back. `hold` keeps the ledger's answer back until release(). */
  async function open(played, { silent = false, hold = false } = {}) {
    const context = await chrome.newContext({ viewport: { width: 900, height: 1000 }, timezoneId: "Asia/Tokyo", permissions: ["clipboard-read", "clipboard-write"] });
    const page = await context.newPage(), asked = [], trouble = [];
    let release;
    const held = hold ? new Promise((go) => { release = go; }) : null;
    page.on("pageerror", (e) => trouble.push(String(e)));
    page.on("console", (m) => { if (m.type() === "error" && !/status of (429|404)|WebSocket/.test(m.text())) trouble.push(m.text()); });
    await page.clock.install({ time: NOON });
    await page.routeWebSocket(/.*/, (socket) => {
      if (socket.url().replace(/\/$/, "") !== H.LEDGER) trouble.push(`another socket: ${socket.url()}`);
      if (played.refused) return socket.close();
      socket.onMessage(async (question) => { asked.push(question); await held; const answer = played.ledger(question); if (answer) socket.send(answer); });
    });
    await page.route(/^https?:/, (route) => {
      const url = route.request().url();
      if (address && url === address) return route.continue();
      if (url.endsWith("/favicon.ico")) return route.fulfill({ status: 204 });
      asked.push(url);
      if (!url.startsWith("https://gateway.pinata.cloud/ipfs/")) { trouble.push(`another server: ${url}`); return route.abort(); }
      return route.fulfill({ ...played.file(url), contentType: "application/json", headers: { "access-control-allow-origin": "*" } });
    });
    const ready = async () => {
      if (silent) for (let i = 0; i < 2; i += 1) { await page.waitForTimeout(150); await page.clock.fastForward(12500); } // two tries of 12 seconds
      await page.waitForFunction(() => !document.getElementById("ask").disabled);
    };
    await page.goto(home);
    if (!hold) await ready();
    everything.push(asked, trouble);
    const using = () => page.textContent("#using");
    return { page, asked, ready, using, release: () => release(), close: () => context.close() };
  }

  const card = (page, id) => page.evaluate((where) => { const box = document.getElementById(where); return {
    headline: box.querySelector(".headline").textContent, head: [...box.querySelectorAll("th")].map((c) => c.textContent), table: [...box.querySelectorAll("tr")].slice(1).map((r) => [...r.children].map((c) => c.textContent)),
    notes: [...box.querySelectorAll("li")].map((l) => l.textContent), links: [...box.querySelectorAll("a")].map((a) => a.href), letter: document.getElementById("letter")?.value }; }, id);
  const before = async (page, key, provider, country) => {
    await page.fill("#key", key);
    await page.selectOption("#provider", provider);
    await page.selectOption("#country", country);
    await page.click("#go");
    return card(page, "out");
  };
  /** Types the key and the two addresses and asks. The answer never holds an address. */
  const after = async ({ page, ready }, key, old, now) => {
    for (const [id, value] of [["#key", key], ["#old", old], ["#new", now]]) await page.fill(id, value);
    await page.click("#ask");
    await ready();
    const said = await card(page, "answer");
    assert.doesNotMatch(await page.evaluate(() => document.body.innerText + [...document.querySelectorAll("textarea")].map((t) => t.value).join()), /\d{1,3}(\.\d{1,3}){3}/, "no address on the page");
    return said;
  };
  const rows = ({ head, table }) => (table.length ? [head, ...table].map((r) => `  ${r[0].padEnd(29)}${r.slice(1, -1).map((c) => c.padEnd(15)).join("")}${r.at(-1)}`.trimEnd()) : []);
  const c = cases(r38), out = [];

  // The page opens, finds the newest round and asks nobody else.
  const main = await open(play(r38)), { page } = main;
  out.push("Opened", `  ${await main.using()}`, "");
  assert.equal(main.asked.length, 10, "one question to the ledger, nine files from the gateway");
  for (const [typed, answer] of [["", "Paste a validator key first."], ["nHnobody", "No validator with that key was scored in round 38."]]) assert.equal((await before(page, typed, "new", "stay")).headline, answer);

  out.push("BEFORE A MOVE", "");
  for (const [what, key, provider, country] of [["Has a seat, a provider nobody else uses", c.back, "new", "stay"], ["Has a seat, Hetzner in Germany", c.back, `=${CROWD.provider}`, `=${CROWD.country}`],
    ["Has a seat, a new server at the same place", c.back, "stay", "stay"], ["No seat, wins one", c.wins, "new", "stay"], ["No seat, does not win one", c.stays, "new", "stay"], ["No visible host", c.hidden, "new", "new"], ["No visible host in round 38, but one in an earlier round", c.gone, "new", "stay"]]) {
    const shown = await before(page, key, provider, country), said = H.explain(r38, key, { provider: provider.replace("=", ""), country: country.replace("=", "") }, [r37, r36]);
    assert.deepEqual([shown.headline, shown.table], [said.headline, said.table], "the page shows what the code says");
    out.push(`${what}${key === c.gone ? "" : `: ${label(key)}`}`, shown.headline, ...rows(shown), ...shown.notes.map((n) => `  - ${n}`), "");
    if (key === c.hidden) assert.deepEqual([shown.table, shown.links], [[], [H.GUIDE]]);
    if (key === c.gone) assert.match(shown.headline, /but an earlier round did/);
  }
  out.push("When to be up, as shown on 31 December 2026 to someone in Tokyo", ...(await page.locator("#when p").allTextContents()).map((t) => `  ${t}`), "", "Caps", ...(await page.locator("#caps p").allTextContents()).map((t) => `  ${t}`), "");
  await page.setViewportSize({ width: 375, height: 800 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth), false, "no sideways scrolling on a phone");
  for (const [old, now, answer] of [["10.0.0.4", NEW, /^The old address must be a public IPv4 address/], [OLD, "example.com", /^The new address must be a public/], [OLD, OLD, /are the same/]]) {
    for (const [id, value] of [["#old", old], ["#new", now]]) await page.fill(id, value);
    await page.click("#ask");
    assert.match((await card(page, "answer")).headline, answer);
  }
  await main.close();

  // After a move: every case, each in a page of its own.
  out.push("AFTER A MOVE", "");
  out.push(...(await Promise.all(Object.entries(AFTER).map(async ([what, how]) => {
    const key = how.at ? c.wins : c.hidden, window = await open(play(r38, scene(r38, key, how))), shown = await after(window, key, ` ${OLD} `, NEW);
    assert.equal(window.asked.length, 11, "the ledger is asked again, and no file is read twice");
    const said = H.tell({ ...r38, checks: H.checks({ evidence: scene(r38, key, how)[H.FILES.evidence], probes: scene(r38, key, how)[H.CHECKS.probes], nodes: scene(r38, key, how)[H.CHECKS.nodes], frozen: "2026-12-29T16:03:53Z" }) }, key, OLD, NEW);
    assert.deepEqual([shown.headline, shown.letter], [said.headline, said.letter]);
    if (shown.letter) { await window.page.click("#copy"); assert.equal(await window.page.evaluate(() => navigator.clipboard.readText()), shown.letter); assert.equal(await window.page.textContent("#copy"), "Copied"); }
    await window.close();
    return [`${what}`, `  ${shown.headline}`, ...shown.notes.slice(0, -2).map((n) => `  - ${n}`), ...(shown.letter ? [`  Note: ${shown.letter.replace(key, "(the key)")}`] : []), ""];
  }))).flat());

  // The one real move, on the files round 38 really published. Its key and addresses are looked up, never printed.
  const files = published(dir, r38), people = files[H.FILES.evidence].validators, probes = files[H.CHECKS.probes];
  const mover = people.find((v) => v.ip === null && probes.filter((p) => p.pubkey_validator === v.master_key).length === 1).master_key;
  const real = await open(play(r38, files)), left = stored(dir, 37, H.FILES.evidence).validators.find((v) => v.master_key === mover).ip;
  const truth = await after(real, mover, left, probes.find((p) => p.pubkey_validator === mover).ip);
  out.push("Validator M, on the files round 38 published, with the address it had in round 37 and the one that answered", `  ${truth.headline}`, ...truth.notes.map((n) => `  - ${n}`), `  Note: ${truth.letter.replace(mover, "(key of M)")}`, "");
  await real.close();

  // The network fails: the page says so, keeps the saved round for the preview, and gives no answer about a move.
  out.push("WHEN THE NEWEST ROUND CAN'T BE READ", "");
  out.push(...(await Promise.all(Object.entries(FAILURES).map(async ([what, how]) => {
    const window = await open(play(r38, how.broken ? adrift(r38) : raw(r38), how), { silent: how.ledger === "silent" }), line = await window.using();
    assert.equal((await before(window.page, c.back, "new", "stay")).headline, H.explain(r38, c.back).headline);
    const shown = await after(window, c.hidden, OLD, NEW);
    assert.equal(shown.headline, "I could not read the newest round, so I can't say whether the scoring sees you.");
    await window.close();
    return [what, `  ${line}`, `  Asked about a move: ${shown.headline}`, ...shown.notes.map((n) => `  - ${n}`), ""];
  }))).flat());

  // A newer round than the saved ones. Its files are round 37's under the number 39.
  const next = { ...r37, round: 39, finished: "2027-01-05" }, later = await open(play(next), { hold: true });
  assert.match(await later.using(), /^Reading the newest round\./);
  assert.equal((await before(later.page, c.back, "stay", "new")).head[1], "Round 38");
  later.release();
  await later.ready();
  const now = await card(later.page, "out");
  assert.deepEqual([now.head[1], await later.page.inputValue("#provider"), await later.page.inputValue("#country")], ["Round 39", "stay", "new"], "the answer is worked out again, for the same move");
  out.push("A newer round appears on the ledger (made up: round 37's files as round 39)", `  ${await later.using()}`, "");
  await later.close();

  // A round loaded by hand serves the preview. It never answers about a move, also not the newest one.
  for (const r of [r36, r38]) {
    const hand = await open({ ...play(r), refused: true });
    await hand.page.click("summary");
    await hand.page.fill("#cid", r.bundle);
    await hand.page.click("#load");
    await hand.ready();
    out.push(`Round ${r.round} loaded by hand, no ledger`, `  ${await hand.using()}`, `  Asked about a move: ${(await after(hand, c.hidden, OLD, NEW)).headline}`, "");
    await hand.close();
  }

  const keys = r38.validators.map((v) => v.key), [asked, trouble] = [0, 1].map((n) => everything.filter((_, i) => i % 2 === n).flat());
  assert.ok(asked.every((what) => ![...keys, OLD, NEW, THIRD, left].some((secret) => what.includes(secret))), "no key and no address leaves the page");
  assert.deepEqual(trouble, []);
  await chrome.close();
  assert.equal(await H.when(TIMES, Date.parse(NOON), "Asia/Tokyo").every((t) => out.some((line) => line.trim() === t)), true);
  const text = `${out.join("\n").trimEnd()}\n\nNo question to the ledger or the gateway held a key or an address, in any of these windows, and nothing else was asked.`;
  assert.doesNotMatch(text, /\d{1,3}(\.\d{1,3}){3}|nH\w{20,}/);
  return text;
}

module.exports = { browser };
if (require.main === module) browser(process.argv[2], process.argv[3], process.argv[4]).then((t) => console.log(t), (e) => { console.error(masked(e.stack)); process.exit(1); });
