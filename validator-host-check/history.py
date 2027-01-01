"""python history.py PATH_TO_DYNAMIC_UNL_SCORING FILES     Needs maxminddb, pydantic and pydantic-settings. FILES is the folder `node cut.js --check FILES` fills.

How often did a validator change its address in rounds 29 to 38, and what did it cost? The team's own formula and seat rule, unedited, on the published files.
Prints counts only. No key, address or label of a validator is printed, and none is written anywhere.
"""
import bisect
import collections
import ipaddress
import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace as NS

TEAM, FILES = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(TEAM))
logging.disable(logging.CRITICAL)  # the team's code logs addresses
ROUNDS, BROKEN = (29, 30, 31, 32, 33, 34, 36, 37, 38), 35  # round 35 located one validator, so no address in it can be compared


def load(n, name):
    return json.loads((FILES / str(n) / name.replace("/", "_")).read_text(encoding="utf-8"))


def read(n):
    """A round: every validator's address, host and seat, the addresses that named each key, and the team's rules on it."""
    from scoring_service.services.diversity_formula import apply_diversity_formula
    from scoring_service.services.provider_families import build_diversity_inputs
    from scoring_service.services.response_parser import ScoringResult, ValidatorScore
    from scoring_service.services.score_formula import apply_formula
    from scoring_service.services.unl_selector import select_unl
    people, scores = load(n, "inputs/validator_evidence.json")["validators"], load(n, "outputs/validator_scores.json")
    model = ScoringResult(raw_response="", complete=True, errors=[], validator_scores=[
        ValidatorScore(master_key=v["master_key"], score=0, consensus=v["consensus"], reliability=v["reliability"], software=v["software"], diversity=0, identity=v["identity"], reasoning="-")
        for v in scores.get("validator_scores") or scores["scores"]])
    published, previous = load(n, "outputs/selected_unl.json")["unl"], load(n, "inputs/previous_unl.json").get("previous_unl") or []
    rules = load(n, "runtime/execution_manifest.json")["code"]["selector"]["parameters"]
    host = {v["master_key"]: ((v["asn"] or {}).get("as_name"), (v["geolocation"] or {}).get("country")) for v in people}
    named = collections.defaultdict(set)
    for probe in load(n, "raw/crawl_probes.json"):
        if probe["pubkey_validator"]:
            named[probe["pubkey_validator"]].add(probe["ip"])

    def run(key=None, home=(None, None)):
        """Scores and list, with one validator at another host. (None, None) is a validator the scoring does not see."""
        profiles = [NS(master_key=k, asn=NS(as_name=h[0]) if h[0] else None, geolocation=NS(country=h[1]) if h[1] else None)
                    for k, h in ((k, home if k == key else h) for k, h in host.items())]
        scored = apply_formula(apply_diversity_formula(model, build_diversity_inputs(profiles)))
        return {s.master_key: (s.diversity, s.score) for s in scored.validator_scores}, \
            select_unl(scored, previous, cutoff=rules["score_cutoff"], max_size=rules["max_size"], min_gap=rules["min_score_gap"]).unl

    final = {s["master_key"]: (s["diversity"], s["final_score"]) for s in load(n, "outputs/final_scores.json")["scores"]}
    return NS(n=n, ip={v["master_key"]: v["ip"] for v in people}, host=host, named=named, seats=published, final=final, run=run, reproduced=run() == (final, published))


def provider_table():
    """The team's own table of address blocks and network names, as a lookup: the longest block that holds the address."""
    starts = []
    for line in next((TEAM / "data" / "asn").glob("ipasn_*.dat")).read_text(encoding="utf-8").splitlines():
        if line and line[0] != ";":
            block, asn = line.split("\t")
            net, bits = block.split("/")
            a, b, c, d = map(int, net.split("."))
            starts.append((a << 24 | b << 16 | c << 8 | d, int(bits), asn))
    starts.sort()
    names = json.loads((TEAM / "data" / "asn" / "asnames.json").read_text(encoding="utf-8"))

    def look(ip):
        number = int(ipaddress.IPv4Address(ip))
        for bits in range(32, 0, -1):  # the longest block first
            start = number >> (32 - bits) << (32 - bits)
            i = bisect.bisect_left(starts, (start, bits, ""))
            if i < len(starts) and starts[i][:2] == (start, bits):
                return names.get(starts[i][2])
        return None
    return look


def main():
    from scoring_service.clients.geolocation import GeolocationClient
    from scoring_service.services.provider_families import family_for
    rounds = [read(n) for n in ROUNDS]
    ok = all(r.reproduced for r in rounds)
    print(f"Rounds {', '.join(map(str, ROUNDS))}: the team's code gives the published scores and list in {sum(r.reproduced for r in rounds)} of {len(rounds)}.")
    broken = load(BROKEN, "inputs/validator_evidence.json")["validators"]
    print(f"Round {BROKEN} is left out: it located {sum(bool(v['ip']) for v in broken)} of {len(broken)} validators.")
    followed, missed = [], []
    for a, b in zip(rounds, rounds[1:]):
        for key, new in b.ip.items():
            old = a.ip.get(key)
            if old and new and old != new:
                followed.append((b, key, (family_for(a.host[key][0]), a.host[key][1]) != (family_for(b.host[key][0]), b.host[key][1])))
            elif old and not new and len(b.named[key]) == 1 and old not in b.named[key]:
                missed.append((a, b, key))
    provider, places = provider_table(), GeolocationClient(str(TEAM / "data" / "geolocation" / "dbip-country-lite.mmdb"))  # the country file the scoring uses

    def look(ip):
        return provider(ip), places.lookup(ip).country
    last = rounds[-1]
    agree = [look(ip) == last.host[k] for k, ip in last.ip.items() if ip]
    moves, elsewhere = len(followed) + len(missed), sum(x[2] for x in followed)
    spot = []
    for a, b, key in missed:
        home = look(next(iter(b.named[key])))
        elsewhere += (family_for(a.host[key][0]), a.host[key][1]) != (family_for(home[0]), home[1])
        spot.append((a, b, key, home))
    print(f"Validators that changed address: {moves}, each to another provider or country: {'yes' if elsewhere == moves else 'NO'}. The scoring followed {len(followed)} and missed {len(missed)}.")
    seated = [(b, key) for b, key, _ in followed if key in b.seats]
    alone = [(b.run(key)[0][key][1], key in b.run(key)[1]) for b, key in seated]
    print(f"Of the {len(followed)} followed, {len(seated)} held a seat right after the move. Replayed as not followed, {sum(s for _, s in alone)} of those {len(seated)} have one: {min(p for p, _ in alone)} to {max(p for p, _ in alone)} points.")
    for a, b, key, home in spot:
        scores, seats = b.run(key, home)
        share = [sum(k != key and h[0] is not None and same(h) for k, h in b.host.items()) for same in (lambda h: family_for(h[0]) == family_for(home[0]), lambda h: h[1] == home[1])]
        print(f"The one missed, 'validator M', round {b.n}: {a.final[key][1]} points in round {a.n}, then {b.final[key][1]} with hosting {b.final[key][0]}, seat {'yes' if key in b.seats else 'no'}.")
        print(f"  Seen at its new address: hosting {scores[key][0]}, {scores[key][1]} points, seat {'yes' if key in seats else 'no'}. The weakest published seat has {min(b.final[k][1] for k in b.seats)}. Others at that provider: {share[0]}, in that country: {share[1]}.")
    print(f"Provider and country of that address: from the scoring's own files. They give the published ones for {sum(agree)} of the {len(agree)} validators with an address in round {last.n}.")
    return 0 if ok and all(agree) else 1


if __name__ == "__main__":
    try:
        code = main()
    except Exception as error:  # no message: it could hold an address
        code = f"{type(error).__name__} in line {error.__traceback__.tb_next.tb_lineno if error.__traceback__.tb_next else error.__traceback__.tb_lineno}"
    sys.exit(code)
