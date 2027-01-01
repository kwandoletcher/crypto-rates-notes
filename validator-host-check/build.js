"use strict";
// Writes index.html: page.html with check.js and the saved rounds inside it, so the page is one file.
const { readFileSync, writeFileSync } = require("node:fs");
const { join } = require("node:path");

const read = (name) => readFileSync(join(__dirname, name), "utf8");
const page = () => {
  const code = read("check.js").replace(/^#!.*\n/, "").trimEnd();
  const rounds = `[${[38, 37, 36, 34].map((n) => JSON.stringify(JSON.parse(read(`rounds/${n}.json`)))).join(",\n")}]`, times = JSON.stringify(JSON.parse(read("rounds/TIMES.json")));
  if (/<\/script|<!--/i.test(code + rounds)) throw new Error("neither the code nor the rounds may hold a script tag");
  return read("page.html").replace("/*CHECK.JS*/", () => code).replace("/*ROUNDS*/[]", () => rounds).replace("/*TIMES*/[]", () => times);
};

module.exports = { page };
if (require.main === module) writeFileSync(join(__dirname, "index.html"), page());
