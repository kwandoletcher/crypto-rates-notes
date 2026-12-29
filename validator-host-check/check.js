#!/usr/bin/env node
"use strict";
/*
 * Validator host check: what would changing hosting provider do to a Post Fiat validator's score and its seat? See README.md.
 *
 *   node check.js KEY [--provider NAME | new] [--country NAME | new | stay] [--round 34 | 36 | 37] [--latest]
 *   node check.js --caps [--latest]       how many validators fit the hosting caps proposed for the new chain
 *   node check.js --list [--latest]       the providers and countries of a round, with their counts
 *
 * "new" is a provider or country that no validator in the round uses. Without --provider it tries "new" and keeps the country.
 * --latest reads the newest finished round from the public scoring service. Nothing else goes online, and no key is ever sent.
 * Exit code: 0 answered, 1 no preview possible for this key, 2 wrong usage, 3 could not read the round.
 *
 * index.html carries this same file.
 */
const HostCheck = (() => {
  const GUIDE = "https://postfiat.org/validator-setup/";
  const SERVICE = "https://scoring-testnet.postfiat.org/api/scoring/rounds";
  const GATEWAY = "https://gateway.pinata.cloud/ipfs";
  const FILES = { evidence: "inputs/validator_evidence.json", scores: "outputs/validator_scores.json", finals: "outputs/final_scores.json",
    list: "outputs/selected_unl.json", previous: "inputs/previous_unl.json", manifest: "runtime/execution_manifest.json" };
  const NEW = "new", STAY = "stay";

  // --- The team's rules, from postfiatorg/dynamic-unl-scoring, scoring_service/services. compare.py checks each against their own code.

  const NOISE = new Set(["as", "asn", "inc", "llc", "ltd", "gmbh", "ag", "sa", "srl", "bv", "co", "corp", "corporation", "company", "holdings"]);
  const FAMILIES = [["hetzner", ["hetzner"]], ["vultr", ["vultr", "constant"]], ["akamai", ["akamai", "linode"]]];

  /** provider_families.py: the provider family behind a registered network name. */
  function family(name) {
    if (!name) return null;
    let text = name.trim().replace(/,\s*[A-Za-z]{2}$/, "");
    const dash = text.indexOf(" - ");
    if (dash >= 0) text = text.slice(dash + 3);
    const words = text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").split(" ").map((w) => w.replace(/\p{Nd}+$/u, "")).filter((w) => w && !NOISE.has(w));
    if (!words.length) return name.trim().toLowerCase();
    return FAMILIES.find(([, needles]) => needles.some((n) => words.includes(n)))?.[0] ?? words.join(" ");
  }

  /** diversity_formula.py: the hosting score, from how many located validators share the country and the provider. */
  function hosting(country, provider, located, p) {
    const others = located - 1;
    const alone = (n) => (n === null ? p.unknown_axis_points : p.axis_points);
    if (others < 1) return alone(country) + alone(provider);
    const axis = (n) => (n === null ? p.unknown_axis_points * others : Math.max(0, p.axis_points * others - p.axis_penalty * (n - 1)));
    return Math.floor((2 * (axis(country) + axis(provider)) + others) / (2 * others));
  }

  /** score_formula.py: the final score. */
  function final(v, diversity, { weights: w, consensus_gate_margin: margin }) {
    const sum = w.consensus * v.consensus + w.reliability * v.reliability + w.software * v.software + w.diversity * diversity + w.identity * v.identity;
    return Math.min(Math.floor(sum / 100), v.consensus + margin);
  }

  const ranked = (a, b) => b.score - a.score || (a.key < b.key ? -1 : a.key > b.key ? 1 : 0);

  /** unl_selector.py: the trusted list. A validator without a seat must beat the weakest seat by min_score_gap. */
  function select(scores, previous, { score_cutoff: cutoff, max_size: size, min_score_gap: gap }) {
    const fit = scores.filter((v) => v.score >= cutoff).sort(ranked);
    if (!previous.length) return fit.slice(0, size).map((v) => v.key);
    const had = new Set(previous);
    const list = fit.filter((v) => had.has(v.key)).slice(0, size);
    let open = size - list.length;
    for (const v of fit.filter((x) => !had.has(x.key))) {
      if (open > 0) { list.push(v); open -= 1; continue; }
      const weakest = list.reduce((a, b) => (b.score < a.score || (b.score === a.score && b.key < a.key) ? b : a));
      if (v.score >= weakest.score + gap) list.splice(list.indexOf(weakest), 1, v);
    }
    return list.sort(ranked).map((v) => v.key);
  }

  // --- A round, and one validator moved in it

  const count = (values) => values.reduce((m, v) => (v === null ? m : m.set(v, (m.get(v) || 0) + 1)), new Map());

  /** Scores every validator and picks the list again. `move` is { key, provider, country }: a family and a country name. */
  function run(round, move) {
    const homes = round.validators.map((v) => (move && v.key === move.key ? { provider: move.provider, country: move.country } : { provider: family(v.provider), country: v.country }));
    const providers = count(homes.map((h) => h.provider)), countries = count(homes.map((h) => h.country));
    const located = homes.filter((h) => h.provider !== null).length;
    const rows = new Map(round.validators.map((v, i) => {
      const { provider, country } = homes[i];
      const sharing = { provider: provider === null ? null : providers.get(provider), country: country === null ? null : countries.get(country) };
      const diversity = hosting(sharing.country, sharing.provider, located, round.settings.diversity);
      return [v.key, { ...homes[i], sharing, diversity, score: final(v, diversity, round.settings.score) }];
    }));
    return { rows, located, list: select([...rows].map(([key, r]) => ({ key, score: r.score })), round.previous, round.settings.selector) };
  }

  /** Our result without any move must be the published one, or no preview is given. */
  function verify(round) {
    const { rows, list } = run(round);
    const wrong = round.validators.filter((v) => rows.get(v.key).diversity !== v.diversity || rows.get(v.key).score !== v.final).length;
    const same = list.length === round.list.length && list.every((k, i) => k === round.list[i]);
    return { ok: !wrong && same, scores: round.validators.length - wrong, of: round.validators.length, same };
  }

  // Names no validator uses. No registered name or country can equal them.
  const place = (want, now, unused) => (want === STAY ? now : want === NEW ? unused : want);

  function preview(round, key, { provider = NEW, country = STAY } = {}) {
    const v = round.validators.find((x) => x.key === key);
    if (!v) return { state: "unknown" };
    const before = run(round), was = before.rows.get(key);
    if (was.provider === null || was.country === null) return { state: "hidden", was };
    const home = { provider: place(provider, was.provider, "(a provider nobody uses)"), country: place(country, was.country, "(a country nobody uses)") };
    const after = run(round, { key, ...home }), is = after.rows.get(key);
    const seat = (r) => r.list.indexOf(key) + 1;
    return { state: "ok", moved: home.provider !== was.provider || home.country !== was.country, was, is, seatWas: seat(before), seatIs: seat(after),
      weakest: Math.min(...before.list.map((k) => before.rows.get(k).score)), out: before.list.filter((k) => !after.list.includes(k)).length };
  }

  const reached = new WeakMap();
  /** Everyone without a seat, moved one at a time to a provider nobody uses: how many win one, and how many different seats that is.
   *  With `both`, to a country nobody uses as well. */
  function reach(round, both = false) {
    if (!both && reached.has(round)) return reached.get(round);
    const { rows, list } = run(round), seats = new Set();
    const without = round.validators.filter((v) => !list.includes(v.key));
    const seen = without.filter((v) => rows.get(v.key).provider !== null && rows.get(v.key).country !== null);
    let win = 0;
    for (const { key } of seen) {
      const now = run(round, { key, provider: "(a provider nobody uses)", country: both ? "(a country nobody uses)" : rows.get(key).country }).list;
      if (!now.includes(key)) continue;
      win += 1;
      seats.add(list.filter((k) => !now.includes(k)).join());
    }
    const out = { without: without.length, seen: seen.length, win, seats: seats.size };
    if (!both) reached.set(round, out);
    return out;
  }

  // --- The caps proposed for the new chain: docs/architecture/launch-topology-thresholds.md in postfiatorg/postfiatl1v2, sections 2.1 and 2.2

  /** For a list of n: at most n minus the four-fifths quorum per provider, a third per country, and at least 4 countries. */
  const caps = (n) => ({ provider: n - Math.ceil((4 * n) / 5), country: Math.floor(n / 3), countries: 4 });

  /** The most validators that fit under the caps for a list of n: a maximum flow from providers to countries. */
  function most(pairs, cap) {
    const left = new Map(), add = (a, b, n) => { left.set(a, left.get(a) || new Map()); left.get(a).set(b, (left.get(a).get(b) || 0) + n); };
    for (const [p] of count(pairs.map(([x]) => x))) add("from", `p ${p}`, cap.provider);
    for (const [c] of count(pairs.map(([, x]) => x))) add(`c ${c}`, "to", cap.country);
    for (const [p, c] of pairs) add(`p ${p}`, `c ${c}`, 1);
    for (let total = 0; ; total += 1) {
      const by = new Map([["from", null]]), queue = ["from"];
      while (queue.length && !by.has("to")) {
        const a = queue.shift();
        for (const [b, n] of left.get(a) || []) if (n > 0 && !by.has(b)) { by.set(b, a); queue.push(b); }
      }
      if (!by.has("to")) return total;
      for (let b = "to"; by.get(b) !== null; b = by.get(b)) { add(by.get(b), b, -1); add(b, by.get(b), 1); }
    }
  }

  /** The largest list the round's validators could fill without breaking the proposed provider and country caps. */
  function fit(round) {
    const { rows } = run(round);
    const pairs = [...rows.values()].filter((r) => r.provider !== null && r.country !== null).map((r) => [r.provider, r.country]);
    const sizes = [...count(pairs.map(([, c]) => c)).values()].sort((a, b) => b - a);
    let largest = 0;
    for (let n = 12; n <= pairs.length; n += 1) {
      const cap = caps(n), three = sizes.slice(0, cap.countries - 1).reduce((s, x) => s + Math.min(x, cap.country), 0);
      if (most(pairs, cap) >= n && three < n) largest = n; // three countries alone cannot fill it, so it has at least four
    }
    return { largest, of: round.validators.length, hidden: round.validators.length - pairs.length };
  }

  // --- Reading a round

  const PERSONS = new Set([58087, 207695]); // networks registered under a person's name

  /** Keeps only what the rules need. Domains, IP addresses and the model's written reasons are dropped. */
  function cut(raw) {
    const code = raw.manifest.code;
    if (!code?.score_formula || !code?.diversity_formula) throw new Error("That round is older than the scoring formula this tool uses.");
    const scores = new Map((raw.scores.validator_scores || raw.scores.scores || raw.scores).map((s) => [s.master_key, s]));
    const finals = new Map(raw.finals.scores.map((s) => [s.master_key, s]));
    return {
      round: raw.round, finished: raw.finished, bundle: raw.bundle,
      settings: { selector: code.selector.parameters, score: code.score_formula.parameters, diversity: code.diversity_formula.parameters },
      previous: raw.previous.previous_unl || [], list: raw.list.unl,
      validators: raw.evidence.validators.map((v) => {
        const s = scores.get(v.master_key), f = finals.get(v.master_key), asn = v.asn?.asn ?? null;
        // Some networks are registered under a person's name. The number says the same thing to the rules: a family of its own.
        const provider = PERSONS.has(asn) || /\btrading as\b/i.test(v.asn?.as_name || "") ? `AS${asn}` : v.asn?.as_name ?? null;
        return { key: v.master_key, provider, asn, country: v.geolocation?.country ?? null, consensus: s.consensus, reliability: s.reliability,
          software: s.software, identity: s.identity, diversity: f.diversity, final: f.final_score };
      }),
    };
  }

  async function json(url) {
    let answer;
    try { answer = await fetch(url, { signal: AbortSignal.timeout(30000), credentials: "omit", referrerPolicy: "no-referrer" }); } catch { throw new Error(`Could not reach ${new URL(url).host}. Try again in a minute.`); }
    if (!answer.ok) throw new Error(`${new URL(url).host} answered ${answer.status}. Try again in a minute.`);
    return answer.json();
  }

  /** `base` holds the round's files: the scoring service, or the round's own bundle on IPFS. */
  async function read(base, about) {
    const names = Object.keys(FILES), files = await Promise.all(names.map((n) => json(`${base}/${FILES[n]}`)));
    const round = cut({ ...about, ...Object.fromEntries(names.map((n, i) => [n, files[i]])) });
    if (!verify(round).ok) throw new Error(`Round ${round.round} does not come out as published with the rules in this tool. They may have changed, so no preview is given.`);
    return round;
  }

  async function latest() {
    const { rounds } = await json(`${SERVICE}?limit=10`);
    const r = rounds.find((x) => x.status === "COMPLETE" && x.final_bundle_cid && !x.override_type);
    if (!r) throw new Error("No finished round found.");
    return read(`${SERVICE}/${r.round_number}`, { round: r.round_number, finished: r.completed_at.slice(0, 10), bundle: r.final_bundle_cid });
  }

  async function bundle(cid) {
    if (!/^(Qm[1-9A-HJ-NP-Za-km-z]{44}|b[a-z2-7]{58})$/.test(cid)) throw new Error("That is not a bundle ID. It starts with Qm and has 46 characters.");
    const about = await json(`${GATEWAY}/${cid}/bundle.json`);
    if (about.package_kind !== "final" || about.network !== "testnet") throw new Error("That bundle is not a finished testnet round. Use the final bundle's ID, not the input package's.");
    return read(`${GATEWAY}/${cid}`, { round: about.round_number, finished: about.published_at.slice(0, 10), bundle: cid });
  }

  // --- Words. The page and the command print the same ones.

  const BRANDS = { vultr: "Vultr (The Constant Company)", hetzner: "Hetzner", akamai: "Akamai (Linode)" };
  const many = (n, one, more = `${one}s`) => `${n} ${n === 1 ? one : more}`;

  /** The round's providers and countries, most crowded first. */
  function options(round) {
    const label = new Map();
    for (const v of round.validators) if (v.provider && !label.has(family(v.provider))) label.set(family(v.provider), v.provider.trim().replace(/,\s*[A-Za-z]{2}$/, "").replace(/^.*? - /, ""));
    const { rows } = run(round), all = [...rows.values()];
    const sorted = (field, name) => [...count(all.map((r) => r[field]))].map(([value, n]) => ({ value, n, label: name(value) })).sort((a, b) => b.n - a.n || (a.label < b.label ? -1 : 1));
    return { provider: sorted("provider", (f) => BRANDS[f] || label.get(f)), country: sorted("country", (c) => c) };
  }

  const others = (n, what) => (n === 1 ? `nobody else on that ${what}` : `${many(n - 1, "other validator")} ${what === "country" ? "in" : "on"} it`);

  /** What a preview means, as { level, headline, table, notes }. */
  function explain(round, key, want = {}, earlier = []) {
    const p = preview(round, key, want), name = `round ${round.round}`;
    if (p.state === "unknown") return { level: "unknown", headline: `No validator with that key was scored in ${name}.`, table: [], notes: ["Use the master public key. It starts with nH, and the explorer lists it."] };
    if (p.state === "hidden") return { level: "fix", headline: "Become visible first.", table: [],
      notes: [`In ${name} the network could not see where this validator is hosted, so it got ${p.was.diversity} of 100 for hosting. A move can't be previewed from an unknown start.`,
        `The setup guide explains how to become visible, also without showing your own address: ${GUIDE} (section "Endpoint Visibility and Your Diversity Score").`] };
    const { max_size: size, min_score_gap: gap } = round.settings.selector, r = reach(round);
    const headline = !p.moved ? "That is where it is now. Pick another provider or country."
      : p.seatIs && !p.seatWas ? `On its own, this move would have won a seat in ${name}.`
      : p.seatIs ? `It had a seat in ${name} and would have kept it.`
      : p.seatWas ? `This move would have cost it the seat it had in ${name}.`
      : `This move would not have won a seat in ${name}.`;
    const row = (what, a, b) => [what, String(a), String(b)];
    const table = [
      row("Others on the same provider", p.was.sharing.provider - 1, p.is.sharing.provider - 1),
      row("Others in the same country", p.was.sharing.country - 1, p.is.sharing.country - 1),
      row("Hosting score, out of 100", p.was.diversity, p.is.diversity),
      row("Final score, out of 100", p.was.score, p.is.score),
      row(`Seat, out of ${size}`, p.seatWas ? `yes, place ${p.seatWas}` : "no", p.seatIs ? `yes, place ${p.seatIs}` : "no"),
    ];
    const notes = [];
    if (p.seatWas && !p.seatIs) notes.push("Another validator would have taken the seat.");
    else if (!p.seatIs) notes.push(`The weakest seat had ${p.weakest}. A validator without a seat needs at least ${gap} points more than the weakest one, unless a seat is empty.`);
    notes.push(`Others can move too. In ${name}, ${r.win ? `${r.win} of the ${r.seen} visible validators without a seat could each have won one by changing provider alone, and ${r.seats === 1 ? "it was the same single seat for all of them" : `only ${r.seats} different seats were in reach`}`
      : `none of the ${r.seen} visible validators without a seat could have won one by changing provider alone`}.`);
    for (const old of earlier) {
      const q = preview(old, key, want);
      if (q.state === "ok" && p.moved) notes.push(`The same move in round ${old.round}: score ${q.was.score} to ${q.is.score}, ${q.seatWas ? (q.seatIs ? "seat kept" : "seat lost") : q.seatIs ? "seat won" : "no seat"}.`);
    }
    notes.push(`This replays ${name} with one validator moved and everything else as it was. The next round is scored fresh, and the other scores can change.`);
    notes.push("Downtime during a move can cost more than the move gains: agreeing with the network is half the score, hosting is a tenth.");
    notes.push("Your host is the address the network sees. If a relay stands in front of your validator, the relay's host is the one that counts.");
    return { level: p.seatIs && !p.seatWas && p.moved ? "ok" : p.seatWas && !p.seatIs ? "fix" : "unknown", headline, table, notes };
  }

  /** The caps, for the whole round. Never for one validator. */
  function capsText(rounds) {
    return [...rounds.map((round) => { const f = fit(round); return `Round ${round.round}: a list of up to ${f.largest} of the ${f.of} validators fits. ${many(f.hidden, "validator")} had no visible host and ${f.hidden === 1 ? "is" : "are"} left out.`; }),
      "The caps are a proposal of 1 September 2026 and have not been adopted: at most a fifth of a list on one provider, a third in one country, and at least 4 countries.",
      "They say nothing about who runs a validator. Two validators with the same owner count as two here."];
  }

  return { family, hosting, final, select, run, verify, preview, reach, caps, most, fit, cut, latest, bundle, options, explain, capsText, FILES, SERVICE, GUIDE, NEW, STAY };
})();

if (typeof module !== "undefined") module.exports = HostCheck;
if (typeof require === "function" && typeof module !== "undefined" && require.main === module) (async () => {
  const usage = (why) => { console.error(`${why}\n\nnode check.js KEY [--provider NAME | new] [--country NAME | new | stay] [--round 34 | 36 | 37] [--latest]\nnode check.js --caps [--latest]\nnode check.js --list [--latest]`); process.exit(2); };
  const flags = {}, keys = [];
  for (let i = 2, a = process.argv; i < a.length; i += 1) {
    if (["--provider", "--country", "--round"].includes(a[i])) { if (a[i + 1] === undefined) usage(`${a[i]} needs a value.`); flags[a[i].slice(2)] = a[i += 1]; }
    else if (["--latest", "--caps", "--list"].includes(a[i])) flags[a[i].slice(2)] = true;
    else if (a[i].startsWith("--")) usage(`I don't know ${a[i]}.`);
    else keys.push(a[i]);
  }
  const { join } = require("node:path"), saved = [37, 36, 34].map((n) => require(join(__dirname, "rounds", `${n}.json`)));
  if (flags.latest && flags.round) usage("Use --latest or --round, not both.");
  let round = saved.find((r) => String(r.round) === (flags.round || "37"));
  if (!round) usage("The saved rounds are 34, 36 and 37.");
  if (flags.latest) try { round = await HostCheck.latest(); } catch (e) { console.error(e.message); process.exit(3); }
  if (flags.caps) return console.log(HostCheck.capsText(flags.latest && round.round !== 37 ? [round, ...saved] : saved).join("\n"));
  const opts = HostCheck.options(round);
  if (flags.list) return console.log(["provider", "country"].map((f) => [`${f === "provider" ? "Providers" : "Countries"} in round ${round.round}`, ...opts[f].map((o) => `${String(o.n).padStart(4)}  ${o.label}`)].join("\n")).join("\n\n"));
  if (keys.length !== 1) usage("Give one validator key.");
  /** A typed name must match exactly one name in the round, so that a crowded provider is never taken for an unused one. */
  const pick = (field, typed, fallback) => {
    if (!typed) return fallback;
    if ([HostCheck.NEW, HostCheck.STAY].includes(typed.toLowerCase())) return typed.toLowerCase();
    const words = (s) => s.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean), want = words(typed);
    const all = new Map(opts[field].map((o) => [o.value, words(`${o.label} ${o.value} ${field === "provider" ? round.validators.filter((v) => HostCheck.family(v.provider) === o.value).map((v) => v.provider).join(" ") : ""}`)]));
    const hits = opts[field].filter((o) => want.length && want.every((w) => all.get(o.value).includes(w)));
    if (hits.length === 1) return hits[0].value;
    return usage(hits.length ? `"${typed}" fits more than one ${field}: ${hits.map((o) => o.label).join("; ")}.` : `"${typed}" matches no ${field} name in round ${round.round}. It may be listed under another name. Check --list, and use --${field} new only if it really is not there.`);
  };
  const want = { provider: pick("provider", flags.provider, HostCheck.NEW), country: pick("country", flags.country, HostCheck.STAY) };
  const said = HostCheck.explain(round, keys[0], want, saved.filter((r) => r.round < round.round));
  const name = (field, value) => (value === "new" ? `a ${field} nobody else uses` : value === "stay" ? `the same ${field}` : opts[field].find((o) => o.value === value).label);
  console.log([`Round ${round.round}, finished ${round.finished}. Move to: ${name("provider", want.provider)}, ${name("country", want.country)}.`, "", said.headline,
    ...(said.table.length ? ["", `${"".padEnd(30)}${"now".padEnd(16)}after the move`, ...said.table.map(([w, a, b]) => `${w.padEnd(30)}${a.padEnd(16)}${b}`)] : []), "", ...said.notes.map((n) => `- ${n}`)].join("\n"));
  process.exitCode = said.table.length ? 0 : 1;
})();
