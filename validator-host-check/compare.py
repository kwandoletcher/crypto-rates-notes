"""python compare.py PATH_TO_DYNAMIC_UNL_SCORING     Needs pydantic and pydantic-settings.

Runs the team's own code, unedited, on the same rounds and the same moves as check.js, and compares every answer.
The hosting caps have no team code for a list of any size, so they are checked against a second method written here.
"""
import collections
import concurrent.futures as cf
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
TEAM = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(TEAM))
ROUNDS = (37, 36, 34)


def node(*args):
    return subprocess.run(["node", str(HERE / "sweep.js"), *map(str, args)], capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()


def one_round(n):
    from scoring_service.services.diversity_formula import apply_diversity_formula
    from scoring_service.services.provider_families import build_diversity_inputs, family_for
    from scoring_service.services.response_parser import ScoringResult, ValidatorScore
    from scoring_service.services.score_formula import apply_formula
    from scoring_service.services.unl_selector import select_unl
    r = json.loads((HERE / "rounds" / f"{n}.json").read_text(encoding="utf-8"))
    sel = r["settings"]["selector"]
    model = ScoringResult(raw_response="", complete=True, errors=[], validator_scores=[
        ValidatorScore(master_key=v["key"], score=0, consensus=v["consensus"], reliability=v["reliability"], software=v["software"], diversity=0, identity=v["identity"], reasoning="-")
        for v in r["validators"]])

    def run(move=None):
        profiles = []
        for v in r["validators"]:
            name, country = (move[1], move[2]) if move and move[0] == v["key"] else (v["provider"], v["country"])
            profiles.append(NS(master_key=v["key"], asn=NS(as_name=name) if name else None, geolocation=NS(country=country) if country else None))
        inputs = build_diversity_inputs(profiles)
        scored = apply_formula(apply_diversity_formula(model, inputs))
        unl = select_unl(scored, r["previous"], cutoff=sel["score_cutoff"], max_size=sel["max_size"], min_gap=sel["min_score_gap"]).unl
        return {e["master_key"]: e for e in inputs["validators"]}, {s.master_key: s for s in scored.validator_scores}, unl

    counts, scores, unl = run()
    published = unl == r["list"] and all((scores[v["key"]].diversity, scores[v["key"]].score) == (v["diversity"], v["final"]) for v in r["validators"])
    name_of = {}
    for v in r["validators"]:
        if v["provider"]:
            name_of.setdefault(family_for(v["provider"]), v["provider"])
    providers = [(f, name_of[f]) for f in sorted(name_of)] + [("unused provider", "unused provider")]
    countries = sorted({v["country"] for v in r["validators"] if v["country"]}) + ["unused country"]
    out, off, seen, win, seats, win2, seats2, lost, lost_home = [], set(scores) - set(unl), 0, 0, set(), 0, set(), 0, 0
    for v in sorted(r["validators"], key=lambda v: v["key"]):
        if not v["provider"] or not v["country"]:
            continue
        seen += v["key"] in off
        for f, name in providers:
            for country in countries:
                c, s, now = run((v["key"], name, country))
                me = v["key"]
                out.append("|".join(map(str, (me[-6:], f, country, c[me]["provider_validators"], c[me]["country_validators"], s[me].diversity, s[me].score,
                                              now.index(me) + 1 if me in now else 0, hashlib.sha256(",".join(now).encode()).hexdigest()[:12]))))
                gone = me in unl and me not in now and f == "hetzner"
                lost += gone and country == "Germany"
                lost_home += gone and country == v["country"]
                if me in off and me in now and (f, country) == ("unused provider", "unused country"):
                    win2 += 1
                    seats2.add(tuple(k for k in unl if k not in now))
                if me in off and me in now and f == "unused provider" and country == v["country"]:
                    win += 1
                    seats.add(tuple(k for k in unl if k not in now))
    # Caps, second method: the smallest cut instead of the largest flow. Only a country above its cap can be part of a smallest cut.
    homes = collections.Counter((family_for(v["provider"]), v["country"]) for v in r["validators"] if v["provider"] and v["country"])
    located, largest = sum(homes.values()), 0
    for size in range(12, located + 1):
        per_provider, per_country = size - math.ceil(4 * size / 5), size // 3
        full = collections.Counter()
        for (_, c), k in homes.items():
            full[c] += k
        crowded = [c for c in full if full[c] > per_country]
        best = min(sum(per_country for i, _ in enumerate(crowded) if mask >> i & 1)
                   + sum(min(per_provider, sum(k for (p, c), k in homes.items() if p == f and not (c in crowded and mask >> crowded.index(c) & 1))) for f in name_of)
                   for mask in range(1 << len(crowded)))
        if best >= size:
            largest = size
    out += [f"fit {largest} {len(scores)} {len(scores) - located}", f"reach {win} {seen} {len(off)} {len(seats)} {win2} {len(seats2)} {lost} {lost_home}"]
    ours = node(n)
    same = sum(a == b for a, b in zip(ours, out)) if len(ours) == len(out) else 0
    return n, published, len(scores), same, len(out), out[-2:], next(((a, b) for a, b in zip(ours, out) if a != b), None)


def main():
    from scoring_service.services.provider_families import family_for
    ok = True
    sources = json.loads((HERE / "rounds" / "SOURCES.json").read_text(encoding="utf-8"))
    pins = {(module, sha) for n in ROUNDS for module, sha in sources[str(n)]["code"].items()}
    right = [m for m, sha in pins if hashlib.sha256((TEAM / (m.replace(".", "/") + ".py")).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == sha]
    print(f"Formula and selector files with the hash that rounds 34, 36 and 37 name for themselves: {len(right)} of {len(pins)}.")
    ok &= len(right) == len(pins) == 3
    with cf.ProcessPoolExecutor(3) as pool:
        for n, published, of, same, total, (fit, reach), first in pool.map(one_round, ROUNDS):
            f, r = fit.split(), reach.split()
            print(f"Round {n}: the team's code gives the published scores and list for all {of}: {'yes' if published else 'NO'}. Single moves plus two totals: {same} of {total} the same.")
            print(f"  Won a seat by provider alone: {r[1]} of {r[2]} visible validators without one, {r[4]} different seat{'' if r[4] == '1' else 's'}. By provider and country: {r[5]}, {r[6]} different seat{'' if r[6] == '1' else 's'}.")
            print(f"  Lost a seat by moving to Hetzner in Germany: {r[7]} of 25. To Hetzner in their own country: {r[8]}. Fits the proposed caps: {f[1]} of {f[2]}, {f[3]} with no visible host.")
            if first:
                print("  first difference:", first)
            ok &= published and same == total
    raw = json.loads((TEAM / "data" / "asn" / "asnames.json").read_text(encoding="utf-8"))
    names = sorted(set(map(str, raw.values() if isinstance(raw, dict) else raw)))
    spot = HERE / "names.tmp.json"
    spot.write_text(json.dumps(names), encoding="utf-8")
    ours = node("names", spot)
    spot.unlink()
    same = sum(a == (family_for(b) if b else "null") for a, b in zip(ours, names))
    print(f"Provider families of registered network names: {same} of {len(names)} the same.")
    bad = [(b, a, family_for(b)) for a, b in zip(ours, names) if a != family_for(b)][:5]
    if bad:
        print("  first differences:", bad)
    return 0 if ok and same == len(names) else 1


if __name__ == "__main__":
    sys.exit(main())
