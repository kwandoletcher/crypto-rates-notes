"use strict";
// node proof.js PATH_TO_TASKNODE [CHANNEL]     Prints RAW_PROOF.md. Everything in it is produced here, from captures/.
delete process.env.PULL_RECORD; // only the saved answers, so the text never changes
const { compare } = require("./compare.js");
const { browser, FILE_PAGE, RUN_LINES, FILE_LINES } = require("./browser.js");
const { BREAKS, broken } = require("./breaks.js");
const { LINKS, get } = require("./captures.js");
const L = require("./check.js");

const CASES = [
  ["website text", LINKS.file, FILE_LINES, "file"],
  ["agent", LINKS.run, RUN_LINES, "test run, short form", "test run, long form"],
  ["website text", LINKS.gist, ["puts \"Hello #{@name}!\""], "gist"],
];

async function main() {
  const { said, kept } = await compare(process.argv[2]);
  const shown = await browser(process.argv[3]);
  const failed = await broken(BREAKS[0]);
  const out = ["# Raw proof: which lines of a linked proof the reviewer gets", "",
    "Printed by `proof.js` from real GitHub answers saved in `captures/`. The public run prints it again and compares it byte for byte.", "",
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
  out.push("## The page, in a real browser, given the file's ordinary address", "",
    `\`index.html\` opened from disk, \`${FILE_PAGE}\` pasted in. It read the raw file behind it and showed:`, "",
    "```", shown.file.verdict, ...shown.file.lines, "...", ...shown.file.stop, `(${shown.file.kept} lines marked kept, ${shown.file.cut} marked cut)`, "```", "",
    `For the test run's ordinary address: ${shown.run.verdict}`, "",
    `## Compared with Task Node's review code at ${L.RULES.commit}`, "", ...said.map((s) => `- ${s}`), "",
    "## One rule broken on purpose", "", `Told to ${BREAKS[0][0]}, the tests fail: "${failed[0]}". \`breaks.js\` does this for ${BREAKS.length} rules.`);
  console.log(out.join("\n"));
}

main().then(() => process.exit(0), (error) => { console.error(error); process.exit(1); });
