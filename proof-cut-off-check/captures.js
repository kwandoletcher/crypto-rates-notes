"use strict";
// Real answers from GitHub, used by the comparison, the browser test and the proof. The pull request was saved on
// 2026-12-28, the rest on 2026-12-26. Of the gist's and the pull request's records only the fields the reviewer's reader uses are saved.
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");

const JSON_TYPE = "application/json; charset=utf-8";
const LINKS = {
  run: "https://api.github.com/repos/kwandoletcher/tasknode/actions/runs/51851649006/jobs",
  file: "https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md",
  gist: "https://gist.github.com/octocat/6cad326836d38bd3a7ae",
  pull: "https://github.com/postfiatorg/tasknode/pull/590",
};
const RECORD = "https://api.github.com/repos/postfiatorg/tasknode/pulls/590";
// The public run also fetches the pull request as it is that day, and names the two files here.
const [today, todayChecks] = [process.env.PULL_RECORD, process.env.PULL_CHECKS];
// [name, the link a contributor sends, { address read: saved answer }]. GitHub sent the run's record both ways on one day.
const ANSWERS = [
  ["test run, short form", LINKS.run, { [LINKS.run]: "captures/run-51851649006-short.json" }],
  ["test run, long form", LINKS.run, { [LINKS.run]: "captures/run-51851649006-long.json" }],
  ["file", LINKS.file, { [LINKS.file]: "captures/passport-README.md" }],
  ["gist", LINKS.gist, { "https://api.github.com/gists/6cad326836d38bd3a7ae": "captures/gist-6cad3268.json" }],
  ["pull request", LINKS.pull, { [RECORD]: "captures/pull-590.json", checks: "captures/pull-590-checks.json" }],
  ...(today && todayChecks ? [["pull request, today", LINKS.pull, { [RECORD]: today, checks: todayChecks }]] : []),
];

/** Answers a read from one set of saved files, in the form check.js takes. Any other address is a 404. */
const reader = (files) => async (url) => {
  const path = files[url] || (url.includes("/check-runs?") && files.checks);
  return path ? { status: 200, type: /\.md$/.test(path) ? "text/plain; charset=utf-8" : JSON_TYPE, text: readFileSync(resolve(__dirname, path), "utf8"), limited: false }
    : { status: 404, type: JSON_TYPE, text: "{}", limited: false };
};
const answers = ANSWERS.map(([name, link, files]) => ({ name, link, get: reader(files) }));
/** All saved answers together. The run's short form comes first. */
const get = reader(Object.assign({}, ...ANSWERS.map(([, , files]) => files).reverse()));

module.exports = { LINKS, answers, get };
