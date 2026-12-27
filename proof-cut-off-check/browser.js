"use strict";
// node browser.js [CHANNEL] [SCREENSHOT.png | live | text]     CHANNEL: chrome (default) or msedge. Needs playwright-core.
// Opens index.html from disk in a real browser, answers its reads with saved GitHub answers, and prints what the page shows.
// With "live", the page reads one pinned file from GitHub itself. With "text", prints browser-test/passport-readme.txt.
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const saved = require("./captures.js");

const FILE_PAGE = saved.LINKS.file.replace("raw.githubusercontent.com", "github.com").replace("/8a07e4", "/blob/8a07e4");
const RUN_LINES = ["Tests of the page, and of 10 copies with one check removed each", "Commit the proof to evidence/proof-pages-RUN"];
const FILE_LINES = ["Can I lend against this NAVCoin, how much, and until when?", "43 tests, no network"];
const PULL_LINES = ["Contributors find out from their score", '"changed_files": 24'];

async function browser(channel = "chrome", option = "") {
  const live = option === "live", picture = option.endsWith(".png") ? option : "";
  const { chromium } = require("playwright-core");
  const chrome = await chromium.launch({ channel, headless: true });
  const page = await chrome.newPage({ viewport: { width: 900, height: 900 } });
  const asked = [], trouble = [];
  page.on("pageerror", (e) => trouble.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") trouble.push(m.text()); });
  if (!live) await page.route(/^https?:/, async (route) => {
    const url = route.request().url();
    asked.push(url);
    const { status, type, text } = await saved.get(url);
    await route.fulfill({ status, body: text, headers: { "content-type": type, "access-control-allow-origin": "*" } });
  });
  await page.goto(pathToFileURL(join(__dirname, "index.html")).href);

  const check = async (link, lines) => {
    await page.locator(".item input").nth(1).fill(link);
    await page.fill("#need", lines.join("\n"));
    await page.evaluate(() => document.getElementById("out").replaceChildren());
    await page.click("#go");
    await page.waitForSelector("#verdict");
    await page.click("summary");
    await page.waitForSelector(".text .kept");
    const shown = await page.evaluate(() => {
      const row = (e) => [...e.children].map((c) => c.textContent).join(" ");
      const stop = document.querySelector(".stop");
      return {
        verdict: document.getElementById("verdict").textContent,
        lines: [...document.querySelectorAll("#out > .card")].map((c) => c.innerText.replace(/\s+/g, " ").trim().replace(/^(Kept|Can be cut|Cut|Not found)/, "$1: ")).filter((t) => /^(Kept|Can be cut|Cut|Not found)/.test(t)),
        stop: stop && [row(stop.previousElementSibling), stop.textContent, row(stop.nextElementSibling)],
        rows: [...document.querySelector(".text").children].map((e) => (e.className === "stop" ? { stop: e.textContent }
          : { mark: e.children[0].textContent, at: e.children[1].textContent, text: e.children[2].textContent, hit: e.classList.contains("hit") })),
        kept: document.querySelectorAll(".text .kept").length,
        maybe: document.querySelectorAll(".text .maybe").length,
        cut: document.querySelectorAll(".text .cut").length,
      };
    });
    return shown;
  };

  // The ordinary address of a file, of a test run and, when its record was fetched today, of a pull request.
  const out = { file: await check(FILE_PAGE, FILE_LINES) };
  if (picture) {
    await page.locator(".stop").evaluate((e) => { e.parentElement.scrollTop = e.offsetTop - e.parentElement.offsetTop - 150; });
    await page.screenshot({ path: picture, fullPage: true });
  }
  if (!live) {
    assert.deepEqual(asked, [saved.LINKS.file], "it reads the raw file behind the page and nothing else");
    out.run = await check("https://github.com/kwandoletcher/tasknode/actions/runs/51851649006", RUN_LINES);
    if (process.env.PULL_RECORD) out.pull = await check("https://github.com/postfiatorg/tasknode/pull/590", PULL_LINES);
  }
  assert.deepEqual(trouble, []);
  await chrome.close();
  return out;
}

/** What Chrome showed for the file, as text: the result, then the rows around the top, the stop and each line that was asked about. */
function shownText({ verdict, lines, rows, kept, cut }) {
  const stop = rows.findIndex((r) => r.stop);
  const near = (i) => i < 4 || (i >= stop - 5 && i <= stop + 4) || rows.some((r, k) => r.hit && Math.abs(k - i) <= 2);
  const out = ["What the page showed in a real browser. Printed by `node browser.js chrome text`, and compared byte for byte in the public run.", "",
    `index.html opened from disk. Item 1: Text. Item 2: URL ${FILE_PAGE}`, `Lines typed in: ${FILE_LINES.map((l) => `"${l}"`).join(" and ")}`, "",
    "RESULT", verdict, ...lines, "", "SHOW THE TEXT, LINE BY LINE (mark, character, text; > is a line that was typed in)"];
  let skipped = 0;
  rows.forEach((r, i) => {
    if (!near(i)) { skipped += 1; return; }
    if (skipped) out.push(`          ... ${skipped} more lines ...`);
    skipped = 0;
    out.push(r.stop ? `---------------- ${r.stop} ----------------` : `${r.hit ? ">" : " "} ${r.mark.padEnd(5)}${r.at.padStart(6)} | ${r.text}`.trimEnd());
  });
  if (skipped) out.push(`          ... ${skipped} more lines ...`);
  return [...out, "", `${kept + cut} lines shown: ${kept} marked kept, ${cut} marked cut.`].join("\n");
}

module.exports = { browser, FILE_PAGE, RUN_LINES, FILE_LINES };
if (require.main === module) {
  browser(process.argv[2], process.argv[3]).then((out) => {
    console.log(process.argv[3] === "text" ? shownText(out.file) : JSON.stringify(out, (key, value) => (key === "rows" ? undefined : value), 1));
  }, (error) => { console.error(error); process.exit(1); });
}
