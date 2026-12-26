#!/usr/bin/env python3
"""Can I lend against this NAVCoin, how much, and until when?

Reads a coin's published state and a credit policy you write. Prints a passport: a status, a loan limit capped
by what redemption can pay, the block it expires after, and what would have to change for the coin to pass.

  python navcoin_passport.py issue --live b24 --policy policies/lender.json
  python navcoin_passport.py issue --evidence evidence/a666-2026-11-11.json --policy policies/treasury.json \\
      --coins 100 --loan 25 --out passport.json
  python navcoin_passport.py check --passport passport.json --evidence evidence/a666-2026-11-11.json \\
      --policy policies/treasury.json --at 1180

Exit codes: 0 within the policy, 1 refused or hypothetical, 2 no answer because something is missing, altered or
unreadable.
Python 3.9+, standard library only, no keys. Money is integer arithmetic, rounded against the borrower.
"""
import argparse
import hashlib
import json
import sys
import urllib.request

SCHEMA = "navcoin-passport.v1"
POLICY_SCHEMA = "navcoin-passport.policy.v1"
API = "https://tasknode.postfiat.org/api/l1/navcoin/profiles/"
CLASSES = ("cryptographic", "controlled", "attested", "overlay", "unclassified")
BPS, PPM = 10_000, 1_000_000
# Blocks after the reading at which a chain stops using its price, where the code fixes one:
# postfiatl1v2 81ce9a9f, crates/nav_reserve_protocol/src/lib.rs line 247, MAX_PRICE_USE_WINDOW.
# The old network set its limit in each coin's proof profile and route instead, so it has none here.
OLD_CHAIN = "postfiat-wan-devnet-2"
CHAIN_PRICE_WINDOW = {"postfiat-testnet-1": 100, OLD_CHAIN: None}
# The old network's readings and prices carry 8 decimals: its A666 price 116736912 is $1.16736912.
OLD_VALUE_DECIMALS = 8


class NoAnswer(Exception):
    """Something needed is missing, malformed or altered. Never turned into a pass."""


# ---------------------------------------------------------------- reading input

def parse(raw, what):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise NoAnswer(f"{what}: field '{k}' appears twice")
            out[k] = v
        return out

    def constant(name):
        raise NoAnswer(f"{what}: {name} is not a number")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except (ValueError, RecursionError) as e:
        raise NoAnswer(f"{what} is not valid JSON: {e}")


def at(record, path):
    """The value at a dotted path, or None where any step is absent."""
    for key in path.split("."):
        if not isinstance(record, dict) or key not in record:
            return None
        record = record[key]
    return record


def whole(record, path, what=None):
    """A non-negative integer that must be there. Floats, booleans and text are refused."""
    v = at(record, path)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise NoAnswer(f"{what or path} is missing or is not a whole number: {v!r}")
    return v


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def digest(raw):
    return "sha3-384:" + hashlib.sha3_384(raw).hexdigest()


CLASS_FIELDS = {"cryptographic": "cryptographically_verified_value", "controlled": "controlled_value",
                "attested": "attested_value", "overlay": "consensus_overlay_value"}


def bare(packet):
    """The old network's early readings class nothing and give no gross assets, debts or reading block."""
    return not any(packet.get(v) for v in CLASS_FIELDS.values()) and not packet.get("gross_assets") \
        and not packet.get("observation_not_after")


def classes_of(packet, net):
    """Net assets split by how they were proven. What the reading does not class stays 'unclassified'."""
    split = {k: 0 if bare(packet) else whole(packet, v) for k, v in CLASS_FIELDS.items()}
    named = sum(split.values())
    if named > net:
        raise NoAnswer(f"the proof classes add up to {named}, more than net assets of {net}")
    split["unclassified"] = net - named
    return split


def gross_and_debts(packet, net):
    """Gross assets and debts, or (None, None) where the reading publishes net assets alone."""
    if bare(packet):
        return None, None
    gross, debts = whole(packet, "gross_assets"), whole(packet, "total_liabilities")
    if gross - debts != net:
        raise NoAnswer(f"gross assets {gross} less debts {debts} is not net assets {net}")
    return gross, debts


def newest(packets, height):
    done = [p for p in packets if isinstance(p, dict) and p.get("state") == "finalized"
            and whole(p, "submitted_at_height") <= height]
    if not done:
        raise NoAnswer(f"no finalized reading at or before block {height}")
    top = max(whole(p, "epoch") for p in done)
    best = [p for p in done if p["epoch"] == top]
    if len(best) != 1:
        raise NoAnswer(f"{len(best)} finalized readings claim epoch {top}")
    return best[0]


def common(packet, profile, height, chain, value_decimals, coin_decimals, route_max_age=None):
    net = whole(packet, "verified_net_assets")
    submitted = whole(packet, "submitted_at_height")
    read = 0 if bare(packet) else whole(packet, "observation_not_after")
    if read > submitted or submitted > height:
        raise NoAnswer(f"blocks out of order: read {read}, submitted {submitted}, now {height}")
    limits = {"proof profile": whole(profile, "max_snapshot_age_blocks")}
    if chain not in CHAIN_PRICE_WINDOW:
        raise NoAnswer(f"this tool does not know the chain {chain!r}, so it cannot tell when a price is too old")
    if CHAIN_PRICE_WINDOW[chain] is not None:
        limits["chain"] = CHAIN_PRICE_WINDOW[chain]
    if route_max_age is not None:
        limits["redemption route"] = route_max_age
    gross, debts = gross_and_debts(packet, net)
    return {
        "chain": chain, "height": height, "epoch": whole(packet, "epoch"), "packet_id": packet["packet_id"],
        "value_decimals": value_decimals, "coin_decimals": coin_decimals,
        "net_assets": net, "gross_assets": gross, "debts": debts,
        "classes": classes_of(packet, net), "sources": whole(packet, "source_count"),
        "supply": whole(packet, "circulating_supply"), "price": whole(packet, "nav_per_unit"),
        "submitted_block": submitted, "reading_block": read or None,
        "age_limits": limits, "challenge_blocks": whole(profile, "challenge_window_blocks"),
        "nav_policy": {"profile": profile["profile_id"], "valuation": profile["valuation_policy_hash"]},
    }


def perimeter(here, everywhere, facts):
    """Coins on Post Fiat, coins wrapped or in transit elsewhere, and whether they add up to the reading's supply."""
    return {"coins_on_post_fiat": here, "coins_elsewhere": everywhere - here,
            "supply_adds_up": here <= everywhere == facts["supply"]}


def redemption(open_now, cash, coins, price, keep_bps, coin_decimals):
    """What cashing in can pay right now, in value atoms: the cash there, or less if fewer coins qualify."""
    if not open_now:
        return {"redemption_open": False, "redemption_cash": cash, "redeemable_coins": coins, "redemption_pays": 0}
    pays = min(cash, coins * price // 10 ** coin_decimals) * keep_bps // BPS
    return {"redemption_open": True, "redemption_cash": cash, "redeemable_coins": coins, "redemption_pays": pays}


def from_app(record):
    """Task Node's public coin page, /api/l1/navcoin/profiles/NAME."""
    proof = record["proof"]
    if not record["coin"]["asset_id"] == record["asset"]["asset_id"] == proof["asset_id"]:
        raise NoAnswer("the page mixes records of different coins")
    height = whole(proof, "current_height")
    decimals = whole(record, "coin.valuation_decimals")
    packet = newest(proof.get("packets") or [], height)
    facts = common(packet, proof["active_profile"], height, proof["chain_id"], decimals,
                   whole(record, "asset.precision"),
                   whole(record, "route.max_nav_age_blocks") if record["route"] else None)
    if not isinstance(record["coin"]["retired"], bool):
        raise NoAnswer("the coin page does not say whether the coin is retired")
    cash_in, route = at(record, "coin.capabilities.cash_in.available"), record["route"]
    if not isinstance(cash_in, bool) or cash_in and route is None:
        raise NoAnswer("the coin page does not say whether coins can be cashed in, or for how much")
    if route is None:  # no route off the chain either, so the chain's own count is every coin there is
        counted, pays = whole(record, "asset.outstanding_supply"), {**redemption(False, 0, 0, 0, 0, 0), "redemption_last_block": None}
    else:
        counted, pays = whole(route, "authorized_valid_supply_atoms"), from_route(route, 6, facts, proof["asset_id"], cash_in)
    facts.update({"name": record["coin"]["name"], "asset_id": record["asset"]["asset_id"],
                  "retired": record["coin"]["retired"], **perimeter(whole(record, "asset.outstanding_supply"), counted, facts),
                  "issuer_can_freeze": at(record, "asset.freeze_enabled"),
                  "issuer_can_claw_back": at(record, "asset.clawback_enabled"), **pays})
    return facts


def old_chain(name):
    if name != OLD_CHAIN:
        raise NoAnswer(f"this file format is only known to use 8 decimals on {OLD_CHAIN}, not {name!r}")
    return name


def from_routes(record, coin):
    """An answer of the founders' routes reader (tools/nav-proof-watch), schema postfiat.navcoin.routes.v1."""
    found = [r for r in record["routes"] if coin and (coin.lower() in r["name"].lower().split() or coin == r["asset_id"])]
    if len(found) != 1:
        raise NoAnswer("pick one coin with --coin; this file holds: " + ", ".join(r["name"] for r in record["routes"]))
    r = found[0]
    packet, supply = r["proof"], r["source"]["supply"]
    if packet.get("state") != "finalized":
        raise NoAnswer("the reading is not finalized")
    facts = common(packet, packet["profile"], whole(r, "chain_height"), old_chain(r["source"]["proof"]["chain_id"]),
                   OLD_VALUE_DECIMALS, whole(r, "precision"), whole(supply, "max_nav_age_blocks"))
    where = [r["location"][k] for k in ("pftl_atoms", "ethereum_atoms", "in_flight_atoms", "other_venues_atoms")]
    if not all(isinstance(w, str) and w.isdecimal() for w in where):
        raise NoAnswer("the split of coins between chains is missing")
    facts.update({"name": r["name"], "asset_id": r["asset_id"], "retired": None,
                  **perimeter(int(where[0]), sum(map(int, where)), facts),
                  "issuer_can_freeze": None, "issuer_can_claw_back": None,
                  **from_route(supply, r["source"]["route"]["settlement_asset_precision"], facts, r["asset_id"])})
    return facts


def from_state(record):
    """A666's state, frozen by the founders on 11 November 2026, schema postfiat.z3.g2_selected_state.v1."""
    asset, nav, route = record["a666_asset"], record["a666_nav"], record["a666_primary_route"]
    packet = nav["finalized_packet"]
    if packet.get("state") != "finalized":
        raise NoAnswer("the reading is not finalized")
    facts = common(packet, nav["active_profile"], whole(record, "fleet.height"),
                   old_chain(record["fleet"]["chain_id"]), OLD_VALUE_DECIMALS, whole(asset, "precision"),
                   whole(route, "max_nav_age_blocks"))
    on_ethereum = whole(record, "ethereum_route_bindings.wrapped_navcoin_token.total_supply_atoms")
    facts.update({"name": asset["code"], "asset_id": asset["asset_id"], "retired": None,
                  **perimeter(whole(asset, "outstanding_supply"), whole(asset, "outstanding_supply") + on_ethereum, facts),
                  "issuer_can_freeze": asset["freeze_enabled"], "issuer_can_claw_back": asset["clawback_enabled"],
                  **from_route(route, record["pfusdc_family"]["asset"]["precision"], facts, asset["asset_id"])})
    return facts


def from_route(route, cash_decimals, facts, asset_id, open_now=True):
    """The chain's route record. Open means what Task Node's wallet checks before a cash-in (redeem/model.js): live, not
    paused, its supply adds up, inside its policy's blocks, and priced on this same reading."""
    if not all(isinstance(route.get(k), bool) for k in ("paused", "live_value_enabled", "invariant_holds")):
        raise NoAnswer("the record does not say whether redemption is paused or live")
    if route.get("native_nav_asset_id") != asset_id:
        raise NoAnswer("the redemption route belongs to another coin")
    # The wallet refuses a cash-in from one block before the route's terms end, so the last good block is two before.
    keep, last = whole(route, "redeem_multiplier_bps"), whole(route, "policy_expires_at_height") - 2
    if keep > BPS or facts["value_decimals"] < cash_decimals:
        raise NoAnswer("the redemption terms make no sense: it would pay more than the price, or in finer units")
    open_now = (open_now and not route["paused"] and route["live_value_enabled"] and route["invariant_holds"]
                and whole(route, "policy_valid_from_height") <= facts["height"] <= last
                and whole(route, "pricing_nav_epoch") == facts["epoch"])
    cash = whole(route, "settlement_reserve_atoms") * 10 ** (facts["value_decimals"] - cash_decimals)
    return {**redemption(open_now, cash, whole(route, "available_redeem_atoms"), facts["price"], keep,
                         facts["coin_decimals"]), "redemption_last_block": last}


def load_facts(raw, coin=None):
    record = parse(raw, "evidence")
    try:
        if at(record, "proof.schema") == "postfiat.nav_reserve_proof_status.v1":
            f = from_app(record)
            if coin and coin.lower() not in (f["name"].lower(), f["asset_id"]):
                raise NoAnswer(f"this page is {f['name']}, not {coin}: another coin")
            return f
        if at(record, "schema") == "postfiat.navcoin.routes.v1":
            return from_routes(record, coin)
        if at(record, "schema") == "postfiat.z3.g2_selected_state.v1":
            return from_state(record)
    except (KeyError, TypeError, AttributeError) as e:
        raise NoAnswer(f"evidence is missing something the check needs: {e!r}")
    raise NoAnswer("evidence is in none of the three formats this tool reads")


def load_policy(raw):
    p = parse(raw, "policy")
    want = {"schema", "name", "note", "haircut_bps", "unreported_debt_bps", "min_loan_coverage_ppm", "max_age_blocks",
            "max_share_of_supply_bps", "accept_missing_reading_block", "accept_issuer_freeze"}
    if not isinstance(p, dict) or p.get("schema") != POLICY_SCHEMA:
        raise NoAnswer(f"policy schema must be {POLICY_SCHEMA}")
    if set(p) != want:
        raise NoAnswer(f"policy fields differ: missing {sorted(want - set(p))}, unknown {sorted(set(p) - want)}")
    if not isinstance(p["haircut_bps"], dict) or set(p["haircut_bps"]) != set(CLASSES):
        raise NoAnswer(f"haircut_bps must name every proof class: {', '.join(CLASSES)}")
    for k in CLASSES:
        if p["haircut_bps"][k] is not None and whole(p, f"haircut_bps.{k}") > BPS:
            raise NoAnswer(f"haircut for {k} is over 100%")
    for k in ("unreported_debt_bps", "max_share_of_supply_bps"):
        if whole(p, k) > BPS:
            raise NoAnswer(f"{k} is over 100%")
    if whole(p, "min_loan_coverage_ppm") < PPM:
        raise NoAnswer("min_loan_coverage_ppm is under 100%: the loan would exceed the collateral")
    whole(p, "max_age_blocks")
    for k in ("accept_missing_reading_block", "accept_issuer_freeze"):
        if not isinstance(p[k], bool):
            raise NoAnswer(f"{k} must be true or false")
    return p


# ---------------------------------------------------------------- the decision

def counted_value(f, p):
    """Haircut gross assets, then take off reported debts in full and the policy's room for unreported ones."""
    net, gross = f["net_assets"], f["gross_assets"] if f["gross_assets"] is not None else f["net_assets"]
    if not net:
        return 0
    kept = sum(v * (BPS - p["haircut_bps"][k]) for k, v in f["classes"].items() if p["haircut_bps"][k] is not None)
    room = -(-gross * p["unreported_debt_bps"] // BPS)
    return max(0, kept * gross // (net * BPS) - (f["debts"] or 0) - room)


def usd(atoms, decimals, places=None):
    places = decimals if places is None else places
    q = atoms // 10 ** (decimals - places)
    head, tail = divmod(q, 10 ** places)
    return f"${head:,}" + (f".{tail:0{places}d}" if places else "")


def pct(bps):
    return f"{bps // 100}%" if bps % 100 == 0 else f"{bps / 100:.2f}%"


def evaluate(f, p, coins=None, loan=None):
    """The decision. `coins` in coin atoms, `loan` in value atoms. Every reason is listed, in a fixed order."""
    d, unit = f["value_decimals"], 10 ** f["coin_decimals"]
    fails, exceptions = [], []

    def fail(code, found, fix):
        fails.append({"code": code, "found": found, "to_pass": fix})

    if f["retired"]:
        fail("retired", "Task Node lists this coin as retired", "nothing would")
    if f["height"] < f["submitted_block"] + f["challenge_blocks"]:
        fail("challenge_open", "the reading can still be challenged",
             f"wait for block {f['submitted_block'] + f['challenge_blocks']:,}")

    # Age, against the strictest limit anyone sets: the chain, the proof profile, the redemption route or the policy.
    limits = {**f["age_limits"], "policy": p["max_age_blocks"]}
    max_age, start = min(limits.values()), f["reading_block"]
    if start is None:
        start = f["submitted_block"]
        if p["accept_missing_reading_block"]:
            exceptions.append("the reading block is not published, so age counts from the submission block")
        else:
            fail("reading_block_missing", "the record does not say when the assets were read",
                 "publish the reading block, or a policy that counts from the submission block")
    age, expires = f["height"] - start, start + max_age
    if f["redemption_last_block"] is not None:
        expires = min(expires, f["redemption_last_block"])
    if age > max_age:
        fail("reading_too_old", f"the reading is {age:,} blocks old", f"a reading at most {max_age} blocks old")

    # Does the coin's own accounting hold, before any haircut?
    if f["supply"] == 0:
        fail("no_coins", "no coins outstanding, so there is nothing to pledge and no limit per coin", "coins in circulation")
    elif f["price"] != f["net_assets"] * unit // f["supply"]:
        fail("price_mismatch", "the price is not net assets divided by coins", "a price that matches the reading")
    if f["supply_adds_up"] is False:
        fail("supply_mismatch", "the coins counted on each chain do not match the reading", "a reading taken after the last change")

    # What counts toward the loan.
    counted, out = counted_value(f, p), [k for k, v in f["classes"].items() if v and p["haircut_bps"][k] is None]
    if out and not counted:
        share = sum(f["classes"][k] for k in out) * BPS // f["net_assets"]
        fail("proof_class", f"{pct(share)} of net assets is {' and '.join(out)}, which this policy does not count",
             "assets proven in a class the policy counts")
    if f["classes"]["unclassified"] and p["haircut_bps"]["unclassified"] is not None:
        exceptions.append(f"assets the reading does not class count at a {pct(p['haircut_bps']['unclassified'])} haircut")
    if f["gross_assets"] is None:
        exceptions.append("the reading publishes net assets alone, so borrowing inside the reserve is unknown")
    elif not f["debts"]:
        exceptions.append("the reading reports no debts. If it is an account's net value, borrowing inside it is unknown")

    # Can a lender turn pledged coins into money?
    if not f["redemption_open"]:
        fail("redemption_closed", "coins cannot be cashed in", "an open redemption route")
    elif not f["redemption_pays"]:
        fail("redemption_empty", "redemption is open but has nothing to pay with", "cash set aside to redeem coins")
    control = [f[k] for k in ("issuer_can_freeze", "issuer_can_claw_back")]
    if any(v is not False for v in control):
        text = ("the record does not say whether the issuer can freeze or take back coins" if None in control
                else "the issuer can freeze or take back coins")
        if p["accept_issuer_freeze"]:
            exceptions.append(text)
        else:
            fail("issuer_control", text, "a coin whose record shows its issuer cannot")

    # Most to lend per coin = counted value / (coins x minimum coverage). That is the Glass post's sixth condition,
    # solved for the value of one claim. In total: what redemption can pay, or the policy's share of all coins,
    # whichever is less, over the same minimum coverage.
    cover, supply = p["min_loan_coverage_ppm"], f["supply"]
    per_coin = counted * unit * PPM // (supply * cover) if supply else None
    ceilings = {"redemption": f["redemption_pays"] * PPM // cover,
                "share_of_supply": counted * p["max_share_of_supply_bps"] * PPM // (BPS * cover) if supply else 0}
    bound = min(ceilings, key=ceilings.get)
    if not fails and not ceilings[bound]:
        fail("no_room", "the policy leaves nothing to lend", "more counted assets, or a lighter policy")

    ask = None
    if coins is not None:
        value = counted * coins // supply if supply else 0
        most = min(value * PPM // cover, ceilings[bound])
        ask = {"coins": coins, "loan": loan, "counted_collateral": value, "coverage_ppm": value * PPM // loan,
               "most_you_could_lend": most}
        if coins > supply:
            fail("more_than_exist", "the pledge is larger than the supply", "a pledge of coins that exist")
        elif loan > most:
            fail("loan_too_large", f"{usd(loan, d, 2)} asked, {usd(most, d, 2)} allowed", "a smaller loan or more coins")

    codes = {x["code"] for x in fails}
    status = ("REVOKED" if "retired" in codes else "CHALLENGED" if "challenge_open" in codes
              else "STALE" if codes & {"reading_too_old", "reading_block_missing"}
              else "DEFICIENT" if codes else "ACTIVE")
    active = status == "ACTIVE"
    return {
        "status": status, "issued_at_block": f["height"], "expires_after_block": expires,
        "age_blocks": age, "max_age_blocks": max_age, "max_age_set_by": min(limits, key=limits.get),
        "counted_value": counted, "loan_limit_per_coin": per_coin if active else None,
        "loan_limit_total": ceilings[bound] if active else 0, "limited_by": bound if active else None,
        "request": ask, "failures": fails, "exceptions": exceptions,
        "actions": {"new_loan": active, "repay": True, "add_collateral": True, "challenge": True},
    }


def suppose(f, changes):
    """Hypothetical facts, to see what would change the answer. Never a real passport."""
    f = dict(f)
    for key, text in changes:
        if key == "reading_block" and text.isdecimal() and int(text) <= f["height"]:
            f["reading_block"], f["submitted_block"] = int(text), min(f["height"], max(int(text), f["submitted_block"]))
        elif key == "supply":
            f["supply"] = atoms(text, f["coin_decimals"], key)
            f["price"] = f["net_assets"] * 10 ** f["coin_decimals"] // f["supply"] if f["supply"] else f["price"]
        elif key == "redemption_pays":
            f["redemption_pays"] = f["redemption_cash"] = atoms(text, f["value_decimals"], key)
            f["redemption_open"] = f["redemption_pays"] > 0
        else:
            raise NoAnswer(f"--what-if takes reading_block (up to now), supply or redemption_pays, not {key}={text}")
    return f


def passport(evidence_raw, policy_raw, coin=None, coins=None, loan=None, what_if=()):
    f, p = load_facts(evidence_raw, coin), load_policy(policy_raw)
    if what_if:
        f = suppose(f, what_if)
    body = {
        "schema": SCHEMA, "coin": f["name"], "hypothetical": bool(what_if),
        "observed": f, "evidence_root": digest(evidence_raw),
        "policy": p, "policy_root": digest(canonical(p)),
        "result": evaluate(f, p, coins, loan),
    }
    return {**body, "passport_id": digest(canonical(body))}


def recheck(given_raw, evidence_raw, policy_raw, height, live_raw=None):
    """The receiving side. Nobody signs a passport and anyone can recompute its id, so rebuild it from the evidence
    and the policy, compare every field, then test it at the receiver's own block."""
    given = parse(given_raw, "passport")
    try:
        f, ask = given["observed"], given["result"]["request"]
        coins, loan = (None, None) if ask is None else (whole(ask, "coins"), whole(ask, "loan"))
        if loan == 0:
            raise NoAnswer("the passport's loan is zero")
        rebuilt = passport(evidence_raw, policy_raw, f["asset_id"], coins, loan)
    except (KeyError, TypeError, AttributeError) as e:
        raise NoAnswer(f"the passport has a missing or malformed field: {e!r}")
    if canonical(rebuilt) != canonical(given):
        raise NoAnswer("the passport does not match its evidence and policy. Do not use it")
    if height < f["height"]:
        raise NoAnswer(f"block {height} is before the passport was issued at block {f['height']}")
    r = rebuilt["result"]
    if r["status"] != "ACTIVE":
        return False, f"{r['status']} when issued"
    if height > r["expires_after_block"]:
        return False, f"EXPIRED, good through block {r['expires_after_block']:,}, now {height:,}"
    if live_raw is not None:
        now = passport(live_raw, policy_raw, f["asset_id"])
        if now["observed"]["packet_id"] != f["packet_id"]:
            return False, "SUPERSEDED, the chain has a newer reading"
        if now["result"]["status"] != "ACTIVE":
            return False, "CHANGED, refused today: " + ", ".join(x["found"] for x in now["result"]["failures"])
        if now["result"]["loan_limit_total"] < (ask["loan"] if ask else r["loan_limit_total"]):
            return False, "CHANGED, less can be lent now than when it was issued"
    return True, f"ACTIVE through block {r['expires_after_block']:,}"


# ---------------------------------------------------------------- command line

def show(doc):
    f, r, p = doc["observed"], doc["result"], doc["policy"]
    d, unit = f["value_decimals"], 10 ** f["coin_decimals"]
    whole_coins = lambda n: f"{n // unit:,}.{n % unit:0{f['coin_decimals']}d}"
    split = ", ".join(f"{pct(v * BPS // f['net_assets'])} {k}" for k, v in f["classes"].items() if v)
    out = ["HYPOTHETICAL, not the coin's real state"] if doc["hypothetical"] else []
    out += [f"{f['name']}, policy \"{p['name']}\": {r['status']}",
           f"  chain {f['chain']}, block {f['height']:,}; {'read' if f['reading_block'] else 'submitted'} at block "
           f"{f['reading_block'] or f['submitted_block']:,}, {r['age_blocks']:,} blocks old "
           f"(limit {r['max_age_blocks']}, set by the {r['max_age_set_by']})",
           f"  observed: net assets {usd(f['net_assets'], d, 2)} ({split}), {whole_coins(f['supply'])} coins",
           f"  observed: {whole_coins(f['coins_on_post_fiat'])} coins on Post Fiat, {whole_coins(f['coins_elsewhere'])} on other "
           f"chains; {'adds up' if f['supply_adds_up'] else 'does NOT add up'} to the reading",
           f"  observed: redemption {'open' if f['redemption_open'] else 'closed'}, can pay "
           f"{usd(f['redemption_pays'], d, 2)} ({whole_coins(f['redeemable_coins'])} coins redeemable, "
           f"{usd(f['redemption_cash'], d, 2)} of cash)",
           f"  policy: counts {usd(r['counted_value'], d, 2)} after haircuts, debts and "
           f"{pct(p['unreported_debt_bps'])} for unreported debts"]
    if r["status"] == "ACTIVE":
        why = {"share_of_supply": f"the policy's {pct(p['max_share_of_supply_bps'])} of all coins",
               "redemption": f"what redemption can pay over {p['min_loan_coverage_ppm'] / PPM:g}x coverage"}[r["limited_by"]]
        out += [f"  limit: {usd(r['loan_limit_per_coin'], d, 4)} per coin, {usd(r['loan_limit_total'], d, 2)} in total, "
                f"limited by {why}", f"  good through block {r['expires_after_block']:,}"]
    else:
        out.append("  no new loan. Repaying, adding collateral and challenging stay open")
    if r["request"]:
        q = r["request"]
        out.append(f"  asked: {usd(q['loan'], d, 2)} on {whole_coins(q['coins'])} coins, coverage "
                   f"{q['coverage_ppm'] // PPM}.{q['coverage_ppm'] % PPM:06d}x")
    out += [f"  - {x['found']}. To pass: {x['to_pass']}" for x in r["failures"]]
    out += [f"  exception: {x}" for x in r["exceptions"]]
    return "\n".join(out + [f"  id {doc['passport_id']}"])


def atoms(text, decimals, what):
    head, _, tail = text.partition(".")
    if not (head + tail).isdecimal() or not head or len(tail) > decimals:
        raise NoAnswer(f"{what} must be a plain amount with at most {decimals} decimals: {text}")
    return int(head + tail.ljust(decimals, "0"))


def fetch(slug):
    if not slug.isalnum():
        raise NoAnswer(f"not a coin name: {slug}")
    req = urllib.request.Request(API + slug.lower(), headers={"User-Agent": "navcoin-passport"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except OSError as e:
        raise NoAnswer(f"could not read {API + slug.lower()}: {e}")


def read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError as e:
        raise NoAnswer(f"could not read {path}: {e.strerror}")


def write(path, raw):
    try:
        with open(path, "wb") as fh:
            fh.write(raw)
    except OSError as e:
        raise NoAnswer(f"could not write {path}: {e.strerror}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("fetch", help="save a coin's public record")
    a.add_argument("slug"); a.add_argument("--out", required=True)
    a = sub.add_parser("issue", help="evaluate a coin under a policy")
    src = a.add_mutually_exclusive_group(required=True)
    src.add_argument("--live", metavar="COIN"); src.add_argument("--evidence")
    a.add_argument("--policy", required=True); a.add_argument("--coin", help="which coin, if the file holds several")
    a.add_argument("--coins"); a.add_argument("--loan", help="US dollars")
    a.add_argument("--what-if", action="append", default=[], metavar="NAME=VALUE",
                   help="suppose a different reading_block, supply or redemption_pays")
    a.add_argument("--out", help="save the passport"); a.add_argument("--save-evidence", help="save what --live read")
    a = sub.add_parser("check", help="re-verify someone's passport at your block")
    for name in ("--passport", "--evidence", "--policy"):
        a.add_argument(name, required=True)
    now = a.add_mutually_exclusive_group(required=True)
    now.add_argument("--at", type=int, help="the current block")
    now.add_argument("--live", metavar="COIN", help="read the current block and newest reading from the coin's page")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "fetch":
            raw = fetch(args.slug)
            f = load_facts(raw)
            write(args.out, raw)
            print(f"saved {f['name']} at block {f['height']:,}, {len(raw):,} bytes, {digest(raw)[:25]}...")
            return 0
        if args.cmd == "check":
            live = fetch(args.live) if args.live else None
            height = load_facts(live)["height"] if live else args.at
            ok, why = recheck(read(args.passport), read(args.evidence), read(args.policy), height, live)
            print(("within the policy: " if ok else "refused: ") + why)
            return 0 if ok else 1
        raw = fetch(args.live) if args.live else read(args.evidence)
        policy = read(args.policy)
        if (args.coins is None) != (args.loan is None):
            raise NoAnswer("--coins and --loan go together")
        coins = loan = None
        if args.coins:
            f = load_facts(raw, args.coin)
            coins, loan = atoms(args.coins, f["coin_decimals"], "--coins"), atoms(args.loan, f["value_decimals"], "--loan")
            if not loan:
                raise NoAnswer("--loan must be more than zero")
        changes = [tuple(c.partition("=")[::2]) for c in args.what_if]
        if changes and args.out:
            raise NoAnswer("a hypothetical passport cannot be saved")
        doc = passport(raw, policy, args.coin, coins, loan, changes)
        if args.save_evidence:
            write(args.save_evidence, raw)
        if args.out:
            write(args.out, json.dumps(doc, indent=1, sort_keys=True).encode("ascii") + b"\n")
        print(show(doc))
        return 0 if doc["result"]["status"] == "ACTIVE" and not doc["hypothetical"] else 1
    except NoAnswer as e:
        print(f"no answer: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
