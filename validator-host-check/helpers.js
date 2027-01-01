"use strict";
// Shared by the tests, the browser check and the proof scripts. Every address here is made up: 192.88.99.0/24 is an old relay block that nobody hosts in.
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const H = require("./check.js");

const ROUNDS = [38, 37, 36, 34].map((n) => require(`./rounds/${n}.json`)), TIMES = require("./rounds/TIMES.json");
/** A validator is shown as v_ and 10 hex digits of its key's SHA-256, the label validatooor's unl-round-verify uses. Keys are public, so it is a label and not a secret. */
const label = (key) => `v_${createHash("sha256").update(key).digest("hex").slice(0, 10)}`;
const CROWD = { provider: "hetzner", country: "Germany" }; // the most validators on one provider and in one country together

/** The counts of a round over all seat holders and all visible validators without a seat, moved one at a time through both rounds. */
function counts(round) {
  const { rows, list } = H.run(round), seen = (k) => rows.get(k).provider !== null && rows.get(k).country !== null;
  const back = (want) => list.filter((k) => H.preview(round, k, want).seatIs).length;
  return { holders: list.length, lost: list.filter((k) => !H.preview(round, k).seatNot).length, unused: back({}), same: back({ provider: H.STAY }), crowd: back(CROWD), visible: [...rows.keys()].filter(seen).length };
}

/** One validator of each kind in a round, found by looking and never typed in. `hidden` was never seen in a saved round, `gone` was, before this one. */
function cases(round) {
  const { rows, list } = H.run(round), all = round.validators.map((v) => v.key).sort(), off = all.filter((k) => !list.includes(k) && rows.get(k).provider !== null);
  const ends = (keys, want, wanted) => keys.find((k) => Boolean(H.preview(round, k, want).seatIs) === wanted);
  const unseen = all.filter((k) => rows.get(k).provider === null), known = (k) => ROUNDS.some((r) => r.round < round.round && r.validators.some((v) => v.key === k && v.provider !== null));
  return { back: ends(list.toSorted(), {}, true), lost: ends(list.toSorted(), CROWD, false), wins: ends(off, {}, true), stays: ends(off, {}, false), hidden: unseen.find((k) => !known(k)), gone: unseen.find(known), seated: list[0] };
}

const OLD = "192.88.99.201", NEW = "192.88.99.202", THIRD = "192.88.99.203";
/** The files a round is read from, rebuilt from a saved copy, with made-up addresses and with things in them that must be thrown away. */
function raw(r) {
  const params = r.settings, ip = new Map(r.validators.map((v, i) => [v.key, v.provider ? `192.88.99.${i + 1}` : null]));
  const probes = r.validators.flatMap((v, i) => (v.provider ? [[ip.get(v.key), v.key]] : [])).map(([a, k]) => ({ ip: a, port: 2559, pubkey_validator: k }));
  return {
    "bundle.json": { round_number: r.round, published_at: `${r.finished}T19:11:34+00:00`, package_kind: "final", network: "testnet", input_package: { frozen_at: `${r.finished}T16:03:53.662895+00:00` } },
    [H.FILES.evidence]: { validators: r.validators.map((v) => ({ master_key: v.key, ip: ip.get(v.key), domain: "operator.example", asn: v.provider && { asn: v.asn, as_name: v.provider }, geolocation: v.country && { country: v.country } })) },
    [H.FILES.scores]: { validator_scores: r.validators.map((v) => ({ master_key: v.key, score: 1, diversity: 1, reasoning: "written by a model", consensus: v.consensus, reliability: v.reliability, software: v.software, identity: v.identity })) },
    [H.FILES.finals]: { scores: r.validators.map((v) => ({ master_key: v.key, diversity: v.diversity, final_score: v.final })) },
    [H.FILES.list]: { unl: r.list },
    [H.FILES.previous]: { previous_unl: r.previous },
    [H.FILES.manifest]: { code: { selector: { parameters: params.selector }, score_formula: { parameters: params.score }, diversity_formula: { parameters: params.diversity } } },
    [H.CHECKS.probes]: probes,
    [H.CHECKS.nodes]: { nodes: probes.filter((p) => p.pubkey_validator).map((p) => ({ ip: p.ip, country: "Belgium" })) },
  };
}

/** What a round can find after a move: where it saw the validator, which addresses it asked and whether they named the key, and which were on the network's list. */
const AFTER = {
  "seen at the new address": { at: NEW, asked: { [NEW]: true } },
  "seen at the new address, old server still on": { at: NEW, asked: { [NEW]: true, [OLD]: true } },
  "seen at the old address": { at: OLD, asked: { [OLD]: true } },
  "seen at the old address, both answer": { at: OLD, asked: { [OLD]: true, [NEW]: true } },
  "seen somewhere else": { at: THIRD, asked: { [THIRD]: true, [NEW]: false } },
  "moved and not cleared": { at: null, asked: { [OLD]: false, [NEW]: true }, listed: [NEW] },
  "moved, old address still listed": { at: null, asked: { [OLD]: false, [NEW]: true } },
  "moved, wrong old address typed": { at: null, asked: { [THIRD]: false, [NEW]: true }, listed: [NEW] },
  "both addresses answer": { at: null, asked: { [OLD]: true, [NEW]: true } },
  "the new address and a strange one answer": { at: null, asked: { [OLD]: false, [NEW]: true, [THIRD]: true } },
  "only a strange address answers": { at: null, asked: { [OLD]: false, [NEW]: false, [THIRD]: true } },
  "the two addresses typed the wrong way round": { at: null, asked: { [NEW]: false, [OLD]: true }, listed: [OLD] },
  "none answers": { at: null, asked: { [OLD]: false, [NEW]: false } },
  "none answers, the new one was not asked": { at: null, asked: { [OLD]: false } },
};

/** raw(r) with one validator in one of the cases above. */
function scene(r, key, { at, asked, listed = Object.keys(asked) }) {
  const files = raw(r), me = files[H.FILES.evidence].validators.find((v) => v.master_key === key), rest = files[H.CHECKS.probes].filter((p) => p.pubkey_validator && p.pubkey_validator !== key);
  me.ip = at;
  files[H.CHECKS.probes] = [...rest, ...Object.entries(asked).map(([ip, names]) => ({ ip, port: 2559, pubkey_validator: names ? key : null }))];
  files[H.CHECKS.nodes] = { nodes: [...rest.map((p) => ({ ip: p.ip })), ...listed.map((ip) => ({ ip }))] };
  return files;
}

/** raw(r) as a round whose own address check broke: it found one validator, and asked everyone else in vain. */
function adrift(r) {
  const files = raw(r), [first] = files[H.CHECKS.probes];
  for (const v of files[H.FILES.evidence].validators) if (v.ip !== first.ip) v.ip = null;
  for (const p of files[H.CHECKS.probes]) if (p !== first) p.pubkey_validator = null;
  return files;
}

const hex = (text) => Buffer.from(text).toString("hex").toUpperCase();
/** One message on the ledger, the way the archive answers it. */
const message = (round, bundle, { by = H.SCORER, type = "pf_dynamic_unl", validated = true, result = "tesSUCCESS" } = {}) => ({ validated, meta: { TransactionResult: result }, tx: { Account: by, Destination: H.SCORER, TransactionType: "Payment",
  Memos: [{ Memo: { MemoType: hex(type), MemoData: hex(JSON.stringify({ type, round_number: round, final_bundle_cid: bundle })) } }] } });

/** Plays the ledger and the file gateway back. `ledger`: ok, silent, refused, or a list of pages. `gateway`: ok, 429, cut or gone. */
const play = (r, files = raw(r), { ledger = "ok", gateway = "ok" } = {}) => ({
  refused: ledger === "refused",
  /** The ledger's answer to one question, or null for none. */
  ledger(question) {
    const { command, account, marker = 0, id } = JSON.parse(question), pages = Array.isArray(ledger) ? ledger : [[message(r.round, r.bundle)]];
    if (ledger === "silent" || command !== "account_tx" || account !== H.SCORER) return null;
    return JSON.stringify({ id, status: "success", type: "response", result: { account, transactions: pages[marker], ...(marker + 1 < pages.length && { marker: marker + 1 }) } });
  },
  file(url) {
    const file = files[String(url).split(`https://gateway.pinata.cloud/ipfs/${r.bundle}/`)[1]], text = JSON.stringify(file || {});
    return { status: gateway === "429" ? 429 : file && gateway !== "gone" ? 200 : 404, body: gateway === "cut" ? text.slice(0, text.length / 2) : text };
  },
});

/** Puts a played ledger and gateway in the place of the network, for this process. Without one, every use of the network fails the test. */
function install(played) {
  globalThis.fetch = async (url) => {
    if (!played) throw new Error(`the test went online: ${url}`);
    const { status, body } = played.file(url);
    return { ok: status === 200, status, json: async () => JSON.parse(body) };
  };
  globalThis.WebSocket = class {
    constructor(url) {
      if (!played || url !== H.LEDGER) throw new Error(`the test went online: ${url}`);
      setImmediate(() => (played.refused ? this.onerror?.() : this.onopen?.()));
    }
    send(question) { const data = played.ledger(question); if (data) setImmediate(() => this.onmessage?.({ data })); }
    close() {}
  };
}

/** For what a script prints when it fails: no address and no key of the played or downloaded files gets into a public log. */
const masked = (text) => String(text).replace(/\b\d{1,3}(\.\d{1,3}){3}\b/g, "(address)").replace(/\bnH\w{20,}/g, "(key)");
/** The published files of a round, from the folder `node cut.js --check FILES` fills, in the form play() takes. */
const stored = (dir, n, name) => JSON.parse(readFileSync(join(dir, String(n), name.replace("/", "_")), "utf8"));
const published = (dir, r) => ({ ...raw(r), ...Object.fromEntries([...Object.values(H.FILES), ...Object.values(H.CHECKS)].map((name) => [name, stored(dir, r.round, name)])) });

module.exports = { masked, stored, published, ROUNDS, TIMES, label, CROWD, counts, cases, raw, OLD, NEW, THIRD, AFTER, scene, adrift, message, play, install };

// node -r ./helpers.js check.js ...     the command with the network played back. PLAY names the case, the ledger and the gateway. Without PLAY nothing online answers.
if (process.env.PLAY !== undefined && require.main !== module) {
  const [name, ledger, gateway] = process.env.PLAY.split("|"), r = ROUNDS[0];
  install(name ? play(r, AFTER[name] ? scene(r, cases(r)[AFTER[name].at ? "wins" : "hidden"], AFTER[name]) : raw(r), { ledger, gateway }) : null);
  delete require.cache[require.resolve("./check.js")]; // so that Node still runs it as the command
}
