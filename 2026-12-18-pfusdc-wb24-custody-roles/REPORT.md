# pfUSDC vault and wB24 custody roles: verdicts on checklist rows A3 and A9

postfiatorg/postfiatl1v2 `42300fb`, `docs/review/navcoin-second-set-of-eyes-checklist-20261116.md` L33 (A3) and L39 (A9). Every value was read at Ethereum block 26653877 (`0x14db6774ef6ab80786d7ab37d3b7981817fd0094ab5d61372db6b886c7773f00`, read B0); read ids resolve in `reads_custody.jsonl` (contract code bodies in `code_reads.jsonl`). A map of who can call what, not an audit; proof soundness is out of scope. A source "match" means the deployed dispatcher's selector set equals the source's external and public functions; function bodies were not compiled or compared (`run_output.txt` L67).

## Verdicts

**A3, every way USDC can leave the vault: PASS on custody roles, read from the selector-matched source (proof validity out of scope).** Vault `0xE7A432a2…7A2C` matches VaultL1 16/16 (runtime keccak `0xc6dbb722…` = `docs/status/bridge-audit-map.md` L160). Its only token calls are `transferFrom` at L154 (deposit, into the vault) and `transfer` at L216 inside `withdrawWithProof` (L191), with no low-level call (`run_output.txt` L70-L72). The owner `0x1455…d8c0`, a wallet (R4, R35), holds `setPaused(bool)` (L122) and `transferOwnership(address)` (L116). A pause blocks exits and deposits alike (`if (paused) revert` at L196 and L132; L73-L74). Holding `transferOwnership` goes beyond a literal "pause and nothing else"; we leave that call to the reviewer. Nothing after the constructor writes `finalityVerifier`; EIP-1967 slots are zero (R1–R3); no DELEGATECALL or SELFDESTRUCT. Not paused at the block (R5).

**A9, who can unpause, re-point or upgrade: UNCLEAR.** The list is below: 9 role-gated functions, and no proxy slot, DELEGATECALL or SELFDESTRUCT in the five in-repo contracts. Two things stop a PASS:
1. The files A9 cites are not the deployed code (table: the controller shares 2 of 28 selectors with the cited crates file, the receipt verifier 21 of 30); the deployed code matches the `ops/b24-replacement` copies exactly.
2. The deployed controller has governance-gated `setReturnPaused(bool)`; `ops/b24-replacement/contracts/source-provenance.json` L24 calls that change "Not deployed".

Settled by the maintainers naming the `ops/b24-replacement` files as the deployed B24 source and updating A9 and L24.

## Source match (deployed / source / both selectors)
```
vault            0xE7A4…7A2C  VaultL1 = crates/ethereum-contracts/src/ERC20BridgeVaultL1.sol            16/16/16
vault verifier   0xc398…b655  crates/…/PFTLFinalityVerifierV1.sol at f4a5e31 (2026-07-17)             24/24/24; at main 24/26/24
wB24             0x540F…5dbF  Handoff = crates/…/PFTLUniswapHandoffController.sol, WrappedVenueNAVCoin  17/17/17
controller       0x2C7D…6056  MarketV2 = ops/b24-replacement/contracts/src/PFTLUniswapPrimaryMarketV2.sol  28/28/28; A9's Handoff controller 28/41/2
receipt verifier 0x01d3…985F  ops/b24-replacement/contracts/src/PFTLReceiptFinalityVerifierV2.sol      30/30/30; A9's crates copy 30/34/21
SP1 gateway      0x397a…da9b  not in this repo (Succinct): code keccak 0x11612dc6… and owner only
```

## Role-gated functions and holders
```
contract | functions | gate (file:line) | holder | kind | reads
vault | setPaused(bool), transferOwnership(address) | onlyOwner VaultL1:122, :116 | 0x1455…d8c0 | wallet | R4 R35
controller | setMintPaused(bool), setReturnPaused(bool) | governance MarketV2:213, :250 | 0xf77b…f7e1 | wallet | R22 R43
wB24 | setController(address), lockController(), transferOwnership(address) | onlyOwner Handoff:962, :973, :954 | 0xf77b…f7e1 | wallet | R16 R43
wB24 | mint(address,uint256), burnFromBridge(address,uint256) | onlyController Handoff:1000, :1012 | 0x2c7d…6056 | contract | R17 R37
```
Controller state: `mintPaused` 1 (R23), `returnPaused` 1 (R24). wB24 `controller_locked` is 1 (R18), and `setController` reverts while it is set (Handoff L962-L965). Neither verifier has a role-gated function. The repo labels `0xf77b…f7e1` "Operator wallet (Ethereum)" (handoff L77); `0x1455…d8c0` has none. The SP1 gateway's owner `0xcafe…6878` (R33) is a 171-byte contract (R42); its powers were not assessed.

## The raw read behind every holder, as a keyless replay
Each `#` line is the archived result of the call above it (`reads_custody.jsonl`, verbatim).
```
R() { curl -s -X POST https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$1\",\"params\":$2}"; echo; }
R eth_call '[{"to":"0xE7A432a28b20621A70E845C7F202004Cf98e7A2C","data":"0x8da5cb5b"},"0x196b4b5"]'
#  R4 USDC vault owner() -> 0x0000000000000000000000001455bd7fbfbf92a171ef36025e13959e3b0ad8c0
R eth_call '[{"to":"0x540FDa223a2198690d31920a921A0b9DfF335dbF","data":"0x8da5cb5b"},"0x196b4b5"]'
#  R16 wB24 token owner() -> 0x000000000000000000000000f77b1876803c01967c5a62ef28c5f6de4574f7e1
R eth_call '[{"to":"0x540FDa223a2198690d31920a921A0b9DfF335dbF","data":"0xf77c4791"},"0x196b4b5"]'
#  R17 wB24 token controller() -> 0x0000000000000000000000002c7db4c2ff8514334f62e6630226e95e72fa6056
R eth_call '[{"to":"0x2C7DB4C2fF8514334F62e6630226E95e72Fa6056","data":"0x5aa6e675"},"0x196b4b5"]'
#  R22 Handoff controller governance() -> 0x000000000000000000000000f77b1876803c01967c5a62ef28c5f6de4574f7e1
R eth_call '[{"to":"0x397a5f7f3dbd538f23de225b51f532c34448da9b","data":"0x8da5cb5b"},"0x196b4b5"]'
#  R33 SP1 gateway owner() -> 0x000000000000000000000000cafef00d348adbd57c37d1b77e0619c6244c6878
R eth_getCode '["0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0","0x196b4b5"]'
#  R35 -> 0x
R eth_getCode '["0xf77b1876803c01967c5a62ef28c5f6de4574f7e1","0x196b4b5"]'
#  R43 -> 0x
R eth_getCode '["0xcafef00d348adbd57c37d1b77e0619c6244c6878","0x196b4b5"]'
#  R42 -> 171 bytes, keccak 0xb89c1b3bdf2cf8827818646bce9a8f6e372885f8c55e5c07acbd307cb133b000; raw in reads_custody.jsonl
```

## Full source match and reads (from `run_output.txt`)
```
L28 USDC vault 0xE7A432a28b20621A70E845C7F202004Cf98e7A2C
L29   stated: docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md L71
L30   code (CODE-vault): 4718 bytes, keccak 0xc6dbb722c23bfc841624bb909fcb54d84a65a2ea6ece96e2a28bf61d5dea6d05; dispatcher 16 selectors
L31   DELEGATECALL 0, SELFDESTRUCT 0, CALLCODE 0 (metadata trailer excluded); eip1967.implementation 0 (R1), eip1967.admin 0 (R2), eip1967.beacon 0 (R3)
L32   MATCH   crates@main:crates/ethereum-contracts/src/ERC20BridgeVaultL1.sol ERC20BridgeVaultL1 (named by A3): deployed 16, source 16, both 16
L34 Vault finality verifier 0xc398a26bd997168c3c966763b0a97829d14db655
L35   stated: docs/status/bridge-audit-map.md L161
L36   code (CODE-vault_verifier): 11319 bytes, keccak 0xbe4f974fe001792e00ed6c5a95bb1433e7212fbaa239c970a440a7646f649ee4; dispatcher 24 selectors
L37   DELEGATECALL 0, SELFDESTRUCT 0, CALLCODE 0 (metadata trailer excluded); eip1967.implementation 0 (R8), eip1967.admin 0 (R9), eip1967.beacon 0 (R10)
L38   MATCH   crates@f4a5e31:crates/ethereum-contracts/src/PFTLFinalityVerifierV1.sol PFTLFinalityVerifierV1 (file at f4a5e31 (2026-07-17)): deployed 24, source 24, both 24
L39   differs crates@main:crates/ethereum-contracts/src/PFTLFinalityVerifierV1.sol PFTLFinalityVerifierV1 (file at main): deployed 24, source 26, both 24
L41 wB24 token 0x540FDa223a2198690d31920a921A0b9DfF335dbF
L42   stated: docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md L72
L43   code (CODE-wb24): 2817 bytes, keccak 0xcb3492cf5409851a665f629cb55cb8714a5d374dc268cc8d087c9461b1ffd47a; dispatcher 17 selectors
L44   DELEGATECALL 0, SELFDESTRUCT 0, CALLCODE 0 (metadata trailer excluded); eip1967.implementation 0 (R13), eip1967.admin 0 (R14), eip1967.beacon 0 (R15)
L45   MATCH   crates@main:crates/ethereum-contracts/src/PFTLUniswapHandoffController.sol WrappedVenueNAVCoin: deployed 17, source 17, both 17
L47 Handoff controller 0x2C7DB4C2fF8514334F62e6630226E95e72Fa6056
L48   stated: docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md L73
L49   code (CODE-controller): 8180 bytes, keccak 0xb3e5f757fcbbd5ab33a7bc3846225b7b632b63f00b890888ee3c00e8a85f11c5; dispatcher 28 selectors
L50   DELEGATECALL 0, SELFDESTRUCT 0, CALLCODE 0 (metadata trailer excluded); eip1967.implementation 0 (R19), eip1967.admin 0 (R20), eip1967.beacon 0 (R21)
L51   MATCH   b24-replacement@main:ops/b24-replacement/contracts/src/PFTLUniswapPrimaryMarketV2.sol PFTLUniswapPrimaryMarketV2: deployed 28, source 28, both 28
L52   differs crates@main:crates/ethereum-contracts/src/PFTLUniswapHandoffController.sol PFTLUniswapHandoffController (named by A9): deployed 28, source 41, both 2
L53   differs crates@main:crates/ethereum-contracts/src/PFTLUniswapPrimaryMarketV2.sol PFTLUniswapPrimaryMarketV2 (crates copy): deployed 28, source 25, both 25
L55 Handoff verifier 0x01d3A6032dF5f892dFa8a1Fc11F04f1c123C985F
L56   stated: docs/handoffs/2026-11-17___claude__navcoin_b24_live_and_solana_route_to_dravlic.md L74
L57   code (CODE-receipt_verifier): 8257 bytes, keccak 0x40073b7002c6b2de527f24f4022eae77d91487f22c27335d8db2810776b63295; dispatcher 30 selectors
L58   DELEGATECALL 0, SELFDESTRUCT 0, CALLCODE 0 (metadata trailer excluded); eip1967.implementation 0 (R27), eip1967.admin 0 (R28), eip1967.beacon 0 (R29)
L59   MATCH   b24-replacement@main:ops/b24-replacement/contracts/src/PFTLReceiptFinalityVerifierV2.sol PFTLReceiptFinalityVerifierV2: deployed 30, source 30, both 30
L60   differs crates@main:crates/ethereum-contracts/src/PFTLReceiptFinalityVerifierV2.sol PFTLReceiptFinalityVerifierV2 (named by A9): deployed 30, source 34, both 21
L62 SP1 gateway 0x397a5f7f3dbd538f23de225b51f532c34448da9b
L63   stated: docs/status/bridge-audit-map.md L162
L64   code (CODE-gateway): 1975 bytes, keccak 0x11612dc6695484a4dfcac5ae1a7bcb093f891eb93d8aa9ddeca7f24a1f3b7d57; dispatcher 7 selectors
L65   outside the dispatcher match by the card's limit: Succinct's code, not in this repo; code hash and owner only
L67 A match means the deployed dispatcher's selector set equals the source's set of external and public functions (state-variable getters included). Function bodies were not compiled or compared.
L69 == Vault source (crates/ethereum-contracts/src/ERC20BridgeVaultL1.sol at 42300fb): token-moving and low-level-call lines, and pause checks
L70   token call L154: if (!token.transferFrom(msg.sender, address(this), amount)) revert TokenTransferFromFailed();
L71   token call L216: if (!token.transfer(recipient, amount)) revert TokenTransferFailed();
L72   low-level calls: 0
L73   pause check L132: if (paused) revert VaultPaused();   (in: function depositV2(uint256 amount, string calldata pftlRecipient, bytes32 nonce, bytes32 routeBinding))
L74   pause check L196: if (paused) revert VaultPaused();   (in: function withdrawWithProof(bytes calldata publicValues, bytes calldata proofBytes))
```

## Reproduce
```
git clone https://github.com/kwandoletcher/crypto-rates-notes.git && cd crypto-rates-notes/2026-12-18-pfusdc-wb24-custody-roles
python3 custody_roles.py                    # offline: rebuilds every table from the archived reads; last line '0 checks failed'
python3 custody_roles.py --live 0x196b4b5   # re-reads every value at the pinned block from keyless nodes
```
`clean_rerun.txt` is both runs from a fresh clone, each diffed against the committed `run_output.txt`.
