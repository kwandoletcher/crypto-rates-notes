# Evidence: pfUSDC issuer-freeze gate in exit_capacity.py (postfiatorg/postfiatl1v2 #774, #777)

- Issue: https://github.com/postfiatorg/postfiatl1v2/issues/774
- PR: https://github.com/postfiatorg/postfiatl1v2/pull/777 (open, not merged), head `32ba6859ad2a6409b9b1c7bdee79bf939ee5cc98` off main `2449b304bb08`, 3 files, +118 -4. Full patch at the end of this file (`pr777.patch`, sha256 2c67f22d75a51265...).
- Upstream CI waits for a maintainer to approve a first-time contributor's run. Fork run: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49691324684, jobs `fixed` and `unfixed` success, on `ci/issuer-freeze-gate-tests` `ae9de8ff1987` = PR head plus one workflow file; `tools/nav-proof-watch` tree `5c00f3070b7c` on both.

## The gate (exit_capacity.py, three excerpts from the patch)
```
+def read_bool(result: str) -> bool:
[4 comment lines]
+    if len(result) != 66:
+        raise ValueError(f"expected one 32-byte boolean word, got {result!r}")
+    value = int(result, 16)
+    if value not in (0, 1):
+        raise ValueError(f"boolean word holds {value}, not 0 or 1")
+    return value == 1
[...]
+    # Issuer freeze: the USDC issuer can blacklist any address or pause the
+    # token. Either leaves the vault's balance on chain but unable to move.
+    vault_blacklisted = read_bool(eth_call(eth_rpc, usdc,
+                                           is_blacklisted_data(vault), timeout))
+    usdc_paused = read_bool(eth_call(eth_rpc, usdc, selector("paused()"),
+                                     timeout))
[...]
+    gates["usdc_issuer_freeze"] = {
+        "pass": not vault_blacklisted and not usdc_paused,
+        "measured": {
+            "usdc_token": usdc,
+            "pfusdc_vault": vault,
+            "vault_blacklisted": vault_blacklisted,
+            "usdc_paused": usdc_paused,
+        },
+        "why": (
+            "the USDC issuer must not have blacklisted the vault or paused "
+            "USDC; either freezes the vault's USDC, so it cannot pay exits"
+        ),
+    }
```

## Without the gate the tests fail, with it they pass (`ci_transcript.txt`, verbatim)
Job `unfixed`: exit_capacity.py restored from `2449b30`, new tests kept, `python -m unittest -v test_nav_proof_watch` (Python 3.12):
```
1122 [unfixed] FAIL: test_blacklisted_vault_fails_issuer_freeze_gate (test_nav_proof_watch.ExitCapacityGateTests.test_blacklisted_vault_fails_issuer_freeze_gate)
1123 [unfixed] FAIL: test_paused_usdc_token_fails_issuer_freeze_gate (test_nav_proof_watch.ExitCapacityGateTests.test_paused_usdc_token_fails_issuer_freeze_gate)
1128 [unfixed] ERROR: test_unfrozen_vault_passes_issuer_freeze_gate (test_nav_proof_watch.ExitCapacityGateTests.test_unfrozen_vault_passes_issuer_freeze_gate)
1129 [unfixed] ERROR: test_selectors_match_cast_derivation (test_nav_proof_watch.ExitCapacityTests.test_selectors_match_cast_derivation)
1130 [unfixed] Ran 34 tests in 1.575s
1131 [unfixed] FAILED (failures=6, errors=2)
```
Job `fixed`: `(cd tools/nav-proof-watch && python -m unittest test_nav_proof_watch)`, product-security-ci's command:
```
1617 [fixed] Ran 34 tests in 1.461s
1619 [fixed] OK
```

## Unreadable answers fail closed (exit 4, never VERIFIED)
```
+        for answer in ("0x", "0x" + "0" * 62, "0x" + "0" * 63 + "2",
+                       ValueError("eth_call error: execution reverted")):
+            with self.subTest(answer=answer):
+                code, out, err = self.healthy_exit(answering(answer))
+                self.assertEqual(code, 4, out + err)
+                self.assertIn("read failed", err)
+                self.assertNotIn("buyer exit VERIFIED", out)
```
On main all four subtests fail (main never reads, so it verifies, exit 0); with the gate the test passes:
```
1124 [unfixed] FAIL: test_unreadable_freeze_answer_exits_4 (test_nav_proof_watch.ExitCapacityGateTests.test_unreadable_freeze_answer_exits_4) (answer='0x')
1285 [fixed] test_unreadable_freeze_answer_exits_4 (test_nav_proof_watch.ExitCapacityGateTests.test_unreadable_freeze_answer_exits_4) ... ok
```

## Mainnet reads, block 26639500 (2026-12-16T01:09:47Z), https://gateway.tenderly.co/public/mainnet
| Read on USDC | calldata | raw | value |
|---|---|---|---|
| isBlacklisted(pfUSDC vault) | `0xfe575a87000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c` | `0x0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| paused() | `0x5c975abb` | `0x0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| isBlacklisted(control) | `0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448` | `0x0000000000000000000000000000000000000000000000000000000000000001` | 1 |

Control `0x2b2a970c3c9bf0b7721564abb76b324d497df448`: USDC `Blacklisted` event at block 26631785, tx `0xb1f638095ac0a13dbc81f0ba2cd07a6815cdb23bed186e04679258c021cf0a5f`; no `UnBlacklisted` for it through the pinned block. `0xfe575a87` = first 4 bytes of Keccak-256("isBlacklisted(address)") (`keccak_selectors.py`). Replay:
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a87000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x1967c8c"]}'
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x1967c8c"]}'
```

## Full patch (`pr777.patch`, verbatim)
```
From 32ba6859ad2a6409b9b1c7bdee79bf939ee5cc98 Mon Sep 17 00:00:00 2001
From: kwandoletcher <24406456+kwandoletcher@users.noreply.github.com>
Date: Wed, 16 Dec 2026 01:11:43 +0000
Subject: [PATCH] nav-proof-watch: fail the exit check when the USDC issuer has
 frozen the pfUSDC vault

exit_capacity.py passed vault_usdc_coverage on the vault's USDC balance, totalObligations() and the vault's paused(). USDC's issuer can blacklist an address or pause the token, and either leaves the balance in place but unable to move, so a frozen vault still read as a verified buyer exit. The new usdc_issuer_freeze gate reads USDC isBlacklisted(vault) and USDC paused(); either one fails the gate (exit 2), and an answer that is not one 32-byte 0/1 word, or an eth_call error, exits 4.
---
 tools/nav-proof-watch/README.md               |  4 +-
 tools/nav-proof-watch/exit_capacity.py        | 45 +++++++++++-
 tools/nav-proof-watch/test_nav_proof_watch.py | 73 ++++++++++++++++++-
 3 files changed, 118 insertions(+), 4 deletions(-)

diff --git a/tools/nav-proof-watch/README.md b/tools/nav-proof-watch/README.md
index 52a7000a6..9e53573fb 100644
--- a/tools/nav-proof-watch/README.md
+++ b/tools/nav-proof-watch/README.md
@@ -96,7 +96,9 @@ nothing else alarms).
 `exit_capacity.py` measures each route's sell lane and settlement reserve
 (scaled by `settlement_asset_precision`; refused as malformed if absent), the
 pfUSDC vault's USDC balance against `totalObligations()` and its `paused()`
-flag. The pfUSDC-to-USDC lane status is not exposed publicly; the operator
+flag, and whether the USDC issuer has frozen that balance: USDC's
+`isBlacklisted(vault)` and USDC's own `paused()` (gate `usdc_issuer_freeze`;
+an unreadable answer exits 4). The pfUSDC-to-USDC lane status is not exposed publicly; the operator
 supplies it with `--usdc-lane-status`. A failed measured gate gives exit 2 even
 when the lane file is missing; a missing lane file alone gives exit 3.
 
diff --git a/tools/nav-proof-watch/exit_capacity.py b/tools/nav-proof-watch/exit_capacity.py
index c94bc9a04..71c393471 100644
--- a/tools/nav-proof-watch/exit_capacity.py
+++ b/tools/nav-proof-watch/exit_capacity.py
@@ -9,7 +9,8 @@
 1. HTTP GET of the wallet API routes endpoint (`postfiat.navcoin.routes.v1`,
    ``--routes-url``, required, no default);
 2. read-only `eth_call` against an Ethereum RPC for the pfUSDC vault's
-   USDC balance, its `totalObligations()` and `paused()`.
+   USDC balance, its `totalObligations()` and `paused()`, and for the USDC
+   token's `isBlacklisted(vault)` and `paused()` (an issuer freeze).
 
 It never signs, submits, pauses, proposes or deploys anything.
 
@@ -91,8 +92,12 @@ def selector(signature: str) -> str:
         #   totalObligations() -> 0xfbe1f9eb
         #   paused()           -> 0x5c975abb
         #   balanceOf(address) -> 0x70a08231 (used inline above)
+        # Derived 2026-12-16 as the first 4 bytes of Keccak-256 of the
+        # signature, with a Keccak checked against the three selectors above:
+        #   isBlacklisted(address) -> 0xfe575a87 (USDC FiatToken)
         "totalObligations()": "0x" + "fbe1f9eb",
         "paused()": "0x" + "5c975abb",
+        "isBlacklisted(address)": "0x" + "fe575a87",
     }
     if signature in known:
         return known[signature]
@@ -104,10 +109,28 @@ def balance_of_data(address: str) -> str:
     return "0x70a08231" + address.lower().replace("0x", "").rjust(64, "0")
 
 
+def is_blacklisted_data(address: str) -> str:
+    return (selector("isBlacklisted(address)")
+            + address.lower().replace("0x", "").rjust(64, "0"))
+
+
 def read_uint(result: str) -> int:
     return int(result, 16)
 
 
+def read_bool(result: str) -> bool:
+    # A boolean return is one 32-byte word holding 0 or 1. Anything else (the
+    # empty "0x" of a contract without the function, a short or long answer,
+    # another value) is unreadable: raise, so the run exits 4 instead of
+    # passing a gate on a guessed answer.
+    if len(result) != 66:
+        raise ValueError(f"expected one 32-byte boolean word, got {result!r}")
+    value = int(result, 16)
+    if value not in (0, 1):
+        raise ValueError(f"boolean word holds {value}, not 0 or 1")
+    return value == 1
+
+
 # ---------------------------------------------------------------------------
 # Lane status input (operator-supplied; never invented)
 # ---------------------------------------------------------------------------
@@ -184,6 +207,12 @@ def check(routes_url: str, eth_rpc: str, config: dict[str, Any],
                                          timeout))
     paused = read_uint(eth_call(eth_rpc, vault, selector("paused()"),
                                 timeout)) == 1
+    # Issuer freeze: the USDC issuer can blacklist any address or pause the
+    # token. Either leaves the vault's balance on chain but unable to move.
+    vault_blacklisted = read_bool(eth_call(eth_rpc, usdc,
+                                           is_blacklisted_data(vault), timeout))
+    usdc_paused = read_bool(eth_call(eth_rpc, usdc, selector("paused()"),
+                                     timeout))
     ethereum = {
         "rpc": eth_rpc,
         "pfusdc_vault": vault,
@@ -238,6 +267,20 @@ def check(routes_url: str, eth_rpc: str, config: dict[str, Any],
         ),
     }
 
+    gates["usdc_issuer_freeze"] = {
+        "pass": not vault_blacklisted and not usdc_paused,
+        "measured": {
+            "usdc_token": usdc,
+            "pfusdc_vault": vault,
+            "vault_blacklisted": vault_blacklisted,
+            "usdc_paused": usdc_paused,
+        },
+        "why": (
+            "the USDC issuer must not have blacklisted the vault or paused "
+            "USDC; either freezes the vault's USDC, so it cannot pay exits"
+        ),
+    }
+
     verified = all(g["pass"] for g in gates.values())
     capacity = {
         "redemption_at_nav_pfusdc_total": sum(
diff --git a/tools/nav-proof-watch/test_nav_proof_watch.py b/tools/nav-proof-watch/test_nav_proof_watch.py
index d41b2ee7d..2c77cd4e6 100644
--- a/tools/nav-proof-watch/test_nav_proof_watch.py
+++ b/tools/nav-proof-watch/test_nav_proof_watch.py
@@ -273,14 +273,19 @@ def test_evaluate_refuses_on_empty_log(self):
 
 class ExitCapacityTests(unittest.TestCase):
     def fake_eth(self, vault_usdc=76_067_140, obligations=76_067_140,
-                 paused=0):
+                 paused=0, blacklisted=0, usdc_paused=0):
+        usdc = ec.DEFAULT_CONFIG["usdc_token"].lower()
+
         def fake_call(rpc, to, data, timeout=20.0):
             if data.startswith("0x70a08231"):
                 return "0x" + hex(vault_usdc)[2:].rjust(64, "0")
             if data.startswith("0xfbe1f9eb"):
                 return "0x" + hex(obligations)[2:].rjust(64, "0")
+            if data.startswith("0xfe575a87"):
+                return "0x" + hex(blacklisted)[2:].rjust(64, "0")
             if data.startswith("0x5c975abb"):
-                return "0x" + hex(paused)[2:].rjust(64, "0")
+                value = usdc_paused if to.lower() == usdc else paused
+                return "0x" + hex(value)[2:].rjust(64, "0")
             raise AssertionError(f"unexpected call {data}")
         return fake_call
 
@@ -372,6 +377,7 @@ def test_selectors_match_cast_derivation(self):
         self.assertEqual(ec.selector("paused()"), "0x5c975abb")
         self.assertEqual(ec.balance_of_data(
             "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")[:10], "0x70a08231")
+        self.assertEqual(ec.selector("isBlacklisted(address)"), "0xfe575a87")
 
 
 def single(tmp, recorded_ms, *, route="synthetic", epoch=10, observation_ms=None,
@@ -534,6 +540,69 @@ def test_missing_settlement_precision_is_a_read_error(self):
             code = ec.main(["--routes-url", URL, "--eth-rpc", "file://eth"])
         self.assertEqual(code, 4)
 
+    @staticmethod
+    def healthy_exit(fake):
+        """Run the CLI on a synthetic exit that verifies unless `fake` says
+        otherwise: open sell lanes with reserve, a live lane, a covered vault."""
+        payload = json.loads(json.dumps(load_fixture()))
+        for route in payload["routes"]:
+            route["state"] = {"buy": True, "sell": True, "state": "Open"}
+            supply = (route.get("source") or {}).get("supply") or {}
+            supply["settlement_reserve_atoms"] = "50000000"
+        lane = {"live_value_enabled": True, "operator_test_only": False,
+                "observed_at_unix_ms": 1794340224000, "source": "synthetic test"}
+        out, err = io.StringIO(), io.StringIO()
+        with tempfile.TemporaryDirectory() as tmp, \
+             mock.patch.object(ec, "fetch_routes", return_value=payload), \
+             mock.patch.object(ec, "eth_call", fake), \
+             contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
+            lane_path = Path(tmp) / "lane.json"
+            lane_path.write_text(json.dumps(lane), encoding="utf-8")
+            code = ec.main(["--routes-url", URL, "--eth-rpc", "file://eth",
+                            "--usdc-lane-status", str(lane_path)])
+        return code, out.getvalue(), err.getvalue()
+
+    def test_blacklisted_vault_fails_issuer_freeze_gate(self):
+        code, out, _ = self.healthy_exit(
+            ExitCapacityTests.fake_eth(None, blacklisted=1))
+        self.assertEqual(code, 2, out)
+        self.assertIn("failed gates: usdc_issuer_freeze", out)
+
+    def test_paused_usdc_token_fails_issuer_freeze_gate(self):
+        code, out, _ = self.healthy_exit(
+            ExitCapacityTests.fake_eth(None, usdc_paused=1))
+        self.assertEqual(code, 2, out)
+        self.assertIn("failed gates: usdc_issuer_freeze", out)
+
+    def test_unreadable_freeze_answer_exits_4(self):
+        healthy = ExitCapacityTests.fake_eth(None)
+
+        def answering(answer):
+            def fake(rpc, to, data, timeout=20.0):
+                if data.startswith("0xfe575a87"):
+                    if isinstance(answer, Exception):
+                        raise answer
+                    return answer
+                return healthy(rpc, to, data, timeout)
+            return fake
+
+        for answer in ("0x", "0x" + "0" * 62, "0x" + "0" * 63 + "2",
+                       ValueError("eth_call error: execution reverted")):
+            with self.subTest(answer=answer):
+                code, out, err = self.healthy_exit(answering(answer))
+                self.assertEqual(code, 4, out + err)
+                self.assertIn("read failed", err)
+                self.assertNotIn("buyer exit VERIFIED", out)
+
+    def test_unfrozen_vault_passes_issuer_freeze_gate(self):
+        code, out, _ = self.healthy_exit(ExitCapacityTests.fake_eth(None))
+        self.assertEqual(code, 0, out)
+        verdict = json.loads(out[:out.rindex("\nVERDICT")])
+        gate = verdict["gates"]["usdc_issuer_freeze"]
+        self.assertTrue(gate["pass"])
+        self.assertFalse(gate["measured"]["vault_blacklisted"])
+        self.assertFalse(gate["measured"]["usdc_paused"])
+
 
 class LogIntegrityTests(unittest.TestCase):
     def observed(self, tmp, runs=3):
```
