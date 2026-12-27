"use strict";
// Writes index.html: page.html with check.js inside it, so the page works as one file opened from disk.
const { readFileSync, writeFileSync } = require("node:fs");
const { join } = require("node:path");

const read = (name) => readFileSync(join(__dirname, name), "utf8");
const page = () => {
  const code = read("check.js").replace(/^#!.*\n/, "");
  if (code.includes("</script")) throw new Error("check.js may not contain a closing script tag");
  return read("page.html").replace("/*CHECK.JS*/", () => code.trimEnd());
};

module.exports = { page };
if (require.main === module) writeFileSync(join(__dirname, "index.html"), page());
