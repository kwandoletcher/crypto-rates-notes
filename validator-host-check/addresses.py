"""python addresses.py PATH_TO_DYNAMIC_UNL_SCORING FILES     Needs httpx, pydantic and pydantic-settings. FILES is the folder `node cut.js --check FILES` fills.

Does the page name the right case after a move? The team's own address code, scoring_service/clients/crawl.py, unedited, asks servers that are played back here.
What it finds goes to check.js in the form the round's public files have, and the two answers are compared. Every address and key in the cases is made up.
Rounds 36 to 38 are then replayed with the answers their own servers gave, and each of their validators is moved there in the five cases. Of that, only counts are printed.
"""
import collections
import ipaddress
import itertools
import json
import logging
import random
import subprocess
import sys
from pathlib import Path

HERE, TEAM, FILES = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(TEAM))
logging.disable(logging.CRITICAL)  # the team's code logs addresses
import httpx  # noqa: E402

KEY, OTHER = "nHMadeUpKeyOfTheValidatorThatMoves", "nHMadeUpKeyOfAnotherValidator"
OLD, NEW, THIRD, HOME = "192.88.99.201", "192.88.99.202", "192.88.99.203", "192.88.99.1"  # an old relay block that nobody hosts in


def scoring(answers, listed, keys, stored):
    """The team's resolver. `answers` is {address: the key it names, or None}. An address that is not in it does not answer."""
    from scoring_service.clients.crawl import CrawlClient

    def server(request):
        if request.url.host not in answers:
            raise httpx.ConnectError("down")

        async def body():
            named = answers[request.url.host]
            yield json.dumps({"server": {"pubkey_validator": named} if named else {}}).encode()
        return httpx.Response(200, content=body())
    return CrawlClient(transport=httpx.MockTransport(server)).resolve_validators([{"ip": ip, "port": 2559} for ip in listed], set(keys), stored)


def case(on, stored, listed=None):
    """One validator that moves, next to one that stays. Returns where the team's code sees it, and the round's files for the page."""
    answers, listed = {HOME: OTHER, **on}, [HOME, *(on if listed is None else listed)]
    found, probes = scoring(answers, listed, [KEY, OTHER], {OTHER: HOME, **({KEY: stored} if stored else {})})
    return found.get(KEY), {"evidence": [{"master_key": k, "ip": found.get(k)} for k in (KEY, OTHER)], "probes": probes, "nodes": [{"ip": ip} for ip in listed], "key": KEY, "old": OLD, "now": NEW}


def page(cases, texts=()):
    return json.loads(subprocess.run(["node", str(HERE / "states.js")], input=json.dumps({"cases": cases, "texts": list(texts)}), capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def right(found, files):
    """The answer that is right for what the team's code found, worked out from its result and not from check.js."""
    if found:
        return {files["now"]: "seen", files["old"]: "old"}.get(found, "neither")
    named = [p["ip"] for p in files["probes"] if p["pubkey_validator"] == files["key"]]
    return "none" if not named else "several" if len(named) > 1 else "moved" if named == [files["now"]] else "other"


def main():
    good = True
    five = [("before the move", {OLD: KEY}, OLD, None), ("moved, address not cleared", {NEW: KEY}, OLD, None), ("moved, the old address passes traffic on, not cleared", {OLD: KEY, NEW: KEY}, OLD, None),
            ("address cleared, both answer", {OLD: KEY, NEW: KEY}, None, None), ("address cleared, old one off", {NEW: KEY}, None, None)]
    results = [case(on, stored, listed) for _, on, stored, listed in five]
    said = page([files for _, files in results])["cases"]
    same = 0
    for (name, *_), (found, files), (state, words, _) in zip(five, results, said):
        same += state == right(found, files)
        print(f"  {name}. Team: {({OLD: 'seen at the old one', NEW: 'seen at the new one'}).get(found, 'not seen')}. Page: {words}")
    print(f"Five cases of a move, team's address code and page: {same} of {len(five)} the same.")
    good &= same == len(five)

    mixes = [(stored, how, listed) for stored in (None, OLD, NEW, THIRD) for how in itertools.product("key none off".split(), repeat=3) for listed in itertools.product((True, False), repeat=3)]
    results = []
    for stored, how, listed in mixes:
        on = {ip: KEY if h == "key" else None for ip, h in zip((OLD, NEW, THIRD), how) if h != "off"}
        results.append(case(on, stored, [ip for ip, yes in zip((OLD, NEW, THIRD), listed) if yes]))
    said = page([files for _, files in results])["cases"]
    same = sum(state == right(*result) for result, (state, *_) in zip(results, said))
    moved = [(stored, letter, listed) for (stored, _, listed), (state, _, letter) in zip(mixes, said) if state == "moved"]
    print(f"Every mix of address on file, answers and network list: {same} of {len(mixes)} the same. " + ", ".join(f"{k} {n}" for k, n in sorted(collections.Counter(s for s, *_ in said).items())) + ".")
    print(f"'Moved and not cleared' was the answer {len(moved)} times, with another address on file each time: {'yes' if all(s in (OLD, THIRD) for s, *_ in moved) else 'NO'}."
          f" The note was offered {sum(letter for _, letter, _ in moved)} times, only with the old address on file and gone from the list: {'yes' if all(s == OLD and not listed[0] for s, letter, listed in moved if letter) else 'NO'}.")
    good &= same == len(mixes) and all(s in (OLD, THIRD) for s, *_ in moved) and all(s == OLD and not listed[0] for s, letter, listed in moved if letter)

    from scoring_service.clients.crawl import canonical_public_ipv4
    blocks = [ipaddress.ip_network(b) for b in "0.0.0.0/8 10.0.0.0/8 100.64.0.0/10 127.0.0.0/8 169.254.0.0/16 172.16.0.0/12 192.0.0.0/29 192.0.2.0/24 192.168.0.0/16 198.18.0.0/15 198.51.100.0/24 203.0.113.0/24 224.0.0.0/4 240.0.0.0/4".split()]
    # 192.0.0.8 is left out: whether Python calls it public depends on its version.
    edges = {str(ipaddress.IPv4Address(int(ip) + step)) for b in blocks for ip in (b[0], b[-1]) for step in (-1, 0, 1) if 0 <= int(ip) + step < 2 ** 32} - {"192.0.0.8"}
    dice = random.Random(38)
    texts = sorted(edges) + [str(ipaddress.IPv4Address(dice.getrandbits(32))) for _ in range(5000)] + ["::ffff:192.88.99.7", "::1", "192.88.99.07", "192.88.99", "192.88.99.256", "192.88.99.7:2559", "example.com", "", "0xc0.88.99.7"]
    same = sum(a == canonical_public_ipv4(b) for a, b in zip(page([], texts)["texts"], texts))
    print(f"Typed addresses taken or refused as the team's code does: {same} of {len(texts)}.")
    good &= same == len(texts)

    load = lambda n, name: json.loads((FILES / str(n) / name).read_text(encoding="utf-8"))  # noqa: E731
    seen_in = lambda n: {v["master_key"]: v["ip"] for v in load(n, "inputs_validator_evidence.json")["validators"]}  # noqa: E731
    tally = []
    for before, n in ((34, 36), (36, 37), (37, 38)):  # round 35 located one validator
        was, now, probes = seen_in(before), seen_in(n), load(n, "raw_crawl_probes.json")
        answers, listed = {p["ip"]: p["pubkey_validator"] for p in probes}, [x["ip"] for x in load(n, "raw_vhs_topology.json")["nodes"] if x.get("ip")]
        stored = {k: ip or was[k] for k, ip in now.items() if ip or was.get(k)}  # the addresses on file: where this round or the one before saw each validator
        found, again = scoring(answers, listed, now, stored)
        alike = {(p["ip"], p["pubkey_validator"]) for p in again} == {(p["ip"], p["pubkey_validator"]) for p in probes}
        # Then every validator with an address moves, in this round's own files: its old address is the real one, its new one is made up.
        results = []
        for key, old in now.items():
            for _, on, on_file, _ in five if old else ():
                moved = {**{ip: k for ip, k in answers.items() if ip != old}, **{{OLD: old, NEW: NEW}[ip]: key for ip in on}}
                there = [ip for ip in listed if ip != old] + [{OLD: old, NEW: NEW}[ip] for ip in on]
                seen, asked = scoring(moved, there, now, {**{k: ip for k, ip in stored.items() if k != key}, **({key: old} if on_file else {})})
                results.append((seen.get(key), {"evidence": [{"master_key": k, "ip": seen.get(k)} for k in now], "probes": asked, "nodes": [{"ip": ip} for ip in there], "key": key, "old": old, "now": NEW}))
        said = page([files for _, files in results])["cases"]
        tally.append((len(probes), sum(found.get(k) == ip for k, ip in now.items()), len(now), alike, sum(state == right(*r) for r, (state, *_) in zip(results, said)), len(results)))
    each = lambda text: ", ".join(text.format(*t) for t in tally)  # noqa: E731
    print(f"Rounds 36, 37 and 38 replayed with their own {each('{0}')} address checks: the team's code finds {each('{1} of {2}')} validators as published, and asks the same addresses: {'yes' if all(t[3] for t in tally) else 'NO'}.")
    print(f"Every validator with an address in them, moved in each of the five cases in that round's own files: {each('{4} of {5}')} the same.")
    good &= all(t[1] == t[2] and t[3] and t[4] == t[5] > 0 for t in tally)
    one = [k for k, ip in now.items() if not ip and sum(p["pubkey_validator"] == k for p in probes) == 1]  # from here on round 38, the last one read
    good &= len(one) == 1
    new = next(p["ip"] for p in probes if p["pubkey_validator"] == one[0])
    cleared, _ = scoring(answers, listed, now, {k: ip for k, ip in stored.items() if k != one[0]})
    people = [{"master_key": k, "ip": ip} for k, ip in now.items()]
    ask = lambda k, old, here: {"evidence": people, "probes": probes, "nodes": [{"ip": ip} for ip in listed], "key": k, "old": old, "now": here}  # noqa: E731
    said = page([ask(one[0], was[one[0]], new), *(ask(k, OLD, ip) for k, ip in now.items() if ip)])["cases"]
    print(f"The one validator of round 38 with no address and one answer, 'validator M': team's code: {'not seen' if one[0] not in found else 'SEEN'}, and {'seen at the new address' if cleared.get(one[0]) == new else 'NOT SEEN'} once its old one is cleared."
          f" Page: {said[0][1]}, note offered: {'yes' if said[0][2] else 'NO'}. The page says 'Seen' for {sum(s == 'seen' for s, *_ in said[1:])} of the {len(said) - 1} with an address.")
    good &= one[0] not in found and cleared.get(one[0]) == new and said[0][0] == "moved" and said[0][2] and all(s == "seen" for s, *_ in said[1:])
    return 0 if good else 1


if __name__ == "__main__":
    try:
        code = main()
    except Exception as error:  # no message: it could hold an address
        code = f"{type(error).__name__} in line {error.__traceback__.tb_next.tb_lineno if error.__traceback__.tb_next else error.__traceback__.tb_lineno}"
    sys.exit(code)
