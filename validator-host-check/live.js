"use strict";
// node live.js [CHANNEL] [ADDRESS]     The real ledger and the real file gateway, read by the page in a real browser. Nothing is played back here.
// The result changes every week, so it is checked for its shape only and compared with no file. The last line is for the step name in the public run.
// A server that does not answer is said in words and is no failure. A wrong account or an older round is one.
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const H = require("./check.js");
const { ROUNDS: [saved] } = require("./helpers.js");

async function main(channel = "chrome", address = "") {
  const config = await fetch("https://scoring-testnet.postfiat.org/api/scoring/config", { signal: AbortSignal.timeout(20000) }).then((r) => (r.ok ? r.json() : null), () => null);
  if (config) assert.equal(config.foundation_publisher_address, H.SCORER, "the scoring's account is another one now");
  console.log(config ? `The scoring's own settings name ${H.SCORER} as its account, the one in check.js.` : "The scoring's settings could not be read.");
  const chrome = await require("playwright-core").chromium.launch({ channel, headless: true }), page = await chrome.newPage(), trouble = [], hosts = new Set();
  page.on("pageerror", (e) => trouble.push(String(e)));
  page.on("console", (m) => { if (/Content Security Policy/i.test(m.text())) trouble.push(m.text()); });
  page.on("websocket", (w) => hosts.add(new URL(w.url()).host));
  page.on("request", (r) => { if (r.url().startsWith("http")) hosts.add(new URL(r.url()).host); });
  const start = Date.now();
  await page.goto(address || pathToFileURL(join(__dirname, "index.html")).href);
  await page.waitForFunction(() => !document.getElementById("ask").disabled, null, { timeout: 150000 });
  const line = await page.textContent("#using");
  await chrome.close();
  assert.deepEqual(trouble, []);
  console.log(`The page after ${((Date.now() - start) / 1000).toFixed(1)} seconds: ${line}`);
  console.log(`It spoke to: ${[...hosts].sort().join(", ")}`);
  return verdict(line);
}

/** What the page's line about its round proves, for the step name. The line itself is in the log and says why a round could not be read. */
function verdict(line) {
  const found = line.match(/^Uses round (\d+) of \S+, the newest one on the ledger: \d+ validators, \d+ seats\.$/);
  if (!found) return "not reachable, so not proven in this run";
  assert.ok(Number(found[1]) >= saved.round, "an older round than the saved one");
  return `found round ${found[1]} by itself, scores and seats as published`;
}

module.exports = { verdict };
if (require.main === module) main(process.argv[2], process.argv[3]).then((said) => console.log(said), (e) => { console.error(e); process.exit(1); });
