"use strict";
// Shared by the tests, the browser check and proof.js.
const { createHash } = require("node:crypto");
const H = require("./check.js");

const ROUNDS = [37, 36, 34].map((n) => require(`./rounds/${n}.json`));
/** A validator is shown as v_ and 10 hex digits of its key's SHA-256, the label validatooor's unl-round-verify uses. Keys are public, so it is a label and not a secret. */
const label = (key) => `v_${createHash("sha256").update(key).digest("hex").slice(0, 10)}`;

/** One validator of each kind in a round, found by looking and never typed in. */
function cases(round) {
  const { rows, list } = H.run(round), all = round.validators.map((v) => v.key).sort(), seen = (k) => rows.get(k).provider !== null && rows.get(k).country !== null;
  const off = all.filter((k) => !list.includes(k) && seen(k));
  const crowd = { provider: "hetzner", country: "Germany" }; // the most validators on one provider and in one country together
  const lose = (want) => all.filter((k) => list.includes(k) && !H.preview(round, k, want).seatIs), losing = lose(crowd);
  return { crowd, losing, losingAtHome: lose({ ...crowd, country: "stay" }), loses: losing[0], wins: off.find((k) => H.preview(round, k).seatIs), stays: off.find((k) => !H.preview(round, k).seatIs), hidden: all.find((k) => !seen(k)), seated: list[0] };
}

/** The six files a round is read from, rebuilt from a saved copy, with things in them that must be thrown away. */
function raw(r) {
  const params = r.settings;
  return {
    "bundle.json": { round_number: r.round, published_at: `${r.finished}T19:11:34+00:00`, package_kind: "final", network: "testnet" },
    [H.FILES.evidence]: { validators: r.validators.map((v) => ({ master_key: v.key, ip: "192.0.2.1", domain: "operator.example", asn: v.provider && { asn: v.asn, as_name: v.provider }, geolocation: v.country && { country: v.country } })) },
    [H.FILES.scores]: { validator_scores: r.validators.map((v) => ({ master_key: v.key, score: 1, diversity: 1, reasoning: "written by a model", consensus: v.consensus, reliability: v.reliability, software: v.software, identity: v.identity })) },
    [H.FILES.finals]: { scores: r.validators.map((v) => ({ master_key: v.key, diversity: v.diversity, final_score: v.final })) },
    [H.FILES.list]: { unl: r.list },
    [H.FILES.previous]: { previous_unl: r.previous },
    [H.FILES.manifest]: { code: { selector: { parameters: params.selector }, score_formula: { parameters: params.score }, diversity_formula: { parameters: params.diversity } } },
  };
}

module.exports = { ROUNDS, label, cases, raw };
