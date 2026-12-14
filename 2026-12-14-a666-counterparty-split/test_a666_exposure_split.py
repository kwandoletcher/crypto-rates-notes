"""Reference checks for a666_exposure_split.py.

Vectors come from standard hashes, Post Fiat's published A666 leg files (inputs/), and the archived public reads
(reads_a666.json). Run: python -m unittest test_a666_exposure_split -v
"""
import json
import os
import unittest

import a666_exposure_split as x

HERE = os.path.dirname(os.path.abspath(__file__))


def read_json(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def archived(label_prefix, epoch_height=None):
    reads = x.read_archive(os.path.join(HERE, "reads_a666.json"))["reads"]
    for r in reads:
        if r["label"].startswith(label_prefix) and (epoch_height is None or epoch_height in json.dumps(r["body"])):
            return r
    raise KeyError(label_prefix)


class Codecs(unittest.TestCase):
    def test_keccak_known(self):
        self.assertEqual(x.keccak256(b"").hex(), "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        self.assertEqual(x.keccak256(b"Transfer(address,address,uint256)").hex()[:8], "ddf252ad")

    def test_hypercore_snapshot_topic(self):
        # topic0 of the reader contract's log, as served by the public HyperEVM node
        log = archived("Hyperliquid HyperEVM eth_getBlockReceipts")["response"]["result"]
        topics = [lg["topics"][0] for rc in log for lg in rc["logs"]]
        self.assertIn("0x" + x.keccak256(x.HL_EVENT).hex(), topics)

    def test_base58_stake_program(self):
        raw = x.b58decode("Stake11111111111111111111111111111111111111")
        self.assertEqual(raw.hex(), "06a1d8179137542a983437bdfe2a7ab2557f535c8a78722b68a49dc000000000")
        self.assertEqual(x.b58encode(raw), "Stake11111111111111111111111111111111111111")

    def test_chainlink_answer(self):
        raw = "0x" + "".join(v.to_bytes(32, "big").hex() for v in (5, 187960642660, 1, 1785702871, 5))
        self.assertEqual(x.chainlink_answer(raw), (187960642660, 1785702871))


class HyperliquidRules(unittest.TestCase):
    def payload(self):
        """Hand-built snapshot: account value $100 (withdrawable $60), ntl_pos $500, one short perp, one spot token."""
        w = lambda v: (v % (1 << 256)).to_bytes(32, "big")
        acct = bytes.fromhex("1455bd7fbfbf92a171ef36025e13959e3b0ad8c0")
        head = b"\0" * 12 + acct + w(100_000_000) + w(40_000_000) + w(500_000_000) + w(100_000_000) + w(60_000_000)
        perps = w(1) + w(1) + w(-5000) + w(100000)            # perp 1: szi -0.5 (szDecimals 4), mark 1000.00
        spots = w(1) + w(404) + w(250_000_000) + w(50_000_000) + w(8) + w(36_000_000_000)   # 2.5 units, 0.5 held, $360
        return head + w(256) + w(256 + len(perps)) + perps + spots

    def test_decode_and_values(self):
        snap = x.hl_decode_payload(self.payload())
        self.assertEqual(snap["account"], "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0")
        self.assertEqual(snap["perps"], [{"perp": 1, "szi": -5000, "mark_px": 100000}])
        v = x.hl_values(snap)
        self.assertEqual(v["cash_usd_e8"], 10_000_000_000)          # $100 account value as cash
        self.assertEqual(v["spot_usd_e8"], 90_000_000_000)          # 2.5 x $360 = $900 (locked $180 + unlocked $720)
        self.assertEqual(v["perp_notional_usd_e8"], 50_000_000_000)  # 0.5 x $1000 = $500 = ntl_pos
        self.assertTrue(v["perp_notional_matches_account"])
        self.assertEqual(v["gross_usd_e8"], 100_000_000_000)

    def test_rejects_withdrawable_above_value(self):
        snap = x.hl_decode_payload(self.payload())
        snap["withdrawable_e6"] = snap["account_value_e6"] + 1
        with self.assertRaises(ValueError):
            x.hl_values(snap)

    def test_public_log_reproduces_published_gross(self):
        for e, h in ((7, 42133747), (8, 42138107)):
            leg = read_json("inputs", f"epoch-{e}", "hyperliquid.json")
            rc = archived("Hyperliquid HyperEVM eth_getBlockReceipts", hex(h))["response"]["result"]
            log = [lg for r in rc for lg in r["logs"]
                   if lg["address"].lower() == leg["quantity_evidence"]["proof"]["policy"]["reader_contract"].lower()][0]
            _, payload = x.hl_decode_event(bytes.fromhex(log["data"][2:]))
            self.assertEqual(x.hl_values(x.hl_decode_payload(payload))["gross_usd_e8"], int(leg["gross_assets"]))


class FloorRules(unittest.TestCase):
    """The kit floors per position for EVM spot and once on the aggregate for Solana; both are pinned to the unit."""
    def test_evm_spot_floors_per_position(self):
        leg = read_json("inputs", "epoch-7", "ethereum-spot.json")
        eth_px, usdc_px = 187454000000, 99981988
        q = leg["quantity_evidence"]["proof"]["chains"]
        eth = [int(c["native_account"]["balance"], 16) for c in q]
        usdc = [int(t["balance"]["value"], 16) for c in q for t in c["tokens"]]
        per_position = sum(x.value_floor(v, eth_px, 18) for v in eth) + sum(x.value_floor(v, usdc_px, 6) for v in usdc)
        summed_first = (sum(eth) * eth_px * 10 ** 6 + sum(usdc) * usdc_px * 10 ** 18) // 10 ** 24
        self.assertEqual(per_position, int(leg["gross_assets"]))    # 63,777,051,951
        self.assertEqual(summed_first, int(leg["gross_assets"]) + 1)

    def test_solana_floors_the_aggregate(self):
        leg = read_json("inputs", "epoch-8", "solana-stake.json")
        snap = x.sol_decode_payload(leg["quantity_evidence"]["proof"]["reader_payload"])
        lam = [p["lamports"] for p in snap["positions"]]
        self.assertEqual(lam, [4_833_000_000] * 3)
        self.assertEqual(x.value_floor(sum(lam), 7265781757, 9), int(leg["gross_assets"]))      # 105,346,569,694
        self.assertEqual(sum(x.value_floor(v, 7265781757, 9) for v in lam), int(leg["gross_assets"]) - 1)

    def test_near_value(self):
        self.assertEqual(x.value_floor(4885632639079020712717133038, 170400910, 24), 832516247624)


class SolanaPayload(unittest.TestCase):
    def test_layout(self):
        leg = read_json("inputs", "epoch-8", "solana-stake.json")
        p = leg["quantity_evidence"]["proof"]
        snap = x.sol_decode_payload(p["reader_payload"])
        self.assertEqual((snap["version"], snap["slot"], snap["epoch"]), (1, int(p["reader_slot"]), int(p["reader_epoch"])))
        self.assertEqual(len(p["reader_payload"]), 60 + 3 * 224)
        self.assertTrue(all(q["owner_program"] == "Stake11111111111111111111111111111111111111" for q in snap["positions"]))

    def test_stake_accounts_deactivated(self):
        # activation and deactivation both at epoch 985, reader epoch 1011: the kit counts the lamports liquid
        for e in (7, 8):
            p = read_json("inputs", f"epoch-{e}", "solana-stake.json")["quantity_evidence"]["proof"]
            snap = x.sol_decode_payload(p["reader_payload"])
            self.assertTrue(all(q["deactivation_epoch"] == 985 < snap["epoch"] for q in snap["positions"]))

    def test_rejects_bad_magic(self):
        with self.assertRaises(ValueError):
            x.sol_decode_payload(b"XXSNAP01" + b"\0" * 52)


class FullReplay(unittest.TestCase):
    """Replays every archived public read against the committed leg files; every check must pass."""
    @classmethod
    def setUpClass(cls):
        legs, shas, expected = x.load_inputs(os.path.join(HERE, "inputs"))
        archive = x.read_archive(os.path.join(HERE, "reads_a666.json"))
        assert archive["inputs_sha256"] == shas
        cls.res = x.run(legs, expected, x.Source(archive, fetch=False))

    def test_all_checks_pass(self):
        failed = [t for e in x.EPOCHS for t, ok in self.res[e]["checks"] if not ok]
        self.assertEqual(failed, [])

    def test_epoch8_shares(self):
        r = self.res[8]
        self.assertEqual(r["gross"], 2859789254961)
        self.assertEqual(r["tiers"][x.TIER_DIRECT], 952909159388)       # Aave + EVM spot + NEAR, 33.32%
        self.assertEqual(r["tiers"][x.TIER_READER], 1901243862700)      # Hyperliquid + Solana, 66.48%
        self.assertEqual(r["tiers"][x.TIER_PARTIAL], 5636232873)        # Monero, 0.20%
        self.assertEqual(x.pct(r["tiers"][x.TIER_READER], r["gross"]), "66.48%")
        self.assertEqual(sum(r["places"].values()), r["gross"])
        self.assertEqual(r["card"]["publicly rechecked"], 952909159388)            # the card's split: 33.32%
        self.assertEqual(r["card"]["venue- or custodian-attested"], 1906880095573)  # 66.68%

    def test_hyperliquid_split_and_hedges(self):
        hl = next(row for row in self.res[8]["rows"] if row["leg"] == "hyperliquid")["hl"]
        self.assertEqual(hl["cash_usd_e8"] + hl["spot_usd_e8"], 1795897293006)
        self.assertEqual(hl["cash_usd_e8"], 930362030100)                # USDC margin equity, 32.53%
        self.assertEqual([p["name"] for p in hl["perp_rows"]], ["ETH", "SOL", "NEAR", "HYPE", "XMR"])
        self.assertTrue(all(p["size"] < 0 for p in hl["perp_rows"]))     # all five are shorts
        self.assertEqual(sum(p["notional_usd_e8"] for p in hl["perp_rows"]), 22296061569 * 100)


if __name__ == "__main__":
    unittest.main()
