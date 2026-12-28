#!/usr/bin/env node
"use strict";
/*
 * Proof cut-off check for Task Node contributors. See README.md.
 *
 *   node check.js agent LINK [LINK] [--need "a line your proof depends on"]... [--show]
 *   node check.js website ITEM [ITEM] [--need "..."]... [--show]
 *   node check.js agent LINK --kept        prints the exact text the reviewer keeps, and nothing else
 *
 * An ITEM is a link sent as URL, or one of: text, file, screenshot, code, commit:LINK, pr:LINK.
 * Exit code: 0 ready, 1 something to fix, 2 wrong usage, 3 could not check.
 *
 * index.html carries this same file. It reads only GitHub's public records, raw files and gists.
 */
const ProofCheck = (() => {
  // Read from postfiatorg/tasknode at this commit: server/task-review-core.js, server/task-review-evidence.js,
  // server/github-evidence.js, server/tasknode-terminal-evidence.js and shared/evidence-limits.js.
  const RULES = {
    commit: "9d24f47e98b286b20a1498b22c4819f65fbefe8a",
    checked: "2026-12-28",
    items: { website: 2, agent: 3 }, // items in one submission or answer. An agent's summary is one of its 3
    text: 6000, // characters kept from a link
    gist: 30000, // characters kept from a gist
    gistFiles: 50,
    link: 1000, // characters of the link itself
    description: 2000, // characters kept of a pull request's description or a commit's message
    checks: 100, // check results asked for
  };
  const TYPES = ["url", "text", "file", "screenshot", "code", "commit", "pr"];
  const HOSTS = ["api.github.com", "raw.githubusercontent.com", "gist.githubusercontent.com"];
  const n = (x) => x.toLocaleString("en-US");

  // ---- Which items the reviewer opens ----

  /** items: [{ type, value }]. via: "website" or "agent". An agent's summary always takes the first place. */
  function places(items, via) {
    if (!["website", "agent"].includes(via)) throw new Error("via must be website or agent");
    const all = via === "agent" ? [{ type: "text", value: "", summary: true }, ...items] : items;
    return all.map((item, i) => {
      const seen = i < RULES.items[via], open = seen ? target(item) : "";
      return { ...item, place: i + 1, seen, open, opened: !!open };
    });
  }

  /** The address the reviewer opens for an item, or "". A commit or pr item is opened only for a GitHub commit or pull request. */
  function target({ type, value = "" }) {
    if (type === "url") return value.trim();
    if (type !== "commit" && type !== "pr") return "";
    return (value.match(/https?:\/\/[^\s)>\]"']+/g) || []).map((l) => l.replace(/[.,;:]+$/, "")).find((l) => github(l)) || "";
  }

  // ---- Links ----

  const parts = (link) => new URL(link).pathname.split("/").filter(Boolean);
  const hostOf = (link) => new URL(link).hostname.toLowerCase();

  /** Why the reviewer never opens this link, or "". */
  function refusal(link) {
    if (link.length > RULES.link) return `The reviewer uses only the first ${n(RULES.link)} characters of a link, so this one breaks.`;
    let url;
    try { url = new URL(link); } catch { return "This is not a full link. It has to start with https://"; }
    const host = url.hostname.toLowerCase();
    return ["http:", "https:"].includes(url.protocol) && !url.username && !url.password && host && host !== "localhost" && !host.endsWith(".localhost")
      ? "" : "The reviewer does not open this link.";
  }

  /** Where the reviewer reads this link from, or "" when this checker does not read it. A gist is read through its record. */
  function source(link) {
    const [, id] = parts(link);
    if (hostOf(link) === "gist.github.com") return id ? `https://api.github.com/gists/${encodeURIComponent(id)}` : "";
    return HOSTS.includes(hostOf(link)) ? link.replace(/^http:/i, "https:") : "";
  }

  /** A GitHub pull request or commit page. The reviewer reads these through GitHub's API: { pull, owner, repo, id } or null. */
  function github(link) {
    let url;
    try { url = new URL(link); } catch { return null; }
    if (!/^https?:$/.test(url.protocol) || !["github.com", "www.github.com"].includes(url.hostname.toLowerCase())) return null;
    const [owner, repo, kind, id = ""] = url.pathname.split("/").filter(Boolean);
    if (kind === "pull" && /^\d{1,9}$/.test(id)) return { pull: true, owner, repo, id };
    return kind === "commit" && /^[0-9a-f]{7,40}$/i.test(id) ? { pull: false, owner, repo, id: id.toLowerCase() } : null;
  }

  /** The public record or raw file behind a GitHub page, or "". */
  function record(link) {
    if (!["github.com", "www.github.com"].includes(hostOf(link))) return "";
    const [owner, repo, kind, id, ...rest] = parts(link);
    const api = `https://api.github.com/repos/${owner}/${repo}`;
    const at = (re) => (re.exec(new URL(link).hash) || [])[1];
    if ((kind === "pull" || kind === "issues") && /^\d+$/.test(id || "")) {
      const comment = at(/^#issuecomment-(\d+)$/), line = at(/^#discussion_r(\d+)$/), review = at(/^#pullrequestreview-(\d+)$/);
      if (comment) return `${api}/issues/comments/${comment}`;
      if (line) return `${api}/pulls/comments/${line}`;
      if (review) return `${api}/pulls/${id}/reviews/${review}`;
      return `${api}/${kind === "pull" ? "pulls" : "issues"}/${id}`;
    }
    if (kind === "actions" && id === "runs" && /^\d+$/.test(rest[0] || "")) return `${api}/actions/runs/${rest[0]}/jobs`;
    if (kind === "commit" && /^[0-9a-f]{7,40}$/i.test(id || "")) return `${api}/commits/${id}`;
    if (kind === "blob" && id && rest.length) return `https://raw.githubusercontent.com/${owner}/${repo}/${id}/${rest.join("/")}`;
    return "";
  }

  /** True when the file behind a raw link changes with the next push. */
  const moves = (link) => hostOf(link) === "raw.githubusercontent.com" && !/^[0-9a-f]{40}$/i.test(parts(link)[2] || "");

  // ---- What the reviewer keeps ----

  /**
   * Task Node's layout for a gist: readmes and text files first, then each file's share of the 30,000.
   * files says, for each file, which part is kept and which is not. Past 50 files, a file is left out whole.
   */
  function gistText(body) {
    const rank = ({ filename }) => {
      const name = String(filename || "").toLowerCase();
      return name === "readme" || name.startsWith("readme.") || ["md", "markdown", "txt", "rst", "adoc"].includes(name.split(".").at(-1)) ? 0 : 1;
    };
    const all = Object.values(body.files || {}).filter((f) => typeof f?.content === "string")
      .sort((a, b) => rank(a) - rank(b) || String(a.filename || "").localeCompare(String(b.filename || "")));
    const used = all.slice(0, RULES.gistFiles);
    const least = Math.max(250, Math.floor(RULES.gist / Math.max(used.length, 1) / 2));
    const share = used.map((f) => Math.min(f.content.length, least));
    let left = Math.max(0, RULES.gist - share.reduce((t, x) => t + x, 0) - used.length * 40);
    used.forEach((f, i) => {
      const more = Math.min(f.content.length - share[i], left);
      share[i] += more;
      left -= more;
    });
    let text = `GIST MANIFEST: ${used.length} text file(s) included` +
      (all.length > used.length ? `, ${all.length - used.length} file(s) omitted by safety limit` : "");
    const starts = used.map(({ filename, content }, i) => {
      text += `\n\nFILE: ${String(filename || "gist-file").trim().slice(0, 160)} | original_chars=${content.length} | included_chars=${share[i]}`;
      if (share[i]) text += "\n";
      const start = text.length;
      text += content.slice(0, share[i]);
      if (share[i] < content.length) text += `\n[truncated omitted_chars=${content.length - share[i]}]`;
      return start;
    });
    const kept = text.trim().slice(0, RULES.gist); // the headings above can push the last file past the end
    const files = all.map(({ filename, content }, i) => {
      const end = i < used.length ? Math.max(0, Math.min(share[i], kept.length - starts[i])) : 0;
      return { name: String(filename || "gist-file"), text: content, kept: content.slice(0, end), safe: end, reach: end, start: starts[i], left: i >= used.length };
    });
    return { kept, files };
  }

  /** Why nothing could be read, or null. */
  function failure(res) {
    if (!res) return { state: "unknown", why: "GitHub could not be reached from here. Check your connection and try again." };
    if (res.limited) {
      return { state: "unknown", why: "GitHub allows 60 signed-out reads an hour from one address, and yours are used up. Try again later. This says nothing about the link." };
    }
    if (res.status >= 500) return { state: "unknown", why: `GitHub answered with an error of its own (${res.status}). Try again.` };
    if (res.status === 404) return { state: "bad", why: "Not found (404). A private page looks the same to the reviewer." };
    return res.status < 200 || res.status > 299 ? { state: "bad", why: `GitHub refuses a signed-out reader (${res.status}).` } : null;
  }

  /**
   * Open one link and keep what the reviewer keeps. get(url) returns { status, type, text, limited }.
   * state: "read", "bad" (the reviewer gets nothing useful) or "unknown" (this checker could not tell).
   */
  async function open(link, get) {
    const ref = github(link);
    if (ref) return openGithub(ref, get);
    const res = await get(source(link)).catch(() => null);
    const no = failure(res);
    if (no) return no;
    if (hostOf(link) === "gist.github.com") {
      let body;
      try { body = JSON.parse(res.text); } catch { return { state: "unknown", why: "GitHub's gist record could not be read. Try again." }; }
      const gist = gistText(body);
      return gist.files.some((f) => f.kept.trim()) ? { state: "read", ...gist } : { state: "bad", why: "The gist opens, but there is no text in it." };
    }
    if (/^(image|audio|video)\/(?!svg)|^application\/(pdf|zip|gzip|x-gzip|octet-stream)/i.test(res.type || "")) {
      return { state: "bad", why: `This is a ${res.type.split(";")[0]} file. The reviewer gets its raw bytes, not the picture or the pages.` };
    }
    const text = res.text.trim();
    if (!text) return { state: "bad", why: "The link opens, but there is no text in it." };
    const [safe, reach] = hostOf(link) === "api.github.com" ? spread(text) : [RULES.text, RULES.text];
    const kept = text.slice(0, RULES.text);
    return { state: "read", record: hostOf(link) === "api.github.com", kept, files: [{ name: "", text, kept, safe, reach, start: 0 }] };
  }

  /**
   * GitHub sends the same record in three forms: on one line, spaced out, or spaced out with empty lists opened up.
   * Rebuilds all three from the one that arrived, without touching a character inside quotes.
   */
  function forms(text) {
    const tokens = text.match(/"[^"\\]*(?:\\.[^"\\]*)*"|[{}[\],:]|[^\s{}[\],:"]+/g) || [];
    const spaced = (openEmpty) => {
      let out = "", depth = 0;
      const line = () => `\n${"  ".repeat(depth)}`;
      for (let i = 0; i < tokens.length; i += 1) {
        const t = tokens[i], next = tokens[i + 1];
        if ((t === "{" && next === "}") || (t === "[" && next === "]")) {
          out += !openEmpty ? t + next : t === "[" ? `[\n${line()}]` : `{${line()}}`;
          i += 1;
        } else if (t === "{" || t === "[") { depth += 1; out += t + line(); }
        else if (t === "}" || t === "]") { depth -= 1; out += line() + t; }
        else out += t === "," ? t + line() : t === ":" ? ": " : t;
      }
      return out;
    };
    return [tokens.join(""), spaced(false), spaced(true)];
  }

  /** Walks a record to `end`, or until it has passed `most` characters that are not layout. Returns [place, characters passed]. */
  function walk(text, end, most) {
    let at = 0, count = 0, quoted = false, escaped = false;
    for (; at < Math.min(end, text.length) && count < most; at += 1) {
      const c = text[at];
      if (!quoted && /\s/.test(c)) continue;
      count += 1;
      if (escaped) escaped = false;
      else if (c === '"') quoted = !quoted;
      else if (quoted && c === "\\") escaped = true;
    }
    return [at, count];
  }

  /** What Task Node writes down about a pull request or commit, from GitHub's record and check results. */
  function githubText({ pull, owner, repo, id }, item, checks) {
    const cut = (v, max) => String(v || "").trim().slice(0, max);
    const obj = (v) => (v && typeof v === "object" && !Array.isArray(v) ? v : {});
    const list = (v) => (Array.isArray(v) ? v : []);
    const base = obj(item.base), detail = obj(item.commit), files = list(item.files), runs = list(checks?.check_runs);
    const about = pull ? [
      `GitHub pull request ${owner}/${repo}#${id}, read from GitHub's public API.`,
      `Title: ${cut(item.title, 300)}`,
      `Author: ${cut(obj(item.user).login, 120)}`,
      item.merged ? `Merged on ${item.merged_at} into ${cut(base.ref, 200)} as commit ${cut(item.merge_commit_sha, 40)}.`
        : `Not merged. State: ${cut(item.state, 40)}${item.draft ? ", draft" : ""}.`,
      `Default branch: ${cut(obj(base.repo).default_branch, 200)}. Size: ${Number(item.changed_files || 0)} files, +${Number(item.additions || 0)} -${Number(item.deletions || 0)}, ${Number(item.commits || 0)} commits.`,
    ] : [
      `GitHub commit ${owner}/${repo}@${cut(item.sha, 40)}, read from GitHub's public API.`,
      `Author: ${cut(obj(item.author).login || obj(detail.author).name, 120)}. Date: ${cut(obj(detail.committer).date, 40)}.`,
      `Size: +${Number(obj(item.stats).additions || 0)} -${Number(obj(item.stats).deletions || 0)}.`,
      `Files: ${files.slice(0, 40).map((f) => cut(f?.filename, 200)).join(", ")}${files.length > 40 ? ` and ${files.length - 40} more` : ""}`,
    ];
    const newest = new Map(); // a check that ran again counts once
    for (const run of runs) {
      const name = cut(run?.name, 120) || "unnamed", old = newest.get(name);
      if (!old || Number(run?.id || 0) > Number(old.id || 0)) newest.set(name, run);
    }
    const states = [...newest].map(([name, run]) => [name, run.status === "completed" ? cut(run.conclusion, 40) || "unknown" : "still running"]);
    const running = states.filter(([, s]) => s === "still running").length;
    const passed = states.filter(([, s]) => ["success", "neutral", "skipped"].includes(s)).length;
    const more = Number(checks?.total_count || 0) > runs.length ? ` GitHub lists ${checks.total_count} runs, and the first ${runs.length} were read.` : "";
    const results = !checks ? "Checks: GitHub did not answer, so their results are unknown." : !runs.length ? "Checks: none reported."
      : `Checks: ${passed} passed, ${states.length - passed - running} did not pass, ${running} still running.${more}\n${states.slice(0, 40).map(([name, s]) => `- ${name}: ${s}`).join("\n")}`;
    const words = String((pull ? item.body : detail.message) || "").trim();
    const head = [about.join("\n"), results, words ? `${pull ? "Description" : "Message"}, written by the author:\n` : ""].filter(Boolean).join("\n\n");
    const kept = (head + words.slice(0, RULES.description)).trim().slice(0, RULES.text);
    return { state: "read", github: true, pull, running, checked: !!checks, kept,
      files: [{ name: "", text: (head + words).trim(), kept, safe: kept.length, reach: kept.length, start: 0 }] };
  }

  async function openGithub(ref, get) {
    const repo = `https://api.github.com/repos/${encodeURIComponent(ref.owner)}/${encodeURIComponent(ref.repo)}`;
    let res;
    try { res = await get(`${repo}/${ref.pull ? "pulls" : "commits"}/${ref.id}`); } catch { res = null; }
    const no = failure(res);
    if (no) return no;
    let item, checks = null;
    try { item = JSON.parse(res.text); } catch { return { state: "unknown", why: "GitHub's record could not be read. Try again." }; }
    const sha = String((ref.pull ? item.head?.sha : item.sha) || "").trim().slice(0, 40);
    try {
      const answer = await get(`${repo}/commits/${encodeURIComponent(sha)}/check-runs?per_page=${RULES.checks}`);
      if (answer.status >= 200 && answer.status < 300) checks = JSON.parse(answer.text);
    } catch { /* the reviewer also goes on without them */ }
    return githubText(ref, item, checks);
  }

  /** Two places in the text that arrived. Up to the first, every form is kept. Past the second, none is. */
  function spread(text) {
    const stop = RULES.text;
    try { JSON.parse(text); } catch { return [stop, stop]; }
    const stops = forms(text).map((form) => walk(text, Infinity, walk(form, stop, Infinity)[1])[0]);
    const safe = Math.min(stop, ...stops), reach = Math.max(stop, ...stops);
    return [text.slice(safe, stop).trim() ? safe : stop, text.slice(stop, reach).trim() ? reach : stop];
  }

  // ---- Lines ----

  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  /**
   * First place a line appears, however it is wrapped. JSON records write quotes and line breaks as \" and \n.
   * Part of a longer word or number does not count: "0 failed" is not in "10 failed", nor "500 tests" in "1,500 tests".
   */
  function locate(line, text) {
    const words = line.trim().split(/\s+/).filter(Boolean);
    if (!words.length) return null;
    const gap = "(?:\\s|\\\\[nrt])+";
    // GitHub's one-line form has no space after ":" and ",". Its other forms do. Either way of typing it is found.
    const join = (list) => list.reduce((all, w, i) => all + (/[:,]$/.test(words[i - 1]) ? `(?:${gap})?` : gap) + w);
    const loose = (w) => w.replace(/":(?=.)|,(?=")|\\\{(?=")/g, `$&(?:${gap})?`);
    const plain = join(words.map((w) => loose(escape(w))));
    const json = join(words.map((w) => escape(JSON.stringify(w).slice(1, -1))));
    const first = words[0], last = words.at(-1);
    const before = (/^[\p{L}\p{N}]/u.test(first) ? "(?<=^|[^\\p{L}\\p{N}]|\\\\[nrt])" : "") + (/^\p{N}/u.test(first) ? "(?<!\\p{N}[.,])" : "");
    const after = (/[\p{L}\p{N}]$/u.test(last) ? "(?![\\p{L}\\p{N}])" : "") + (/\p{N}$/u.test(last) ? "(?![.,]\\p{N})" : "");
    const hit = new RegExp(`${before}(?:${plain}|${json})${after}`, "u").exec(text);
    return hit && { start: hit.index, end: hit.index + hit[0].length };
  }

  /** Whether the reviewer gets a line: "kept", "maybe" (it depends on the form GitHub sends), "cut" or "missing". at counts from 1. */
  function lineIn(line, result) {
    const found = result.files.map((file) => {
      const spot = locate(line, file.text);
      if (!spot) return { state: "missing" };
      const state = spot.end <= file.safe ? "kept" : spot.end <= file.reach ? "maybe" : "cut";
      return { state, at: spot.start + 1, name: file.name, split: spot.start < file.kept.length };
    });
    return ["kept", "maybe", "cut"].map((state) => found.find((f) => f.state === state)).find(Boolean) || { state: "missing" };
  }

  // For display, a record is also broken before each field and after each \n written inside its text.
  const LINE = /(?<=\n)/, RECORD = /(?<=\n)|(?<=[^\\]\\n)|(?<=[,{])(?="[^"\\]*":)/;

  /** The opened text in pieces for display: { state: "kept" | "maybe" | "cut" | "file", at, text, past, hit }. past: after the cut in the form that arrived. */
  function marked(result, need = []) {
    const out = [];
    for (const file of result.files) {
      if (file.name) out.push({ state: "file", text: `${file.name}${file.left ? ` (left out: the reviewer takes ${RULES.gistFiles} files)` : ""}` });
      const { text, kept, safe, reach } = file;
      const spots = need.map((line) => locate(line, text)).filter(Boolean);
      const edges = [0, Math.min(safe, text.length), kept.length, Math.min(reach, text.length), text.length];
      ["kept", "maybe", "maybe", "cut"].forEach((state, i) => {
        let at = edges[i];
        for (const piece of edges[i + 1] > at ? text.slice(at, edges[i + 1]).split(result.record ? RECORD : LINE) : []) {
          out.push({ state, at: at + 1, text: piece, past: i > 1, hit: spots.some((s) => s.start < at + piece.length && s.end > at) });
          at += piece.length;
        }
      });
    }
    return out;
  }

  function lineNote(line, sources, blind) {
    const found = sources.map((s) => ({ ...s, ...lineIn(line, s.result) }));
    const where = (f) => (f.swapped ? `the link suggested for item ${f.place}` : `item ${f.place}`) + (f.name ? `, file ${f.name}` : "");
    const best = ["kept", "maybe", "cut"].flatMap((state) => [false, true].map((swapped) => found.find((f) => f.state === state && !!f.swapped === swapped))).find(Boolean);
    if (!best) {
      return blind ? { line, mark: "unknown", level: "unknown", note: "Not in anything this checker could read." }
        : { line, mark: "missing", level: "fix", note: "Not in any link the reviewer opens, as written here." };
    }
    const at = `First found at character ${n(best.at)} of ${where(best)}.`;
    if (best.state === "kept") return { line, mark: "kept", level: best.swapped ? "unknown" : "ok", swapped: !!best.swapped, note: at };
    const why = best.state === "maybe" ? "Some of the forms GitHub sends this record in keep it, and some lose it." : best.split ? "The cut runs through it." : "That is after the cut.";
    return { line, mark: best.state, level: "fix", note: `${at} ${why} Move it nearer the top, or link something shorter.` };
  }

  // ---- The whole check ----

  const MOVES = "This link follows a branch, so it changes with your next push. Use the link with the full commit in it.";

  /** How much is kept of what arrived, and a fingerprint of the exact kept text. */
  async function amounts(result) {
    const count = (list) => list.reduce((t, x) => t + x.length, 0);
    const kept = count(result.files.map((f) => f.kept)), all = count(result.files.map((f) => f.text));
    if (globalThis.crypto?.subtle) {
      const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(result.kept));
      result.sha256 = [...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, "0")).join("");
    }
    const notes = [`${result.github ? `The reviewer reads this ${result.pull ? "pull request" : "commit"} from GitHub: its ${result.pull ? "title, author, state" : "author, files"} and size, how many checks passed and the first 40 by name, and the first ${n(RULES.description)} characters of its ${result.pull ? "description" : "message"}. Comments and code are not read. ` : ""}Opens now, from your connection. ${kept < all ? `The reviewer keeps ${n(kept)} characters of it and cuts ${n(all - kept)}.` : `The reviewer keeps all ${n(all)} characters.`}`];
    const [file] = result.files;
    if (file.safe < Math.min(file.reach, file.text.length)) {
      notes.push("GitHub sends a record like this in shorter and longer forms, and you cannot choose which. This one arrived in one of them. " +
        `Only the first ${n(file.safe)} characters here are kept in every form.`);
    }
    return notes;
  }

  async function check({ items, via, need = [], get }) {
    const rows = [], sources = [];
    for (const item of places(items, via)) {
      const row = { ...item, value: (item.value || "").trim(), level: "ok", notes: [] };
      rows.push(row);
      const say = (level, note) => { row.level = level; row.notes.push(note); };
      if (item.summary) say("ok", "Your summary is item 1. It counts as your own statement, and two more items are read after it.");
      else if (!item.seen) {
        say("fix", via === "agent" ? "Too many. An agent can send a summary and two items. With a third, Task Node refuses the submission, or quietly drops one that your summary also contains."
          : `Too many. The website form takes ${RULES.items.website} items.`);
      } else if (!item.opened) {
        if (/^https?:\/\//i.test(row.value)) {
          say("fix", item.type === "commit" || item.type === "pr"
            ? `Never opened. A link sent as ${item.type} is opened only if it is a GitHub commit or pull request. Send this one as URL.`
            : `Never opened. A link sent as ${item.type} is not read. Send it as URL.`);
        } else say("ok", "Nothing to open. It counts as your own statement.");
      } else if (refusal(item.open)) say("fix", refusal(item.open));
      else if (github(item.open) || source(item.open)) {
        row.result = await open(item.open, get);
        if (row.result.state === "read") {
          row.notes.push(...await amounts(row.result));
          sources.push({ place: row.place, result: row.result });
          if (moves(item.open)) row.notes.push(MOVES);
          if (row.result.github && !row.result.checked) say("unknown", "GitHub did not give this checker the check results. The reviewer may get them, and a long list moves everything below it. Try again later.");
          if (row.result.running) say("unknown", `${row.result.running} of its checks ${row.result.running > 1 ? "are" : "is"} still running, so what the reviewer reads will change. Look again when they finish.`);
          if (row.result.github && new URL(item.open).hash && /comments|reviews/.test(record(item.open))) {
            say("fix", `This link points at a comment, but the reviewer reads the pull request itself. Send the comment's own record: ${record(item.open)}`);
          }
        } else say(row.result.state === "bad" ? "fix" : "unknown", row.result.why);
      } else if (record(item.open)) {
        // The page itself is not read. The record behind it is opened first and offered only if it can be read.
        const link = record(item.open);
        const result = await open(link, get);
        if (result.state === "read") {
          row.swap = { link, result };
          say("unknown", `This is a github.com page, which this checker does not read. Send what is behind it instead: ${link}`);
          row.notes.push(...await amounts(result));
          if (moves(link)) row.notes.push(MOVES);
          sources.push({ place: row.place, result, swapped: true });
        } else say(result.state === "bad" ? "fix" : "unknown", result.why);
      } else say("unknown", "This checker reads only GitHub's public records, raw files and gists, so it cannot tell for this link.");
    }

    const blind = rows.some((r) => r.opened && r.level === "unknown");
    const lines = need.map((l) => l.trim()).filter(Boolean).map((line) => lineNote(line, sources, blind));
    const all = [...rows, ...lines].map((r) => r.level);
    const opened = rows.some((r) => r.opened);
    const level = !opened || all.includes("fix") ? "fix" : all.includes("unknown") ? "unknown" : "ok";
    const some = (mark) => {
      const count = lines.filter((l) => l.mark === mark).length;
      return count && (lines.length === 1 ? "Your line" : `${count} of your ${lines.length} lines`) + (mark === "maybe" ? " can be" : count > 1 ? " are" : " is");
    };
    const verdict = !opened ? "The reviewer will not open any link. Everything counts as your own statement."
      : some("cut") ? `${some("cut")} cut off before the reviewer reads that far.`
        : some("maybe") ? `${some("maybe")} cut off, depending on the form GitHub sends.`
          : level === "fix" ? "Something here needs fixing before you submit."
            : lines.length && lines.every((l) => l.mark === "kept") && lines.some((l) => l.swapped) ? "Send the suggested link instead. Then every line you listed is kept."
              : level === "unknown" ? "Part of this could not be checked."
                : lines.length ? "The reviewer can open your links, and every line you listed is kept." : "The reviewer can open your links.";
    return { via, level, verdict, rows, lines };
  }

  /** Signed out. The same call works in a browser page and in Node. */
  async function get(link) {
    const res = await fetch(link, { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" });
    const limited = [403, 429].includes(res.status) && (res.headers.get("x-ratelimit-remaining") === "0" || !!res.headers.get("retry-after"));
    return { status: res.status, type: res.headers.get("content-type") || "", text: await res.text(), limited };
  }

  return { RULES, TYPES, places, refusal, source, github, githubText, record, moves, gistText, forms, open, locate, lineIn, marked, check, get };
})();

// ---- The command ----

if (typeof module !== "undefined") {
  const MARK = { ok: "OK     ", fix: "FIX    ", unknown: "UNKNOWN" };
  const WORD = { kept: "KEPT   ", maybe: "MAYBE  ", cut: "CUT    ", missing: "MISSING", unknown: "UNKNOWN" };

  const report = (out, show) => {
    const text = [out.verdict, ""];
    for (const line of out.lines) text.push(`${WORD[line.mark]} ${line.line}`, `        ${line.note}`);
    if (out.lines.length) text.push("");
    for (const row of out.rows) {
      text.push(`${MARK[row.level]} ${row.place}. ${row.summary ? "your summary" : [row.type, row.value].filter(Boolean).join(" ")}`);
      for (const note of row.notes) text.push(`        ${note}`);
      const result = row.swap?.result || (row.result?.state === "read" && row.result);
      if (result) text.push(`        Kept text: ${result.kept.length} characters, sha256 ${result.sha256 || "not available here"}`);
      if (show && result) {
        for (const piece of ProofCheck.marked(result)) text.push(piece.state === "file" ? `file         | ${piece.text}` : `${piece.state.padEnd(5)}${String(piece.at).padStart(7)} | ${piece.text.trimEnd()}`);
      }
    }
    return text.join("\n");
  };

  const parse = (argv) => {
    const [via, ...rest] = argv;
    if (!["agent", "website"].includes(via)) return null;
    const items = [], need = [];
    let show = false, kept = false;
    for (let i = 0; i < rest.length; i += 1) {
      if (rest[i] === "--show") show = true;
      else if (rest[i] === "--kept") kept = true;
      else if (rest[i] === "--need" && rest[i + 1] !== undefined) need.push(rest[i += 1]);
      else if (rest[i].startsWith("--")) return null;
      else {
        const typed = /^(text|file|screenshot|code|commit|pr)(?::(.*))?$/s.exec(rest[i]);
        items.push(typed ? { type: typed[1], value: typed[2] || "" } : { type: "url", value: rest[i] });
      }
    }
    return items.length ? { via, items, need, show, kept } : null;
  };

  module.exports = { ...ProofCheck, report, parse };

  if (require.main === module) {
    const args = parse(process.argv.slice(2));
    if (!args) {
      console.error('Usage: node check.js agent LINK [--need "a line your proof depends on"] [--show]\n' +
        "       node check.js website text LINK [--need ...] [--show]\n" +
        "An item is a link sent as URL, or text, file, screenshot, code, commit:LINK, pr:LINK. \n" +
        "--show prints the opened text with each line marked. --kept prints only the exact text the reviewer keeps.");
      process.exitCode = 2;
    } else {
      ProofCheck.check({ ...args, get: ProofCheck.get }).then((out) => {
        if (args.kept) process.stdout.write(out.rows.map((row) => (row.swap?.result || row.result)?.kept || "").join(""));
        else console.log(report(out, args.show));
        process.exitCode = { ok: 0, fix: 1, unknown: 3 }[out.level];
      });
    }
  }
}
