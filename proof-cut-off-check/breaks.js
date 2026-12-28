"use strict";
// node breaks.js     Breaks one rule in a copy of check.js, runs the tests, and expects one to fail. Then the next rule.
const { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } = require("node:fs");
const { execFile, execFileSync } = require("node:child_process");
const { tmpdir } = require("node:os");
const { join } = require("node:path");

const BREAKS = [
  ["keep 6,001 characters", "text: 6000,", "text: 6001,"],
  ["keep 30,001 characters of a gist", "gist: 30000,", "gist: 30001,"],
  ["take 51 files of a gist", "gistFiles: 50,", "gistFiles: 51,"],
  ["let the website form take 3 items", "items: { website: 2,", "items: { website: 3,"],
  ["let an agent send 3 items after its summary", "agent: 3 }", "agent: 4 }"],
  ["keep 2,001 characters of a description", "description: 2000,", "description: 2001,"],
  ["count a check that ran twice by its first run", "if (!old || Number(run?.id || 0) > Number(old.id || 0))", "if (!old)"],
  ["trust a page whose checks could not be read", "if (row.result.github && !row.result.checked)", "if (false)"],
  ["call a running check finished", "run.status === \"completed\" ?", "true ?"],
  ["read a pull request as an ordinary page", "if (ref) return openGithub(ref, get);", ""],
  ["forget that an agent's summary is item 1", "via === \"agent\" ? [{", "via === \"none\" ? [{"],
  ["open any link sent as Commit", ".find((l) => github(l)) || \"\"", "[0] || \"\""],
  ["say nothing about a link that is not opened", "if (/^https?:\\/\\//i.test(row.value)) {", "if (false) {"],
  ["do not drop space at the ends first", "const text = res.text.trim();", "const text = res.text;"],
  ["accept a missing page", "if (res.status === 404)", "if (res.status === 999)"],
  ["accept a refused page", "return res.status < 200 || res.status > 299 ?", "return res.status < 200 ?"],
  ["blame the link when GitHub's allowance is used up", "if (res.limited)", "if (false)"],
  ["trust the form of a record that arrived", "const stops = forms(text)", "const stops = [text]"],
  ["forget the form with empty lists opened up", "spaced(false), spaced(true)]", "spaced(false), spaced(false)]"],
  ["find 0 failed in 10 failed", "const before = (/^[\\p{L}\\p{N}]/u.test(first) ?", "const before = (false ?"],
  ["find pass 2 in pass 24", "const after = (/[\\p{L}\\p{N}]$/u.test(last) ?", "const after = (false ?"],
  ["miss quotes and line breaks written the JSON way", "(?:${plain}|${json})", "(?:${plain})"],
  ["call a line kept when the cut runs through it", "spot.end <= file.safe ?", "spot.start < file.safe ?"],
  ["call a test run's page ready", "level: best.swapped ? \"unknown\" : \"ok\"", "level: \"ok\"", "say(\"unknown\", `This is a github.com page", "say(\"ok\", `This is a github.com page"],
  ["read a site outside the list", "return HOSTS.includes(hostOf(link)) ?", "return hostOf(link) !== \"github.com\" ?"],
  ["ignore that a branch link changes", "if (moves(item.open))", "if (false)"],
];

/** Runs the tests on a broken copy. Resolves to the names of the tests that failed. */
function broken([, ...edits]) {
  const dir = mkdtempSync(join(tmpdir(), "break-"));
  for (const name of ["check.js", "page.html", "build.js", "test.js"]) cpSync(join(__dirname, name), join(dir, name));
  let code = readFileSync(join(dir, "check.js"), "utf8");
  for (let i = 0; i < edits.length; i += 2) {
    if (code.split(edits[i]).length !== 2) throw new Error(`not found exactly once: ${edits[i]}`);
    code = code.replace(edits[i], () => edits[i + 1]);
  }
  writeFileSync(join(dir, "check.js"), code);
  execFileSync(process.execPath, [join(dir, "build.js")]); // so the test that compares the two files still passes
  return new Promise((done) => {
    execFile(process.execPath, ["--test", "--test-reporter=tap", join(dir, "test.js")], (_, out) => {
      rmSync(dir, { recursive: true });
      done([...out.matchAll(/^\s*not ok \d+ - (.*)$/gm)].map((m) => m[1]).filter((name) => !name.endsWith("test.js")));
    });
  });
}

module.exports = { BREAKS, broken };
if (require.main === module) {
  Promise.all(BREAKS.map(broken)).then((all) => {
    all.forEach((failed, i) => console.log(`${failed.length ? "noticed" : "MISSED "} ${BREAKS[i][0]}${failed.length ? `: "${failed[0]}"` : ""}`));
    const noticed = all.filter((f) => f.length).length;
    console.log(`${noticed} of ${BREAKS.length} broken rules noticed`);
    process.exitCode = noticed === BREAKS.length ? 0 : 1;
  });
}
