# What ties a NAVCoin mint to its export, and do the tests notice?

The export proof authorizes a wrapped NAVCoin mint on Ethereum. In postfiatl1v2, [`verify_receipt_witness`](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/pftl_uniswap_proofs/src/lib.rs#L305-L382) has 29 refusal clauses that tie the finalized receipt, the route's export record and the mint packet together: amount, recipient, token, chain and the rest. This folder removes each one, records which tests fail, and records whether the guest's `ExportProofInput::verify` then accepts the export that the clause used to refuse.

Pinned: postfiatl1v2 main at `85c307b1784b60bd532f203ed9c4a4119484ce99`. Tests under check: commit [`6526b8be`](https://github.com/kwandoletcher/postfiatl1v2/commit/6526b8be13634440d2029f9d5172f512bc6b5478), one commit on top of it that changes `tests.rs` only.

## Result

- On main, you can remove any one of the 29 clauses and the crate's 21 tests still pass. [PR 863](https://github.com/postfiatorg/postfiatl1v2/pull/863) showed that.
- With the 29 new tests and one control, the crate passes 51 of 51.
- Remove any one of the 29 clauses and only its own test fails: 50 of 51 pass.
- Each time, `ExportProofInput::verify` then accepts the altered export: 29 of 29. Nothing later in the guest catches it.
- Merged with PR 863 in either order, the crate passes 76 of 76. Together the two PRs settle all 63 refusal clauses of the verifier: 54 have a test, and nine are always refused first by an earlier check.

Who uses this: a maintainer or release reviewer editing the verifier can look up a line and see what an edit that dropped it would let through.

## How each test works

1. Read `export.json`, a synthetic export the verifier accepts.
2. Change one binding, for example the recipient in the export record.
3. Recompute what depends on it: packet digest, route state hash, receipt hash, receipt root.
4. Sign every block again with the fixture's key.
5. Call `ExportProofInput::verify` and assert the exact refusal message.

The control does the same with nothing changed, and `verify` accepts it. The tests for 378 and 379 change their field after step 4, because step 3 writes it.

## Every clause

With the clause in place, `verify` refuses the altered export with exactly this message, and the test asserts it:

| `lib.rs` lines | Refusal message |
|---|---|
| 305, 306, 307, 309 | `receipt is not the exact finalized export debit` |
| 316 | `export receipt does not bind the supplied route state` |
| 356 to 379 | `mint packet does not exactly match the finalized route export` |

| `lib.rs` line | Clause replaced with `false` | The only test that fails | Altered export, clause removed |
|---|---|---|---|
| 305 | `witness.receipt.transition != "export_debit"` | `receipt_transition` | accepted |
| 306 | `witness.receipt.block_height > header.height` | `receipt_height_above_block` | accepted |
| 307 | `witness.receipt.packet_hash.as_deref() != Some(witness.mint_packet.source_packet_hash.as_str())` | `receipt_packet_hash` | accepted |
| 309 | `witness.receipt.amount_atoms != Some(witness.mint_packet.mint_amount_atoms)` | `receipt_amount` | accepted |
| 316 | `witness.receipt.route_id != route.route_id` | `receipt_route_id` | accepted |
| 356 | `export.status != PFTL_UNISWAP_EXPORT_STATUS_SOURCE_DEBITED` | `export_status` | accepted |
| 357 | `export.ethereum_packet_schema_version != Some(PFTL_UNISWAP_EXTERNAL_PACKET_SCHEMA_V2)` | `export_packet_schema` | accepted |
| 358 | `export.route_epoch != Some(v2.route_epoch)` | `export_route_epoch` | accepted |
| 359 | `export.policy_hash.as_ref() != Some(&policy.policy_hash)` | `export_policy_hash` | accepted |
| 360 | `export.ethereum_packet_digest.as_deref() != Some(expected_digest.as_str())` | `export_packet_digest` | accepted |
| 361 | `export.reservation_id.as_deref() != Some(witness.mint_packet.reservation_id.as_str())` | `export_reservation` | accepted |
| 362 | `export.nonce != witness.mint_packet.nonce` | `export_nonce` | accepted |
| 363 | `export.ethereum_recipient != witness.mint_packet.ethereum_recipient` | `export_recipient` | accepted |
| 364 | `export.amount_atoms != witness.mint_packet.mint_amount_atoms` | `export_amount` | accepted |
| 365 | `export.settlement_value_atoms != Some(witness.mint_packet.settlement_value_atoms)` | `export_settlement_value` | accepted |
| 366 | `export.source_height != witness.mint_packet_source_height()` | `export_source_height` | accepted |
| 367 | `export.destination_deadline_seconds != witness.mint_packet.deadline_seconds` | `export_deadline` | accepted |
| 368 | `witness.mint_packet.route_config_digest != route.route_config_digest` | `mint_route_config_digest` | accepted |
| 369 | `witness.mint_packet.settlement_asset_id != route.settlement_asset_id` | `mint_settlement_asset_id` | accepted |
| 370 | `witness.mint_packet.native_nav_asset_id != route.native_nav_asset_id` | `mint_native_nav_asset_id` | accepted |
| 371 | `witness.mint_packet.pricing_reserve_packet_hash != policy.pricing_reserve_packet_hash` | `mint_pricing_reserve_packet_hash` | accepted |
| 372 | `witness.mint_packet.policy_hash_commitment != bytes_to_hex(&policy_commitment)` | `mint_policy_hash_commitment` | accepted |
| 373 | `witness.mint_packet.route_epoch != v2.route_epoch` | `mint_route_epoch` | accepted |
| 374 | `witness.mint_packet.pricing_nav_epoch != policy.pricing_nav_epoch` | `mint_pricing_nav_epoch` | accepted |
| 375 | `witness.mint_packet.destination_chain_id != route.ethereum_chain_id` | `mint_destination_chain_id` | accepted |
| 376 | `witness.mint_packet.destination_controller != route.handoff_controller` | `mint_destination_controller` | accepted |
| 377 | `witness.mint_packet.wrapped_token != route.wrapped_navcoin_token` | `mint_wrapped_token` | accepted |
| 378 | `witness.mint_packet.source_receipt_hash != witness.receipt.receipt_hash` | `mint_source_receipt_hash` | accepted |
| 379 | `witness.mint_packet.source_receipt_root != *receipt_root` | `mint_source_receipt_root` | accepted |

## What this does not show

- A bug. All 29 clauses are in place on main, and each one refuses its altered export there.
- That an outsider could submit one of these exports. 27 of the 29 need the committee's signatures. The other two, 378 and 379, change fields that no signature covers and that the verifier reads only to compare.
- What the Ethereum contracts would refuse. I ran the guest's verifier, not the contracts.
- That each clause is needed against every other alteration. Each test tries one.

## Rerun

```
git clone https://github.com/kwandoletcher/postfiatl1v2 up && git -C up checkout 6526b8be13634440d2029f9d5172f512bc6b5478
python3 knockout.py up
```

It takes a few minutes on a desktop. `--shard 1/8` runs an eighth of it. CI runs the eight parts in a namespace with no network, `report.py` checks the merged logs, and the run's artifacts keep cargo's full output for every removal: [export-proof-bindings](https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/export-proof-bindings.yml).
