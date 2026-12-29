"use strict";
// node browser.js [CHANNEL] [ADDRESS]     CHANNEL: chrome (default) or msedge. Needs playwright-core.
// Opens index.html from disk, or the page at ADDRESS, in a real browser, and prints what it shows for one validator of each kind in round 37.
// Validators are printed as labels. The result is browser-test/result.txt.
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const H = require("./check.js");
const { ROUNDS: [r37, r36], label, cases, raw } = require("./helpers.js");

async function browser(channel = "chrome", address = "") {
  const { chromium } = require("playwright-core");
  const chrome = await chromium.launch({ channel, headless: true });
  const page = await chrome.newPage({ viewport: { width: 900, height: 1000 } });
  const home = address || pathToFileURL(join(__dirname, "index.html")).href, asked = [], trouble = [];
  page.on("pageerror", (e) => trouble.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") trouble.push(m.text()); });
  page.on("request", (r) => { if (r.url() !== home && !r.url().endsWith("/favicon.ico")) asked.push(r.url()); });
  await page.goto(home);

  const out = [], show = async (what, key, provider, country) => {
    await page.fill("#key", key);
    await page.selectOption("#provider", provider);
    await page.selectOption("#country", country);
    await page.click("#go");
    const shown = await page.evaluate(() => ({
      headline: document.getElementById("headline").textContent,
      move: ["provider", "country"].map((id) => document.getElementById(id).selectedOptions[0].textContent).join(", "),
      table: [...document.querySelectorAll("#out tr")].slice(1).map((r) => [...r.children].map((c) => c.textContent)),
      notes: [...document.querySelectorAll("#out li")].map((l) => l.textContent),
      links: [...document.querySelectorAll("#out a")].map((a) => a.href),
    }));
    out.push(`${what}: ${label(key)}`, `Move: ${shown.move}`, shown.headline, ...shown.table.map(([w, a, b]) => `  ${w}: ${a} -> ${b}`), ...shown.notes.map((n) => `  - ${n}`), "");
    return shown;
  };

  for (const [typed, answer] of [["", "Paste a validator key first."], ["nHnobody", "No validator with that key was scored in round 37."]]) {
    await page.fill("#key", typed);
    await page.click("#go");
    assert.equal(await page.textContent("#headline"), answer);
  }
  const c = cases(r37);
  out.push("Round 37", "");
  const win = await show("No seat, wins one", c.wins, "new", "stay");
  assert.deepEqual(win.table, H.explain(r37, c.wins).table, "the page shows what the code says");
  await show("No seat, does not win one", c.stays, "new", "stay");
  await show("Has a seat, loses it", c.loses, `=${c.crowd.provider}`, `=${c.crowd.country}`);
  const hidden = await show("No visible host", c.hidden, "new", "new");
  assert.deepEqual([hidden.table, hidden.links], [[], [H.GUIDE]]);
  out.push("Caps on the page", ...(await page.locator("#caps p").allTextContents()).map((t) => `  ${t}`), "");
  assert.deepEqual(asked, [], "nothing was asked of any server");
  await page.setViewportSize({ width: 375, height: 800 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth), false, "no sideways scrolling on a phone");

  // Another round, read the way the page does it. The gateway's answers are rebuilt from the saved copy of round 36.
  const files = raw(r36);
  await page.route("https://gateway.pinata.cloud/**", (route) => {
    const file = files[route.request().url().split(`/ipfs/${r36.bundle}/`)[1]];
    return route.fulfill({ status: file ? 200 : 404, contentType: "application/json", headers: { "access-control-allow-origin": "*" }, body: JSON.stringify(file || {}) });
  });
  await page.click("summary");
  await page.fill("#cid", r36.bundle);
  await page.click("#load");
  await page.waitForFunction(() => !document.getElementById("load").disabled);
  out.push(await page.textContent("#loaded"), "");
  const c36 = cases(r36);
  await show("Round 36, no seat", c36.stays, "new", "stay");
  assert.equal(asked.length, 7, "one read for each file of the round");
  assert.ok(asked.every((url) => ![...r36.validators, ...r37.validators].some((v) => url.includes(v.key))), "no key leaves the page");
  assert.deepEqual(trouble, []);
  await chrome.close();
  return `${out.join("\n").trimEnd()}\n\nNothing was sent before a newer round was asked for. Then 7 files were read, and no address held a validator key.`;
}

module.exports = { browser };
if (require.main === module) browser(process.argv[2], process.argv[3]).then((t) => console.log(t), (e) => { console.error(e); process.exit(1); });
