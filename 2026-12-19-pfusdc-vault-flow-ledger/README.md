# pfUSDC vault flow ledger and checklist item A4

Pinned finalized Ethereum block **26661974** (2026-12-19T04:19:35Z). Vault: `ERC20BridgeVaultL1` at
[`0xE7A432a28b20621A70E845C7F202004Cf98e7A2C`](https://etherscan.io/address/0xE7A432a28b20621A70E845C7F202004Cf98e7A2C),
which backs series S pfUSDC in [postfiatorg/postfiatl1v2](https://github.com/postfiatorg/postfiatl1v2). Its checker:
`PFTLFinalityVerifierV1` at [`0xc398a26BD997168C3C966763B0A97829d14dB655`](https://etherscan.io/address/0xc398a26BD997168C3C966763B0A97829d14dB655).
Read ids in brackets (K, B, O, T, G, C, W, S) are labels in this folder's archives; every figure below is printed by
`vault_flow.py` in `run_output.txt`, `ledger.csv` or `reconciliation.txt`.

**Ledger.** From the vault's creation block 25922752 to the pin, 17 USDC transfers came in (5,474.675834 USDC) and 9
went out (5,022.063310 USDC). The net, 452.612524 USDC, equals the vault's USDC `balanceOf` [K06] and its
`totalObligations()` [K07] at the pin: unexplained difference 0 atoms against each. All 9 outflows went through
`withdrawWithProof`.

**A4: PASS (the item is settled; the claim is confirmed).** Checklist row A4 asks whether "the vault's checker pins the
older bridge setting", to be "confirmed or disproved from the deployed bytecode"
([checklist L34](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/docs/review/navcoin-second-set-of-eyes-checklist-20261116.md#L34)).
The checker's deployed runtime code carries four constructor-set immutables: the PFTL chain-id hash
keccak256("postfiat-wan-devnet-2"), genesis commitment `0x396aceff…9418`, route epoch 10 and route profile commitment
`0x0ee9f5cd…200e`. Each sits in PUSH32 instructions of the code [C01], equals its getter read at the pin [G01, G02, G04,
G05] and equals the repo's Nov 16 audit fixture. No function can change them.

**Who uses this.** Holders and reviewers of series S pfUSDC, to judge how much USDC backs it and what its exits depend
on. It is different work from the rewarded card "Test depositV2 Obligation Accumulation and Open Fork PR", which tests
`depositV2` accounting in Solidity on a fork; this note reads the deployed vault's on-chain history.

## Observed facts

1. **Every transfer, two sources.** Routescan's keyless log API returned 17 inbound and 9 outbound USDC `Transfer` logs
   for the vault over the full range, under its 1,000-row page cap [K05]. A Tenderly `eth_getLogs` sweep of the same
   range in 493 chunks of 1,500 blocks returned the same 26 logs, row for row [W].
2. **Running balance.** After each of the 26 flow blocks (one flow per block), the ledger's running sum equals the
   vault's `balanceOf` [B01-B26] and its `totalObligations()` [O01-O26]: 26 of 26 each. The vault held 0 USDC the block
   before its creation [B00]. `totalObligations` rises only in `depositV2` and falls only in `withdrawWithProof`
   ([vault L158, L210](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/crates/ethereum-contracts/src/ERC20BridgeVaultL1.sol#L158)),
   so every inflow raised the obligations by its amount.
3. **Inflows.** 10 were `depositV2` calls on the vault (5,138.492004 USDC; selector `0x2391b457` =
   `depositV2(uint256,string,bytes32,bytes32)`, vault L127). 7 came in transactions sent to
   `0xdb9b1e94b5b69df7e401ddbede43491141047db3` (336.183830 USDC; that transaction's selector `0xcef6d209`), a contract
   with 11,503 bytes of code, keccak `0x762a7cca…d1d3` [C03], not named in the repo files cited here. The ledger's
   selector column is the selector of the transaction that carried the transfer.
4. **Outflows.** All 9 are calls to the vault with selector `0xb8e3ec32` = `withdrawWithProof(bytes,bytes)` (vault
   L191) [T], and each of those transactions also advanced the checker (`PFTLCheckpointAdvanced` in the same
   transaction [K11]):

   | Block | UTC date | USDC | Recipient |
   |---|---|---:|---|
   | 25923667 | 2026-09-07 | 9.932860 | `0x1455…d8c0`, the vault's `owner()` [K10] |
   | 26093837 | 2026-10-01 | 1.000000 | `0x9279…0752` |
   | 26429177 | 2026-11-16 | 0.500000 | `0xf77b…f7e1`, "Operator wallet (Ethereum)" (handoff L77) |
   | 26429211 | 2026-11-16 | 0.250000 | `0xf77b…f7e1` |
   | 26430718 | 2026-11-16 | 0.250000 | `0xf77b…f7e1` |
   | 26434824 | 2026-11-17 | 0.500000 | `0x9a33…7d50` |
   | 26435025 | 2026-11-17 | 1.494500 | `0x9a33…7d50` |
   | 26572737 | 2026-12-06 | 1.000000 | `0xf77b…f7e1` |
   | 26579485 | 2026-12-07 | 5,007.135950 | `0x1455…d8c0` |

   The largest outflow, 5,007.135950 USDC at block 26579485, is a verified proof withdrawal at PFTL height 2272.
   `0x1455…d8c0` also created both contracts [K03] and is the vault owner in the repo's audit fixture
   ([audit.json L17](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/ops/withdraw/fixtures/audit.json#L17)).
5. **The handoff's rows.** The handoff's three paid withdrawals of 0.5, 0.25 and 0.25 USDC
   ([handoff L108-L110](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md#L108-L110))
   are ledger rows 3-5 above, the last being its `0x21bbaf84…718b`. Its 5,025 USDC deposit `0x009c8320…2f85`
   (L112) is an inflow row.
6. **What the checker pins.** At the pin:

   | Value | Getter read | PUSH32 byte offsets in the code [C01] | Audit fixture (Nov 16) |
   |---|---|---|---|
   | PFTL chain-id hash | `0xe61f64cf…cc00` = keccak256("postfiat-wan-devnet-2") [G01] | 548, 5634, 9056 | same |
   | Genesis commitment | `0x396aceff…9418` [G02] | 1062, 5720, 9142 | same |
   | Route epoch | 10 [G04] | 927, 6002 | 10 |
   | Route profile commitment | `0x0ee9f5cd…200e` [G05] | 857, 5911 | same |

   The fixture is [audit.json L67-L72](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/ops/withdraw/fixtures/audit.json#L67-L72),
   read at block 26428889. The checker's code (11,319 bytes, keccak `0xbe4f974f…9ee4`) equals the fixture's code hash
   (L57), and the vault's code hash equals L11. In the checker source, each of the four is assigned once, in the
   constructor ([PFTLFinalityVerifierV1.sol L153-L157 at f4a5e316](https://github.com/postfiatorg/postfiatl1v2/blob/f4a5e316b7e91509618414384e1b479276b60985/crates/ethereum-contracts/src/PFTLFinalityVerifierV1.sol#L153-L157)).
7. **Checkpoint events.** The checker emitted 26 `PFTLCheckpointAdvanced` events, all with one committee root,
   `0xfdc30235…ab4b` [K11]. They come in four runs: Sep 7 and Oct 1 (PFTL heights 1019 and 1071, each with a
   withdrawal); Nov 16-17 (1136 to 1331 before the first handoff payout, then 1371 to 1419 with five withdrawals), the
   handoff's "caught up by proof" (L108); and Dec 6-7 (1484 to 2264, then 2267 and 2272 with the last two withdrawals).
   The last event is at block 26579485, 2026-12-07T16:17:59Z. `latestFinalizedHeight()` is 2272 [G13]; the fixture
   recorded 1071.
8. **Another chain id on main.** A status note on main describes payments on "the fresh `postfiat-testnet-1` network"
   ([feature-payments-20261217.md L9](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/docs/status/feature-payments-20261217.md#L9)).
   keccak256("postfiat-testnet-1") is `0xdccf3878…`, not the pinned hash.

## Assumptions

- Routescan and Tenderly report every log in range. Two independent sources agree row for row, and a missed transfer
  would break the running balance at the next flow block.
- The checker source at `f4a5e316` is the deployed code's source. The repo's fixture says its code matches the
  source except immutables (audit.json L89), and the custody note of 2026-12-18 matched all 24 of its selectors. The
  pinned values here come from the chain, not the source; the source supplies line numbers and the constructor rule.
- Solidity writes an immutable into PUSH32 instructions of the runtime code, and a literal 10 would compile to PUSH1.
  So the two PUSH32 sites holding the 32-byte word for 10 are read as the route-epoch immutable. The getter gives 10
  either way.
- A keccak256 match to the string "postfiat-wan-devnet-2" identifies the chain by that name; the checker hashes the
  chain id the same way (PFTLFinalityVerifierV1.sol L379).

## Limitations

- Whether postfiat-wan-devnet-2 still finalizes checkpoints was not observed.
- Proof validity and the PFTL side are out of scope. A withdrawal counts as proof-gated because its transaction called
  `withdrawWithProof` and succeeded; this note does not re-verify any SP1 proof or PFTL state.
- Blockscout answered 429 ("Too many requests") and was not used. publicnode refused historical reads (403), so the
  state reads (balances, obligations, getters, code) come from one node, Tenderly; the log lists come from two.
- Transaction reads are archived reduced: each input is kept as its selector, byte length and keccak256, not as raw
  bytes, so no proof payload is republished. `eth_getTransactionByHash` on any node gives the raw input to check.
- Only checkpoint events are archived from the checker; withdrawal events and their commitments are left out.
- `0xdb9b1e94…7db3` is not identified. Its 7 transactions carried deposits that raised `totalObligations` by their
  amounts; nothing more is claimed about it.

## Remaining-balance exit requirements

What the deployed code requires of any withdrawal from the remaining 452.612524 USDC. This section states the
requirements only; it makes no statement on whether such a proof can be produced today.

1. A call to `withdrawWithProof(publicValues, proofBytes)` on the vault while it is not paused (vault L196;
   `paused()` is 0 at the pin [K08]).
2. The vault hands both to the checker's `verifyAndConsume` (vault L203). In the checker
   ([source at f4a5e316](https://github.com/postfiatorg/postfiatl1v2/blob/f4a5e316b7e91509618414384e1b479276b60985/crates/ethereum-contracts/src/PFTLFinalityVerifierV1.sol#L173-L225)):
   - proof and public values each within the size limits (L183-L188);
   - public values bound to proof program version 1 (L259), the pinned chain-id hash (L260), genesis commitment
     (L261), protocol version 1 (L264), route profile commitment (L265) and route epoch 10 (L268);
   - a committee root that follows from an accepted prior checkpoint (L269, L306-L320, L191);
   - the pinned asset, Ethereum chain id 1, this vault and its code hash, and USDC and its code hash (L274-L285);
   - a non-zero payout, and a withdrawal height at or below the proven finalized height (L286-L288);
   - an unused proof nullifier and withdrawal id (L194-L199);
   - an SP1 proof that verifies under program key `0x0015b046…9d87` (L201).
3. Back in the vault: an amount no greater than `totalObligations` (L205), unused withdrawal and burn commitments
   (L206-L209), and a transfer that moves exactly that amount (L216-L220).
4. The repo's exit tool picks the exit profile pinned on Ethereum: the one route profile in exported governance with
   route epoch 10 whose hash matches the pinned commitment, within its activation interval, for a witness whose chain
   id, genesis and protocol version match the pins
   ([exit_profile.py L21-L22, L32-L33](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/ops/withdraw/exit_profile.py#L21-L33)).

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes && cd crypto-rates-notes/2026-12-19-pfusdc-vault-flow-ledger
python3 -I vault_flow.py          # offline, from the committed archives; rewrites ledger.csv and reconciliation.txt
python3 -I vault_flow.py --live   # re-reads every value from keyless public sources (about 1,070 reads)
```

The CI workflow `.github/workflows/vault-flow-ledger.yml` runs the offline rebuild and checks each output's sha256.
