# NAVCoin reserve-proof fee carry under fee-schedule-v1: a stdlib calculator

fee-schedule-v1 is calibrated, not active; the legacy NavReserveSubmit floor is 37 atoms. Nothing upstream was changed.

Pinned: postfiatl1v2 `dcbd7e583e02e30a4a2ac3398044efe25e03f71e`. Calculator `fee_carry.py` at crypto-rates-notes `d6258a6bd5cb4cf86b60df9288999e1e08681890`. L-numbers are `run_output.txt` lines.

## 1. Core rows

All 16 Section 4.3 floors (computed = Lean = spec) and their baseline payload checks (baseline `payload_bytes` = Lean fixture; each FastPay baseline row backs a pruned and an unpruned floor):
```
fixture: floor computed=Lean=spec | baseline row: payload baseline=Lean
benchPlain: 22=22=22 PASS L66 | transparent: 11022=11022 PASS L112
benchEveryday: 40=40=40 PASS L68 | everyday: 14986=14986 PASS L110
benchRootPayment: 266=266=266 PASS L70 | root_payment: 69684=69684 PASS L111
benchFastPayCertUnpruned: 394=394=394 PASS L72 | fastpay_certificate: 48577=48577 PASS L103
benchFastPayCertPruned: 221=221=221 PASS L74 | fastpay_certificate: 48577=48577 PASS L104
benchFastPayUnwrapUnpruned: 356=356=356 PASS L76 | fastpay_unwrap: 44696=44696 PASS L105
benchFastPayUnwrapPruned: 214=214=214 PASS L78 | fastpay_unwrap: 44696=44696 PASS L106
benchFastSwap: 1055=1055=1055 PASS L80 | fastswap: 183049=183049 PASS L117
benchNavReserve: 35059=35059=35059 PASS L82 | nav_reserve: 14801=14801 PASS L109
benchNavMint: 79=79=79 PASS L84 | nav_mint: 11465=11465 PASS L102
benchOrchardNative: 14053=14053=14053 PASS L86 | orchard: 18929=18929 PASS L115
benchAssetOrchardSwap: 42058=42058=42058 PASS L88 | asset_orchard_swap: 20999=20999 PASS L113
benchAssetOrchardEgress: 42034=42034=42034 PASS L90 | asset_orchard_egress: 16488=16488 PASS L114
benchNftMint: 76=76=76 PASS L92 | nft_mint: 11264=11264 PASS L107
benchNftOffer: 42=42=42 PASS L94 | nft_offer: 11205=11205 PASS L108
benchGovernance: 0=0=0 PASS L96 | governance: 22538=22538 PASS L116
```
NavReserveSubmit, D-1 and the wA666 comparator (verbatim):
```
L82 PASS floor benchNavReserve: computed 35059 = Lean 35059 = spec 35059  (byte 29 + sig 0 + proof 35000 + state 20 + reserve 10)
L98 PASS Section 4.3 NAVCoin reserve submit row: terms `29 + 35000 + 20 + 10` = computed nonzero terms `29 + 35000 + 20 + 10`; legacy floor column 37 (today's floor; v1 is not active)
L120 PASS D-1: 4 x 35059 = 140236 atoms = spec 140236
L164 swaps 90; fees 12.439604 USD, of which LP 9.951786 USD (protocol fee excluded); fees paid in wA666 valued at the swap's pre-trade pool price
L165 window: pool initialized block 25626970 at 2026-07-27T21:55:11Z to 2026-12-14T21:00:00Z, 139.9617 days; LP fee income annualized x 365/days = 25.95 USD/yr
```
Annual burn; break-even = USD per PFT at which a year's burn equals (a) 10 bp of NAV a year or (b) the wA666 LP fees, size reference only (L174-L186, spacing collapsed):
```
cadence | scale | atoms/submit | submits/yr | PFT/yr | BE 10bp $1M | BE 10bp $10M | BE 10bp $100M | BE wA666 LP fees
every 60 s | 1x | 35,059 | 525,600.0000 | 18,427.010400 | 0.054268 | 0.542682 | 5.426816 | 0.001408
every 60 s | 10x | 350,590 | 525,600.0000 | 184,270.104000 | 0.005427 | 0.054268 | 0.542682 | 0.000141
every 60 s | 100x | 3,505,900 | 525,600.0000 | 1,842,701.040000 | 0.000543 | 0.005427 | 0.054268 | 0.000014
hourly | 1x | 35,059 | 8,760.0000 | 307.116840 | 3.256090 | 32.560898 | 325.608977 | 0.084505
hourly | 10x | 350,590 | 8,760.0000 | 3,071.168400 | 0.325609 | 3.256090 | 32.560898 | 0.008450
hourly | 100x | 3,505,900 | 8,760.0000 | 30,711.684000 | 0.032561 | 0.325609 | 3.256090 | 0.000845
daily | 1x | 35,059 | 365.0000 | 12.796535 | 78.146154 | 781.461544 | 7814.615441 | 2.028114
daily | 10x | 350,590 | 365.0000 | 127.965350 | 7.814615 | 78.146154 | 781.461544 | 0.202811
daily | 100x | 3,505,900 | 365.0000 | 1,279.653500 | 0.781462 | 7.814615 | 78.146154 | 0.020281
weekly | 1x | 35,059 | 52.1429 | 1.828076 | 547.023081 | 5470.230809 | 54702.308086 | 14.196798
weekly | 10x | 350,590 | 52.1429 | 18.280764 | 54.702308 | 547.023081 | 5470.230809 | 1.419680
weekly | 100x | 3,505,900 | 52.1429 | 182.807643 | 5.470231 | 54.702308 | 547.023081 | 0.141968
```
Source sha256 (L3-L10; URLs in section 2):
```
spec 9f339a551bf1cd592d4f367544fbc4a98675633b2c163fc15a5b906deb340388
schedule 552593eb655c0dcbd8549869459a58f508a729d63c63f5566f11136272424a28
types 419e014a5c7beadcdd778395515219547f73f911d199b34aeaea3942ddab49eb
safety 622830ac7594ee3ea3e43a9d5066345d653222e58205dfee4a1e78574b167363
conformance 097efebeabc4e7e06b85fbf83c9d586db39b4ed4898d170e79abb688bf55757f
baseline 8046640ea1a656993051a48ecf2b0020d172a26038ea761ebf8575aa689e61d4
wa666_swaps 27adc52da64079f6f6c55fa450eafa61a6bd2f715105e01377276d44e660b482
wa666_reads ba6a67342d8efdeb22065fa3b1c73bcd931c394df47b42149a26767be3e9e9b4
```
Replay (Python 3, no packages, no keys):
```
curl -sSfO https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/d6258a6bd5cb4cf86b60df9288999e1e08681890/2026-12-17-navcoin-reserve-proof-fee-carry/fee_carry.py
sha256sum fee_carry.py     # 802cc9c75e5739814b03b6fb9f501eec7708504aa38c7fa48b88a4b8a2448d44
python3 fee_carry.py        # exit 0; last line: 0 checks failed
sha256sum fee_vectors.tsv  # 1d4a5c61f7e48f44582dcce138e4b77beb6424d43730ff513164a728003a588a
```

## 2. What is checked

| check | PASS rows |
|---|---:|
| Section 3.2 constant = Lean `v1Params` | 23 |
| Section 3.2 rows read (23) | 1 |
| Section 4.2 equation 5 (sp1Groth16Asset) present, 35,000 per proof | 1 |
| Section 4.3 has 14 rows giving 16 floors; Lean lists 16 | 1 |
| Section 4.3 floor = Lean `v1_params_concrete_floors` = computed | 16 |
| floor / 1,000,000 = the table's PFT column | 16 |
| NAV row terms = computed; legacy column 37 | 1 |
| baseline file has 14 rows | 1 |
| baseline payload_bytes = Lean bench payload (14 rows mapped to 16 floors) | 16 |
| D-1: 4 x 35,059 = 140,236 | 1 |
| Section 4.7 block mixes, units and atoms | 5 |
| Lean `v1_calibrated_fixtures` | 10 |
| Lean `canonicalVectors` (also in `fee_vectors.tsv`) | 23 |
| submits per year per cadence, 365-day year | 4 |
| **total** | **119** |

FAIL rows: 0 (L188 0 checks failed). The Lean checker itself was not run. The calculator reads the parameters, fixtures, floor equations, calibrated fixtures and vectors from the Lean text and ports `minimumFee` and `txProofUnits` from Schedule.lean. `fee_vectors.tsv` is in the `label<TAB>fee<TAB>proofUnits` format that Conformance.lean's `checkTraceLine` reads.

Reruns, both with the same `fee_carry.py` sha256 and both identical to `run_output.txt` except the pull-time line (compared line by line when this file was built):
- `linux_rerun.txt`: Python 3.14.4, fresh directory, the file copied in.
- `clean_rerun.txt`: Python 3.14.4, empty directory, `fee_carry.py` fetched from the pinned raw URL at `d6258a6`; its own `diff` against the committed `run_output.txt` exits 0.

Source hashes, replayable one by one:
```
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/docs/specs/fee-schedule-v1.md | sha256sum  # 9f339a551bf1cd592d4f367544fbc4a98675633b2c163fc15a5b906deb340388 (spec)
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Schedule.lean | sha256sum  # 552593eb655c0dcbd8549869459a58f508a729d63c63f5566f11136272424a28 (schedule)
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Types.lean | sha256sum  # 419e014a5c7beadcdd778395515219547f73f911d199b34aeaea3942ddab49eb (types)
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Safety.lean | sha256sum  # 622830ac7594ee3ea3e43a9d5066345d653222e58205dfee4a1e78574b167363 (safety)
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean | sha256sum  # 097efebeabc4e7e06b85fbf83c9d586db39b4ed4898d170e79abb688bf55757f (conformance)
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/benchmarks/fee-sizing/baseline-20261215.jsonl | sha256sum  # 8046640ea1a656993051a48ecf2b0020d172a26038ea761ebf8575aa689e61d4 (baseline)
curl -sSf https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/swaps_2026-12-14.csv | sha256sum  # 27adc52da64079f6f6c55fa450eafa61a6bd2f715105e01377276d44e660b482 (wa666_swaps)
curl -sSf https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/reads_key.jsonl | sha256sum  # ba6a67342d8efdeb22065fa3b1c73bcd931c394df47b42149a26767be3e9e9b4 (wa666_reads)
```

## 3. Stated assumptions and limits

- 365-day year. Cadences: every 60 s, hourly, daily, weekly (365/7 submits a year).
- D-1 scales multiply every floor (spec Section 7: `1x`, `10x` or `100x`). The calculator states the three scales; it does not read them from the spec.
- Comparator (a) is an example, not a sourced fee: 10 bp of NAV a year at NAV $1M, $10M and $100M.
- Comparator (b) is the wA666/USDC pool's LP fee income in our archived trace (crypto-rates-notes `4da24d1`, `swaps_2026-12-14.csv`), annualized over the window from pool initialization (block 25626970) to the Dec 14, 2026 close. The trace's last wA666 swap is at 2026-11-19T07:56:35Z (the file's last `wA666` row), so the window's final stretch has no swaps and pulls the annual figure down. Fees paid in wA666 are valued at the swap's pre-trade pool price. The LP figure excludes the Uniswap protocol fee part. All fees including that part: 12.439604 USD, or 32.44 USD a year on the same window (12.439604 x 365 / 139.9617); break-even prices against that total are 32.44 / 25.95 times the LP column. It is a size reference only: wA666's issuer neither earns nor pays these fees.
- fee-schedule-v1 is calibrated, not active. Today's legacy NavReserveSubmit floor is 37 atoms (Section 4.3, legacy column).
- Coverage: the port includes `fastPayDeposit` and `governanceRelayedBatch`, but no upstream bench fixture, calibrated fixture or vector at the pin uses either family, so no check here exercises them. Every fixture has `pqMultiplierBps` 10000 and `governanceWork` 0 (`mkBench`, Safety.lean), so the PQ multiplier and governance-work terms are exercised only at those values.
- Observation, nothing changed upstream: the spec text at the pin says 18 vectors (lines 36, 623 and 685), while Conformance.lean `canonicalVectors` lists 23 and the Rust differential test asserts `labels.len()` is 23. Replay:
```
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/docs/specs/fee-schedule-v1.md | grep -n '18 floor vectors\|all 18'
curl -sSf https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/crates/execution/tests/lean_fee_schedule_v1_conformance.rs | grep -n 'labels.len()'
```

## 4. Full output (`run_output.txt`)

```
fee-schedule-v1 is calibrated, not active; the legacy NavReserveSubmit floor is 37 atoms. Nothing upstream was changed.
Sources pulled 2026-12-17T19:08:26Z (postfiatl1v2 dcbd7e583e02e30a4a2ac3398044efe25e03f71e, crypto-rates-notes 4da24d1f70ad3f4e7b25e285ab8cca416e0452bb):
  spec         9f339a551bf1cd592d4f367544fbc4a98675633b2c163fc15a5b906deb340388    79812 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/docs/specs/fee-schedule-v1.md
  schedule     552593eb655c0dcbd8549869459a58f508a729d63c63f5566f11136272424a28     9019 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Schedule.lean
  types        419e014a5c7beadcdd778395515219547f73f911d199b34aeaea3942ddab49eb     4891 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Types.lean
  safety       622830ac7594ee3ea3e43a9d5066345d653222e58205dfee4a1e78574b167363    17207 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Safety.lean
  conformance  097efebeabc4e7e06b85fbf83c9d586db39b4ed4898d170e79abb688bf55757f     4983 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean
  baseline     8046640ea1a656993051a48ecf2b0020d172a26038ea761ebf8575aa689e61d4     6954 B  https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/dcbd7e583e02e30a4a2ac3398044efe25e03f71e/benchmarks/fee-sizing/baseline-20261215.jsonl
  wa666_swaps  27adc52da64079f6f6c55fa450eafa61a6bd2f715105e01377276d44e660b482    34237 B  https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/swaps_2026-12-14.csv
  wa666_reads  ba6a67342d8efdeb22065fa3b1c73bcd931c394df47b42149a26767be3e9e9b4   964596 B  https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/reads_key.jsonl
Read from Lean: 34 v1Params fields, 16 bench fixtures, 16 floor equations, 10 calibrated fixtures, 23 canonical vectors.

== 0. Section 3.2 constants = Lean v1Params; Section 4.2 equations recorded
PASS spec Section 3.2 table rows read: 23
PASS constant baseTxFee: spec 1 = Lean v1Params 1
PASS constant payloadByteQuantum: spec 512 = Lean v1Params 512
PASS constant stateByteQuantum: spec 256 = Lean v1Params 256
PASS constant mlDsa65VerifyFee: spec 0 = Lean v1Params 0
PASS constant mlDsa87VerifyFee: spec 10 = Lean v1Params 10
PASS constant slhDsaVerifyFee: spec 128 = Lean v1Params 128
PASS constant everydayApprovalFee: spec 1 = Lean v1Params 1
PASS constant fastPayBaseFee: spec 25 = Lean v1Params 25
PASS constant fastPayVoteVerifyFee: spec 16 = Lean v1Params 16
PASS constant fastPayInputFee: spec 1 = Lean v1Params 1
PASS constant fastPayNewObjectFee: spec 1000 = Lean v1Params 1000
PASS constant fastPayPrunableStateFee: spec 20 = Lean v1Params 20
PASS constant fastPayDepositMinFee: spec 22 = Lean v1Params 22
PASS constant fastSwapExecSurcharge: spec 500 = Lean v1Params 500
PASS constant fastSwapSettlementMinFee: spec 1000 = Lean v1Params 1000
PASS constant sp1Groth16VerifyFee: spec 35000 = Lean v1Params 35000
PASS constant orchardActionProofFee: spec 6000 = Lean v1Params 6000
PASS constant orchardBundleProofMinFee: spec 14000 = Lean v1Params 14000
PASS constant assetOrchardProofFee: spec 42000 = Lean v1Params 42000
PASS constant pqBiniusProofFee: spec 4500 = Lean v1Params 4500
PASS constant navMintWorkFee: spec 40 = Lean v1Params 40
PASS constant nftMintWorkFee: spec 40 = Lean v1Params 40
PASS constant nftOfferAcceptWorkFee: spec 20 = Lean v1Params 20
Section 4.2 text: 4334 B, sha256 6daa3247478725cffe5531dc5175399a5040a90b5160b7c2f867953da14e5616; equations ported from Schedule.lean minimumFee:
  - `byte_fee = ceil_div(payload_bytes, 512)`
  - `state_fee = ceil_div(canonical_state_bytes(tx), 256)`
  - `sig_fee(alg)`: `0` for ML-DSA-65; `10` for ML-DSA-87; `128` for SLH-DSA root/successor; `129` for SLH-DSA root with everyday approval (`FeeScheduleV1.sigVerifyFee`).
  1. **Transparent (`transparentTransfer`):** `max(1, byte_fee + sig_fee + state_fee + creation_reserve)`
  2. **FastPay v3 certificate and unwrap:**
  - Certificate (`fastPayCert`): `25 + byte_fee + 16 × quorum_votes + input_count + 1_000 × max(output_count − input_count, 0) + fastpay_state_fee`
  - Unwrap (`fastPayUnwrap`): `25 + byte_fee + 16 × quorum_votes + input_count + fastpay_state_fee`
  - `fastpay_state_fee = 20` if the pruning flag is set, else `state_fee`. `byte_fee` covers the full certificate bytes.
  3. **FastPay deposit (`fastPayDeposit`):** `max(22, byte_fee + sig_fee + creation_reserve)`, with `creation_reserve = 10` for the created owned object. There is no `state_fee` term; the reserve prices the object.
  4. **FastSwap settlement (`fastSwapSettlement`):** `max(1_000, byte_fee + 16 × quorum_votes + 500 + state_fee)`
  5. **SP1 Groth16 asset ops (`sp1Groth16Asset`):** `byte_fee + sig_fee + 35_000 × max(1, proof_count) + state_fee + creation_reserve`
  6. **NAVCoin mint (`navCoinMint`):** `byte_fee + sig_fee + 40 + state_fee + creation_reserve`
  7. **Orchard native (`orchardNative`):** `byte_fee + max(6_000 × orchard_action_count, 14_000) + state_fee + creation_reserve`
  8. **AssetOrchard swap and private egress (`assetOrchardSwap`, `assetOrchardPrivateEgress`):** `byte_fee + 42_000 × max(1, proof_count) + state_fee`
  9. **AssetOrchard private primary (`assetOrchardPrivatePrimary`):** `byte_fee + 42_000 × max(2, proof_count) + state_fee`
  10. **PQ Binius (`pqBiniusShielded`):** `scale_fee_bps(4_500, multiplier_bps) + byte_fee + state_fee + creation_reserve`
  - `scale_fee_bps(base, bps) = ceil_div(base × max(10_000, bps), 10_000)` (`FeeScheduleV1.scaleFeeBps`).
  11. **NFT mint (`nftMint`):** `byte_fee + sig_fee + 40 + state_fee + creation_reserve`.
  **NFT offer accept (`nftOfferAccept`):** `byte_fee + sig_fee + 20 + state_fee`.
  12. **Governance:**
  - Validator-quorum batch (`governanceQuorumBatch`): `0`. It is bounded by the governance caps of Section 4.6.
  - Relayed batch (`governanceRelayedBatch`): `max(1, byte_fee + governance_work + state_fee)`. The governance caps do not apply to it. Its state is priced at the same rate as all other retained state, and it is bounded by `MAX_BATCH_PAYLOAD_BYTES`. Existing governance authorization checks are unchanged (limitation L-8).
PASS NavReserveSubmit uses equation 5 (sp1Groth16Asset) with sp1Groth16VerifyFee 35000; the port's sp1Groth16Asset branch has the same five terms
benchNavReserve inputs (Safety.lean): family sp1Groth16Asset, sig mlDsa65, payload 14801 B, reserve 10, proofs 1; canonical state bytes 5120

== 1. Section 4.3 floors (16 floor checks; the spec table has 14 rows, FastPay cert and unwrap give two floors each)
PASS spec table 14 rows give 16 floors; Lean theorem lists 16
PASS floor benchPlain: computed 22 = Lean 22 = spec 22  (byte 22 + sig 0 + state 0 + reserve 0)
PASS units benchPlain: 22 atoms / 1,000,000 = 0.000022 PFT = spec PFT column 0.000022
PASS floor benchEveryday: computed 40 = Lean 40 = spec 40  (byte 30 + sig 10 + state 0 + reserve 0)
PASS units benchEveryday: 40 atoms / 1,000,000 = 0.00004 PFT = spec PFT column 0.000040
PASS floor benchRootPayment: computed 266 = Lean 266 = spec 266  (byte 137 + sig 129 + state 0 + reserve 0)
PASS units benchRootPayment: 266 atoms / 1,000,000 = 0.000266 PFT = spec PFT column 0.000266
PASS floor benchFastPayCertUnpruned: computed 394 = Lean 394 = spec 394  (base 25 + byte 95 + votes 80 + inputs 1 + new objects 0 + state 193)
PASS units benchFastPayCertUnpruned: 394 atoms / 1,000,000 = 0.000394 PFT = spec PFT column 0.000394
PASS floor benchFastPayCertPruned: computed 221 = Lean 221 = spec 221  (base 25 + byte 95 + votes 80 + inputs 1 + new objects 0 + state 20)
PASS units benchFastPayCertPruned: 221 atoms / 1,000,000 = 0.000221 PFT = spec PFT column 0.000221
PASS floor benchFastPayUnwrapUnpruned: computed 356 = Lean 356 = spec 356  (base 25 + byte 88 + votes 80 + inputs 1 + state 162)
PASS units benchFastPayUnwrapUnpruned: 356 atoms / 1,000,000 = 0.000356 PFT = spec PFT column 0.000356
PASS floor benchFastPayUnwrapPruned: computed 214 = Lean 214 = spec 214  (base 25 + byte 88 + votes 80 + inputs 1 + state 20)
PASS units benchFastPayUnwrapPruned: 214 atoms / 1,000,000 = 0.000214 PFT = spec PFT column 0.000214
PASS floor benchFastSwap: computed 1055 = Lean 1055 = spec 1055  (byte 358 + votes 160 + exec 500 + state 37)
PASS units benchFastSwap: 1055 atoms / 1,000,000 = 0.001055 PFT = spec PFT column 0.001055
PASS floor benchNavReserve: computed 35059 = Lean 35059 = spec 35059  (byte 29 + sig 0 + proof 35000 + state 20 + reserve 10)
PASS units benchNavReserve: 35059 atoms / 1,000,000 = 0.035059 PFT = spec PFT column 0.035059
PASS floor benchNavMint: computed 79 = Lean 79 = spec 79  (byte 23 + sig 0 + work 40 + state 16 + reserve 0)
PASS units benchNavMint: 79 atoms / 1,000,000 = 0.000079 PFT = spec PFT column 0.000079
PASS floor benchOrchardNative: computed 14053 = Lean 14053 = spec 14053  (byte 37 + proof 14000 + state 16 + reserve 0)
PASS units benchOrchardNative: 14053 atoms / 1,000,000 = 0.014053 PFT = spec PFT column 0.014053
PASS floor benchAssetOrchardSwap: computed 42058 = Lean 42058 = spec 42058  (byte 42 + proof 42000 + state 16)
PASS units benchAssetOrchardSwap: 42058 atoms / 1,000,000 = 0.042058 PFT = spec PFT column 0.042058
PASS floor benchAssetOrchardEgress: computed 42034 = Lean 42034 = spec 42034  (byte 33 + proof 42000 + state 1)
PASS units benchAssetOrchardEgress: 42034 atoms / 1,000,000 = 0.042034 PFT = spec PFT column 0.042034
PASS floor benchNftMint: computed 76 = Lean 76 = spec 76  (byte 22 + sig 0 + work 40 + state 4 + reserve 10)
PASS units benchNftMint: 76 atoms / 1,000,000 = 0.000076 PFT = spec PFT column 0.000076
PASS floor benchNftOffer: computed 42 = Lean 42 = spec 42  (byte 22 + sig 0 + work 20 + state 0)
PASS units benchNftOffer: 42 atoms / 1,000,000 = 0.000042 PFT = spec PFT column 0.000042
PASS floor benchGovernance: computed 0 = Lean 0 = spec 0  ()
PASS units benchGovernance: 0 atoms / 1,000,000 = 0 PFT = spec PFT column 0
PASS Section 4.3 NAVCoin reserve submit row: terms `29 + 35000 + 20 + 10` = computed nonzero terms `29 + 35000 + 20 + 10`; legacy floor column 37 (today's floor; v1 is not active)

== 2. Baseline payload sizes (14 rows of benchmarks/fee-sizing/baseline-20261215.jsonl against the Lean fixtures)
PASS baseline rows: 14
PASS payload nav_mint -> benchNavMint: baseline 11465 = Lean 11465
PASS payload fastpay_certificate -> benchFastPayCertUnpruned: baseline 48577 = Lean 48577
PASS payload fastpay_certificate -> benchFastPayCertPruned: baseline 48577 = Lean 48577
PASS payload fastpay_unwrap -> benchFastPayUnwrapUnpruned: baseline 44696 = Lean 44696
PASS payload fastpay_unwrap -> benchFastPayUnwrapPruned: baseline 44696 = Lean 44696
PASS payload nft_mint -> benchNftMint: baseline 11264 = Lean 11264
PASS payload nft_offer -> benchNftOffer: baseline 11205 = Lean 11205
PASS payload nav_reserve -> benchNavReserve: baseline 14801 = Lean 14801
PASS payload everyday -> benchEveryday: baseline 14986 = Lean 14986
PASS payload root_payment -> benchRootPayment: baseline 69684 = Lean 69684
PASS payload transparent -> benchPlain: baseline 11022 = Lean 11022
PASS payload asset_orchard_swap -> benchAssetOrchardSwap: baseline 20999 = Lean 20999
PASS payload asset_orchard_egress -> benchAssetOrchardEgress: baseline 16488 = Lean 16488
PASS payload orchard -> benchOrchardNative: baseline 18929 = Lean 18929
PASS payload governance -> benchGovernance: baseline 22538 = Lean 22538
PASS payload fastswap -> benchFastSwap: baseline 183049 = Lean 183049

== 3. D-1 and the Section 4.7 block mixes
PASS D-1: 4 x 35059 = 140236 atoms = spec 140236
PASS mix '4 SP1': 4000 units, 140236 atoms = spec 4,000 units, 140,236 atoms
PASS mix '2 AssetOrchard swaps + 2 two-action bundles + 1 PQ + 1 SP1': 4000 units, 152179 atoms = spec 4,000 units, 152,179 atoms
PASS mix '6 two-action bundles + 1 AssetOrchard swap + 1 SP1': 4000 units, 161435 atoms = spec 4,000 units, 161,435 atoms
PASS mix '2 eight-action bundles + 4 PQ + 1 SP1': 4000 units, 151005 atoms = spec 4,000 units, 151,005 atoms
PASS mix '4 PQ + 3 SP1': 4000 units, 124769 atoms = spec 4,000 units, 124,769 atoms

== 4. Lean v1_calibrated_fixtures and canonicalVectors (extra checks)
PASS calibrated cert5: (257, 0) = Lean (257, 0)
PASS calibrated unwrap5: (247, 0) = Lean (247, 0)
PASS calibrated cert: (667, 0) = Lean (667, 0)
PASS calibrated unwrap: (657, 0) = Lean (657, 0)
PASS calibrated one: (14033, 325) = Lean (14033, 325)
PASS calibrated benchOrchardNative: (14053, 325) = Lean (14053, 325)
PASS calibrated eight: (48177, 1000) = Lean (48177, 1000)
PASS calibrated issue: (84085, 2100) = Lean (84085, 2100)
PASS calibrated redeem: (84085, 2100) = Lean (84085, 2100)
PASS calibrated pq: (4898, 250) = Lean (4898, 250)
PASS vector transparent: (22, 0) = Lean (22, 0)
PASS vector everyday: (40, 0) = Lean (40, 0)
PASS vector root_payment: (266, 0) = Lean (266, 0)
PASS vector fastpay_cert_unpruned: (394, 0) = Lean (394, 0)
PASS vector fastpay_cert_pruned: (221, 0) = Lean (221, 0)
PASS vector fastpay_unwrap_unpruned: (356, 0) = Lean (356, 0)
PASS vector fastpay_unwrap_pruned: (214, 0) = Lean (214, 0)
PASS vector fastlane_certificate: (219, 0) = Lean (219, 0)
PASS vector fastlane_dual: (348, 0) = Lean (348, 0)
PASS vector fastswap: (1055, 0) = Lean (1055, 0)
PASS vector nav_reserve: (35059, 1000) = Lean (35059, 1000)
PASS vector nav_mint: (79, 0) = Lean (79, 0)
PASS vector orchard_native: (14053, 325) = Lean (14053, 325)
PASS vector asset_orchard_swap: (42058, 1050) = Lean (42058, 1050)
PASS vector asset_orchard_egress: (42034, 1050) = Lean (42034, 1050)
PASS vector nft_mint: (76, 0) = Lean (76, 0)
PASS vector nft_offer: (42, 0) = Lean (42, 0)
PASS vector governance_quorum: (0, 0) = Lean (0, 0)
PASS vector fastswap_two_quorums: (1056, 0) = Lean (1056, 0)
PASS vector fastpay_cert_quorum_17: (667, 0) = Lean (667, 0)
PASS vector fastpay_unwrap_quorum_17: (657, 0) = Lean (657, 0)
PASS vector fastpay_eight_outputs: (7275, 0) = Lean (7275, 0)
PASS vector everyday_signed_payment: (52, 0) = Lean (52, 0)
Wrote fee_vectors.tsv: label<TAB>fee<TAB>proofUnits, the format Conformance.lean checkTraceLine reads (the Lean checker was not run).

== 5. wA666/USDC pool swap fees, archived trace (size reference only, not issuer revenue)
swaps 90; fees 12.439604 USD, of which LP 9.951786 USD (protocol fee excluded); fees paid in wA666 valued at the swap's pre-trade pool price
window: pool initialized block 25626970 at 2026-07-27T21:55:11Z to 2026-12-14T21:00:00Z, 139.9617 days; LP fee income annualized x 365/days = 25.95 USD/yr

== 6. NavReserveSubmit carry: floor 35059 atoms (byte 29 + sig 0 + proof 35000 + state 20 + reserve 10), year 365 days, 1 PFT = 1,000,000 atoms
PASS submits per year, every 60 s: 525600 (525,600.000000)
PASS submits per year, hourly: 8760 (8,760.000000)
PASS submits per year, daily: 365 (365.000000)
PASS submits per year, weekly: 365/7 (52.142857)

Break-even PFT price (USD/PFT) = comparator USD per year / PFT burned per year. Comparator (a): 10 bp of NAV per year (example) at NAV $1,000,000, $10,000,000, $100,000,000. Comparator (b): wA666 LP fee income 25.95 USD/yr (size reference only).
cadence     scale  atoms/submit  submits/yr      PFT/yr         BE vs 10bp $1M   BE vs 10bp $10M  BE vs 10bp $100M  BE vs wA666 LP fees (size ref only)
every 60 s     1x       35,059  525,600.0000   18,427.010400         0.054268         0.542682         5.426816         0.001408
every 60 s    10x      350,590  525,600.0000  184,270.104000         0.005427         0.054268         0.542682         0.000141
every 60 s   100x    3,505,900  525,600.0000  1,842,701.040000         0.000543         0.005427         0.054268         0.000014
hourly         1x       35,059    8,760.0000      307.116840         3.256090        32.560898       325.608977         0.084505
hourly        10x      350,590    8,760.0000    3,071.168400         0.325609         3.256090        32.560898         0.008450
hourly       100x    3,505,900    8,760.0000   30,711.684000         0.032561         0.325609         3.256090         0.000845
daily          1x       35,059      365.0000       12.796535        78.146154       781.461544      7814.615441         2.028114
daily         10x      350,590      365.0000      127.965350         7.814615        78.146154       781.461544         0.202811
daily        100x    3,505,900      365.0000    1,279.653500         0.781462         7.814615        78.146154         0.020281
weekly         1x       35,059       52.1429        1.828076       547.023081      5470.230809     54702.308086        14.196798
weekly        10x      350,590       52.1429       18.280764        54.702308       547.023081      5470.230809         1.419680
weekly       100x    3,505,900       52.1429      182.807643         5.470231        54.702308       547.023081         0.141968

0 checks failed
```
