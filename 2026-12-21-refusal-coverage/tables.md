# Refusal coverage at postfiatorg/postfiatl1v2 4fa3047e952e3f34ab147142b9982556ce0de5dd

From CI run 50844066337 (job 156923528247) on commit f8848212 of this repository: https://github.com/kwandoletcher/crypto-rates-notes/actions/runs/50844066337. Each module's suite ran 10 times, one test at a time, with no network. Status: `covered` = executed in every run; `SOMETIMES` = in some runs (timing-dependent); `UNTESTED` = in none. Tests are named by method; the class is in results/<module>.json.

## ops/chain-watch/chain_watch.py (test_chain_watch)

`ops/chain-watch/chain_watch.py` sha256 `2f83fcee994e1d351f1f46372a1508b5da638b52933b6e3be0ee1fad6fce6f7b`; 19 tests per run; 355 lines of the module executed. **21 raise statements: 14 covered in every run, 1 in some runs, 6 in none.**

| Line | Status | Runs | Kind | Statement | Tests that executed it |
|---:|---|---:|---|---|---|
| L72 | UNTESTED | 0/10 | raise | `raise ValueError("status payload is not a JSON object")` | none |
| L76 | covered | 10/10 | raise | `raise ValueError("invalid block_height")` | test_15_malformed_rpc_responses_and_monotonic_deadline |
| L78 | covered | 10/10 | raise | `raise ValueError("invalid block_tip_hash")` | test_15_malformed_rpc_responses_and_monotonic_deadline |
| L102 | covered | 10/10 | raise | `raise ValueError("rpc endpoints must not be empty")` | test_11_cli_validation_returns_exit_code_2 |
| L107 | covered | 10/10 | raise | `raise ValueError(f"empty endpoint in {raw!r}")` | test_11_cli_validation_returns_exit_code_2 |
| L113 | covered | 10/10 | raise | `raise ValueError(f"empty endpoint name in {token!r}")` | test_11_cli_validation_returns_exit_code_2 |
| L120 | covered | 10/10 | raise | `raise ValueError(f"invalid IPv6 endpoint {token!r}")` | test_11_cli_validation_returns_exit_code_2, test_14_ipv6_endpoint_parsing |
| L125 | covered | 10/10 | raise | `raise ValueError(f"missing port in endpoint {token!r}")` | test_11_cli_validation_returns_exit_code_2 |
| L128 | covered | 10/10 | raise | `raise ValueError(f"bracket IPv6 host in endpoint {token!r}")` | test_11_cli_validation_returns_exit_code_2, test_14_ipv6_endpoint_parsing |
| L130 | UNTESTED | 0/10 | raise | `raise ValueError(f"invalid host in endpoint {token!r}")` | none |
| L132 | covered | 10/10 | raise | `raise ValueError(f"invalid port in endpoint {token!r}")` | test_11_cli_validation_returns_exit_code_2, test_14_ipv6_endpoint_parsing |
| L135 | covered | 10/10 | raise | `raise ValueError(f"port out of range in endpoint {token!r}")` | test_11_cli_validation_returns_exit_code_2 |
| L153 | UNTESTED | 0/10 | raise | `raise TimeoutError("RPC read timed out")` | none |
| L160 | SOMETIMES | 2/10 | raise | `raise TimeoutError("RPC read timed out")` | test_15_malformed_rpc_responses_and_monotonic_deadline |
| L167 | covered | 10/10 | raise | `raise ValueError("RPC response too large")` | test_15_malformed_rpc_responses_and_monotonic_deadline |
| L170 | UNTESTED | 0/10 | raise | `raise ValueError("empty RPC response")` | none |
| L173 | UNTESTED | 0/10 | raise | `raise ValueError("RPC response is not a JSON object")` | none |
| L176 | covered | 10/10 | raise | `raise ValueError(f"rpc error: {err}")` | test_15_malformed_rpc_responses_and_monotonic_deadline |
| L243 | covered | 10/10 | reraise | `raise` | test_16_unwritable_state_file_returns_exit_code_2 |
| L261 | covered | 10/10 | raise | `raise ValueError("reads must not be empty")` | test_13_majority_height_and_monotonic_height_since |
| L541 | UNTESTED | 0/10 | raise | `raise ValueError("no validators configured")` | none |

## tools/tasknode-validator-binding/registry.py (test_registry)

`tools/tasknode-validator-binding/registry.py` sha256 `8d0b1f91f09b2cbfcd397c791db521a17ed890368e35fec345f363043f9d8d0d`; 10 tests per run; 165 lines of the module executed. **32 raise statements: 11 covered in every run, 0 in some runs, 21 in none.**

| Line | Status | Runs | Kind | Statement | Tests that executed it |
|---:|---|---:|---|---|---|
| L31 | UNTESTED | 0/10 | raise | `raise ValueError('UTC timestamp required')` | none |
| L37 | UNTESTED | 0/10 | raise | `raise ValueError('read method required')` | none |
| L43 | UNTESTED | 0/10 | raise | `raise ValueError('RPC frame truncated or oversized')` | none |
| L46 | UNTESTED | 0/10 | raise | `raise ValueError('read-only RPC refused or mismatched')` | none |
| L57 | UNTESTED | 0/10 | raise | `raise ValueError('invalid registry count')` | none |
| L62 | UNTESTED | 0/10 | raise | `raise ValueError('invalid validator record')` | none |
| L64 | covered | 10/10 | raise | `raise ValueError('invalid or duplicate validator key')` | test_registry_rejects_duplicate_key_and_bad_length |
| L75 | UNTESTED | 0/10 | raise | `raise ValueError('invalid block identity')` | none |
| L78 | covered | 10/10 | raise | `raise ValueError('block has no precommit certificate')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L80 | covered | 10/10 | raise | `raise ValueError('precommit certificate identity mismatch')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L83 | covered | 10/10 | raise | `raise ValueError('precommit certificate chain mismatch')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L85 | UNTESTED | 0/10 | raise | `raise ValueError("historical registry chain mismatch")` | none |
| L87 | UNTESTED | 0/10 | raise | `raise ValueError("unexpected compact precommit certificate")` | none |
| L92 | covered | 10/10 | raise | `raise ValueError('invalid precommit signer')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L94 | UNTESTED | 0/10 | raise | `raise ValueError('precommit vote does not match certificate')` | none |
| L97 | covered | 10/10 | raise | `raise ValueError('invalid precommit signature encoding')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L100 | covered | 10/10 | raise | `raise ValueError('precommit quorum not met')` | test_reject_wrong_phase_chain_identity_duplicate_votes_and_missing_qc |
| L166 | covered | 10/10 | raise | `raise ValueError('at least two independent validator RPC sources required')` | test_consistent_snapshot_and_chain_reset_failure |
| L174 | UNTESTED | 0/10 | raise | `raise ValueError('chain moved during snapshot; preserve previous publication')` | none |
| L176 | UNTESTED | 0/10 | raise | `raise ValueError('unexpected chain identity')` | none |
| L182 | covered | 10/10 | raise | `raise ValueError('RPC sources disagree; preserve previous publication')` | test_disagreeing_sources_preserve_previous_state |
| L186 | UNTESTED | 0/10 | raise | `raise ValueError('RPC sources are not distinct validators')` | none |
| L190 | covered | 10/10 | raise | `raise ValueError('chain reset; explicit observer reset required')` | test_consistent_snapshot_and_chain_reset_failure |
| L194 | UNTESTED | 0/10 | raise | `raise ValueError('chain regression detected')` | none |
| L198 | UNTESTED | 0/10 | raise | `raise ValueError('observer catch-up exceeds bounded run')` | none |
| L203 | UNTESTED | 0/10 | raise | `raise ValueError('missing committed blocks')` | none |
| L209 | UNTESTED | 0/10 | raise | `raise ValueError('block sequence gap')` | none |
| L212 | UNTESTED | 0/10 | raise | `raise ValueError('block parent mismatch')` | none |
| L216 | UNTESTED | 0/10 | raise | `raise ValueError('block tip mismatch')` | none |
| L219 | UNTESTED | 0/10 | raise | `raise ValueError('snapshot clock or read duration invalid')` | none |
| L222 | UNTESTED | 0/10 | raise | `raise ValueError('observer clock regression')` | none |
| L241 | covered | 10/10 | raise | `raise ValueError('refusing to write inside a validator data directory')` | test_refuses_to_write_inside_validator_data_directory |

## ops/withdraw/faucet_service.py (test_faucet_service)

`ops/withdraw/faucet_service.py` sha256 `8dd454abd7095118b2bad2aeb7411a7ebf1c6cd2fd8f560dc9c9f579be0a1868`; 4 tests per run; 55 lines of the module executed. **2 raise statements: 0 covered in every run, 0 in some runs, 2 in none.**

| Line | Status | Runs | Kind | Statement | Tests that executed it |
|---:|---|---:|---|---|---|
| L38 | UNTESTED | 0/10 | raise | `raise RuntimeError('chain busy')` | none |
| L52 | UNTESTED | 0/10 | raise | `raise RuntimeError('grant not confirmed: '+out.strip()[-300:])` | none |

L160 of chain_watch.py is timing-dependent: it raises when an RPC read's deadline passes between two checks, so whether a test reaches it depends on scheduling (2/10 in this run, 7/10 in a local run). Its test names can include a test that did not start the thread that raised (see README, Known limits).
