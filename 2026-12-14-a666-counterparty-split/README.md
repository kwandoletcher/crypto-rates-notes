# A666 NAVCoin: counterparty-exposure split of the proven reserve, epochs 7 and 8

**Where this departs from the task card.** The card expected the Hyperliquid, Solana and Monero legs to be venue- or custodian-attested rather than publicly rechecked. On the card's split, epoch 8 is **33.32% publicly rechecked and 66.68% attested** (epoch 7: 33.20% and 66.80%). Two of the three attested legs still reproduce to the unit from public on-chain reader outputs:
- **Hyperliquid:** the reader contract's public HyperEVM log carries the full snapshot. Its values are venue-reported by the HyperCore precompiles.
- **Solana:** the reader program's on-chain return data is the sha256 of the snapshot published in the leg file.

The tables below keep the card's class beside a recheck tier:
- **A:** a direct state read at the checkpoint.
- **B:** an on-chain reader output, reproduced to the unit.
- **C:** partly rechecked.

Post Fiat's qualification README classes all six legs as cryptographic, with zero attested value. The tiers here measure something narrower: what an outsider can re-derive with keyless public calls.

**Who uses this:**
- an A666 holder deciding what to price as counterparty risk behind the reserve;
- Post Fiat reviewers deciding which legs an outsider can recheck without the SP1 host or the checkpoint committee.

## Per-leg reconciliation (USD e8 atoms; 1e8 = $1)

Every leg except Monero reproduces its published `gross_assets` and `total_liabilities` to the unit, and the six legs sum to the totals in `expected-results.json`. The run passes 96 checks with 0 failures, and all 16 reference checks pass.

**Epoch 7**

| Leg | Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490426576 | 56,313,960,116 | 56,313,960,116 | 0 | 20,094,872,960 / 20,094,872,960 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669282, Arbitrum 490426576 | 63,777,051,951 | 63,777,051,951 | 0 | 0 / 0 | 2.23% |
| hyperliquid | venue-attested | B | HyperEVM 42133747 | 1,796,814,744,249 | 1,796,814,744,249 | 0 | 0 / 0 | 62.92% |
| near-stake | publicly rechecked | A | NEAR 209646057 (head 209646388), Arbitrum 490426576 | 828,029,820,028 | 828,029,820,028 | 0 | 0 / 0 | 28.99% |
| solana-stake | custodian-attested | B | Solana slot 436824335, Ethereum 25669219 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.69% |
| xmr-reserve | custodian-attested | C | Monero 3731525, Optimism 155049943 | 5,603,945,591 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,855,886,091,629** | | | **20,094,872,960** | 100.00% |

| Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490426576 | 56,313,960,116 | 56,313,960,116 | 0 | 20,094,872,960 / 20,094,872,960 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669282, Arbitrum 490426576 | 63,777,051,951 | 63,777,051,951 | 0 | 0 / 0 | 2.23% |
| hyperliquid | venue-attested | B | HyperEVM 42133747 | 1,796,814,744,249 | 1,796,814,744,249 | 0 | 0 / 0 | 62.92% |
| near-stake | publicly rechecked | A | NEAR 209646057 (head 209646388), Arbitrum 490426576 | 828,029,820,028 | 828,029,820,028 | 0 | 0 / 0 | 28.99% |
| solana-stake | custodian-attested | B | Solana slot 436824335, Ethereum 25669219 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.69% |
| xmr-reserve | custodian-attested | C | Monero 3731525, Optimism 155049943 | 5,603,945,591 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,855,886,091,629** | | | **20,094,872,960** | 100.00% |

| Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490426576 | 56,313,960,116 | 56,313,960,116 | 0 | 20,094,872,960 / 20,094,872,960 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669282, Arbitrum 490426576 | 63,777,051,951 | 63,777,051,951 | 0 | 0 / 0 | 2.23% |
| hyperliquid | venue-attested | B | HyperEVM 42133747 | 1,796,814,744,249 | 1,796,814,744,249 | 0 | 0 / 0 | 62.92% |
| near-stake | publicly rechecked | A | NEAR 209646057 (head 209646388), Arbitrum 490426576 | 828,029,820,028 | 828,029,820,028 | 0 | 0 / 0 | 28.99% |
| solana-stake | custodian-attested | B | Solana slot 436824335, Ethereum 25669219 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.69% |
| xmr-reserve | custodian-attested | C | Monero 3731525, Optimism 155049943 | 5,603,945,591 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,855,886,091,629** | | | **20,094,872,960** | 100.00% |

**Epoch 8**

| Leg | Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490442989 | 56,466,228,620 | 56,466,228,620 | 0 | 20,094,965,843 / 20,094,965,843 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669625, Arbitrum 490442989 | 63,926,683,144 | 63,926,683,144 | 0 | 0 / 0 | 2.24% |
| hyperliquid | venue-attested | B | HyperEVM 42138107 | 1,795,897,293,006 | 1,795,897,293,006 | 0 | 0 / 0 | 62.80% |
| near-stake | publicly rechecked | A | NEAR 209654573 (head 209655010), Arbitrum 490442989 | 832,516,247,624 | 832,516,247,624 | 0 | 0 / 0 | 29.11% |
| solana-stake | custodian-attested | B | Solana slot 436837482, Ethereum 25669625 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.68% |
| xmr-reserve | custodian-attested | C | Monero 3731575, Optimism 155053487 | 5,636,232,873 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,859,789,254,961** | | | **20,094,965,843** | 100.00% |

| Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490442989 | 56,466,228,620 | 56,466,228,620 | 0 | 20,094,965,843 / 20,094,965,843 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669625, Arbitrum 490442989 | 63,926,683,144 | 63,926,683,144 | 0 | 0 / 0 | 2.24% |
| hyperliquid | venue-attested | B | HyperEVM 42138107 | 1,795,897,293,006 | 1,795,897,293,006 | 0 | 0 / 0 | 62.80% |
| near-stake | publicly rechecked | A | NEAR 209654573 (head 209655010), Arbitrum 490442989 | 832,516,247,624 | 832,516,247,624 | 0 | 0 / 0 | 29.11% |
| solana-stake | custodian-attested | B | Solana slot 436837482, Ethereum 25669625 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.68% |
| xmr-reserve | custodian-attested | C | Monero 3731575, Optimism 155053487 | 5,636,232,873 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,859,789,254,961** | | | **20,094,965,843** | 100.00% |

| Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490442989 | 56,466,228,620 | 56,466,228,620 | 0 | 20,094,965,843 / 20,094,965,843 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669625, Arbitrum 490442989 | 63,926,683,144 | 63,926,683,144 | 0 | 0 / 0 | 2.24% |
| hyperliquid | venue-attested | B | HyperEVM 42138107 | 1,795,897,293,006 | 1,795,897,293,006 | 0 | 0 / 0 | 62.80% |
| near-stake | publicly rechecked | A | NEAR 209654573 (head 209655010), Arbitrum 490442989 | 832,516,247,624 | 832,516,247,624 | 0 | 0 / 0 | 29.11% |
| solana-stake | custodian-attested | B | Solana slot 436837482, Ethereum 25669625 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.68% |
| xmr-reserve | custodian-attested | C | Monero 3731575, Optimism 155053487 | 5,636,232,873 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,859,789,254,961** | | | **20,094,965,843** | 100.00% |

## Where the epoch-8 assets sit

| Counterparty location | Gross | Share |
|---|---:|---:|
| Hyperliquid account: USDC margin equity (backs the short perps) | 930,362,030,100 | 32.53% |
| Hyperliquid account: spot XMR1 (XMR - Wagyu.xyz) | 865,535,262,906 | 30.27% |
| NEAR staking pool astro-stakers.poolv1.near | 832,516,247,624 | 29.11% |
| Solana stake accounts (3, deactivated at epoch 985: liquid SOL, no validator exposure) | 105,346,569,694 | 3.68% |
| self-custody wallet (Ethereum and Arbitrum) | 63,926,683,144 | 2.24% |
| Aave v3 pool on Arbitrum (collateral; the USDC debt is the only liability) | 56,466,228,620 | 1.97% |
| self-custody wallet (Monero) | 5,636,232,873 | 0.20% |

**One Hyperliquid account holds 62.80% of gross.** Its snapshot, decoded from the public log at HyperEVM block 42138107, shows:
- **Margin:** account value $9,303.62, margin used $3,013.57, withdrawable $6,208.49.
- **Spot:** 23.773347 of token XMR1 at $364.078. Hyperliquid's current spotMeta labels XMR1 "XMR - Wagyu.xyz". It is a non-canonical token, and this analysis does not verify its redemption path.
- **Shorts:** five perps totalling $22,296.06 notional. The total equals the account's own `ntl_pos` to the unit.

Set against the same assets held in the reserve:

| Asset | Held in the reserve | Short on Hyperliquid | Net units | Short notional |
|---|---|---:|---:|---:|
| ETH | 0.295339 in wallets; 0.300415 as Aave WETH collateral (collateral USD / ETH price) | 0.3000 | +0.2958 | $564.27 |
| SOL | 14.499 in deactivated stake accounts | 14.50 | −0.0010 | $1,066.82 |
| NEAR | 4,885.632639 staked | 4,852.5 | +33.1326 | $8,268.61 |
| XMR | 23.773347 XMR1 on Hyperliquid; about 0.154190 native (implied from the published gross) | 23.773 | +0.1545 | $8,655.23 |
| HYPE | none of the six legs | 71.28 | −71.28 | $3,741.13 |

What this means for a holder:
- **Hyperliquid exposure:** a Hyperliquid failure or freeze would expose the 62.80% held there. It would also leave the SOL, NEAR, ETH and XMR legs held elsewhere without their hedges.
- **XMR1:** the 30.27% in XMR1 adds exposure to whoever stands behind that token.
- **HYPE:** the short ($3,741.13, 13.08% of gross) is unhedged within the six legs. Any HYPE held outside the reserve would not show here.
- **Solana:** the three stake accounts were activated and deactivated at epoch 985, and the reader epoch is 1011. The kit's own rule counts them liquid, so the Solana leg carries no validator exposure and earns no staking rewards.

## Missing public historical read, per leg

| Leg | What an outsider cannot read at the checkpoint |
|---|---|
| Aave v3 Arbitrum | Nothing: archive state at the checkpoint block is served keyless. |
| EVM spot | Nothing: archive balances on Ethereum and Arbitrum, and the Chainlink answers, are served keyless. |
| NEAR stake | Nothing: archival RPC serves the pool's `get_account` at the snapshot block. |
| Hyperliquid | HyperCore account state at HyperEVM blocks 42133747 and 42138107. The info API (`clearinghouseState`, `spotClearinghouseState`) serves current state only. The recheck reproduces the reader contract's public log, whose values the HyperCore precompiles report (venue-reported). |
| Solana stake | Stake-account data at slots 436824335 and 436837482. `getAccountInfo` serves current state only. The lamports come from the payload in the leg file, which is bound by sha256 to the reader program's on-chain return data; the reader transaction loads all three stake accounts. |
| Monero | The output amount. Monero encrypts amounts on chain, and decoding needs the reserve proof's shared secret plus ed25519 point arithmetic (the RingCT amount and commitment check), which this standard-library script does not implement. Spent status is read as current status: unspent now means unspent at the head. |

## Method

For each epoch and leg, the script reads the leg file from postfiatl1v2 at commit db159c4 and recomputes `gross_assets` and `total_liabilities` from public reads at the leg's own checkpoint:

- **Aave:** `getUserAccountData(owner)` at the checkpoint block gives collateral (the gross) and debt (the liabilities), in base currency.
- **EVM spot:**
  - `eth_getBalance` and USDC `balanceOf` at each chain's checkpoint, which match the proof's balances;
  - Chainlink `latestRoundData` for ETH/USD and USDC/USD on Arbitrum;
  - value = floor(quantity × answer / 10^decimals), floored per position (summing first is one unit high in epoch 7).
- **NEAR:** the pool's `get_account(reader)` at the snapshot block, which matches the proof's Borsh event. Then the pool's code hash, the head block hash, and NEAR/USD on Arbitrum.
- **Hyperliquid:**
  - `eth_getBlockByNumber` (hash and time) and `eth_getBlockReceipts` on rpc.hyperliquid.xyz/evm;
  - the `HyperCoreSnapshot(bytes32,uint64,bytes)` log from reader 0xddb4…a2cb, with topic1 = keccak256(payload ‖ salt);
  - the payload decoded with the kit's `compute_values`: gross = spot (floored) + account value × 100.
  - Asset names come from Hyperliquid's `meta` and `spotMeta` as served at fetch time (`reads_hl_metadata.json`).
- **Solana:**
  - `getTransaction` for the reader transaction: its slot, no error, the program id, return data = sha256(payload), and the three stake accounts loaded;
  - the PFSNAP01 payload decoded to lamports and stake epochs;
  - SOL/USD on Ethereum, floored once on the aggregate.
- **Monero:**
  - a public daemon's `get_block_header_by_height` for the head and output blocks;
  - `get_transactions` for the reserve transaction;
  - `is_key_image_spent`;
  - XMR/USD on Optimism.

Every price read also matches the Chainlink transmission archived in the leg file.

## Reproduce

```
python a666_exposure_split.py                       # replay: archived reads + committed leg files, no network
python -m unittest test_a666_exposure_split -v      # 16 reference checks, including a full replay
python a666_exposure_split.py --fetch               # re-read every public source and rewrite the archives
python a666_exposure_split.py --download-legs       # re-download the 12 leg files and expected-results.json
```

Python 3.9+, standard library only, no API keys. The exit code is 1 if any check fails.

The `--fetch` nodes, all keyless:

| Chain or source | Nodes |
|---|---|
| Ethereum | gateway.tenderly.co/public/mainnet |
| Arbitrum | arbitrum-one.public.blastapi.io |
| Optimism | mainnet.optimism.io |
| HyperEVM | rpc.hyperliquid.xyz/evm |
| Solana | api.mainnet-beta.solana.com |
| NEAR | archival-rpc.mainnet.near.org, with archival-rpc.mainnet.fastnear.com as fallback |
| Monero | xmr-node.cakewallet.com:18081 |
| Hyperliquid metadata | api.hyperliquid.xyz/info |

## Reference checks (`test_output.txt`: 16 tests, OK)

- **Codecs:** keccak-256 vectors and the HyperCoreSnapshot topic; base58 against the Stake program id; Chainlink answer decoding.
- **Hyperliquid:**
  - a hand-built payload checks the decode and the kit's value rules;
  - withdrawable above account value is rejected;
  - both epochs' public logs reproduce the published gross.
- **Floor rules:**
  - EVM spot floors per position: epoch 7 sums to 63,777,051,951, and summing first gives one unit more;
  - Solana floors once on the aggregate: 105,346,569,694, and per position gives one unit less;
  - the NEAR value.
- **Solana payload:** the layout (60 + 3 × 224 bytes), deactivation at epoch 985 below reader epoch 1011, and a bad magic is rejected.
- **Full replay:**
  - every check passes;
  - the epoch-8 tier and card shares;
  - the Hyperliquid split and all five perps short, with notionals summing to `ntl_pos`.

## Files

- `a666_exposure_split.py`, `test_a666_exposure_split.py`, `test_output.txt`.
- `report_a666_exposure_split.md` and `run_output.txt`: both epochs' tables, the hedge map, the missing reads, and 96 checks.
- `reads_a666.json`: every chain read, one per line, raw responses with node and pull time.
- `reads_hl_metadata.json`: Hyperliquid `meta` and `spotMeta`.
- `inputs/`: Post Fiat's twelve leg files and `expected-results.json`, byte for byte from postfiatl1v2 at db159c4. The sha256 of each is in the report.
- `RAW_PROOF.md`: the raw reads behind the headline figures, with keyless replays.
- `clean_clone_rerun.txt`: a fresh clone running the tests and the replay.

## Limits

- XMR1's backing is not checked.
- The Monero amount is not decoded (0.20% of gross).
- The hedge map reads XMR1 as XMR.
- Aave WETH units are collateral USD divided by the Chainlink ETH/USD answer at the same block.
- Positions outside the six legs are not visible.

This analysis was built with AI assistance (Claude) and checked by hand. Not investment advice.
