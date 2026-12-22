# Which NAVCoin export-proof refusals do the tests notice?

The export proof authorizes a wrapped NAVCoin mint on Ethereum. [`crates/pftl_uniswap_proofs/src/lib.rs`](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/pftl_uniswap_proofs/src/lib.rs) in postfiatl1v2 decides which witnesses it accepts. This folder removes each of that verifier's 63 refusal clauses, one at a time, and records which tests fail.

Pinned: postfiatl1v2 main at `85c307b1784b60bd532f203ed9c4a4119484ce99`. Tests under check: commit [`5d4ec17b`](https://github.com/kwandoletcher/postfiatl1v2/commit/5d4ec17ba6a901c7df8de26df79804f6a0485f35), one commit on top of it that changes `tests.rs` only.

## Result

- On main, you can remove any one of the 63 clauses and the crate's 21 tests still pass.
- At `5d4ec17b`, with `lib.rs` unmodified, all 46 tests pass: the 21 that were there and the 25 new ones.
- With the 25 new tests, 25 clauses are covered. Removing one of them fails its own test and no other.
- The other 38 are not covered. Nine are always refused by an earlier check. The other 29 are not settled here.

Who uses this: a maintainer or release reviewer editing the verifier can look up a line and see whether a test would notice if the edit dropped it.

## The nine an earlier check refuses first

| `lib.rs` line | Earlier check |
|---|---|
| 290 | [`pfusdc_proofs/src/lib.rs` 734](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/pfusdc_proofs/src/lib.rs#L734), run by the finality call at 273 |
| 326, 327, 328 | [`types/src/market_nav_asset_types.rs` 3006, 3012, 3013](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/types/src/market_nav_asset_types.rs#L3006-L3013), run by `route.validate()` at 315 |
| 340, 341, 342 | [same file, 2541, 2542, 2543](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/types/src/market_nav_asset_types.rs#L2541-L2543) |
| 343, 345 | [same file, 2550, 2552](https://github.com/postfiatorg/postfiatl1v2/blob/85c307b1784b60bd532f203ed9c4a4119484ce99/crates/types/src/market_nav_asset_types.rs#L2550-L2553) |

`earlier_check.rs` holds one test for each. It breaks what the clause reads and asserts the earlier check's message.

## Every clause

| `lib.rs` line | Function | Clause replaced with `false` | Tests that fail |
|---|---|---|---|
| 290 | `verify_receipt_witness` | `finalized.committed_block.pftl_uniswap_receipt_root.as_ref() != Some(receipt_root)` | none |
| 295 | `verify_receipt_witness` | `witness.receipt.receipt_hash != pftl_uniswap_consensus_receipt_computed_hash(&witness.receipt)` | `receipt_hash_not_recomputed` |
| 305 | `verify_receipt_witness` | `witness.receipt.transition != "export_debit"` | none |
| 306 | `verify_receipt_witness` | `witness.receipt.block_height > header.height` | none |
| 307 | `verify_receipt_witness` | `witness.receipt.packet_hash.as_deref() != Some(witness.mint_packet.source_packet_hash.as_str())` | none |
| 309 | `verify_receipt_witness` | `witness.receipt.amount_atoms != Some(witness.mint_packet.mint_amount_atoms)` | none |
| 316 | `verify_receipt_witness` | `witness.receipt.route_id != route.route_id` | none |
| 317 | `verify_receipt_witness` | `witness.receipt.state_after_hash != pftl_uniswap_route_state_hash(route)` | `route_state_changed_after_receipt` |
| 326 | `verify_receipt_witness` | `v2.route_schema_version != PFTL_UNISWAP_ROUTE_SCHEMA_V2` | none |
| 327 | `verify_receipt_witness` | `v2.outbound_verification_class != PFTL_UNISWAP_TRUST_CLASS_TRUSTLESS_FINALITY` | none |
| 328 | `verify_receipt_witness` | `v2.return_verification_class != PFTL_UNISWAP_TRUST_CLASS_BFT_CHECKPOINT` | none |
| 340 | `verify_receipt_witness` | `policy.issue_multiplier_bps < PFTL_UNISWAP_BPS_DENOMINATOR` | none |
| 341 | `verify_receipt_witness` | `policy.redeem_multiplier_bps > PFTL_UNISWAP_BPS_DENOMINATOR` | none |
| 342 | `verify_receipt_witness` | `policy.redeem_multiplier_bps == 0` | none |
| 343 | `verify_receipt_witness` | `policy.issue_multiplier_bps > PFTL_UNISWAP_BPS_DENOMINATOR + PFTL_UNISWAP_MAX_PRIMARY_SPREAD_BPS` | none |
| 345 | `verify_receipt_witness` | `policy.redeem_multiplier_bps < PFTL_UNISWAP_BPS_DENOMINATOR - PFTL_UNISWAP_MAX_PRIMARY_SPREAD_BPS` | none |
| 356 | `verify_receipt_witness` | `export.status != PFTL_UNISWAP_EXPORT_STATUS_SOURCE_DEBITED` | none |
| 357 | `verify_receipt_witness` | `export.ethereum_packet_schema_version != Some(PFTL_UNISWAP_EXTERNAL_PACKET_SCHEMA_V2)` | none |
| 358 | `verify_receipt_witness` | `export.route_epoch != Some(v2.route_epoch)` | none |
| 359 | `verify_receipt_witness` | `export.policy_hash.as_ref() != Some(&policy.policy_hash)` | none |
| 360 | `verify_receipt_witness` | `export.ethereum_packet_digest.as_deref() != Some(expected_digest.as_str())` | none |
| 361 | `verify_receipt_witness` | `export.reservation_id.as_deref() != Some(witness.mint_packet.reservation_id.as_str())` | none |
| 362 | `verify_receipt_witness` | `export.nonce != witness.mint_packet.nonce` | none |
| 363 | `verify_receipt_witness` | `export.ethereum_recipient != witness.mint_packet.ethereum_recipient` | none |
| 364 | `verify_receipt_witness` | `export.amount_atoms != witness.mint_packet.mint_amount_atoms` | none |
| 365 | `verify_receipt_witness` | `export.settlement_value_atoms != Some(witness.mint_packet.settlement_value_atoms)` | none |
| 366 | `verify_receipt_witness` | `export.source_height != witness.mint_packet_source_height()` | none |
| 367 | `verify_receipt_witness` | `export.destination_deadline_seconds != witness.mint_packet.deadline_seconds` | none |
| 368 | `verify_receipt_witness` | `witness.mint_packet.route_config_digest != route.route_config_digest` | none |
| 369 | `verify_receipt_witness` | `witness.mint_packet.settlement_asset_id != route.settlement_asset_id` | none |
| 370 | `verify_receipt_witness` | `witness.mint_packet.native_nav_asset_id != route.native_nav_asset_id` | none |
| 371 | `verify_receipt_witness` | `witness.mint_packet.pricing_reserve_packet_hash != policy.pricing_reserve_packet_hash` | none |
| 372 | `verify_receipt_witness` | `witness.mint_packet.policy_hash_commitment != bytes_to_hex(&policy_commitment)` | none |
| 373 | `verify_receipt_witness` | `witness.mint_packet.route_epoch != v2.route_epoch` | none |
| 374 | `verify_receipt_witness` | `witness.mint_packet.pricing_nav_epoch != policy.pricing_nav_epoch` | none |
| 375 | `verify_receipt_witness` | `witness.mint_packet.destination_chain_id != route.ethereum_chain_id` | none |
| 376 | `verify_receipt_witness` | `witness.mint_packet.destination_controller != route.handoff_controller` | none |
| 377 | `verify_receipt_witness` | `witness.mint_packet.wrapped_token != route.wrapped_navcoin_token` | none |
| 378 | `verify_receipt_witness` | `witness.mint_packet.source_receipt_hash != witness.receipt.receipt_hash` | none |
| 379 | `verify_receipt_witness` | `witness.mint_packet.source_receipt_root != *receipt_root` | none |
| 469 | `validate_witness_bounds` | `witness.schema != PFTL_UNISWAP_RECEIPT_PROOF_WITNESS_SCHEMA_V1` | `receipt_wrong_schema` |
| 472 | `validate_witness_bounds` | `witness.chain_id.is_empty()` | `receipt_empty_chain_id` |
| 473 | `validate_witness_bounds` | `witness.genesis_hash.is_empty()` | `receipt_empty_genesis_hash` |
| 474 | `validate_witness_bounds` | `witness.protocol_version == 0` | `receipt_zero_protocol_version` |
| 475 | `validate_witness_bounds` | `witness.prior_checkpoint_block_id.is_empty()` | `receipt_empty_prior_checkpoint` |
| 476 | `validate_witness_bounds` | `witness.committee_epoch == 0` | `receipt_zero_committee_epoch` |
| 477 | `validate_witness_bounds` | `witness.committee.is_empty()` | `receipt_empty_committee` |
| 478 | `validate_witness_bounds` | `witness.committee.len() > MAX_COMMITTEE_MEMBERS` | `receipt_oversized_committee` |
| 479 | `validate_witness_bounds` | `witness.finality_ancestry.len() > MAX_FINALITY_ANCESTRY_STEPS` | `receipt_too_many_ancestry_steps` |
| 490 | `validate_checkpoint_witness_bounds` | `witness.schema != PFTL_UNISWAP_CHECKPOINT_PROOF_WITNESS_SCHEMA_V1` | `checkpoint_wrong_schema` |
| 498 | `validate_checkpoint_witness_bounds` | `witness.chain_id.is_empty()` | `checkpoint_empty_chain_id` |
| 499 | `validate_checkpoint_witness_bounds` | `witness.protocol_version == 0` | `checkpoint_zero_protocol_version` |
| 500 | `validate_checkpoint_witness_bounds` | `witness.committee_epoch == 0` | `checkpoint_zero_committee_epoch` |
| 501 | `validate_checkpoint_witness_bounds` | `witness.committee.is_empty()` | `checkpoint_empty_committee` |
| 502 | `validate_checkpoint_witness_bounds` | `witness.committee.len() > MAX_COMMITTEE_MEMBERS` | `checkpoint_oversized_committee` |
| 503 | `validate_checkpoint_witness_bounds` | `witness.finality_ancestry.len() > MAX_FINALITY_ANCESTRY_STEPS` | `checkpoint_too_many_ancestry_steps` |
| 514 | `validate_finality_ancestry_bounds` | `step.committee_epoch == 0` | `ancestry_zero_committee_epoch` |
| 515 | `validate_finality_ancestry_bounds` | `step.committee.is_empty()` | `ancestry_empty_committee` |
| 516 | `validate_finality_ancestry_bounds` | `step.committee.len() > MAX_COMMITTEE_MEMBERS` | `ancestry_oversized_committee` |
| 517 | `validate_finality_ancestry_bounds` | `step.next_committee.len() > MAX_COMMITTEE_MEMBERS` | `ancestry_oversized_next_committee` |
| 518 | `validate_finality_ancestry_bounds` | `step.governance_payload_json.len() > 1_048_576` | `ancestry_oversized_governance_payload` |
| 519 | `validate_finality_ancestry_bounds` | `(step.next_committee.is_empty() != (step.next_committee_epoch == 0))` | `ancestry_next_epoch_without_next_committee` |
| 520 | `validate_finality_ancestry_bounds` | `(step.governance_payload_json.is_empty() && !step.next_committee.is_empty())` | `ancestry_next_committee_without_payload` |

## Not settled here

- The 29 clauses at 305, 306, 307, 309, 316 and 356 to 379. They tie the receipt, the route's export record and the mint packet together, so testing one needs a re-signed export. This folder does not say whether an earlier check covers any of them.
- A knocked-out clause that no test notices is a gap in the tests. It does not show that the verifier accepts a bad witness: all 63 clauses are in place on main.
- The knock-outs run this crate's own tests. Outside CI, on my own machine, I also removed all 25 covered clauses at once and ran 129 `postfiat-node` tests on the export path: the ones matched by `uniswap`, `export_proof`, `export_rotation` and `external_lane`, plus `chain_signed_rotations_verify_in_the_export_guest`. All 129 passed. I did not run the rest of the workspace suite that way.

## Rerun

```
git clone https://github.com/kwandoletcher/postfiatl1v2 up && git -C up checkout 5d4ec17ba6a901c7df8de26df79804f6a0485f35
python3 knockout.py up
```

It takes a few minutes on a desktop. `--shard 1/8` runs an eighth of it. CI runs the eight parts in a namespace with no network, `report.py` checks the merged logs, and the run's artifacts keep cargo's full output for every knock-out: [export-proof-refusals](https://github.com/kwandoletcher/crypto-rates-notes/actions/workflows/export-proof-refusals.yml).
