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
  assert.deepEqual([core.URL_EXCERPT_MAX_CHARS, core.GIST_EXCERPT_MAX_CHARS, core.GIST_MAX_FILES, core.GITHUB_EVIDENCE_CHECKS_MAX], [R.text, R.gist, R.gistFiles, R.checks]);

  // Which items get opened, and at which address: every type with every kind of value, alone and in pairs, sent both ways.
  let mixes = 0;
  const { EVIDENCE_ITEM_LIMIT } = await import(pathToFileURL(join(dir, "shared", "evidence-limits.js")));
  const { MAX_TASK_EVIDENCE_ITEMS } = await import(pathToFileURL(join(dir, "src/features/tasks/task-evidence-drafts.js")));
  assert.deepEqual(R.items, { website: MAX_TASK_EVIDENCE_ITEMS, agent: EVIDENCE_ITEM_LIMIT });
  const types = { url: "url", text: "text", file: "file", screenshot: "screenshot", code: "code", commit: "github_commit", pr: "github_pr" };
  const values = [RAW, "https://github.com/o/r/pull/7", "https://github.com/o/r/pull/7/files#r1", "Merged: https://github.com/o/r/commit/ABCDEF1.", "(https://www.github.com/o/r/pull/12)",
    "https://github.com/o/r/pull/new", "https://github.com/o/r/commit/xyz", "abcdef1234567", "", "`https://github.com/o/r/pull/7`", "[https://github.com/o/r/pull/7](https://github.com/o/r/pull/7)",
    "[PR](https://github.com/o/r/pull/7)", "https://github.com/o/r/pull/7!", "{https://github.com/o/r/pull/7}", "HTTPS://github.com/o/r/pull/7", "<https://github.com/o/r/pull/7>", "https://github.com/o/r/pull/7;,."];
  const one = L.TYPES.flatMap((type) => values.map((value) => ({ type, value })));
  for (const via of ["website", "agent"]) {
    for (const items of [...one.map((a) => [a]), ...one.flatMap((a) => one.map((b) => [a, b]))]) {
      const opened = [];
      const sent = items.map((i) => ({ artifact_type: via === "agent" && i.type === "commit" ? "git_commit" : types[i.type], value: i.value }));
      const payload = via === "agent" ? terminalTaskEvidenceSubmission({ summary: "done", evidence: sent }) : { evidence_items: sent };
      await theirs.processedEvidenceFromPayload(payload, { fetchExcerpt: async (link) => { opened.push(link); return null; } });
      assert.deepEqual(L.places(items, via).filter((p) => p.opened).map((p) => p.open), opened, JSON.stringify({ via, items }));
      mixes += 1;
    }
  }
  said.push(`which links get opened: ${mixes} of ${mixes} the same`);

  // A link buried in text, with every kind of character around it.
  const buried = 20000, bits = ["https://github.com/o/r/pull/7", "https://github.com/o/r/commit/abcdef1", "https://", "http://github.com/o/r/pull/8", "HTTPS://github.com/o/r/pull/9", "https://a.example/x",
    " ", "\n", "`", "(", ")", "[", "]", "<", ">", "{", "}", "'", '"', "!", "?", ".", ",", ";", ":", "#", "/", "é", "a", "7"];
  const { evidenceItemUrl } = await load("github-evidence.js");
  for (let i = 0; i < buried; i += 1) {
    const value = Array.from({ length: 1 + rnd(9) }, () => pick(bits)).join("");
    assert.equal(L.places([{ type: "pr", value }], "website")[0].open, evidenceItemUrl("github_pr", value), JSON.stringify(value));
  }
  said.push(`links found inside text: ${buried} of ${buried} the same`);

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

  // Pull request and commit pages, with fields missing, null, too long or of the wrong kind.
  const both = async (link, get) => {
    const fetchImpl = async (url) => { const a = await get(String(url)); return new Response(a.text, { status: a.status, headers: { "content-type": a.type || "" } }); };
    return [await theirs.fetchUrlExcerpt(link, { fetchImpl, lookupFn: async () => [{ address: "1.1.1.1" }] }), await L.open(link, get)];
  };
  const pages = 1500;
  const odd = (value) => pick([value, value, value, value, value, null, undefined, "", 7]);
  const words = () => text(pick([0, 30, 1990 + rnd(20), 5000]));
  for (let i = 0; i < pages; i += 1) {
    const checks = pick([0, 0, 1, 3, 45]);
    const runs = { total_count: odd(checks + pick([0, 0, 60])), check_runs: odd(Array.from({ length: checks }, () => ({ id: odd(rnd(99)), name: odd(text(pick([8, 8, 130]))),
      status: pick(["completed", "completed", "in_progress", "queued"]), conclusion: pick(["success", "neutral", "skipped", "failure", "cancelled", null]) }))) };
    const pull = { title: odd(text(pick([20, 320]))), user: odd({ login: "me" }), merged: pick([true, false]), merged_at: "2026-12-28T00:00:00Z", merge_commit_sha: odd("c".repeat(40)), state: odd("open"), draft: pick([true, false]),
      base: odd({ ref: "main", repo: odd({ default_branch: "main" }) }), changed_files: odd(3), additions: odd(10), deletions: odd(0), commits: odd(1), head: odd({ sha: "abc" }), body: odd(words()) };
    const commit = { sha: "abc".repeat(13), author: odd({ login: "me" }), commit: odd({ author: odd({ name: "Me" }), committer: odd({ date: "2026-12-28T00:00:00Z" }), message: odd(words()) }),
      stats: odd({ additions: 1, deletions: 2 }), files: odd(Array.from({ length: pick([0, 2, 60]) }, (_, n) => ({ filename: odd(`dir/${n}-${text(9)}`) }))) };
    const isPull = i % 2 === 0, bad = i % 12 === 0 ? pick([404, 403, 500]) : 200, noChecks = i % 9 === 0;
    const get = async (url) => ({ limited: false, type: "application/json", ...(url.includes("/check-runs?")
      ? { status: noChecks ? 403 : 200, text: JSON.stringify(runs) } : url.startsWith("https://api.github.com/") ? { status: bad, text: JSON.stringify(isPull ? pull : commit) } : { status: 503, text: "" }) });
    const [them, us] = await both(`https://github.com/o/r/${isPull ? "pull/7" : "commit/ABCDEF1"}`, get);
    assert.equal(us.state === "read", them.status === "extracted", JSON.stringify([bad, them.status, us.state]));
    if (us.state === "read") {
      assert.equal(us.kept, them.excerpt);
      assert.ok(us.files[0].text.startsWith(us.kept));
    }
  }
  said.push(`what is read from a pull request or commit page: ${pages} of ${pages} the same`);

  // Real answers from GitHub, a record in two of its forms.
  const kept = {};
  for (const { name, link, get } of saved.answers) {
    const [them, us] = await both(link, get);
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
