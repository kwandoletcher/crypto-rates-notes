"use strict";
// Real answers from GitHub, saved on 2026-12-26 and used by the comparison, the browser test and the proof.
// Of the gist's record only "files" is saved, the part the reviewer's reader uses.
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");

const JSON_TYPE = "application/json; charset=utf-8";
const LINKS = {
  run: "https://api.github.com/repos/kwandoletcher/tasknode/actions/runs/51851649006/jobs",
  file: "https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md",
  gist: "https://gist.github.com/octocat/6cad326836d38bd3a7ae",
  pull: "https://api.github.com/repos/postfiatorg/tasknode/pulls/590",
};
// GitHub sent the run's record both ways on the same day. A read gets the short one.
const ANSWERS = [
  ["test run, short form", LINKS.run, "captures/run-51851649006-short.json", JSON_TYPE],
  ["test run, long form", LINKS.run, "captures/run-51851649006-long.json", JSON_TYPE],
  ["file", LINKS.file, "captures/passport-README.md", "text/plain; charset=utf-8"],
  ["gist", LINKS.gist, "captures/gist-6cad3268.json", JSON_TYPE],
];
// The public run also fetches this pull request's record as it is that day, and names the file here.
if (process.env.PULL_RECORD) ANSWERS.push(["pull request, today", LINKS.pull, process.env.PULL_RECORD, JSON_TYPE]);

const answers = ANSWERS.map(([name, link, path, type]) => ({ name, link, type, text: readFileSync(resolve(__dirname, path), "utf8") }));
/** The saved answer to a read, in the form check.js takes. Any other address is a 404. */
const get = async (url) => {
  const found = answers.find((a) => a.link === url || (a.name === "gist" && url === "https://api.github.com/gists/6cad326836d38bd3a7ae"));
  return found ? { status: 200, type: found.type, text: found.text, limited: false } : { status: 404, type: JSON_TYPE, text: "{}", limited: false };
};

module.exports = { LINKS, answers, get };
