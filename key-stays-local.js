"use strict";
// Opens the live page, types keys and addresses into it, and prints every request the browser makes, with what was sent.
// node key-stays-local.js chrome ROUND38.json     needs playwright-core. ROUND38.json is rounds/38.json of this repository.
// The ledger and the file gateway are the real ones. When one of them is slow or refuses, the page asks again or says so, and the record would be another one.
// Then the whole visit is made again, up to five times. The reason is printed, and a typed text in a request stops everything in every visit, kept or not.
const { chromium } = require("playwright-core");
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const LIVE = "https://kwandoletcher.github.io/crypto-rates-notes/validators/", VISITS = 5, PAUSE = 65000;

const round = JSON.parse(readFileSync(process.argv[3], "utf8")), keys = round.validators.map((v) => v.key);
const made = "nHTestKeyOnlyForThisCheckNotARealValidator123456789", real = round.list[7]; // the eighth seat of round 38, v_82e2a5e8a1
const typed = { "the made-up key": made, "the published key": real, "the old address": "8.8.8.8", "the new address": "1.1.1.1" };
const forms = (text) => [text, encodeURIComponent(text), Buffer.from(text).toString("base64").replace(/=+$/, ""), Buffer.from(text).toString("hex"), createHash("sha256").update(text).digest("hex")].map((f) => f.toLowerCase());

/** One visit to the live page, in a browser of its own. `sent` and `headers` fill up while it runs. */
async function visit(sent, headers) {
  const browser = await chromium.launch({ channel: process.argv[2] });
  try {
    const page = await browser.newPage(), wire = await page.context().newCDPSession(page), results = [];
    // The same events that fill the Network panel: requests with their bodies, and the sockets with each message sent. The last two add the headers the browser writes itself.
    await wire.send("Network.enable", { maxPostDataSize: 1 << 20 });
    let step = "the page opens";
    wire.on("Network.requestWillBeSent", ({ requestId: id, request: r }) => sent.push({ id, step, line: `${r.method} ${r.url}`, all: JSON.stringify([r.url, r.headers, r.postData || "", r.hasPostData || false]), body: r.hasPostData ? r.postData || "(not readable)" : "none" }));
    wire.on("Network.webSocketCreated", ({ requestId: id, url }) => sent.push({ id, step, line: `SOCKET ${url}`, all: url, body: "none" }));
    wire.on("Network.webSocketFrameSent", ({ response: { payloadData: text } }) => sent.push({ step, line: "SOCKET MESSAGE", all: text, body: text }));
    const add = (id, more) => headers.set(id, (headers.get(id) || "") + JSON.stringify(more));
    wire.on("Network.requestWillBeSentExtraInfo", ({ requestId, headers: more }) => add(requestId, more));
    wire.on("Network.webSocketWillSendHandshakeRequest", ({ requestId, request }) => add(requestId, request.headers));

    const html = await (await page.goto(LIVE)).body();
    await page.waitForFunction(() => /^Uses round|^I could not read/.test(document.getElementById("using").textContent), null, { timeout: 120000 });
    await page.waitForTimeout(1500);
    const opened = await page.textContent("#using");
    const ask = async (name, key, form, more = {}) => {
      step = name;
      await page.fill("#key", key);
      for (const [id, text] of Object.entries(more)) await page.fill(`#${id}`, text);
      await page.click(`#${form}`);
      const out = form === "go" ? "#out" : "#answer";
      await page.waitForSelector(`${out} .headline`);
      await page.waitForFunction(() => !document.getElementById("ask").disabled, null, { timeout: 120000 });
      await page.waitForTimeout(1500);
      // All the text of the page, also what is folded away, and the texts of boxes and links. The fields somebody types into are left out.
      const shown = await page.evaluate(() => { const main = document.querySelector("main"); return [document.title, main.innerText, main.textContent, ...[...document.querySelectorAll("textarea, a")].map((e) => e.value || e.href)].join("\n"); });
      results.push({ name, headline: await page.textContent(`${out} .headline`), typed: Object.keys(typed).filter((what) => shown.includes(typed[what])), keys: keys.filter((k) => shown.includes(k)).length });
    };
    await ask("preview, a made-up key", made, "go");
    await ask("preview, a published key of round 38", real, "go");
    await ask("after a move, the same key and two typed addresses", real, "ask", { old: typed["the old address"], new: typed["the new address"] });
    const kept = await page.evaluate(() => ({ address: location.href, local: localStorage.length, session: sessionStorage.length, cookie: document.cookie }));
    return { html, opened, using: await page.textContent("#using"), results, kept };
  } finally { await browser.close(); }
}

/** Why a visit is made again: only for what the two servers did, never for what the page sent. */
function trouble({ opened, using }, sent) {
  for (const line of [opened, using]) if (!/, the newest one on the ledger: /.test(line)) return line;
  const sockets = sent.filter((s) => s.line.startsWith("SOCKET wss:")).map((s) => s.step);
  return new Set(sockets).size < sockets.length ? "the ledger was slow, so the page asked it a second time" : "";
}

(async () => {
  let seen, sent, holding;
  for (let n = 1; ; n += 1) {
    const headers = new Map();
    let why;
    sent = [];
    try { seen = await visit(sent, headers); why = trouble(seen, sent); } catch (e) { why = e.message.split("\n")[0]; }
    holding = (texts) => { const all = texts.flatMap(forms); return sent.filter((s) => { const text = (s.all + (headers.get(s.id) || "")).toLowerCase(); return all.some((f) => text.includes(f)); }).length; };
    if (holding([...Object.values(typed), ...keys])) throw new Error(`Visit ${n}: a request holds a typed text or a validator's key.`);
    if (!why) break;
    console.error(`Visit ${n} of ${VISITS} is not the one recorded: ${why}`);
    if (n === VISITS) throw new Error("The ledger or the file gateway did not answer in time.");
    await new Promise((done) => setTimeout(done, PAUSE));
  }

  const say = console.log, { html, using, results, kept } = seen;
  say(`Live page ${LIVE}\n  SHA-256 ${createHash("sha256").update(html).digest("hex")}\n  ${using}\n`);
  for (const name of ["the page opens", ...results.map((r) => r.name)]) {
    const mine = sent.filter((s) => s.step === name), answer = results.find((r) => r.name === name);
    say(`While ${name}: ${mine.length} request${mine.length === 1 ? "" : "s"} or messages`);
    for (const line of mine.map((s) => `  ${s.line} | body: ${s.body}`).sort()) say(line);
    if (answer) say(`  The page says: ${answer.headline}\n  Found in the page's text: ${answer.typed.join(", ") || "no typed text"}, ${answer.keys} of the ${keys.length} keys of round 38`);
  }
  say("\nRequests and messages that hold it, in the address, headers, body or message");
  for (const [what, text] of Object.entries(typed)) say(`  ${what}: ${holding([text])} of ${sent.length}`);
  say(`  the ${keys.length} keys of round 38: ${holding(keys)} of ${sent.length}`);
  say(`\nAfter it: the page's address is ${kept.address}, ${kept.local} entries in local storage, ${kept.session} in session storage, cookies: ${kept.cookie || "none"}`);
})().catch((e) => { console.error(e.message); process.exit(1); });
