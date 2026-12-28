"use strict";
// node --test test.js     No network: every answer a site could give is made up here.
const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const L = require("./check.js");

const RAW = "https://raw.githubusercontent.com/o/r/" + "a".repeat(40) + "/PROOF.md";
const site = (text, more = {}) => async (url) => ({ status: 200, type: "text/plain", text, url, ...more });
const url = (value) => ({ type: "url", value });
const run = (items, get, more = {}) => L.check({ items, via: "website", get, ...more });
// For links that must not be opened. check() survives a failing read, so the count is what proves it.
let opened = 0;
const never = async () => { opened += 1; throw new Error("opened"); };
test.afterEach(() => assert.equal(opened, 0, "a link was opened that must not be"));

test("the website form: two items, and only a link that can be opened is opened", async () => {
  const seen = [];
  const get = async (link) => { seen.push(link); return site("proof")(link); };
  const out = await run([url(RAW), { type: "text", value: "" }, url(`${RAW}?3`)], get);
  assert.deepEqual(seen, [RAW]);
  assert.deepEqual(out.rows.map((r) => r.level), ["ok", "ok", "fix"]);
  assert.match(out.rows[2].notes[0], /takes 2 items/);
  assert.equal(out.level, "fix");
});

test("a connected agent: a summary and two more items, and a third is refused", async () => {
  const two = await run([url(RAW), url(`${RAW}?2`)], site("proof"), { via: "agent" });
  assert.deepEqual(two.rows.map((r) => [r.place, r.opened]), [[1, false], [2, true], [3, true]]);
  assert.equal(two.level, "ok");
  const three = await run([url(RAW), url(`${RAW}?2`), url(`${RAW}?3`)], site("proof"), { via: "agent" });
  assert.equal(three.level, "fix");
  assert.match(three.rows[3].notes[0], /refuses the submission, or quietly drops one/);
});

test("a link sent as Text or Code, or a commit item that is no commit, is not opened, and the check says how to send it", async () => {
  for (const type of ["commit", "pr", "text", "code"]) {
    const out = await run([{ type, value: RAW }], never);
    assert.equal(out.rows[0].level, "fix");
    assert.match(out.rows[0].notes[0], /as URL/);
    assert.match(out.verdict, /will not open any link/);
  }
});

const PULL = "https://github.com/o/r/pull/7";
const API = "https://api.github.com/repos/o/r";
/** GitHub's two answers for a pull request: its record and the checks on its newest commit. */
const hub = (item, checks = { total_count: 0, check_runs: [] }, asked = []) => async (link) => {
  asked.push(link);
  return site(JSON.stringify(link.includes("/check-runs") ? checks : item), { type: "application/json" })(link);
};
const PR = { title: "Fix it", user: { login: "me" }, state: "open", base: { ref: "main", repo: { default_branch: "main" } }, changed_files: 2, additions: 30, deletions: 4, commits: 1, head: { sha: "abc" } };

test("a pull request page is read as its state, checks and the first 2,000 characters of its description", async () => {
  const asked = [], body = `43 tests passed\n${"x".repeat(1984)}y\nlate line`;
  const checks = { total_count: 3, check_runs: [{ id: 1, name: "ci", status: "completed", conclusion: "failure" }, { id: 5, name: "ci", status: "completed", conclusion: "success" }, { id: 2, name: "slow", status: "in_progress" }] };
  for (const item of [url(PULL), url(`${PULL}/files`), { type: "commit", value: `see ${PULL}.` }, { type: "pr", value: PULL }]) {
    const out = await run([item], hub({ ...PR, body }, checks, asked), { need: ["43 tests passed", "late line", "ci: success", "Not merged. State: open.", "diff --git"] });
    assert.deepEqual(out.lines.map((l) => l.mark), ["kept", "cut", "kept", "kept", "unknown"]);
    assert.match(out.rows[0].result.kept, /^GitHub pull request o\/r#7, read from GitHub's public API\.\nTitle: Fix it\n/);
    assert.match(out.rows[0].result.kept, /Checks: 1 passed, 0 did not pass, 1 still running\./);
    assert.ok(out.rows[0].result.kept.endsWith("x"));
    assert.match(out.rows[0].notes.at(-1), /1 of its checks is still running/);
    assert.equal(out.rows[0].level, "unknown");
  }
  assert.deepEqual(asked.slice(0, 2), [`${API}/pulls/7`, `${API}/commits/abc/check-runs?per_page=100`]);
});

test("a commit page is read as its files, checks and message", async () => {
  const item = { sha: "a".repeat(40), author: null, commit: { author: { name: "Me" }, committer: { date: "2026-12-28T00:00:00Z" }, message: "Add proof" }, stats: { additions: 3 }, files: [{ filename: "a.js" }, { filename: "b.js" }] };
  const out = await run([url("https://github.com/o/r/commit/ABCDEF1")], hub(item), { need: ["Files: a.js, b.js", "Add proof", "Checks: none reported.", "Author: Me"] });
  assert.equal(out.level, "ok");
});

test("a pull request that is private, or a used-up allowance, is never called ready", async () => {
  assert.equal((await run([url(PULL)], site("{}", { status: 404 }))).level, "fix");
  assert.equal((await run([url(PULL)], site("{}", { status: 403, limited: true }))).level, "unknown");
  const noChecks = async (link) => (link.includes("/check-runs") ? site("{}", { status: 403 })(link) : hub({ ...PR, body: "43 tests passed" })(link));
  const out = await run([url(PULL)], noChecks, { need: ["43 tests passed"] });
  assert.match(out.rows[0].result.kept, /results are unknown/);
  assert.equal(out.level, "unknown", "a long list of checks could push the line out");
});

test("a link to a comment on a pull request gives the reviewer the pull request, so it is something to fix", async () => {
  const out = await run([url(`${PULL}#issuecomment-55`)], hub(PR));
  assert.equal(out.level, "fix");
  assert.match(out.rows[0].notes.at(-1), /issues\/comments\/55/);
});

test("no link at all is never ready", async () => {
  assert.equal((await run([{ type: "text", value: "I did it" }], never)).level, "fix");
});

test("links the reviewer never opens", async () => {
  for (const link of ["proof.md", "ftp://api.github.com/x", "https://me:secret@[2606:4700::1111]/", "http://localhost:3000/", `${RAW}?${"x".repeat(1000)}`]) {
    const out = await run([url(link)], never);
    assert.equal(out.level, "fix", link.slice(0, 60));
  }
});

test("a site this checker does not read is 'cannot tell', and is not contacted", async () => {
  for (const link of ["https://example.com/proof", "https://x.com/a/status/1", "https://github.com/o/r", "https://github.com/o/r/tree/main/docs", "https://github.com/o/r/pull/new"]) {
    const out = await run([url(link)], never, { need: ["43 tests"] });
    assert.deepEqual([out.level, out.lines[0].mark], ["unknown", "unknown"], link);
  }
});

test("a missing, private or refused page is a problem", async () => {
  for (const status of [401, 403, 404, 410]) assert.equal((await run([url(RAW)], site("x", { status }))).level, "fix", String(status));
  assert.match((await run([url(RAW)], site("x", { status: 404 }))).rows[0].notes[0], /private page looks the same/);
});

test("a used-up GitHub allowance, a site error and a dead connection are 'cannot tell', never ready and never the link's fault", async () => {
  const dead = async () => { throw new Error("socket hang up"); };
  for (const get of [site("x", { status: 403, limited: true }), site("x", { status: 503 }), dead]) {
    const out = await run([url(RAW)], get, { need: ["x"] });
    assert.equal(out.level, "unknown");
    assert.equal(out.lines[0].level, "unknown");
  }
});

test("space at both ends is dropped first, then exactly 6,000 characters are kept", async () => {
  const whole = await run([url(RAW)], site(`  ${"a".repeat(6000)}  `));
  assert.match(whole.rows[0].notes[0], /keeps all 6,000/);
  const cut = await run([url(RAW)], site(`\n${"a".repeat(6000)}b`));
  assert.match(cut.rows[0].notes[0], /keeps 6,000 characters of it and cuts 1\./);
  assert.equal(cut.rows[0].result.kept, "a".repeat(6000));
});

test("each line is kept, cut or missing, with its place", async () => {
  const text = `43 tests passed${"\n.".repeat(3000)}58 of 58 noticed`;
  const out = await run([url(RAW)], site(text), { need: ["43 tests passed", "58 of 58 noticed", "0 crashes", "  "] });
  assert.deepEqual(out.lines.map((l) => [l.mark, l.level]), [["kept", "ok"], ["cut", "fix"], ["missing", "fix"]]);
  assert.match(out.lines[0].note, /First found at character 1 of item 1/);
  assert.match(out.lines[1].note, /character 6,016 of item 1/);
  assert.equal(out.verdict, "1 of your 3 lines is cut off before the reviewer reads that far.");
});

test("a line that the cut runs through is cut", async () => {
  const out = await run([url(RAW)], site(`${"a".repeat(5990)} the final result`), { need: ["the final result"] });
  assert.equal(out.lines[0].mark, "cut");
  assert.match(out.lines[0].note, /The cut runs through it/);
});

test("a line kept in either opened link is enough", async () => {
  const get = async (link) => site(link === RAW ? `${"a".repeat(6000)} total 12` : "total 12")(link);
  assert.match((await run([url(RAW), url(`${RAW}?b`)], get, { need: ["total 12"] })).lines[0].note, /of item 2/);
});

test("the whole text is marked line by line, in order, and no piece spans the cut", async () => {
  const text = Array.from({ length: 700 }, (_, i) => `line ${i} ${"x".repeat(i % 9)}`).join("\n");
  const pieces = L.marked((await run([url(RAW)], site(text))).rows[0].result, ["line 3 xxx"]);
  assert.equal(pieces.map((p) => p.text).join(""), text);
  assert.equal(pieces.filter((p) => p.state === "kept").map((p) => p.text).join(""), text.slice(0, 6000));
  assert.deepEqual(pieces.filter((p) => p.hit).map((p) => p.text), ["line 3 xxx\n"]);
  let at = 1;
  for (const p of pieces) { assert.equal(p.at, at); at += p.text.length; }
});

test("a GitHub record: what arrived is what is shown, and a line is kept only if all three forms keep it", async () => {
  const link = "https://api.github.com/repos/o/r/actions/runs/1/jobs";
  const data = { steps: Array.from({ length: 150 }, (_, i) => ({ name: `step ${i} done`, labels: [], conclusion: "success" })), body: 'one\ntwo "b"\\n' };
  const three = L.forms(JSON.stringify(data));
  assert.equal(three[1], JSON.stringify(data, null, 2));
  assert.ok(three[2].includes('"labels": [\n\n      ],'));
  const all = three.map((f) => f.slice(0, 6000)), need = data.steps.map((s) => `"${s.name}"`);
  const want = need.map((q) => all.filter((k) => k.includes(q)).length).map((c) => (c === 3 ? "kept" : c ? "maybe" : "cut"));
  assert.deepEqual([...new Set(want)], ["kept", "maybe", "cut"]);
  for (const form of three) {
    assert.deepEqual(L.forms(form), three);
    const out = await run([url(link)], site(`${form}\n`), { need });
    assert.deepEqual(out.lines.map((l) => l.mark), want);
    assert.equal(out.rows[0].result.kept, form.slice(0, 6000));
    const pieces = L.marked(out.rows[0].result);
    assert.equal(pieces.map((p) => p.text).join(""), form);
    assert.equal(pieces.filter((p) => !p.past).map((p) => p.text).join(""), form.slice(0, 6000));
  }
});

test("a line that is only sometimes kept is something to fix, and the check says why", async () => {
  const record = JSON.stringify({ steps: Array.from({ length: 90 }, (_, i) => ({ name: `step ${i} done`, conclusion: "success" })) });
  const out = await run([url("https://api.github.com/repos/o/r/actions/runs/1/jobs")], site(record), { need: ["step 89 done"] });
  assert.ok(record.length < 6000);
  assert.deepEqual([out.level, out.lines[0].mark], ["fix", "maybe"]);
  assert.match(out.lines[0].note, /some lose it/);
  assert.match(out.rows[0].notes[1], /Only the first [\d,]+ characters here are kept in every form/);
  assert.equal(out.verdict, "Your line can be cut off, depending on the form GitHub sends.");
});

test("a line inside a record is shown field by field", async () => {
  const pieces = L.marked(await L.open("https://api.github.com/x", site('{"a":1,"body":"one\\ntwo, \\"b\\": no","c":{"d":[1,2]}}')));
  assert.deepEqual(pieces.map((p) => p.text), ["{", '"a":1,', '"body":"one\\n', 'two, \\"b\\": no",', '"c":{', '"d":[1,2]}}']);
});

test("part of a longer number or word is not the line", () => {
  for (const [line, text] of [["0 failed", "10 failed"], ["43 tests passed", "143 tests passed"], ["pass 2", "pass 24"], ["500 tests", "1,500 tests"],
    ["1.5", "1.57"], ["43", "43,000"], ["pass", "passed"]]) assert.equal(L.locate(line, text), null, `${line} in ${text}`);
  for (const [line, text] of [["43 tests", "ran 43 tests."], ["Tests ok", '{"b":"x\\nTests ok\\n"}'], ["(a+b)", "x(a+b)y"], ["10 failed", "0 passed, 10 failed"]]) {
    assert.ok(L.locate(line, text), `${line} in ${text}`);
  }
});

test("a number split by the cut is not kept", async () => {
  const out = await run([url(RAW)], site(`${"a ".repeat(2996)}pass 24`), { need: ["pass 24", "pass 2"] });
  assert.deepEqual(out.lines.map((l) => l.mark), ["kept", "missing"]);
  const split = await run([url(RAW)], site(`${"a ".repeat(2997)}pass 24`), { need: ["pass 24", "pass 2"] });
  assert.equal(split.rows[0].result.kept.slice(-6), "pass 2");
  assert.deepEqual(split.lines.map((l) => l.mark), ["cut", "missing"]);
});

test("a raw file is never treated as a record", async () => {
  const text = '{"a":1,"b":[2]}';
  assert.equal((await L.open(RAW, site(text))).kept, text);
});

test("a piece of a record is found in every form, typed with or without spaces", () => {
  for (const form of L.forms('{"a":{"merged":false,"n":24},"list":["x","y"]}')) {
    for (const line of ['"merged":false', '"merged": false', '"merged":false,"n":24', '{"merged":false', '"x","y"']) assert.ok(L.locate(line, form), `${line} in ${form}`);
    assert.equal(L.locate('"n":2', form), null);
  }
});

test("a needed line is found however it is wrapped, and inside a JSON record", async () => {
  const record = JSON.stringify({ merged: false, body: 'It says "done"\nand 3+4 (seven)' });
  const out = await run([url("https://api.github.com/repos/o/r/pulls/1")], site(record, { type: "application/json" }),
    { need: ['It says "done" and 3+4 (seven)', '"merged": false', "says done"] });
  assert.deepEqual(out.lines.map((l) => l.level), ["ok", "ok", "fix"]);
});

test("a test run's page is checked through its record, and is never called ready itself", async () => {
  const asked = [];
  const get = async (link) => { asked.push(link); return site('{"name":"43 tests passed"}')(link); };
  const page = url("https://github.com/o/r/actions/runs/7");
  const out = await run([page], get, { need: ["43 tests passed"] });
  assert.deepEqual(asked, [`${API}/actions/runs/7/jobs`]);
  assert.deepEqual([out.level, out.lines[0].mark, out.rows[0].swap.link], ["unknown", "kept", asked[0]]);
  assert.match(out.verdict, /^Send the suggested link instead/);
  assert.equal((await run([page], get, { need: ["44 tests"] })).level, "unknown", "the page may still hold it");
  const both = await run([url(RAW), page], async (link) => site(link === RAW ? "43 tests passed" : "{}")(link), { need: ["43 tests passed"] });
  assert.equal(both.verdict, "Part of this could not be checked.", "the line is in item 1, not in the suggested link");
  const missing = await run([page], site("{}", { status: 404 }));
  assert.deepEqual([missing.level, missing.rows[0].swap], ["fix", undefined]);
});

test("GitHub pages map to their records", () => {
  const api = "https://api.github.com/repos/o/r";
  const cases = {
    "pull/7/files": `${api}/pulls/7`, "issues/9": `${api}/issues/9`, "issues/9#issuecomment-55": `${api}/issues/comments/55`,
    "pull/7#discussion_r66": `${api}/pulls/comments/66`, "pull/7#pullrequestreview-77": `${api}/pulls/7/reviews/77`,
    "actions/runs/88/job/99": `${api}/actions/runs/88/jobs`, "commit/abc1234": `${api}/commits/abc1234`,
    "blob/main/docs/a%20b.md#L3": "https://raw.githubusercontent.com/o/r/main/docs/a%20b.md", "": "", "tree/main/docs": "", "pull/new": "",
  };
  for (const [path, want] of Object.entries(cases)) assert.equal(L.record(`https://github.com/o/r/${path}`), want, path);
  assert.equal(L.record("https://example.com/o/r/pull/7"), "");
});

test("a raw link on a branch is flagged, one on a full commit is not", async () => {
  const branch = await run([url("https://raw.githubusercontent.com/o/r/main/a.md")], site("x"));
  assert.match(branch.rows[0].notes[1], /next push/);
  assert.equal((await run([url(RAW)], site("x"))).rows[0].notes.length, 1);
  const page = await run([url("https://github.com/o/r/blob/main/a.md")], site("x"));
  assert.match(page.rows[0].notes.at(-1), /next push/);
});

test("a picture, a PDF and an empty file are problems", async () => {
  for (const type of ["image/png", "application/pdf", "application/zip"]) {
    assert.equal((await run([url(RAW)], site("%bytes%", { type }))).level, "fix", type);
  }
  assert.equal((await run([url(RAW)], site(" \n "))).level, "fix");
  assert.equal((await run([url("https://gist.github.com/me/a1")], site('{"files":{"a.md":{"filename":"a.md","content":""}}}'))).level, "fix");
});

test("a gist is read through its record, readme first, each file with its own cut", async () => {
  let asked;
  const files = { "a.js": { filename: "a.js", content: `${"b".repeat(40000)}\nEND` }, "README.md": { filename: "README.md", content: "hello" } };
  const get = async (link) => { asked = link; return site(JSON.stringify({ files }))(link); };
  const out = await run([url("https://gist.github.com/me/abc123")], get, { need: ["hello", "END"] });
  assert.equal(asked, "https://api.github.com/gists/abc123");
  const { kept, files: parts } = out.rows[0].result;
  assert.equal(kept.length, 30000);
  assert.deepEqual(parts.map((f) => [f.name, f.kept.length < f.text.length]), [["README.md", false], ["a.js", true]]);
  for (const f of parts) assert.equal(kept.slice(f.start, f.start + f.kept.length), f.kept);
  assert.deepEqual(out.lines.map((l) => l.mark), ["kept", "cut"]);
  assert.match(out.lines[1].note, /character 40,002 of item 1, file a.js/);
});

test("a gist's files past number 50 are left out whole", async () => {
  const files = Object.fromEntries(Array.from({ length: 52 }, (_, i) => [`f${i + 10}.txt`, { filename: `f${i + 10}.txt`, content: `text ${i + 10}` }]));
  const out = await run([url("https://gist.github.com/me/abc123")], site(JSON.stringify({ files })), { need: ["text 59", "text 60"] });
  assert.deepEqual(out.lines.map((l) => l.mark), ["kept", "cut"]);
  assert.match(L.marked(out.rows[0].result).filter((p) => p.state === "file").at(-1).text, /left out/);
});

test("the command: usage and wording", async () => {
  assert.equal(L.parse([]), null);
  assert.equal(L.parse([RAW]), null, "it must be told website or agent");
  assert.equal(L.parse(["agent"]), null);
  assert.equal(L.parse(["agent", RAW, "--need"]), null);
  assert.equal(L.parse(["agent", RAW, "--sure"]), null);
  const args = L.parse(["website", "text", `commit:${RAW}`, "--need", "x"]);
  assert.deepEqual(args, { via: "website", items: [{ type: "text", value: "" }, { type: "commit", value: RAW }], need: ["x"], show: false, kept: false });
  assert.match(L.report(await L.check({ ...args, get: never })), /\nOK {6}1\. text\n/);
});

test("index.html carries this exact check.js", () => {
  assert.equal(readFileSync(join(__dirname, "index.html"), "utf8"), require("./build.js").page());
});
