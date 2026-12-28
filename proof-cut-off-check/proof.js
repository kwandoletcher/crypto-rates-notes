"use strict";
// node proof.js PATH_TO_TASKNODE [CHANNEL]     Prints RAW_PROOF.md. Everything in it is produced here, from captures/.
delete process.env.PULL_RECORD, delete process.env.PULL_CHECKS; // only the saved answers, so the text never changes
const { compare } = require("./compare.js");
const { browser, FILE_LINES, PULL_LINES } = require("./browser.js");
const { BREAKS, broken } = require("./breaks.js");
const { LINKS, get } = require("./captures.js");
const L = require("./check.js");

const CASES = [
  ["agent", LINKS.pull, PULL_LINES, "pull request"],
  ["website text", LINKS.file, FILE_LINES, "file"],
];

async function main() {
  const { said, kept } = await compare(process.argv[2]);
  const shown = await browser(process.argv[3]);
  const failed = await broken(BREAKS[0]);
  const out = ["# Raw proof: which lines of a linked proof the reviewer gets", "",
    "Printed by `proof.js` from real GitHub answers saved in `captures/`. The pull request is shown as saved on 28 December 2026, when it was open. The public run prints it again and compares it byte for byte.", "",
    "Use the page: open https://kwandoletcher.github.io/crypto-rates-notes/ (or a saved copy of `index.html`), paste your links and the lines that matter, press Check.",
    "Use the command: `node check.js agent LINK --need \"a line\"`, or `node check.js website text LINK --need \"a line\"`.", "",
    "## What the command prints, and what Task Node's own reader kept from the same bytes", ""];
  for (const [mode, link, need, ...names] of CASES) {
    const { via, items } = L.parse([...mode.split(" "), link, ...need.flatMap((line) => ["--need", line])]);
    out.push("```", `$ node check.js ${mode} ${link} ${need.map((line) => `--need '${line}'`).join(" ")}`, L.report(await L.check({ via, items, need, get })), "```");
    for (const name of names) {
      const has = need.map((line) => (L.locate(line, kept[name].text) ? "in it" : "not in it"));
      out.push(`Task Node's reader, ${name}: kept ${kept[name].length} characters, sha256 ${kept[name].sha256}. Those lines, in order: ${has.join(", ")}.`);
    }
    out.push("");
  }
  out.push("## The page, in a real browser, given the pull request's address", "", "`index.html` opened from disk. It showed:", "",
    "```", shown.pull.verdict, ...shown.pull.lines, "...", ...shown.pull.stop, `(${shown.pull.kept} lines marked kept, ${shown.pull.cut} marked cut)`, "```", "",
    `Given the file's ordinary address: ${shown.file.verdict}`, `Given the test run's ordinary address: ${shown.run.verdict}`, "",
    `## Compared with Task Node's review code at ${L.RULES.commit}`, "", ...said.map((s) => `- ${s}`), "",
    "## One rule broken on purpose", "", `Told to ${BREAKS[0][0]}, the tests fail: "${failed[0]}". \`breaks.js\` does this for ${BREAKS.length} rules.`);
  console.log(out.join("\n"));
}

main().then(() => process.exit(0), (error) => { console.error(error); process.exit(1); });
