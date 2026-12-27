"use strict";
// node compare.js PATH_TO_TASKNODE
// Gives this checker and Task Node's own review code the same links and the same answers, and stops at any difference.
// The checkout must be at RULES.commit with its packages installed. No network: the answers are made up here or saved in captures/.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { execFileSync } = require("node:child_process");
const { join, resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const L = require("./check.js");
const saved = require("./captures.js");

// A fixed sequence, so every run tests the same cases.
let seed = 20261226;
const rnd = (n) => { seed = (Math.imul(seed, 1103515245) + 12345) >>> 0; return (seed >>> 8) % n; };
const RAW = "https://raw.githubusercontent.com/o/r/main/a.md";
const pick = (list) => list[rnd(list.length)];
const words = ["proof", "43 tests passed", "\n", "  ", "\t", "é", "数", "🙂", '"quoted"', "<b>", "{", "0x1f"];
const text = (length) => { let s = ""; while (s.length < length) s += pick(words); return s.slice(0, length); };

/** Returns the results as lines, and what Task Node's reader kept from each saved answer. */
async function compare(path) {
  const dir = resolve(path || "");
  assert.equal(execFileSync("git", ["-C", dir, "rev-parse", "HEAD"], { encoding: "utf8" }).trim(), L.RULES.commit, "Task Node is at another commit");
  const load = (file) => import(pathToFileURL(join(dir, "server", file)));
  const theirs = await load("task-review-evidence.js");
  const core = await load("task-review-core.js");
  const { terminalTaskEvidenceSubmission } = await load("tasknode-terminal-evidence.js");
  const said = [];

  const { RULES: R } = L;
  assert.deepEqual([core.URL_EXCERPT_MAX_CHARS, core.GIST_EXCERPT_MAX_CHARS, core.GIST_MAX_FILES], [R.text, R.gist, R.gistFiles]);

  // Which items get opened: every mix of up to three types, sent both ways.
  let mixes = 0;
  const realFetch = globalThis.fetch;
  const types = { url: "url", text: "text", file: "file", screenshot: "screenshot", code: "code", commit: "github_commit" };
  for (const via of ["website", "agent"]) {
    for (let n = 1; n <= 3; n += 1) {
      for (let code = 0; code < 6 ** n; code += 1) {
        const items = Array.from({ length: n }, (_, i) => ({ type: L.TYPES[Math.floor(code / 6 ** i) % 6], value: `https://1.1.1.1/${i}` }));
        const opened = [];
        globalThis.fetch = async (link) => { opened.push(String(link)); return new Response("x"); };
        const sent = items.map((i) => ({ artifact_type: types[i.type], value: i.value }));
        await theirs.processedEvidenceFromPayload(via === "agent" ? terminalTaskEvidenceSubmission({ summary: "done", evidence: sent }) : { evidence_items: sent });
        assert.deepEqual(L.places(items, via).filter((p) => p.opened).map((p) => p.value), opened, JSON.stringify({ via, items }));
        mixes += 1;
      }
    }
  }
  globalThis.fetch = realFetch;
  said.push(`which items get opened: ${mixes} of ${mixes} the same`);

  for (const link of ["proof.md", "", "ftp://a.example/", "https://u@[2606:4700::1111]/", "https://u:p@[2606:4700::1111]/", "http://localhost/", "http://x.localhost/", RAW]) {
    assert.equal(!L.refusal(link), theirs.isSafeEvidenceUrlLiteral(link).ok, link);
  }

  // What is kept from an opened link.
  const read = async (link, body, status, type) => {
    const answer = () => new Response(body, { status, headers: { "content-type": type } });
    const seen = await answer().text(); // half of a split emoji becomes a replacement character on the way
    const them = await theirs.fetchUrlExcerpt(link, { fetchImpl: async () => answer(), lookupFn: async () => [{ address: "1.1.1.1" }] });
    return [them, await L.open(link, async () => ({ status, type, text: seen, limited: false }))];
  };
  const files = 2000;
  for (let i = 0; i < files; i += 1) {
    const body = text(i < 30 ? 5990 + i : i % 4 ? 5990 + rnd(20) : rnd(20000)); // every length around the cut, then others
    const status = i < 30 || i % 10 ? 200 : pick([401, 403, 404, 410]);
    const [them, us] = await read("https://a.example/proof", body, status, pick(["text/plain", "application/json; charset=utf-8", "text/markdown"]));
    assert.equal(us.state === "read", them.status === "extracted" && them.excerpt !== "", body.slice(0, 80));
    if (us.state === "read") assert.equal(us.kept, them.excerpt);
  }
  said.push(`text kept from a file: ${files} of ${files} the same`);

  const gists = 1000;
  let full = 0;
  for (let i = 0; i < gists; i += 1) {
    const all = {};
    for (let n = i % 50 ? rnd(6) : 40 + rnd(30); n >= 0; n -= 1) {
      const filename = `${pick(["readme", "README", "notes", "b", "a", "Z"])}${rnd(99)}${pick(["", ".md", ".js", ".txt", ".py"])}`;
      all[filename] = { filename, content: text(pick([0, 40, 3000, 15000])) };
    }
    const [them, us] = await read("https://gist.github.com/me/abc123", JSON.stringify({ files: all }), 200, "application/json");
    if (Object.values(all).every((f) => !f.content.trim())) { // Task Node's reader gets headings only
      assert.equal(us.state, "bad");
      continue;
    }
    assert.equal(us.kept, them.excerpt);
    for (const f of us.files) if (f.kept) assert.equal(them.excerpt.slice(f.start, f.start + f.kept.length), f.kept, "a file's kept part is in the reviewer's text");
    full += us.kept.length === R.gist;
  }
  assert.ok(full > 100, "the 30,000 limit is reached often");
  said.push(`text kept from a gist: ${gists} of ${gists} the same`);

  // Records, in each form GitHub sends. A line is "kept" exactly when Task Node's reader keeps it in all three.
  const records = 300, seen = { kept: 0, maybe: 0, cut: 0 };
  for (let i = 0; i < records; i += 1) {
    const data = { id: rnd(1e6), jobs: [] };
    const size = 3000 + rnd(9000);
    while (JSON.stringify(data).length < size) {
      data.jobs.push({ name: `line ${data.jobs.length}`, labels: pick([[], ["a"], [[], {}]]), extra: pick([{}, null, true, 1.5]), body: text(rnd(200)) });
    }
    const forms = L.forms(JSON.stringify(data)), results = [];
    for (const form of forms) {
      const [them, us] = await read("https://api.github.com/repos/o/r/pulls/1", form, 200, "application/json");
      assert.equal(us.kept, them.excerpt);
      results.push([them.excerpt, us]);
    }
    for (const { name } of data.jobs) {
      const times = results.filter(([kept]) => kept.includes(`"${name}"`)).length;
      const want = times === 3 ? "kept" : times ? "maybe" : "cut";
      seen[want] += 1;
      for (const [, us] of results) assert.equal(L.lineIn(`"${name}"`, us).state, want);
    }
  }
  assert.ok(seen.kept > 500 && seen.maybe > 500 && seen.cut > 500, JSON.stringify(seen));
  const total = seen.kept + seen.maybe + seen.cut;
  said.push(`lines of ${records} records in GitHub's three forms, kept, can be cut or cut: ${total} of ${total} the same`);

  // Real answers from GitHub, a record in two of its forms.
  const kept = {};
  for (const { name, link, type, text: body } of saved.answers) {
    const [them, us] = await read(link, body, 200, type);
    assert.equal(us.kept, them.excerpt, name);
    kept[name] = { length: them.excerpt.length, sha256: createHash("sha256").update(them.excerpt).digest("hex"), text: them.excerpt };
  }
  const real = saved.answers.length;
  said.push(`text kept from real GitHub answers (${saved.answers.map((a) => a.name).join("; ")}): ${real} of ${real} the same`);
  return { said, kept };
}

module.exports = { compare };
if (require.main === module) {
  compare(process.argv[2]).then(({ said }) => {
    console.log(`Compared with postfiatorg/tasknode ${L.RULES.commit}\n${said.join("\n")}`);
    process.exit(0);
  }, (error) => { console.error(error); process.exit(1); });
}
