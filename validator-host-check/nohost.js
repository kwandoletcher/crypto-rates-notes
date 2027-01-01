"use strict";
// node nohost.js     Prints NO_VISIBLE_HOST.md: what the command and the page do for a validator whose host the network could not see.
// What the page showed comes from browser-test/result.txt, which browser.js prints.
const { readFileSync } = require("node:fs");
const { spawnSync } = require("node:child_process");
const { join } = require("node:path");
const assert = require("node:assert/strict");
const { ROUNDS: [r38, ...earlier], label, cases } = require("./helpers.js");
const { BREAKS, broken } = require("./breaks.js");

const key = cases(r38).hidden, code = readFileSync(join(__dirname, "check.js"), "utf8").split("\n");
const run = (k, ...args) => spawnSync(process.execPath, [join(__dirname, "check.js"), k, ...args], { encoding: "utf8" });
/** The one line of check.js that starts with this text, and the lines after it, with their numbers. */
const lines = (start, n = 1) => {
  const at = code.findIndex((l) => l.trim().startsWith(start));
  assert.ok(at >= 0 && code.filter((l) => l.trim().startsWith(start)).length === 1, start);
  return code.slice(at, at + n).map((l, i) => `${at + 1 + i}: ${l.trim()}`);
};

async function main() {
  const out = ["# A validator with no visible host: what the command and the page do", "",
    "Printed by `nohost.js` and compared byte for byte in the public run. The validator is shown as a label, v_ and 10 digits of its key's SHA-256. In the commands the label stands where the full key was typed.", "",
    "## Its saved round 38 input", "", "```", JSON.stringify({ ...r38.validators.find((v) => v.key === key), key: label(key) }), "```", "", "## The command", ""];
  for (const args of [[], ["--provider", "hetzner", "--country", "germany"]]) {
    const { stdout, stderr, status } = run(key, ...args);
    out.push("```", `$ node check.js ${[label(key), ...args].join(" ")}; echo "exit code $?"`, `${stdout}${stderr}`.trim(), `exit code ${status}`, "```", "");
  }
  const all = r38.validators.filter((v) => v.provider === null || v.country === null);
  const known = (v) => earlier.some((r) => r.validators.some((o) => o.key === v.key && o.provider !== null)), never = all.filter((v) => !known(v));
  const quiet = all.filter((v) => [[], ["--provider", "new", "--country", "new"], ["--provider", "hetzner"]].every((a) => {
    const { stdout, status } = run(v.key, ...a);
    return status === 1 && stdout.includes("Become visible first.") === !known(v) && !/Final score|Seat, out of|Address cleared/.test(stdout);
  }));
  out.push(`All of them, three moves each: ${quiet.length} of the ${all.length} validators in round 38 without a visible host get exit code 1 and no table. ${never.length} of them were in none of the saved rounds with a host, and are told to become visible. The other ${all.length - never.length} had one in an earlier round, and are sent to the check for after a move.`, "", "## The page, in a real browser", "", "```");
  const shown = readFileSync(join(__dirname, "browser-test", "result.txt"), "utf8").split("\n"), from = shown.findIndex((l) => l.startsWith("No visible host"));
  out.push(...shown.slice(from, shown.indexOf("", from)), "```", "", "The browser check also asserts that the result holds no table row, and only the link to the setup guide.", "", "## The branch in `check.js`", "", "```");
  out.push(...lines("const before = run(round), was = before.rows.get(key);", 2), "...", ...lines('if (p.state === "hidden") return', 3), "...", ...lines("process.exitCode ||= said.table.length"), "```", "");
  const rule = BREAKS.find(([name]) => name === "preview a move from an unseen host");
  out.push(`The first branch returns before any move is worked out, so there is no "after". The second returns an empty table, so the "before" score and seat are not shown either. The command's exit code comes from that empty table.`, "",
    `With the first branch taken out on purpose, a test fails: "${(await broken(rule))[0]}".`, "",
    "What it does show is the hosting score of 20. That is the published figure for a validator the network could not see. The round also publishes a final score for it, but not where it is hosted, so a move has no starting point.");
  console.log(out.join("\n"));
}
main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
