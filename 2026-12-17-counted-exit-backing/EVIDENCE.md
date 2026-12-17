# Counted exit backing for a frozen pfUSDC vault: PR #777 follow-up commit 6866f78

Commit in PR #777: https://github.com/postfiatorg/postfiatl1v2/pull/777/commits/6866f7818e735fb81e6c1b9de4fe61236f4d7574
Patch: https://github.com/postfiatorg/postfiatl1v2/commit/6866f7818e735fb81e6c1b9de4fe61236f4d7574.patch (`commit.patch` here is that file, byte for byte)
PR: https://github.com/postfiatorg/postfiatl1v2/pull/777 (head 6866f78, parent 32ba685). Issue: https://github.com/postfiatorg/postfiatl1v2/issues/774
Fork CI, Python 3.12: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49950595916 on branch `ci/counted-exit-backing` (this commit plus one workflow commit; `ci_workflow.yml` here is a byte-identical copy of the workflow).

While the `usdc_issuer_freeze` gate fails, `exit_capacity.py` now reports the vault's USDC at 0% counted exit backing and keeps the balance beside it, labelled as not counted. This applies the 0% row of the WS10 proposal ("Issuer freeze confirmed for the vault address", `docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md` L91), which is pending sign-off; counting a token-wide USDC `paused()` the same way is the tool's extension. An unfrozen vault's backing is unchanged. Tested, not proven.

## 1. Pinned mainnet reads, block 26646750 (0x19698de), 2026-12-17T01:24:23Z, hash 0xb410d387c5f4fc7efd70b7c3487cbb799f4f14f5e0ee4bb3049bd6f63505b5ab

Node https://gateway.tenderly.co/public/mainnet, keyless. USDC = 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48, vault = 0xe7a432a28b20621a70e845c7f202004cf98e7a2c (`exit_capacity.DEFAULT_CONFIG`), control = 0x2b2a970c3c9bf0b7721564abb76b324d497df448 (an address Circle blacklisted).

| read | contract | calldata | raw | decoded |
|---|---|---|---|---|
| usdc_balanceOf_vault | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | `0x70a08231000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c` | `0x000000000000000000000000000000000000000000000000000000001afa51ac` | 452612524 = 452.612524 USDC |
| vault_totalObligations | 0xe7a432a28b20621a70e845c7f202004cf98e7a2c | `0xfbe1f9eb` | `0x000000000000000000000000000000000000000000000000000000001afa51ac` | 452612524 = 452.612524 USDC |
| vault_paused | 0xe7a432a28b20621a70e845c7f202004cf98e7a2c | `0x5c975abb` | `0x0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| usdc_isBlacklisted_vault | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | `0xfe575a87000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c` | `0x0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| usdc_paused | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | `0x5c975abb` | `0x0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| usdc_isBlacklisted_control | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | `0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448` | `0x0000000000000000000000000000000000000000000000000000000000000001` | 1 |
| usdc_balanceOf_control | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | `0x70a082310000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448` | `0x0000000000000000000000000000000000000000000000000000000e709ed6c0` | 62019000000 = 62,019.000000 USDC |

Control's `Blacklisted` event: block 26631785, tx 0xb1f638095ac0a13dbc81f0ba2cd07a6815cdb23bed186e04679258c021cf0a5f, topics ['0xffa4e6181777692565cf28528fc88fd1516ea86b56da075235fa575af6a4b855', '0x0000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448']. `UnBlacklisted` logs for it through block 26646750: [] (source https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api).

Replay any row (here the control's `isBlacklisted`); swap `to` and `data` from the table for the others:
```
curl -s -X POST -H 'Content-Type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x19698de"]}' https://gateway.tenderly.co/public/mainnet
```
Expected: `0x0000000000000000000000000000000000000000000000000000000000000001`. `replay_check.py` replays all seven rows and compares the raw answers.

## 2. Tests before and after

Seven results fail on 32ba685 with the new tests and pass with the change: the two frozen-backing subtests (blacklisted vault, paused USDC), four unreadable-answer subtests (a trailing space and a `_` for each of `isBlacklisted(vault)` and USDC `paused()`, which `int()` used to accept), and one error in `test_unfrozen_vault_counts_full_exit_backing` (the counted fields did not exist). The other additions pass on both sides: the two-word answer and the older unreadable answers for USDC `paused()`, and the `isBlacklisted` calldata test. They close the review's test gaps; they do not catch a bug.

```
ci_results.txt L60: [fixed] [Commit under test] 6866f7818e735fb81e6c1b9de4fe61236f4d7574 nav-proof-watch: count a frozen pfUSDC vault's USDC at 0% exit backing
ci_results.txt L2: [unfixed] [Changes against PR head 32ba685]  3 files changed, 94 insertions(+), 17 deletions(-)
ci_results.txt L48: [unfixed] [Without the change the new tests fail and every other test passes] Ran 37 tests in 1.805s
ci_results.txt L49: [unfixed] [Without the change the new tests fail and every other test passes] FAILED (failures=6, errors=1)
ci_results.txt L77: [fixed] [The nav-proof-watch suite passes, as product-security-ci runs it] Ran 37 tests in 1.489s
ci_results.txt L78: [fixed] [The nav-proof-watch suite passes, as product-security-ci runs it] OK
```
The same two runs in WSL (Python 3.14) are in `test_runs.txt`, with every test name.

## 3. The tool's own `check()`, before and after (`capture_output.txt`)

`capture.py` runs `check()` offline: routes from the repo's recorded fixture, Ethereum answers fed to its `eth_call`. `frozen` uses the repo tests' synthetic vault (76.06714 USDC, `isBlacklisted(vault)` = 1); `pinned block 26646750` uses the raw answers in section 1.

```
capture_output.txt L1: == before: exit_capacity.py from 32ba6859
capture_output.txt L3: frozen: usdc_issuer_freeze pass=False vault_usdc=76.06714
capture_output.txt L4: frozen: measured_capacity {"redemption_at_nav_pfusdc_total": 140.344262, "usdc_exit_backing_usdc": 76.06714}
capture_output.txt L5: pinned block 26646750: usdc_issuer_freeze pass=True vault_usdc=452.612524
capture_output.txt L6: pinned block 26646750: measured_capacity {"redemption_at_nav_pfusdc_total": 140.344262, "usdc_exit_backing_usdc": 452.612524}
capture_output.txt L9: == after: exit_capacity.py from 6866f78
capture_output.txt L11: frozen: usdc_issuer_freeze pass=False vault_usdc=76.06714
capture_output.txt L12: frozen: measured_capacity {"redemption_at_nav_pfusdc_total": 140.344262, "usdc_exit_backing_counted_pct": 0, "usdc_exit_backing_usdc": 0.0, "vault_usdc_on_chain_label": "on chain but NOT counted as exit backing: the USDC issuer has frozen it (gate usdc_issuer_freeze)", "vault_usdc_on_chain_usdc": 76.06714}
capture_output.txt L13: pinned block 26646750: usdc_issuer_freeze pass=True vault_usdc=452.612524
capture_output.txt L14: pinned block 26646750: measured_capacity {"redemption_at_nav_pfusdc_total": 140.344262, "usdc_exit_backing_counted_pct": 100, "usdc_exit_backing_usdc": 452.612524, "vault_usdc_on_chain_label": "on chain and counted as exit backing", "vault_usdc_on_chain_usdc": 452.612524}
```

## 4. The frozen-backing test, `test_nav_proof_watch.py` L624-L637 at 6866f78

```
    def test_frozen_vault_counts_zero_exit_backing(self):
        for freeze in ({"blacklisted": 1}, {"usdc_paused": 1}):
            with self.subTest(freeze=freeze):
                code, out, _ = self.healthy_exit(
                    ExitCapacityTests.fake_eth(None, **freeze))
                self.assertEqual(code, 2, out)
                verdict = json.loads(out[:out.rindex("\nVERDICT")])
                capacity = verdict["measured_capacity"]
                self.assertEqual(capacity["usdc_exit_backing_usdc"], 0)
                self.assertEqual(capacity["usdc_exit_backing_counted_pct"], 0)
                self.assertEqual(capacity["vault_usdc_on_chain_usdc"], 76.06714)
                self.assertIn("NOT counted", capacity["vault_usdc_on_chain_label"])
                self.assertEqual(verdict["gates"]["vault_usdc_coverage"]
                                 ["measured"]["vault_usdc"], 76.06714)
```
The change, `exit_capacity.py` L296-L306 at 6866f78:
```
    freeze_clear = gates["usdc_issuer_freeze"]["pass"]
    capacity = {
        "redemption_at_nav_pfusdc_total": sum(
            r["redemption_capacity_pfusdc"] for r in sellable),
        "usdc_exit_backing_usdc": ethereum["vault_usdc"] if freeze_clear else 0.0,
        "usdc_exit_backing_counted_pct": 100 if freeze_clear else 0,
        "vault_usdc_on_chain_usdc": ethereum["vault_usdc"],
        "vault_usdc_on_chain_label": (
            "on chain and counted as exit backing" if freeze_clear else
            "on chain but NOT counted as exit backing: the USDC issuer has "
            "frozen it (gate usdc_issuer_freeze)"),
```

## 5. Superseded CI runs on the same branch

- https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49950235723 failed on a workflow bug: a shallow checkout had no `HEAD~1` for the step that prints the commit under test.
- https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49950451799 was green, but its full-suite step piped into `tail`, so it could not fail.
I amended only the workflow commit each time and force-pushed the CI branch. Commit 6866f78 never changed. Run 49950595916 is the one cited.

## 6. Files

- `commit.patch`: GitHub's `.patch` of 6866f78.
- `ci_workflow.yml`, `ci_results.txt`: the fork workflow, and the result lines of run 49950595916 (Actions logs need a GitHub login and expire).
- `test_runs.txt`: both suite runs in WSL, from a fresh sparse clone of the fork branch.
- `capture.py`, `capture_output.txt`: `check()` before and after, offline.
- `pin_reads.py`, `reads_counted_exit.json`, `replay_check.py`: the pinned reads, their raw answers and a replay.

## 7. Full diff (`commit.patch`)

```diff
From 6866f7818e735fb81e6c1b9de4fe61236f4d7574 Mon Sep 17 00:00:00 2001
From: kwandoletcher <24406456+kwandoletcher@users.noreply.github.com>
Date: Thu, 17 Dec 2026 01:23:35 +0000
Subject: [PATCH] nav-proof-watch: count a frozen pfUSDC vault's USDC at 0%
 exit backing

While the usdc_issuer_freeze gate fails, measured_capacity now reports
usdc_exit_backing_usdc 0 and usdc_exit_backing_counted_pct 0, and keeps the
balance in vault_usdc_on_chain_usdc, labelled as not counted. This is the 0%
row of the WS10 proposal (issuer freeze confirmed for the vault address);
counting a token-wide USDC paused() the same way is this tool's extension.
An unfrozen vault's backing is unchanged.

read_bool now requires "0x" and exactly 64 hex digits before int(), so an
answer with whitespace or "_" exits 4 instead of being read.

Tests: counted backing for blacklisted, USDC-paused and clean vaults; the
isBlacklisted calldata is 0xfe575a87 plus the padded vault; the unreadable
answers (now also two words, a trailing space and "_") exit 4 for USDC
paused() as well as isBlacklisted.

Refs #774
---
 tools/nav-proof-watch/README.md               |  8 ++-
 tools/nav-proof-watch/exit_capacity.py        | 33 +++++++--
 tools/nav-proof-watch/test_nav_proof_watch.py | 70 ++++++++++++++++---
 3 files changed, 94 insertions(+), 17 deletions(-)

diff --git a/tools/nav-proof-watch/README.md b/tools/nav-proof-watch/README.md
index 9e53573fb..d006695ef 100644
--- a/tools/nav-proof-watch/README.md
+++ b/tools/nav-proof-watch/README.md
@@ -98,7 +98,13 @@ nothing else alarms).
 pfUSDC vault's USDC balance against `totalObligations()` and its `paused()`
 flag, and whether the USDC issuer has frozen that balance: USDC's
 `isBlacklisted(vault)` and USDC's own `paused()` (gate `usdc_issuer_freeze`;
-an unreadable answer exits 4). The pfUSDC-to-USDC lane status is not exposed publicly; the operator
+an unreadable answer exits 4). While that gate fails, `measured_capacity`
+reports `usdc_exit_backing_usdc` 0 (`usdc_exit_backing_counted_pct` 0) and keeps
+the balance in `vault_usdc_on_chain_usdc`, labelled as not counted. That is the
+0% row of the WS10 proposal ("Issuer freeze confirmed for the vault address",
+`docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md` L91,
+pending sign-off); treating a token-wide USDC `paused()` the same way is this
+tool's extension. The pfUSDC-to-USDC lane status is not exposed publicly; the operator
 supplies it with `--usdc-lane-status`. A failed measured gate gives exit 2 even
 when the lane file is missing; a missing lane file alone gives exit 3.
 
diff --git a/tools/nav-proof-watch/exit_capacity.py b/tools/nav-proof-watch/exit_capacity.py
index 71c393471..d615fca04 100644
--- a/tools/nav-proof-watch/exit_capacity.py
+++ b/tools/nav-proof-watch/exit_capacity.py
@@ -12,6 +12,9 @@
    USDC balance, its `totalObligations()` and `paused()`, and for the USDC
    token's `isBlacklisted(vault)` and `paused()` (an issuer freeze).
 
+While the USDC issuer has frozen the vault, its USDC counts 0% as exit
+backing; the on-chain balance is still reported, labelled as not counted.
+
 It never signs, submits, pauses, proposes or deploys anything.
 
 The pfUSDC-to-USDC exit lane's liveness (`live_value_enabled`,
@@ -30,6 +33,7 @@
 import argparse
 import hashlib
 import json
+import re
 import sys
 import time
 import urllib.request
@@ -119,11 +123,12 @@ def read_uint(result: str) -> int:
 
 
 def read_bool(result: str) -> bool:
-    # A boolean return is one 32-byte word holding 0 or 1. Anything else (the
-    # empty "0x" of a contract without the function, a short or long answer,
-    # another value) is unreadable: raise, so the run exits 4 instead of
-    # passing a gate on a guessed answer.
-    if len(result) != 66:
+    # A boolean return is one 32-byte word holding 0 or 1: "0x" and exactly 64
+    # hex digits. Anything else (the empty "0x" of a contract without the
+    # function, a short or long answer, whitespace or "_" that int() would
+    # accept, another value) is unreadable: raise, so the run exits 4 instead
+    # of passing a gate on a guessed answer.
+    if not re.fullmatch(r"0x[0-9a-fA-F]{64}", result):
         raise ValueError(f"expected one 32-byte boolean word, got {result!r}")
     value = int(result, 16)
     if value not in (0, 1):
@@ -282,12 +287,26 @@ def check(routes_url: str, eth_rpc: str, config: dict[str, Any],
     }
 
     verified = all(g["pass"] for g in gates.values())
+    # Counted exit backing. The WS10 proposal counts a reserve at 0% when an
+    # issuer freeze is confirmed for the vault address
+    # (docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md,
+    # pending sign-off). This applies that row when USDC's isBlacklisted(vault)
+    # is true and, as this tool's own extension, when USDC's token-wide
+    # paused() is true. The balance stays reported, labelled as not counted.
+    freeze_clear = gates["usdc_issuer_freeze"]["pass"]
     capacity = {
         "redemption_at_nav_pfusdc_total": sum(
             r["redemption_capacity_pfusdc"] for r in sellable),
-        "usdc_exit_backing_usdc": ethereum["vault_usdc"],
+        "usdc_exit_backing_usdc": ethereum["vault_usdc"] if freeze_clear else 0.0,
+        "usdc_exit_backing_counted_pct": 100 if freeze_clear else 0,
+        "vault_usdc_on_chain_usdc": ethereum["vault_usdc"],
+        "vault_usdc_on_chain_label": (
+            "on chain and counted as exit backing" if freeze_clear else
+            "on chain but NOT counted as exit backing: the USDC issuer has "
+            "frozen it (gate usdc_issuer_freeze)"),
         "note": (
-            "measured facts only: route settlement reserves and vault USDC. "
+            "measured facts only: route settlement reserves and vault USDC, "
+            "the latter counted at 0% while the USDC issuer has frozen it. "
             "Any stated capacity above these comes from the product owner's "
             "settlement terms; this tool reports what the chain actually pays."
         ),
diff --git a/tools/nav-proof-watch/test_nav_proof_watch.py b/tools/nav-proof-watch/test_nav_proof_watch.py
index 2c77cd4e6..745ac2971 100644
--- a/tools/nav-proof-watch/test_nav_proof_watch.py
+++ b/tools/nav-proof-watch/test_nav_proof_watch.py
@@ -576,23 +576,75 @@ def test_paused_usdc_token_fails_issuer_freeze_gate(self):
 
     def test_unreadable_freeze_answer_exits_4(self):
         healthy = ExitCapacityTests.fake_eth(None)
+        usdc = ec.DEFAULT_CONFIG["usdc_token"].lower()
+        calls = {
+            "isBlacklisted(vault)": lambda to, data: data.startswith("0xfe575a87"),
+            "USDC paused()": lambda to, data: (data.startswith("0x5c975abb")
+                                               and to.lower() == usdc),
+        }
 
-        def answering(answer):
+        def answering(call, answer):
             def fake(rpc, to, data, timeout=20.0):
-                if data.startswith("0xfe575a87"):
+                if calls[call](to, data):
                     if isinstance(answer, Exception):
                         raise answer
                     return answer
                 return healthy(rpc, to, data, timeout)
             return fake
 
-        for answer in ("0x", "0x" + "0" * 62, "0x" + "0" * 63 + "2",
-                       ValueError("eth_call error: execution reverted")):
-            with self.subTest(answer=answer):
-                code, out, err = self.healthy_exit(answering(answer))
-                self.assertEqual(code, 4, out + err)
-                self.assertIn("read failed", err)
-                self.assertNotIn("buyer exit VERIFIED", out)
+        answers = ("0x", "0x" + "0" * 62, "0x" + "0" * 63 + "2",
+                   "0x" + "0" * 128,          # two words
+                   "0x" + "0" * 63 + " ",     # int() would strip the space
+                   "0x" + "0" * 61 + "_01",   # int() would accept the "_"
+                   ValueError("eth_call error: execution reverted"))
+        for call in calls:
+            for answer in answers:
+                with self.subTest(call=call, answer=answer):
+                    code, out, err = self.healthy_exit(answering(call, answer))
+                    self.assertEqual(code, 4, out + err)
+                    self.assertIn("read failed", err)
+                    self.assertNotIn("buyer exit VERIFIED", out)
+
+    def test_is_blacklisted_asks_usdc_about_the_vault(self):
+        healthy = ExitCapacityTests.fake_eth(None)
+        seen = []
+
+        def recording(rpc, to, data, timeout=20.0):
+            seen.append((to.lower(), data))
+            return healthy(rpc, to, data, timeout)
+
+        code, out, _ = self.healthy_exit(recording)
+        self.assertEqual(code, 0, out)
+        usdc = ec.DEFAULT_CONFIG["usdc_token"].lower()
+        vault = ec.DEFAULT_CONFIG["pfusdc_vault"].lower()
+        self.assertEqual(
+            [call for call in seen if call[1].startswith("0xfe575a87")],
+            [(usdc, "0xfe575a87" + "0" * 24 + vault[2:])])
+
+    def test_frozen_vault_counts_zero_exit_backing(self):
+        for freeze in ({"blacklisted": 1}, {"usdc_paused": 1}):
+            with self.subTest(freeze=freeze):
+                code, out, _ = self.healthy_exit(
+                    ExitCapacityTests.fake_eth(None, **freeze))
+                self.assertEqual(code, 2, out)
+                verdict = json.loads(out[:out.rindex("\nVERDICT")])
+                capacity = verdict["measured_capacity"]
+                self.assertEqual(capacity["usdc_exit_backing_usdc"], 0)
+                self.assertEqual(capacity["usdc_exit_backing_counted_pct"], 0)
+                self.assertEqual(capacity["vault_usdc_on_chain_usdc"], 76.06714)
+                self.assertIn("NOT counted", capacity["vault_usdc_on_chain_label"])
+                self.assertEqual(verdict["gates"]["vault_usdc_coverage"]
+                                 ["measured"]["vault_usdc"], 76.06714)
+
+    def test_unfrozen_vault_counts_full_exit_backing(self):
+        code, out, _ = self.healthy_exit(ExitCapacityTests.fake_eth(None))
+        self.assertEqual(code, 0, out)
+        capacity = json.loads(out[:out.rindex("\nVERDICT")])["measured_capacity"]
+        self.assertEqual(capacity["usdc_exit_backing_usdc"], 76.06714)
+        self.assertEqual(capacity["usdc_exit_backing_counted_pct"], 100)
+        self.assertEqual(capacity["vault_usdc_on_chain_usdc"], 76.06714)
+        self.assertEqual(capacity["vault_usdc_on_chain_label"],
+                         "on chain and counted as exit backing")
 
     def test_unfrozen_vault_passes_issuer_freeze_gate(self):
         code, out, _ = self.healthy_exit(ExitCapacityTests.fake_eth(None))
```
