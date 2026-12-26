"""python -m unittest -v test_navcoin_passport   (no network)"""
import contextlib
import copy
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import navcoin_passport as np

HERE = pathlib.Path(__file__).parent
B24, BMNRC, A666, NOV10 = (HERE / "evidence" / n for n in (
    "b24-2026-12-26.json", "bmnrc-2026-12-26.json", "a666-2026-11-11.json", "a666-bmnrc-2026-11-10.json"))
LENDER, TREASURY = (HERE / "policies" / n for n in ("lender.json", "treasury.json"))


def issue(evidence, pol, **kw):
    e = evidence if isinstance(evidence, bytes) else evidence.read_bytes()
    return np.passport(e, pol.read_bytes(), **kw)


def edited(path, change):
    d = json.loads(path.read_bytes())
    change(d)
    return json.dumps(d).encode()


def codes(result):
    return [x["code"] for x in result["failures"]]


def healthy(**kw):
    """A coin that passes. The tests below break one thing about it at a time."""
    f = {"name": "T", "asset_id": "t", "chain": "test", "height": 1000, "epoch": 1, "packet_id": "x",
         "value_decimals": 6, "coin_decimals": 6, "net_assets": 240_000_000_000, "gross_assets": 240_000_000_000,
         "debts": 0, "sources": 1, "supply": 240_000_000_000, "price": 1_000_000,
         "classes": {"cryptographic": 240_000_000_000, "controlled": 0, "attested": 0, "overlay": 0, "unclassified": 0},
         "submitted_block": 990, "reading_block": 985, "age_limits": {"proof profile": 900, "chain": 100},
         "challenge_blocks": 0, "retired": False, "supply_adds_up": True, "redemption_open": True,
         "redemption_cash": 240_000_000_000, "redeemable_coins": 240_000_000_000, "redemption_pays": 240_000_000_000,
         "issuer_can_freeze": False, "issuer_can_claw_back": False, "redemption_last_block": None}
    return {**f, **kw}


def policy(**kw):
    p = json.loads(TREASURY.read_bytes())
    return {**p, "unreported_debt_bps": 0, "max_share_of_supply_bps": 10_000, **kw}


class KnownAnswers(unittest.TestCase):
    def test_reproduces_the_worked_example_in_the_glass_post(self):
        # Post Fiat, "Glass", 15 August 2026: 240,000 gross, 20% haircut, 192,000 eligible, 160,000 owed,
        # 1.200000x coverage against a 1.100000x minimum, status ACTIVE.
        r = np.evaluate(healthy(), policy(), coins=240_000_000_000, loan=160_000_000_000)
        self.assertEqual((r["counted_value"], r["request"]["coverage_ppm"], r["status"]),
                         (192_000_000_000, 1_200_000, "ACTIVE"))

    def test_the_limit_sits_exactly_at_minimum_coverage(self):
        pledge = 240_000_000_000
        top = np.evaluate(healthy(), policy(), coins=pledge, loan=1)["request"]["most_you_could_lend"]
        r = np.evaluate(healthy(), policy(), coins=pledge, loan=top)
        self.assertEqual((r["status"], r["request"]["coverage_ppm"]), ("ACTIVE", 1_100_000))
        self.assertEqual(codes(np.evaluate(healthy(), policy(), coins=pledge, loan=top + 1)), ["loan_too_large"])

    def test_haircut_goes_on_gross_assets_and_debts_come_off_in_full(self):
        # A666's Aave leg, August 2026: 564.66228620 of assets, 200.94965843 of debts. 20% off the net would count
        # 290.97. 20% off the gross, less the debts, counts 250.78.
        gross, debts = 56_466_228_620, 20_094_965_843
        net = gross - debts
        f = healthy(net_assets=net, gross_assets=gross, debts=debts, classes={**healthy()["classes"], "cryptographic": net})
        self.assertEqual(np.counted_value(f, policy()), 25_078_017_053)

    def test_redemption_cash_matches_the_founders_own_count(self):
        # Their record says the cash backs 120.222695 A666. Cash over price gives the same.
        f = np.load_facts(NOV10.read_bytes(), "a666")
        self.assertEqual(f["redemption_cash"] * 10**6 // f["price"], 120_222_695)

    def test_two_records_of_a666_agree(self):
        a, b = np.load_facts(A666.read_bytes()), np.load_facts(NOV10.read_bytes(), "a666")
        for k in ("asset_id", "packet_id", "net_assets", "supply", "price", "redemption_pays", "redemption_cash", "chain"):
            self.assertEqual(a[k], b[k], k)


class RealCoins(unittest.TestCase):
    def test_live_coins_are_refused_with_every_reason(self):
        for path in (B24, BMNRC):
            for pol, extra in ((LENDER, ["proof_class"]), (TREASURY, [])):
                r = issue(path, pol)["result"]
                self.assertEqual(r["status"], "STALE")
                self.assertEqual(codes(r), ["reading_too_old", "no_coins"] + extra + ["redemption_closed"])
                self.assertEqual((r["loan_limit_per_coin"], r["loan_limit_total"]), (None, 0))

    def test_a666_same_facts_two_policies_two_answers(self):
        r = issue(A666, TREASURY)["result"]
        self.assertEqual((r["status"], r["limited_by"], r["expires_after_block"]), ("ACTIVE", "redemption", 1208))
        self.assertEqual((r["loan_limit_per_coin"], r["loan_limit_total"]), (29_714_850, 10_713_211_724))  # $0.29714850 and $107.13211724
        self.assertEqual(len(r["exceptions"]), 4)
        r = issue(A666, LENDER)["result"]
        self.assertEqual((r["status"], codes(r)), ("STALE", ["reading_block_missing", "proof_class", "issuer_control"]))

    def test_redemption_pays_the_smaller_of_cash_and_redeemable_coins(self):
        f = np.load_facts(A666.read_bytes())
        self.assertEqual((f["redemption_cash"], f["redeemable_coins"], f["redemption_pays"]),
                         (14_034_426_200, 101_000_000, 11_784_532_897))
        self.assertEqual(np.redemption(True, 50, 10**6, 100, np.BPS, 6)["redemption_pays"], 50)

    def test_bmnrc_in_november_had_nothing_to_redeem_with(self):
        r = issue(NOV10, TREASURY, coin="BMNR")["result"]
        self.assertEqual((r["status"], codes(r)), ("DEFICIENT", ["redemption_empty"]))


class WhatIf(unittest.TestCase):
    """The answer follows the inputs. Change one and only its own reason goes away."""
    CHANGES = {"reading_too_old": ("reading_block", "12100"), "no_coins": ("supply", "400000"),
               "redemption_closed": ("redemption_pays", "50000")}

    def test_each_b24_reason_goes_with_its_own_input(self):
        for reason, change in self.CHANGES.items():
            doc = issue(B24, TREASURY, what_if=[change])
            self.assertTrue(doc["hypothetical"])
            self.assertEqual(set(codes(doc["result"])), set(self.CHANGES) - {reason})
        r = issue(B24, TREASURY, what_if=list(self.CHANGES.values()))["result"]
        self.assertEqual((r["status"], r["loan_limit_total"]), ("ACTIVE", 45_454_545_454))
        self.assertEqual(codes(issue(B24, LENDER, what_if=list(self.CHANGES.values()))["result"]), ["proof_class"])

    def test_a_hypothetical_passport_fails_the_check(self):
        doc = issue(B24, TREASURY, what_if=list(self.CHANGES.values()))
        with self.assertRaisesRegex(np.NoAnswer, "does not match"):
            np.recheck(json.dumps(doc).encode(), B24.read_bytes(), TREASURY.read_bytes(), 12_134)

    def test_only_three_things_can_be_supposed(self):
        for change in (("net_assets", "1"), ("reading_block", "99999"), ("reading_block", "x")):
            with self.assertRaisesRegex(np.NoAnswer, "--what-if takes"):
                issue(B24, TREASURY, what_if=[change])

    def test_a_coin_page_with_an_open_route(self):
        # The page's own fields once a coin opens, filled with made-up amounts.
        def opened(d):
            d["coin"]["capabilities"]["cash_in"]["available"] = True
            d["proof"]["packets"][0].update(observation_not_after=12_100, submitted_at_height=12_105,
                                            circulating_supply=400_000_000_000, nav_per_unit=1_058_750)
            d["route"] = {"paused": False, "settlement_reserve_atoms": 50_000_000_000, "available_redeem_atoms": 40_000_000_000,
                          "redeem_multiplier_bps": 9995, "max_nav_age_blocks": 100, "authorized_valid_supply_atoms": 400_000_000_000,
                          "live_value_enabled": True, "invariant_holds": True, "policy_valid_from_height": 12_000,
                          "policy_expires_at_height": 12_900, "pricing_nav_epoch": 4, "native_nav_asset_id": d["asset"]["asset_id"]}
        r = issue(edited(B24, opened), TREASURY)
        self.assertEqual((r["result"]["status"], r["observed"]["redemption_pays"]), ("ACTIVE", 42_328_825_000))
        for change, code in ((lambda d: d["route"].update(paused=True), "redemption_closed"),
                             (lambda d: d["route"].update(live_value_enabled=False), "redemption_closed"),
                             (lambda d: d["route"].update(invariant_holds=False), "redemption_closed"),
                             (lambda d: d["route"].update(policy_expires_at_height=12_135), "redemption_closed"),
                             (lambda d: d["route"].update(policy_valid_from_height=12_135), "redemption_closed"),
                             (lambda d: d["route"].update(pricing_nav_epoch=3), "redemption_closed"),
                             (lambda d: d["route"].update(authorized_valid_supply_atoms=1), "supply_mismatch")):
            self.assertEqual(codes(issue(edited(B24, lambda d: (opened(d), change(d))), TREASURY)["result"]), [code])


class Expiry(unittest.TestCase):
    def setUp(self):
        self.e, self.p = A666.read_bytes(), TREASURY.read_bytes()
        self.doc = json.dumps(np.passport(self.e, self.p)).encode()

    def test_good_through_the_last_block_then_expired(self):
        self.assertEqual(np.recheck(self.doc, self.e, self.p, 1208), (True, "ACTIVE through block 1,208"))
        self.assertEqual(np.recheck(self.doc, self.e, self.p, 1209), (False, "EXPIRED, good through block 1,208, now 1,209"))

    def test_the_block_after_the_limit_is_stale(self):
        for height, status in ((1085, "ACTIVE"), (1086, "STALE")):
            self.assertEqual(np.evaluate(healthy(height=height), policy())["status"], status)

    def test_the_strictest_limit_wins(self):
        for facts, pol, want in ((100, 5000, (100, "chain")), (100, 40, (40, "policy"))):
            r = np.evaluate(healthy(age_limits={"chain": facts, "proof profile": 900}), policy(max_age_blocks=pol))
            self.assertEqual((r["max_age_blocks"], r["max_age_set_by"]), want)

    def test_a_newer_reading_replaces_it(self):
        def live(change):
            return np.recheck(self.doc, self.e, self.p, 1180, edited(A666, change))
        route = lambda **kw: lambda d: d["a666_primary_route"].update(**kw)
        self.assertEqual(live(lambda d: None), (True, "ACTIVE through block 1,208"))
        self.assertEqual(live(lambda d: d["a666_nav"]["finalized_packet"].update(packet_id="newer")), (False, "SUPERSEDED, the chain has a newer reading"))
        self.assertEqual(live(route(paused=True)), (False, "CHANGED, refused today: coins cannot be cashed in"))
        self.assertEqual(live(route(available_redeem_atoms=100_000_000)), (False, "CHANGED, less can be lent now than when it was issued"))
        with self.assertRaisesRegex(np.NoAnswer, "another coin"):
            np.recheck(self.doc, self.e, self.p, 1180, B24.read_bytes())

    def test_the_route_policy_can_end_first(self):
        e = edited(A666, lambda d: d["a666_primary_route"].update(policy_expires_at_height=1182))
        self.assertEqual(np.passport(e, self.p)["result"]["expires_after_block"], 1180)

    def test_a_passport_cannot_step_around_a_newer_reading(self):
        # Issued on yesterday's file. The same check against today's file, which holds a newer reading, refuses it.
        old = edited(B24, lambda d: (d["proof"].update(current_height=5_400), d["proof"]["packets"].pop(0)))
        doc = json.dumps(np.passport(old, self.p)).encode()
        self.assertEqual(json.loads(doc)["observed"]["epoch"], 3)
        with self.assertRaisesRegex(np.NoAnswer, "does not match"):
            np.recheck(doc, B24.read_bytes(), self.p, 12_134)

    def test_not_valid_before_it_was_issued(self):
        with self.assertRaisesRegex(np.NoAnswer, "before the passport was issued"):
            np.recheck(self.doc, self.e, self.p, 1176)

    def test_a_refusal_never_becomes_a_pass(self):
        e = B24.read_bytes()
        doc = json.dumps(np.passport(e, self.p)).encode()
        self.assertEqual(np.recheck(doc, e, self.p, 12_134), (False, "STALE when issued"))


class Altered(unittest.TestCase):
    def setUp(self):
        self.e, self.p = A666.read_bytes(), TREASURY.read_bytes()
        self.doc = np.passport(self.e, self.p)

    def refuse(self, doc=None, e=None, p=None):
        with self.assertRaisesRegex(np.NoAnswer, "does not match"):
            np.recheck(json.dumps(doc or self.doc).encode(), e or self.e, p or self.p, 1180)

    def test_any_changed_field_is_caught_even_with_a_fresh_id(self):
        def leaves(o, path=()):
            for k, v in (o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ()):
                yield from leaves(v, path + (k,)) if isinstance(v, (dict, list)) and v else [(path + (k,), v)]
        tried = 0
        for path, old in list(leaves(self.doc)):
            if path in (("observed", "asset_id"), ("observed", "height"), ("result", "request")):
                continue  # these choose what is rebuilt; the next test covers them
            bad = copy.deepcopy(self.doc)
            spot = bad
            for k in path[:-1]:
                spot = spot[k]
            spot[path[-1]] = "changed" if old != "changed" else 0
            if path != ("passport_id",):
                bad["passport_id"] = np.digest(np.canonical({k: v for k, v in bad.items() if k != "passport_id"}))
            self.refuse(bad)
            tried += 1
        self.assertGreater(tried, 60)

    def test_the_block_and_the_loan_cannot_be_rewritten(self):
        for change in (lambda d: d["observed"].update(height=1176), lambda d: d["result"].update(
                request={"coins": 10**6, "loan": 1, "counted_collateral": 1, "coverage_ppm": 1, "most_you_could_lend": 1})):
            bad = copy.deepcopy(self.doc)
            change(bad)
            self.refuse(bad)

    def test_a_malformed_loan_gives_no_answer(self):
        for ask in ({"coins": 1, "loan": 0}, {"coins": "x", "loan": 1}, [1]):
            bad = copy.deepcopy(self.doc)
            bad["result"]["request"] = ask
            with self.assertRaises(np.NoAnswer):
                np.recheck(json.dumps(bad).encode(), self.e, self.p, 1180)

    def test_different_evidence_or_policy(self):
        self.refuse(e=self.e.replace(b'"settlement_reserve_atoms": 140344262', b'"settlement_reserve_atoms": 940344262'))
        self.refuse(p=self.p.replace(b'"unclassified": 7000', b'"unclassified": 6999'))


class OneThingWrong(unittest.TestCase):
    """The healthy coin passes. Each change alone must stop new loans and give its own reason, and no other."""

    def test_baseline_passes(self):
        self.assertEqual(np.evaluate(healthy(), policy())["status"], "ACTIVE")

    def test_each_alone(self):
        overlay = {**healthy()["classes"], "cryptographic": 0, "overlay": 240_000_000_000}
        cases = {"retired": healthy(retired=True), "challenge_open": healthy(challenge_blocks=11),
                 "reading_too_old": healthy(height=1086), "no_coins": healthy(supply=0),
                 "price_mismatch": healthy(price=999_999), "supply_mismatch": healthy(supply_adds_up=False),
                 "proof_class": healthy(classes=overlay),
                 "redemption_closed": healthy(redemption_open=False, redemption_pays=0),
                 "redemption_empty": healthy(redemption_pays=0)}
        for code, facts in cases.items():
            with self.subTest(code):
                r = np.evaluate(facts, policy())
                self.assertEqual(codes(r), [code])
                self.assertEqual((r["loan_limit_per_coin"], r["loan_limit_total"]), (None, 0))
                self.assertEqual(r["actions"], {"new_loan": False, "repay": True, "add_collateral": True, "challenge": True})
                self.assertEqual(r["status"], {"retired": "REVOKED", "challenge_open": "CHALLENGED",
                                               "reading_too_old": "STALE"}.get(code, "DEFICIENT"))

    def test_what_the_policy_may_accept_is_listed_as_an_exception(self):
        for kw, field, code in (({"issuer_can_freeze": True}, "accept_issuer_freeze", "issuer_control"),
                                ({"issuer_can_claw_back": None}, "accept_issuer_freeze", "issuer_control"),
                                ({"reading_block": None}, "accept_missing_reading_block", "reading_block_missing")):
            base = len(np.evaluate(healthy(), policy())["exceptions"])
            yes, no = (np.evaluate(healthy(**kw), policy(**{field: v})) for v in (True, False))
            self.assertEqual((codes(yes), len(yes["exceptions"])), ([], base + 1))
            self.assertEqual((codes(no), len(no["exceptions"])), ([code], base))

    def test_a_policy_that_leaves_nothing_to_lend(self):
        for kw in ({"unreported_debt_bps": 8000}, {"max_share_of_supply_bps": 0}):
            r = np.evaluate(healthy(), policy(**kw))
            self.assertEqual((r["status"], codes(r)), ("DEFICIENT", ["no_room"]))

    def test_a_pledge_larger_than_the_supply(self):
        self.assertEqual(codes(np.evaluate(healthy(), policy(), coins=240_000_000_001, loan=1)), ["more_than_exist"])

    def test_a_stricter_policy_never_lends_more(self):
        base = np.evaluate(healthy(), policy())["loan_limit_per_coin"]
        for kw in ({"haircut_bps": {**policy()["haircut_bps"], "cryptographic": 2001}}, {"unreported_debt_bps": 1},
                   {"min_loan_coverage_ppm": 1_110_000}):
            self.assertLess(np.evaluate(healthy(), policy(**kw))["loan_limit_per_coin"], base)


class MissingData(unittest.TestCase):
    """No answer, exit code 2, and the name of what is missing. Never a pass."""

    def no(self, path, change, words, coin=None):
        with self.assertRaisesRegex(np.NoAnswer, words):
            issue(edited(path, change), TREASURY, coin=coin)

    def test_each_field_the_decision_needs(self):
        for path, where, names in (
                (B24, lambda d: d["proof"], ("current_height", "active_profile", "chain_id", "asset_id")),
                (B24, lambda d: d["asset"], ("precision", "outstanding_supply")),
                (B24, lambda d: d["coin"], ("valuation_decimals", "retired")), (B24, lambda d: d, ("route",)),
                (B24, lambda d: d["proof"]["packets"][0], (
                    "epoch", "verified_net_assets", "circulating_supply", "nav_per_unit", "submitted_at_height",
                    "attested_value", "source_count", "total_liabilities", "packet_id", "gross_assets", "observation_not_after")),
                (A666, lambda d: d["a666_nav"]["finalized_packet"], ("verified_net_assets", "circulating_supply")),
                (A666, lambda d: d["a666_primary_route"], (
                    "settlement_reserve_atoms", "available_redeem_atoms", "redeem_multiplier_bps", "max_nav_age_blocks")),
                (A666, lambda d: d["a666_asset"], ("freeze_enabled", "outstanding_supply")),
                (A666, lambda d: d["ethereum_route_bindings"]["wrapped_navcoin_token"], ("total_supply_atoms",))):
            for name in names:
                with self.subTest(name):
                    self.no(path, lambda d: where(d).pop(name), name)

    def test_a_number_must_be_a_whole_number(self):
        for bad in (1.5, True, "423500110000", -1, None):
            with self.subTest(bad):
                self.no(B24, lambda d: d["proof"]["packets"][0].update(verified_net_assets=bad), "whole number")

    def test_inconsistent_records(self):
        first = lambda d: d["proof"]["packets"][0]
        self.no(B24, lambda d: first(d).update(attested_value=423500110001), "more than net assets")
        self.no(B24, lambda d: first(d).update(total_liabilities=1), "is not net assets")
        self.no(B24, lambda d: first(d).update(observation_not_after=6785), "out of order")
        self.no(B24, lambda d: d["proof"]["packets"].append(first(d)), "claim epoch")
        self.no(B24, lambda d: [p.update(state="pending") for p in d["proof"]["packets"]], "no finalized reading")
        self.no(B24, lambda d: d["asset"].update(asset_id="other"), "different coins")
        self.no(B24, lambda d: d["coin"]["capabilities"]["cash_in"].update(available=True), "for how much")
        self.no(A666, lambda d: d["a666_nav"]["finalized_packet"].update(state="challenged"), "not finalized")
        self.no(A666, lambda d: d["a666_primary_route"].pop("paused"), "whether redemption is paused")
        self.no(A666, lambda d: d["a666_primary_route"].update(native_nav_asset_id="x"), "belongs to another coin")
        self.no(A666, lambda d: d["a666_primary_route"].update(redeem_multiplier_bps=10_001), "make no sense")
        self.no(B24, lambda d: d["coin"].update(retired=None), "whether the coin is retired")
        self.no(NOV10, lambda d: d["routes"][0]["proof"].update(state="challenged"), "not finalized", "a666")
        self.no(NOV10, lambda d: d["routes"][0]["location"].update(pftl_atoms=None), "split of coins", "a666")
        self.no(NOV10, lambda d: None, "pick one coin")
        self.no(B24, lambda d: None, "not a666", "a666")

    def test_an_unknown_chain(self):
        self.no(B24, lambda d: d["proof"].update(chain_id="postfiat-mainnet"), "does not know the chain")
        self.no(A666, lambda d: d["fleet"].update(chain_id="postfiat-testnet-1"), "only known to use 8 decimals")
        self.no(NOV10, lambda d: d["routes"][0]["source"]["proof"].update(chain_id="x"), "only known to use 8 decimals", "a666")

    def test_unreadable_files(self):
        for raw, words in ((b"\xff\xfe", "not valid JSON"), (b"{", "not valid JSON"), (b'{"a":1,"a":2}', "appears twice"),
                           (b'{"a":NaN}', "not a number"), (b"{}", "none of the three formats")):
            with self.assertRaisesRegex(np.NoAnswer, words):
                np.load_facts(raw)
        for raw, words in ((b"\x00", "passport is not valid JSON"), (b'{"result": {"request": null}}', "missing or malformed field")):
            with self.assertRaisesRegex(np.NoAnswer, words):
                np.recheck(raw, A666.read_bytes(), TREASURY.read_bytes(), 1180)

    def test_policies_must_be_complete(self):
        for change, words in ((lambda p: p.pop("max_age_blocks"), "missing"), (lambda p: p.update(extra=1), "unknown"),
                              (lambda p: p.update(schema="other"), "policy schema"),
                              (lambda p: p["haircut_bps"].pop("attested"), "every proof class"),
                              (lambda p: p.update(haircut_bps=5), "every proof class"),
                              (lambda p: p["haircut_bps"].update(attested=10_001), "haircut for attested is over"),
                              (lambda p: p.update(unreported_debt_bps=10_001), "unreported_debt_bps is over"),
                              (lambda p: p.update(min_loan_coverage_ppm=999_999), "under 100%"),
                              (lambda p: p.update(accept_issuer_freeze=1), "true or false")):
            with self.assertRaisesRegex(np.NoAnswer, words):
                np.load_policy(edited(TREASURY, change))


class CommandLine(unittest.TestCase):
    def run_it(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            return np.main([str(a) for a in args]), out.getvalue(), err.getvalue()

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as t:
            doc = pathlib.Path(t) / "p.json"
            args = ("--evidence", A666, "--policy", TREASURY)
            self.assertEqual(self.run_it("issue", *args, "--out", doc)[0], 0)
            self.assertEqual(self.run_it("check", "--passport", doc, *args, "--at", 1208)[0], 0)
            self.assertEqual(self.run_it("check", "--passport", doc, *args, "--at", 1209)[0], 1)
            doc.write_bytes(doc.read_bytes()[:-40])
            self.assertEqual(self.run_it("check", "--passport", doc, *args, "--at", 1208)[0], 2)
        self.assertEqual(self.run_it("issue", "--evidence", B24, "--policy", LENDER)[0], 1)

    def test_live_reads(self):
        reply = lambda *a, **k: io.BytesIO(B24.read_bytes())
        with mock.patch.object(np.urllib.request, "urlopen", reply), tempfile.TemporaryDirectory() as t:
            doc, saved = pathlib.Path(t) / "p.json", pathlib.Path(t) / "e.json"
            self.assertEqual(self.run_it("issue", "--live", "b24", "--policy", TREASURY, "--out", doc, "--save-evidence", saved)[0], 1)
            self.assertEqual(saved.read_bytes(), B24.read_bytes())
            code, out, _ = self.run_it("check", "--passport", doc, "--evidence", saved, "--policy", TREASURY, "--live", "b24")
            self.assertEqual((code, out), (1, "refused: STALE when issued\n"))
            self.assertEqual(self.run_it("fetch", "b24", "--out", saved)[0], 0)

    def test_no_connection_gives_no_answer(self):
        with mock.patch.object(np.urllib.request, "urlopen", side_effect=OSError("no network")):
            code, out, err = self.run_it("issue", "--live", "b24", "--policy", TREASURY)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("could not read https://tasknode.postfiat.org", err)

    def test_a_hypothetical_pass_never_exits_0(self):
        args = ("issue", "--evidence", B24, "--policy", TREASURY)
        for name, value in WhatIf.CHANGES.values():
            args += ("--what-if", f"{name}={value}")
        code, out, _ = self.run_it(*args)
        self.assertEqual((code, out.splitlines()[0]), (1, "HYPOTHETICAL, not the coin's real state"))
        self.assertIn(": ACTIVE", out)

    def test_a_loan_request(self):
        args = ("issue", "--evidence", A666, "--policy", TREASURY, "--coins", "100", "--loan")
        self.assertEqual(self.run_it(*args, "29.71")[0], 0)
        code, out, _ = self.run_it(*args, "29.72")
        self.assertEqual(code, 1)
        self.assertIn("$29.72 asked, $29.71 allowed", out)

    def test_bad_input_gives_no_answer(self):
        args = ("issue", "--evidence", A666, "--policy", TREASURY)
        for extra, words in ((("--coins", "100"), "go together"), (("--coins", "100", "--loan", "0"), "more than zero"),
                             (("--coins", "1e3", "--loan", "5"), "plain amount"),
                             (("--coins", "1.0000001", "--loan", "5"), "plain amount"),
                             (("--what-if", "supply=5", "--out", HERE / "absent" / "x.json"), "cannot be saved"),
                             (("--out", HERE / "absent" / "x.json"), "could not write")):
            code, out, err = self.run_it(*args, *extra)
            self.assertEqual((code, out), (2, ""))
            self.assertIn(words, err)
        code, _, err = self.run_it("issue", "--evidence", HERE / "absent.json", "--policy", TREASURY)
        self.assertEqual((code, "could not read" in err), (2, True))
        code, _, err = self.run_it("issue", "--live", "../b24", "--policy", TREASURY)
        self.assertEqual((code, "not a coin name" in err), (2, True))


if __name__ == "__main__":
    unittest.main()
