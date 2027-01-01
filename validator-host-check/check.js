#!/usr/bin/env node
"use strict";
/*
 * Validator move planner: what does a server move cost a Post Fiat validator, and has the scoring noticed it? See README.md.
 *
 *   node check.js KEY [--provider NAME | new] [--country NAME | new | stay] [--round 34 | 36 | 37 | 38] [--latest]
 *                                         before a move: score and seat while you are not seen, and after your old address is cleared
 *   node check.js KEY --old ADDRESS --new ADDRESS
 *                                         after a move: which case you are in, from the newest round's own address checks
 *   node check.js --when                  when the scoring asks the addresses
 *   node check.js --caps [--latest]       how many validators fit the hosting caps proposed for the new chain
 *   node check.js --list [--latest]       the providers and countries of a round, with their counts
 *
 * "new" is a provider or country that no validator in the round uses. Without --provider it tries "new" and keeps the country.
 * --latest and --old/--new find the newest round on the ledger and read its files from an IPFS gateway. That needs Node 22 or newer.
 * Nothing else goes online, and no key or address is ever sent or printed back.
 * Exit code: 0 answered (with --old and --new: seen at the new address), 1 no preview possible for this key (or not seen at the new address),
 * 2 wrong usage, 3 the newest round could not be read. With --latest the answer then comes from saved round 38, and says so.
 *
 * index.html carries this same file.
 */
const HostCheck = (() => {
  const GUIDE = "https://postfiat.org/validator-setup/";
  const AUDIT = "https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/peerport-audit";
  const PLAN = "https://github.com/jjlica12-creator/postfiat-validator-tools/tree/main/maint-window-plan";
  const LEDGER = "wss://ws-archive.testnet.postfiat.org"; // it has every round. The network's other socket keeps about three days.
  const SCORER = "rsm4H6JbPGB7o9P5mVQZxhzKBXs2iv88cn"; // the scoring's own account: foundation_publisher_address in its public /api/scoring/config
  const GATEWAY = "https://gateway.pinata.cloud/ipfs";
  const FILES = { evidence: "inputs/validator_evidence.json", scores: "outputs/validator_scores.json", finals: "outputs/final_scores.json",
    list: "outputs/selected_unl.json", previous: "inputs/previous_unl.json", manifest: "runtime/execution_manifest.json" };
  const CHECKS = { probes: "raw/crawl_probes.json", nodes: "raw/vhs_topology.json" };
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
  const UNUSED = { provider: "(a provider nobody uses)", country: "(a country nobody uses)" };
  const place = (want, now, unused) => (want === STAY ? now : want === NEW ? unused : want);

  /** A move takes two rounds. The first does not see the validator. The second does, once its old address is cleared, and starts from the list the first one gave. */
  function path(round, key, home) {
    const unseen = run(round, { key, provider: null, country: null });
    return { unseen, after: run({ ...round, previous: unseen.list }, { key, ...home }) };
  }

  function preview(round, key, { provider = NEW, country = STAY } = {}) {
    const v = round.validators.find((x) => x.key === key);
    if (!v) return { state: "unknown" };
    const before = run(round), was = before.rows.get(key);
    if (was.provider === null || was.country === null) return { state: "hidden", was };
    const home = { provider: place(provider, was.provider, UNUSED.provider), country: place(country, was.country, UNUSED.country) };
    const { unseen, after } = path(round, key, home), seat = (r) => r.list.indexOf(key) + 1;
    return { state: "ok", moved: home.provider !== was.provider || home.country !== was.country, was, not: unseen.rows.get(key), is: after.rows.get(key),
      seatWas: seat(before), seatNot: seat(unseen), seatIs: seat(after), weakest: Math.min(...unseen.list.map((k) => after.rows.get(k).score)) };
  }

  const reached = new WeakMap();
  /** Everyone without a seat, moved one at a time to a provider nobody uses: how many have one after the two rounds, and how many different seats that is. */
  function reach(round) {
    if (reached.has(round)) return reached.get(round);
    const { rows, list } = run(round), seats = new Set();
    const without = round.validators.filter((v) => !list.includes(v.key));
    const seen = without.filter((v) => rows.get(v.key).provider !== null && rows.get(v.key).country !== null);
    let win = 0;
    for (const { key } of seen) {
      const { unseen, after } = path(round, key, { provider: UNUSED.provider, country: rows.get(key).country });
      if (!after.list.includes(key)) continue;
      win += 1;
      seats.add(unseen.list.filter((k) => !after.list.includes(k)).join());
    }
    reached.set(round, { without: without.length, seen: seen.length, win, seats: seats.size });
    return reached.get(round);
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

  // --- The address checks of a round: which address was asked, and which key it named

  // Blocks that are not public. The scoring asks no address in them: canonical_public_ipv4 in scoring_service/clients/crawl.py.
  const CLOSED = ["0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24", "192.168.0.0/16",
    "198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/3"];
  const number = (dots) => dots.split(".").reduce((n, part) => n * 256 + Number(part), 0);

  /** The one spelling of a public IPv4 address the scoring uses, or null. */
  function address(text) {
    const dots = String(text ?? "").replace(/^::ffff:(?=[\d.]+$)/i, "");
    if (!/^(0|[1-9]\d{0,2})(\.(0|[1-9]\d{0,2})){3}$/.test(dots) || dots.split(".").some((part) => part > 255)) return null;
    const inside = (block) => { const [from, bits] = block.split("/"), size = 2 ** (32 - bits); return Math.floor(number(dots) / size) === Math.floor(number(from) / size); };
    return CLOSED.some(inside) ? null : dots;
  }

  /** Every address the round asked, once, with the key it named or null. Older rounds list an address twice. */
  const answers = (probes) => probes.reduce((m, p) => m.set(p.ip, m.get(p.ip) || p.pubkey_validator || null), new Map());
  const naming = (asked, key) => [...asked].filter(([, named]) => named === key).map(([ip]) => ip);

  /** What the round's files say about addresses. It stays in memory: it is never saved, and no word of the page is made from an address.
   *  The published scores say nothing about these two files, so a cut or empty one must not pass for "no address answered". */
  function checks(raw) {
    const nodes = raw.nodes?.nodes;
    if (!Array.isArray(raw.probes) || !Array.isArray(nodes)) throw new Error("The round's address checks are not complete. Try again in a minute.");
    const asked = answers(raw.probes), seen = new Map(raw.evidence.validators.map((v) => [v.master_key, v.ip]));
    if (!nodes.length || ![...seen.values()].some(Boolean) || [...seen].some(([key, ip]) => ip && asked.get(ip) !== key)) throw new Error("The round's address checks do not fit its list of validators, so I can't use them.");
    const found = [...seen.values()].filter(Boolean).length; // round 35 found 1 of 58. Every other round since 29 found two thirds or more.
    if (2 * found < seen.size) throw new Error(`Round ${raw.round} found the address of only ${found} of its ${seen.size} validators, so its own address check went wrong.`);
    return { asked, seen, listed: new Set(nodes.map((n) => address(n.ip))), at: raw.frozen };
  }

  /** Which case a validator is in after a move. `old` and `now` are the two addresses its operator typed. The answer holds no address. */
  function diagnose({ checks: { asked, seen, listed } }, key, old, now) {
    if (!seen.has(key)) return { state: "unknown" };
    const at = seen.get(key), named = naming(asked, key), more = { named: named.length, now: named.includes(now), old: named.includes(old), asked: asked.has(now) };
    if (at) return { state: at === now ? "seen" : at === old ? "old" : "neither", ...more };
    if (named.length > 1) return { state: "several", ...more };
    if (named.length === 1 && named[0] === now) return { state: "moved", ...more, onFile: asked.has(old), listed: listed.has(old) }; // the scoring ignores a lone answer only when it has another address on file
    return { state: named.length ? "other" : "none", ...more };
  }

  async function json(url) {
    let answer;
    try { answer = await fetch(url, { signal: AbortSignal.timeout(30000), credentials: "omit", referrerPolicy: "no-referrer" }); } catch { throw new Error(`Could not reach ${new URL(url).host}. Try again in a minute.`); }
    if (!answer.ok) throw new Error(`${new URL(url).host} answered ${answer.status}. Try again in a minute.`);
    try { return await answer.json(); } catch { throw new Error(`${new URL(url).host} sent a file that is cut short or damaged. Try again in a minute.`); }
  }

  /** `base` holds the round's files: its own bundle on IPFS. `all` names the ones to read. */
  async function read(base, about, all) {
    const names = Object.keys(all), files = await Promise.all(names.map((n) => json(`${base}/${all[n]}`)));
    const raw = { ...about, ...Object.fromEntries(names.map((n, i) => [n, files[i]])) }, found = raw.probes && { checks: checks(raw) }, round = cut(raw);
    if (!verify(round).ok) throw new Error(`Round ${round.round} does not come out as published with the rules in this tool. They may have changed, so no preview is given.`);
    return { ...round, ...found };
  }

  /** The newest round in one answer of the ledger. Anyone can write to the scoring's account, so only messages sent BY it count. */
  function announced(entries) {
    const text = (hex) => new TextDecoder().decode(Uint8Array.from((hex || "").match(/../g) || [], (two) => parseInt(two, 16)));
    const rounds = entries.filter(({ tx, meta, validated }) => tx?.Account === SCORER && validated === true && meta?.TransactionResult === "tesSUCCESS")
      .flatMap(({ tx }) => tx.Memos || []).filter(({ Memo }) => text(Memo.MemoType) === "pf_dynamic_unl").map(({ Memo }) => JSON.parse(text(Memo.MemoData)));
    return rounds.sort((a, b) => b.round_number - a.round_number)[0];
  }

  /** Asks the ledger for the scoring's newest round: its number and its bundle ID. */
  function ledger(wait = 12000) {
    return new Promise((done, fail) => {
      if (typeof WebSocket === "undefined") return void fail(new Error("Reading the ledger needs Node 22 or newer."));
      const socket = new WebSocket(LEDGER), end = (how, what) => { clearTimeout(late); how(what); socket.close(); };
      const late = setTimeout(() => end(fail, new Error("The ledger did not answer.")), wait);
      const ask = (marker) => socket.send(JSON.stringify({ id: 1, command: "account_tx", account: SCORER, limit: 100, ledger_index_min: -1, ledger_index_max: -1, marker }));
      let pages = 0;
      socket.onopen = () => ask();
      socket.onerror = socket.onclose = () => end(fail, new Error("Could not reach the ledger."));
      socket.onmessage = ({ data }) => {
        try {
          const { result } = JSON.parse(data), found = announced(result.transactions);
          if (found) return end(done, found);
          if (!result.marker || (pages += 1) === 5) return end(fail, new Error("No round of the scoring is among the newest messages on the ledger."));
          ask(result.marker);
        } catch { end(fail, new Error("The ledger's answer could not be read.")); }
      };
    });
  }

  /** The newest round, with its address checks. No other round has them, so no other round can answer about a move.
   *  `have` is a round it returned before: its files are not read twice. `least` is the newest saved round's number. */
  async function newest(least, have) {
    const found = await ledger().catch(() => ledger()); // the archive is slow now and then
    if (!(found.round_number >= least)) throw new Error("The ledger only shows rounds older than the saved one.");
    if (have?.checks && have.bundle === found.final_bundle_cid) return have;
    const round = await bundle(found.final_bundle_cid, { ...FILES, ...CHECKS });
    if (round.round !== found.round_number) throw new Error("The ledger and the file name different rounds.");
    return round;
  }

  async function bundle(cid, all = FILES) {
    if (!/^(Qm[1-9A-HJ-NP-Za-km-z]{44}|b[a-z2-7]{58})$/.test(cid)) throw new Error("That is not a bundle ID. It starts with Qm and has 46 characters.");
    const about = await json(`${GATEWAY}/${cid}/bundle.json`);
    if (about.package_kind !== "final" || about.network !== "testnet") throw new Error("That bundle is not a finished testnet round. Use the final bundle's ID, not the input package's.");
    return read(`${GATEWAY}/${cid}`, { round: about.round_number, finished: about.published_at.slice(0, 10), bundle: cid, frozen: about.input_package.frozen_at }, all);
  }

  // --- Words. The page and the command print the same ones.

  const BRANDS = { vultr: "Vultr (The Constant Company)", hetzner: "Hetzner", akamai: "Akamai (Linode)" };
  const many = (n, one, more = `${one}s`) => `${n} ${n === 1 ? one : more}`;
  const day = (iso) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

  /** The team's rule, for the page and the command. page.html holds the same words. */
  const RULE = "Post Fiat's weekly scoring keeps one address for each validator it has seen. Since 8 December 2026 it ignores that validator at any other address. At a new address, including a new relay's, yours counts as having no visible host: it gets 20 of 100 for hosting and can lose its seat. That lasts until the Post Fiat team clears the old address by hand and another round has run. If no round has ever seen yours, there is no address to clear and this does not apply.";
  const TWICE = "Never run one validator key on two servers. Stop the old one before the new one starts.";
  const PRIVATELY = "tell the Post Fiat team privately";
  const SWAPPED = "Check that you did not swap the two.";

  /** The round's providers and countries, most crowded first. */
  function options(round) {
    const label = new Map();
    for (const v of round.validators) if (v.provider && !label.has(family(v.provider))) label.set(family(v.provider), v.provider.trim().replace(/,\s*[A-Za-z]{2}$/, "").replace(/^.*? - /, ""));
    const { rows } = run(round), all = [...rows.values()];
    const sorted = (field, name) => [...count(all.map((r) => r[field]))].map(([value, n]) => ({ value, n, label: name(value) })).sort((a, b) => b.n - a.n || (a.label < b.label ? -1 : 1));
    return { provider: sorted("provider", (f) => BRANDS[f] || label.get(f)), country: sorted("country", (c) => c) };
  }

  /** The seat over the two rounds: what it is called, the sentence, and the colour of the card. */
  const SEATS = {
    kept: ["seat kept", "You would keep the seat, also in the round that does not see you.", "ok"],
    later: ["seat kept, then lost", "You would keep the seat in the round that does not see you, and lose it in the round after your old address is cleared.", "fix"],
    back: ["seat lost, then won back", "You would lose the seat in the round that does not see you, and win it back in the round after your old address is cleared.", "unknown"],
    lost: ["seat lost", "You would lose the seat in the round that does not see you, and this move would not win it back.", "fix"],
    won: ["seat won", "You would win a seat in the round after your old address is cleared, not in the one that does not see you.", "ok"],
    none: ["no seat", "This move would not win a seat.", "unknown"],
  };
  const seats = (p) => SEATS[p.seatWas ? (p.seatNot ? (p.seatIs ? "kept" : "later") : p.seatIs ? "back" : "lost") : p.seatIs ? "won" : "none"];

  /** What a preview means, as { level, headline, columns, table, notes }. */
  function explain(round, key, want = {}, earlier = []) {
    const p = preview(round, key, want), name = `round ${round.round}`;
    if (p.state === "unknown") return { level: "unknown", headline: `No validator with that key was scored in ${name}.`, table: [], notes: ["Use the master public key. It starts with nH, and the explorer lists it."] };
    const guide = `${GUIDE} (section "Endpoint Visibility and Your Diversity Score")`;
    const before = p.state === "hidden" && earlier.find((r) => r.validators.some((v) => v.key === key && v.provider !== null)), named = p.state === "hidden" && round.checks ? naming(round.checks.asked, key).length : 0;
    if (before || named) return { level: "fix", headline: `${name[0].toUpperCase()}${name.slice(1)} did not see this validator, but ${named ? `${many(named, "address", "addresses")} answered with its key` : "an earlier round did"}.`, table: [],
      notes: [`${named ? "The scoring did not accept that" : `Round ${before.round} saw its host`}. In ${name} the validator got ${p.was.diversity} of 100 for hosting and ${p.was.score} points${round.list.includes(key) ? "" : ", without a seat"}. A move can't be previewed from an unknown start.`,
        "If you moved it, the old address is probably still on file, and becoming visible is not enough. Use the check for after a move: it says which case you are in.",
        `If you did not move it, its server has to answer with its key: ${guide}. If it does, ${PRIVATELY}.`] };
    if (p.state === "hidden") return { level: "fix", headline: "Become visible first.", table: [],
      notes: [`In ${name} the network could not see where this validator is hosted, so it got ${p.was.diversity} of 100 for hosting. A move can't be previewed from an unknown start.`,
        `The setup guide explains how to become visible, also without showing your own address: ${guide}.`] };
    const { max_size: size, min_score_gap: gap } = round.settings.selector, r = reach(round), [, headline, level] = seats(p);
    const row = (what, ...cells) => [what, ...cells.map(String)], place = (n) => (n ? `yes, place ${n}` : "no");
    const table = [
      row("Others on the same provider", p.was.sharing.provider - 1, "unknown", p.is.sharing.provider - 1),
      row("Others in the same country", p.was.sharing.country - 1, "unknown", p.is.sharing.country - 1),
      row("Hosting score, out of 100", p.was.diversity, p.not.diversity, p.is.diversity),
      row("Final score, out of 100", p.was.score, p.not.score, p.is.score),
      row(`Seat, out of ${size}`, place(p.seatWas), place(p.seatNot), place(p.seatIs)),
    ];
    const notes = ["The middle column lasts until the Post Fiat team clears your old address, however many rounds that takes. This page knows no way around it: the team's written steps ask for a round with the new address first."];
    if (!p.moved) notes.push("You picked the same provider and country. A new server there has a new address too, so the round is lost all the same.");
    if (!p.seatIs) notes.push(`By then the weakest seat has ${p.weakest}. A validator without a seat needs at least ${gap} points more than the weakest one, unless a seat is empty.`);
    notes.push(`Others can move too. In ${name}, ${r.win ? `${r.win} of the ${r.seen} visible validators without a seat could each have won one this way by changing provider alone, and ${r.seats === 1 ? "it was the same single seat for all of them" : `only ${r.seats} different seats were in reach`}`
      : `none of the ${r.seen} visible validators without a seat could have won one this way by changing provider alone`}.`);
    for (const old of earlier) {
      const q = preview(old, key, want);
      if (q.state === "ok") notes.push(`The same move in round ${old.round}: ${q.was.score} points, ${q.not.score} while not seen, then ${q.is.score}: ${seats(q)[0]}.`);
    }
    notes.push(`This replays ${name} twice with one validator changed and everyone else as they were. The real rounds are scored fresh, and the other scores can change.`);
    notes.push("Downtime during a move can cost more than the move gains: agreeing with the network is half the score, hosting is a tenth.");
    notes.push("Your host is the address the network sees. If a relay stands in front of your validator, the relay's host is the one that counts.");
    notes.push(TWICE);
    return { level, headline, columns: ["", `Round ${round.round}`, "Not seen", "Address cleared"], table, notes };
  }

  /** After a move: the answer in words, as { state, level, headline, notes, letter }. It holds no address, not even the two that were typed.
   *  Only a round with address checks answers, the one newest() read: not a saved one, and not one loaded by hand. Without one it says so, because a failed
   *  read must not look like "not seen". `failed` says why the newest round could not be read just now. */
  function tell(round, key, old, now, failed = "") {
    if (!round.checks) return { state: "unread", level: "unknown", headline: "I could not read the newest round, so I can't say whether the scoring sees you.",
      notes: [`${failed} This says nothing about your validator.`, "Only a round the scoring itself named on the ledger can answer this. The saved ones can't, and neither can one loaded by hand."] };
    const d = diagnose(round, key, old, now), name = `round ${round.round}`, v = round.validators.find((x) => x.key === key);
    const when = [`${name[0].toUpperCase()}${name.slice(1)} asked the addresses in the minutes before ${round.checks.at.slice(11, 16)} UTC on ${day(round.checks.at)}. It can't know of a move made after that.`,
      ...(failed ? [`${failed} So I could not check whether there is a newer round.`] : [])];
    const got = v && `In ${name} it got ${v.diversity} of 100 for hosting and ${v.final} points, ${round.list.includes(key) ? "with a seat" : "without a seat"}.`;
    const say = (level, headline, ...notes) => ({ state: d.state, level, headline, notes: [...notes.filter(Boolean), ...(got ? [got] : []), ...when] });
    const asked = d.asked ? "The scoring asked your new address, and it did not name your key." : "The scoring did not ask your new address: it was not on the network's list of servers.";
    const visible = `How a server shows its key: ${GUIDE} (section "Endpoint Visibility and Your Diversity Score"). Whether yours does, seen from outside: ${AUDIT}`;
    if (d.state === "unknown") return say("unknown", `No validator with that key was scored in ${name}.`, "Use the master public key. It starts with nH, and the explorer lists it.");
    if (d.state === "seen") return say("ok", `Seen: ${name} found your validator at the new address.`, `That is the address you typed as the new one. ${SWAPPED}`, d.named > 1 && `Another address named your key too. If it is your old server, stop it. If it is not yours, ${PRIVATELY}.`);
    if (d.state === "old") return say("unknown", `Not yet: ${name} still found your validator at the old address.`, `That is the address you typed as the old one. ${SWAPPED}`, d.now ? `Your new address named your key too. ${TWICE}` : asked,
      "Once the old address stops answering, the scoring does not see you until the team clears it. Check again after the first round without the old server.");
    if (d.state === "neither") return say("unknown", `Seen, but not where you say: ${name} found your validator at an address that is neither of the two you typed.`, `Check both addresses. If they are right, ${PRIVATELY}.`);
    if (d.state === "several") return say("fix", `Not seen: ${d.named === 2 ? "two" : d.named} addresses answered with your key in ${name}.`,
      d.now && d.old ? "They include both addresses you typed. Stop the old server, and anything that passes its traffic on, before the next round." : `${d.now ? "Your new address is one of them" : d.old ? "Your old address is one of them, your new one is not" : "Neither address you typed is among them"}. If one is not yours, ${PRIVATELY}.`,
      TWICE);
    if (d.state === "other") return say("fix", `Not seen: one address answered with your key in ${name}, and it is not the new one you typed.`,
      d.old ? `It is the one you typed as the old one, and the scoring has a different one on file. ${SWAPPED}` : `It is not your old one either. Check both addresses. If they are right, ${PRIVATELY}.`, asked);
    if (d.state === "none") return say("fix", `Not seen: no address answered with your key in ${name}.`, asked, visible, "If a round saw you at the old address before, answering is not enough: the team has to clear the old one too.");
    const ready = d.onFile && !d.listed;
    return { ...say("fix", `Moved and not cleared: ${name} got an answer from your new address and ignored it, because it has another one on file.`,
      ready ? "Both things the team's written steps ask for hold in that round, so you can send them the note below."
        : d.onFile ? "The team's written steps ask for the old address to be gone from the network's list of servers. In that round it was still on it. Stop the old server and check again after the next round."
        : "The scoring always asks the address on file, and it did not ask the old one you typed. So another one is on file. Check your old address.",
      ready && "I found no place that the team names for such notes. The setup guide mentions its validator Discord channel, and the scoring's code (postfiatorg/dynamic-unl-scoring on GitHub) takes issues. Both can be read by others, so leave the addresses out.",
      "Only the Post Fiat team can clear an address. The round after that stores the new one."),
    ...(ready && { letter: `Validator ${key} has moved to a new server, and round ${round.round} (${day(round.checks.at)}) left it without an address. That round's files show both things the section "Known Validator Endpoints" of ScoringOperations.md asks for: the old address is gone from the network's list (raw/vhs_topology.json), and only the new address answers with the validator's key (raw/crawl_probes.json). Please delete its row from validator_endpoints, so that the next public round stores the new address. I can send both addresses privately. Thank you.` }) };
  }

  /** When the scoring asked the addresses so far, from the rounds' start and freeze times, and the next time by that pattern. */
  function when(times, now = Date.now(), zone = undefined) {
    const DAY = 864e5, MINUTE = 6e4, ms = (iso) => Date.parse(iso), weekday = new Date(times[0].started).getUTCDay();
    const from = Math.floor(Math.min(...times.map((t) => ms(t.started) % DAY)) / MINUTE) * MINUTE, to = Math.ceil(Math.max(...times.map((t) => ms(t.frozen) % DAY)) / MINUTE) * MINUTE;
    const fit = times.filter((t) => new Date(t.started).getUTCDay() === weekday).length;
    let next = Math.floor(now / DAY) * DAY;
    while (new Date(next).getUTCDay() !== weekday || next + to <= now) next += DAY;
    const name = (t, timeZone) => new Date(t).toLocaleDateString("en-GB", { weekday: "long", timeZone }), clock = (t, timeZone) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone });
    const span = (timeZone) => `${clock(next + from, timeZone)} to ${clock(next + to, timeZone)}`;
    return [`The scoring asks each address once per round. ${fit === times.length ? `In all ${fit}` : `In ${fit} of the ${times.length}`} rounds from ${day(times[0].started)} to ${day(times.at(-1).started)} it did so on a ${name(next, "UTC")} between ${span("UTC").replace(" to ", " and ")} UTC.`,
      `By that pattern the next one is on ${name(next, "UTC")} ${day(next)}. On your clock: ${name(next + from, zone)}, ${span(zone)}. If that is less than 24 hours away, wait with a move or a planned stop until the round is over.`,
      `Be up and answering on port 2559 the whole time. No answer then can cost the seat too. This is what happened so far, not a promise: a round can also be started by hand. ${TWICE}`];
  }

  /** The caps, for the whole round. Never for one validator. */
  function capsText(rounds) {
    return [...rounds.map((round) => { const f = fit(round); return `Round ${round.round}: a list of up to ${f.largest} of the ${f.of} validators fits. ${many(f.hidden, "validator")} had no visible host and ${f.hidden === 1 ? "is" : "are"} left out.`; }),
      "The caps are a proposal of 1 September 2026 and have not been adopted: at most a fifth of a list on one provider, a third in one country, and at least 4 countries.",
      "They say nothing about who runs a validator. Two validators with the same owner count as two here."];
  }

  return { family, hosting, final, select, run, verify, path, preview, reach, caps, most, fit, cut, address, checks, diagnose, announced, ledger, newest, bundle, options, explain, tell, when, capsText,
    FILES, CHECKS, GUIDE, AUDIT, PLAN, RULE, UNUSED, LEDGER, SCORER, NEW, STAY };
})();

if (typeof module !== "undefined") module.exports = HostCheck;
if (typeof require === "function" && typeof module !== "undefined" && require.main === module) (async () => {
  const usage = (why) => { console.error(`${why}\n\nnode check.js KEY [--provider NAME | new] [--country NAME | new | stay] [--round 34 | 36 | 37 | 38] [--latest]\nnode check.js KEY --old ADDRESS --new ADDRESS\nnode check.js --when\nnode check.js --caps [--latest]\nnode check.js --list [--latest]`); process.exit(2); };
  const flags = {}, keys = [];
  for (let i = 2, a = process.argv; i < a.length; i += 1) {
    if (["--provider", "--country", "--round", "--old", "--new"].includes(a[i])) { if (a[i + 1] === undefined) usage(`${a[i]} needs a value.`); flags[a[i].slice(2)] = a[i += 1]; }
    else if (["--latest", "--caps", "--list", "--when"].includes(a[i])) flags[a[i].slice(2)] = true;
    else if (a[i].startsWith("--")) usage(`I don't know ${a[i]}.`);
    else keys.push(a[i]);
  }
  const { join } = require("node:path"), at = (name) => require(join(__dirname, "rounds", `${name}.json`)), saved = [38, 37, 36, 34].map(at);
  if (flags.when) return console.log([...HostCheck.when(at("TIMES")), `The rule to wait is from validatooor's maint-window-plan: ${HostCheck.PLAN}`].join("\n"));
  const after = flags.old !== undefined || flags.new !== undefined;
  if (flags.latest && flags.round) usage("Use --latest or --round, not both.");
  if (after && (flags.round || flags.provider || flags.country || flags.caps || flags.list)) usage("--old and --new read the newest round. Use them with the key alone.");
  if (after && keys.length !== 1) usage("Give one validator key.");
  const [old, now] = [flags.old, flags.new].map((text) => HostCheck.address(text?.trim()));
  if (after && !(old && now)) usage(`${old ? "--new" : "--old"} needs a public IPv4 address, four numbers with dots and no port. The scoring asks no other kind.`);
  if (after && old === now) usage("The old and the new address are the same.");
  let round = saved.find((r) => String(r.round) === (flags.round || "38")), failed = "";
  if (!round) usage("The saved rounds are 34, 36, 37 and 38.");
  if (flags.latest || after) try { round = await HostCheck.newest(round.round); } catch (e) { failed = e.message; process.exitCode = 3; }
  const list = (notes) => notes.map((n) => `- ${n}`);
  if (after) {
    const said = HostCheck.tell(round, keys[0], old, now, failed);
    console.log([said.headline, "", ...list(said.notes), ...(said.letter ? ["", "Note for the team:", "", said.letter] : [])].join("\n"));
    process.exitCode ||= said.state === "seen" ? 0 : 1;
    return;
  }
  if (failed) console.log(`I could not read the newest round. ${failed} This uses round ${round.round} of ${round.finished}.\n`);
  if (flags.caps) return console.log(HostCheck.capsText([...new Map([round, ...saved].map((r) => [r.round, r])).values()]).join("\n"));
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
  const line = (cells) => cells.map((c, i) => (i === cells.length - 1 ? c : c.padEnd(i ? 16 : 30))).join("");
  console.log([`Round ${round.round}, finished ${round.finished}. Move to: ${name("provider", want.provider)}, ${name("country", want.country)}.`, "", said.headline,
    ...(said.table.length ? ["", line(said.columns), ...said.table.map(line)] : []), "", ...list(said.notes), ...(said.table.length ? ["", `Before you move: ${HostCheck.RULE}`] : [])].join("\n"));
  process.exitCode ||= said.table.length ? 0 : 1;
})();
