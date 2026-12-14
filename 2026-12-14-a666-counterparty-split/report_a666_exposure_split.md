# A666 NAVCoin counterparty-exposure split, epochs 7 and 8

Qualification `a666-public-successor-20260802`, postfiatl1v2 commit `db159c4`. Amounts are USD e8 atoms (1e8 = $1). Shares are of gross assets.

## Epoch 7: per-leg reconciliation

| Leg | Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490426576 | 56,313,960,116 | 56,313,960,116 | 0 | 20,094,872,960 / 20,094,872,960 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669282, Arbitrum 490426576 | 63,777,051,951 | 63,777,051,951 | 0 | 0 / 0 | 2.23% |
| hyperliquid | venue-attested | B | HyperEVM 42133747 | 1,796,814,744,249 | 1,796,814,744,249 | 0 | 0 / 0 | 62.92% |
| near-stake | publicly rechecked | A | NEAR 209646057 (head 209646388), Arbitrum 490426576 | 828,029,820,028 | 828,029,820,028 | 0 | 0 / 0 | 28.99% |
| solana-stake | custodian-attested | B | Solana slot 436824335, Ethereum 25669219 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.69% |
| xmr-reserve | custodian-attested | C | Monero 3731525, Optimism 155049943 | 5,603,945,591 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,855,886,091,629** | | | **20,094,872,960** | 100.00% |

| Card class (the task card's split) | Gross | Share |
|---|---:|---:|
| venue- or custodian-attested | 1,907,765,259,534 | 66.80% |
| publicly rechecked | 948,120,832,095 | 33.20% |

| Recheck tier | Gross | Share |
|---|---:|---:|
| A. direct state read at the checkpoint | 948,120,832,095 | 33.20% |
| B. on-chain reader output, reproduced to the unit | 1,902,161,313,943 | 66.60% |
| C. partly rechecked (amount not decoded) | 5,603,945,591 | 0.20% |

| Counterparty location | Gross | Share |
|---|---:|---:|
| Hyperliquid account: USDC margin equity (backs the short perps) | 929,872,099,200 | 32.56% |
| Hyperliquid account: spot XMR1 (XMR - Wagyu.xyz) | 866,942,645,049 | 30.36% |
| NEAR staking pool astro-stakers.poolv1.near | 828,029,820,028 | 28.99% |
| Solana stake accounts (3, deactivated at epoch 985: liquid SOL, no validator exposure) | 105,346,569,694 | 3.69% |
| self-custody wallet (Ethereum and Arbitrum) | 63,777,051,951 | 2.23% |
| Aave v3 pool on Arbitrum (collateral; the USDC debt is the only liability) | 56,313,960,116 | 1.97% |
| self-custody wallet (Monero) | 5,603,945,591 | 0.20% |

Hedge map: the Hyperliquid short perps against the same asset held in the reserve (units).

| Asset | Held in the reserve (where) | Short on Hyperliquid | Mark | Short notional | Net units |
|---|---|---:|---:|---:|---:|
| ETH | 0.295339 (ethereum-spot); 0.300415 (aave-arbitrum WETH collateral, USD / ETH price) | -0.3000 | $1,875.5400 | $562.66 | 0.2958 |
| SOL | 14.499000 (solana-stake) | -14.5000 | $73.5760 | $1,066.85 | -0.0010 |
| NEAR | 4,885.632639 (near-stake) | -4,852.5000 | $1.7018 | $8,257.98 | 33.1326 |
| HYPE | none of the six legs | -71.2800 | $52.5240 | $3,743.91 | -71.2800 |
| XMR | 0.154190 (xmr-reserve); 23.773347 (hyperliquid spot XMR1) (native XMR implied from the published gross) | -23.7730 | $364.6700 | $8,669.30 | 0.1545 |

Hyperliquid snapshot (decoded from the public log): account value 9,298,720,992 e6, withdrawable 6,201,720,088 e6, margin used 3,015,525,204 e6, perp notional 22,300,709,130 e6; perps (asset id, szi, mark_px): (1, -3000, 187554), (5, -1450, 735760), (74, -48525, 170180), (159, -7128, 525240), (224, -23773, 364670); spots (token, total, hold, decimals, price e8): (150, 0, 0, 8, 5252400000), (404, 2377334700, 0, 8, 36467000000).

Leg details:

- aave-arbitrum: collateral 56313960116 and debt 20094872960 (base currency, USD e8) at Arbitrum block 490426576
- ethereum-spot: per-position floor of quantity x Chainlink answer on Arbitrum: arbitrum-native-eth 5556809103608000, arbitrum-usdc 0, ethereum-native-eth 289781906358769172, ethereum-usdc 84161443
- hyperliquid: account value $9,298.72 (withdrawable $6,201.72) + spot $8,669.43; 5 short perps, notional $22,300.71
- near-stake: staked 4885632639079020712717133038 yocto x NEAR/USD 169482620 / 1e24; pool unstaked 4
- solana-stake: 3 stake accounts, 14499000000 lamports (aggregate floor) x SOL/USD 7265781757; activation and deactivation epoch 985/985, reader epoch 1011
- xmr-reserve: price XMR/USD 36344360000 rechecked; amount not decoded (published gross implies about 0.154190 XMR)

## Epoch 8: per-leg reconciliation

| Leg | Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |
|---|---|---|---|---:|---:|---:|---|---:|
| aave-arbitrum | publicly rechecked | A | Arbitrum 490442989 | 56,466,228,620 | 56,466,228,620 | 0 | 20,094,965,843 / 20,094,965,843 | 1.97% |
| ethereum-spot | publicly rechecked | A | Ethereum 25669625, Arbitrum 490442989 | 63,926,683,144 | 63,926,683,144 | 0 | 0 / 0 | 2.24% |
| hyperliquid | venue-attested | B | HyperEVM 42138107 | 1,795,897,293,006 | 1,795,897,293,006 | 0 | 0 / 0 | 62.80% |
| near-stake | publicly rechecked | A | NEAR 209654573 (head 209655010), Arbitrum 490442989 | 832,516,247,624 | 832,516,247,624 | 0 | 0 / 0 | 29.11% |
| solana-stake | custodian-attested | B | Solana slot 436837482, Ethereum 25669625 | 105,346,569,694 | 105,346,569,694 | 0 | 0 / 0 | 3.68% |
| xmr-reserve | custodian-attested | C | Monero 3731575, Optimism 155053487 | 5,636,232,873 | not decoded | n/a | 0 / 0 | 0.20% |
| **Total** | | | | **2,859,789,254,961** | | | **20,094,965,843** | 100.00% |

| Card class (the task card's split) | Gross | Share |
|---|---:|---:|
| venue- or custodian-attested | 1,906,880,095,573 | 66.68% |
| publicly rechecked | 952,909,159,388 | 33.32% |

| Recheck tier | Gross | Share |
|---|---:|---:|
| A. direct state read at the checkpoint | 952,909,159,388 | 33.32% |
| B. on-chain reader output, reproduced to the unit | 1,901,243,862,700 | 66.48% |
| C. partly rechecked (amount not decoded) | 5,636,232,873 | 0.20% |

| Counterparty location | Gross | Share |
|---|---:|---:|
| Hyperliquid account: USDC margin equity (backs the short perps) | 930,362,030,100 | 32.53% |
| Hyperliquid account: spot XMR1 (XMR - Wagyu.xyz) | 865,535,262,906 | 30.27% |
| NEAR staking pool astro-stakers.poolv1.near | 832,516,247,624 | 29.11% |
| Solana stake accounts (3, deactivated at epoch 985: liquid SOL, no validator exposure) | 105,346,569,694 | 3.68% |
| self-custody wallet (Ethereum and Arbitrum) | 63,926,683,144 | 2.24% |
| Aave v3 pool on Arbitrum (collateral; the USDC debt is the only liability) | 56,466,228,620 | 1.97% |
| self-custody wallet (Monero) | 5,636,232,873 | 0.20% |

Hedge map: the Hyperliquid short perps against the same asset held in the reserve (units).

| Asset | Held in the reserve (where) | Short on Hyperliquid | Mark | Short notional | Net units |
|---|---|---:|---:|---:|---:|
| ETH | 0.295339 (ethereum-spot); 0.300415 (aave-arbitrum WETH collateral, USD / ETH price) | -0.3000 | $1,880.9000 | $564.27 | 0.2958 |
| SOL | 14.499000 (solana-stake) | -14.5000 | $73.5740 | $1,066.82 | -0.0010 |
| NEAR | 4,885.632639 (near-stake) | -4,852.5000 | $1.7040 | $8,268.61 | 33.1326 |
| HYPE | none of the six legs | -71.2800 | $52.4850 | $3,741.13 | -71.2800 |
| XMR | 0.154190 (xmr-reserve); 23.773347 (hyperliquid spot XMR1) (native XMR implied from the published gross) | -23.7730 | $364.0780 | $8,655.23 | 0.1545 |

Hyperliquid snapshot (decoded from the public log): account value 9,303,620,301 e6, withdrawable 6,208,491,516 e6, margin used 3,013,574,135 e6, perp notional 22,296,061,569 e6; perps (asset id, szi, mark_px): (1, -3000, 188090), (5, -1450, 735740), (74, -48525, 170399), (159, -7128, 524850), (224, -23773, 364078); spots (token, total, hold, decimals, price e8): (150, 0, 0, 8, 5248500000), (404, 2377334700, 0, 8, 36407800000).

Leg details:

- aave-arbitrum: collateral 56466228620 and debt 20094965843 (base currency, USD e8) at Arbitrum block 490442989
- ethereum-spot: per-position floor of quantity x Chainlink answer on Arbitrum: arbitrum-native-eth 5556809103608000, arbitrum-usdc 0, ethereum-native-eth 289781906358769172, ethereum-usdc 84161443
- hyperliquid: account value $9,303.62 (withdrawable $6,208.49) + spot $8,655.35; 5 short perps, notional $22,296.06
- near-stake: staked 4885632639079020712717133038 yocto x NEAR/USD 170400910 / 1e24; pool unstaked 4
- solana-stake: 3 stake accounts, 14499000000 lamports (aggregate floor) x SOL/USD 7265781757; activation and deactivation epoch 985/985, reader epoch 1011
- xmr-reserve: price XMR/USD 36553759000 rechecked; amount not decoded (published gross implies about 0.154190 XMR)

## Missing public historical read, per leg

| Leg | Missing read |
|---|---|
| aave-arbitrum | none: archive state at the checkpoint block is served keyless |
| ethereum-spot | none: archive balances on both chains and the price at the checkpoint are served keyless |
| near-stake | none: archival RPC serves the pool's get_account at the snapshot block |
| hyperliquid | HyperCore account state at block 42138107 / 42133747: the info API (clearinghouseState, spotClearinghouseState) serves current state only. The recheck reproduces the reader contract's public log, whose values the HyperCore precompiles report (venue-reported). |
| solana-stake | stake-account data at the reader slot: getAccountInfo serves current state only. The published payload is bound by sha256 to the reader program's on-chain return data. |
| xmr-reserve | the output amount: Monero encrypts amounts on chain. Decoding it needs the reserve proof's shared secret and ed25519 point arithmetic (RingCT amount and commitment check), which this stdlib script does not implement. Spent status at the head is read as current status (unspent now, so unspent then). |

## Checks

- PASS epoch 7 Aave: eip155:42161 block 490426576 hash = checkpoint hash
- PASS epoch 7 Aave: block time = checkpoint time (1785698774 s)
- PASS epoch 7 aave-arbitrum: recomputed gross 56313960116 = published 56313960116
- PASS epoch 7 aave-arbitrum: recomputed liabilities 20094872960 = published 20094872960
- PASS epoch 7 EVM spot ethereum: eip155:1 block 25669282 hash = checkpoint hash
- PASS epoch 7 EVM spot ethereum: block time = checkpoint time (1785698771 s)
- PASS epoch 7 EVM spot ethereum: native balance 289781906358769172 wei = proof balance
- PASS epoch 7 EVM spot ethereum-usdc: balance 84161443 = proof balance
- PASS epoch 7 EVM spot arbitrum: eip155:42161 block 490426576 hash = checkpoint hash
- PASS epoch 7 EVM spot arbitrum: block time = checkpoint time (1785698774 s)
- PASS epoch 7 EVM spot arbitrum: native balance 5556809103608000 wei = proof balance
- PASS epoch 7 EVM spot arbitrum-usdc: balance 0 = proof balance
- PASS epoch 7 EVM spot price 0xbd41b154 latestRoundData: answer 187454000000 = the leg's archived transmission answer
- PASS epoch 7 EVM spot price 0xdbff913e latestRoundData: answer 99981988 = the leg's archived transmission answer
- PASS epoch 7 ethereum-spot: recomputed gross 63777051951 = published 63777051951
- PASS epoch 7 ethereum-spot: recomputed liabilities 0 = published 0
- PASS epoch 7 Hyperliquid: eip155:999 block 42133747 hash = checkpoint hash
- PASS epoch 7 Hyperliquid: block time = checkpoint time (1785699007 s)
- PASS epoch 7 Hyperliquid: exactly one HyperCoreSnapshot log from reader 0xddb4ed1e in receipt 0
- PASS epoch 7 Hyperliquid: event block_time_ms 1785699007000 = checkpoint time
- PASS epoch 7 Hyperliquid: topic1 = keccak256(payload || proof salt)
- PASS epoch 7 Hyperliquid: payload account = reserve owner 0x1455bd7f
- PASS epoch 7 Hyperliquid: sum |szi| x mark_px = the account's ntl_pos
- PASS epoch 7 Hyperliquid: perp notionals by name sum to the account's ntl_pos
- PASS epoch 7 hyperliquid: recomputed gross 1796814744249 = published 1796814744249
- PASS epoch 7 hyperliquid: recomputed liabilities 0 = published 0
- PASS epoch 7 NEAR: head block 209646388 hash = checkpoint hash
- PASS epoch 7 NEAR: pool code hash J1arLz48fgXcGyCPVckFwLnewNH6j1uw79thsvwqGYTY = policy pool_code_hash
- PASS epoch 7 NEAR: pool staked_balance 4885632639079020712717133038 at block 209646057 = the proof's snapshot event
- PASS epoch 7 NEAR/USD latestRoundData: answer 169482620 = the leg's archived transmission answer
- PASS epoch 7 near-stake: recomputed gross 828029820028 = published 828029820028
- PASS epoch 7 near-stake: recomputed liabilities 0 = published 0
- PASS epoch 7 Solana: reader tx in slot 436824335 = checkpoint slot, no error
- PASS epoch 7 Solana: return data program = reader program Gp2oTn6V
- PASS epoch 7 Solana: on-chain return data = sha256(published reader payload)
- PASS epoch 7 Solana: payload slot, epoch and stake accounts = policy
- PASS epoch 7 Solana: the reader tx loads all three stake accounts
- PASS epoch 7 Solana: all three accounts deactivated at epoch 985 < reader epoch 1011, so liquid (no active stake)
- PASS epoch 7 SOL/USD latestRoundData: answer 7265781757 = the leg's archived transmission answer
- PASS epoch 7 solana-stake: recomputed gross 105346569694 = published 105346569694
- PASS epoch 7 solana-stake: recomputed liabilities 0 = published 0
- PASS epoch 7 Monero: head block 3731525 hash = checkpoint hash
- PASS epoch 7 Monero: reserve tx mined at height 3694232, block hash = pinned output block
- PASS epoch 7 Monero: key image unspent today, so unspent at the checkpoint head
- PASS epoch 7 XMR/USD latestRoundData: answer 36344360000 = the leg's archived transmission answer
- PASS epoch 7: six legs sum to the qualification's gross_assets 2855886091629
- PASS epoch 7: liabilities sum to the qualification's total_liabilities 20094872960
- PASS epoch 7: tier totals and location totals each sum to gross to the unit
- PASS epoch 8 Aave: eip155:42161 block 490442989 hash = checkpoint hash
- PASS epoch 8 Aave: block time = checkpoint time (1785702900 s)
- PASS epoch 8 aave-arbitrum: recomputed gross 56466228620 = published 56466228620
- PASS epoch 8 aave-arbitrum: recomputed liabilities 20094965843 = published 20094965843
- PASS epoch 8 EVM spot ethereum: eip155:1 block 25669625 hash = checkpoint hash
- PASS epoch 8 EVM spot ethereum: block time = checkpoint time (1785702911 s)
- PASS epoch 8 EVM spot ethereum: native balance 289781906358769172 wei = proof balance
- PASS epoch 8 EVM spot ethereum-usdc: balance 84161443 = proof balance
- PASS epoch 8 EVM spot arbitrum: eip155:42161 block 490442989 hash = checkpoint hash
- PASS epoch 8 EVM spot arbitrum: block time = checkpoint time (1785702900 s)
- PASS epoch 8 EVM spot arbitrum: native balance 5556809103608000 wei = proof balance
- PASS epoch 8 EVM spot arbitrum-usdc: balance 0 = proof balance
- PASS epoch 8 EVM spot price 0xbd41b154 latestRoundData: answer 187960642660 = the leg's archived transmission answer
- PASS epoch 8 EVM spot price 0xdbff913e latestRoundData: answer 99981988 = the leg's archived transmission answer
- PASS epoch 8 ethereum-spot: recomputed gross 63926683144 = published 63926683144
- PASS epoch 8 ethereum-spot: recomputed liabilities 0 = published 0
- PASS epoch 8 Hyperliquid: eip155:999 block 42138107 hash = checkpoint hash
- PASS epoch 8 Hyperliquid: block time = checkpoint time (1785703296 s)
- PASS epoch 8 Hyperliquid: exactly one HyperCoreSnapshot log from reader 0xddb4ed1e in receipt 2
- PASS epoch 8 Hyperliquid: event block_time_ms 1785703296000 = checkpoint time
- PASS epoch 8 Hyperliquid: topic1 = keccak256(payload || proof salt)
- PASS epoch 8 Hyperliquid: payload account = reserve owner 0x1455bd7f
- PASS epoch 8 Hyperliquid: sum |szi| x mark_px = the account's ntl_pos
- PASS epoch 8 Hyperliquid: perp notionals by name sum to the account's ntl_pos
- PASS epoch 8 hyperliquid: recomputed gross 1795897293006 = published 1795897293006
- PASS epoch 8 hyperliquid: recomputed liabilities 0 = published 0
- PASS epoch 8 NEAR: head block 209655010 hash = checkpoint hash
- PASS epoch 8 NEAR: pool code hash J1arLz48fgXcGyCPVckFwLnewNH6j1uw79thsvwqGYTY = policy pool_code_hash
- PASS epoch 8 NEAR: pool staked_balance 4885632639079020712717133038 at block 209654573 = the proof's snapshot event
- PASS epoch 8 NEAR/USD latestRoundData: answer 170400910 = the leg's archived transmission answer
- PASS epoch 8 near-stake: recomputed gross 832516247624 = published 832516247624
- PASS epoch 8 near-stake: recomputed liabilities 0 = published 0
- PASS epoch 8 Solana: reader tx in slot 436837482 = checkpoint slot, no error
- PASS epoch 8 Solana: return data program = reader program Gp2oTn6V
- PASS epoch 8 Solana: on-chain return data = sha256(published reader payload)
- PASS epoch 8 Solana: payload slot, epoch and stake accounts = policy
- PASS epoch 8 Solana: the reader tx loads all three stake accounts
- PASS epoch 8 Solana: all three accounts deactivated at epoch 985 < reader epoch 1011, so liquid (no active stake)
- PASS epoch 8 SOL/USD latestRoundData: answer 7265781757 = the leg's archived transmission answer
- PASS epoch 8 solana-stake: recomputed gross 105346569694 = published 105346569694
- PASS epoch 8 solana-stake: recomputed liabilities 0 = published 0
- PASS epoch 8 Monero: head block 3731575 hash = checkpoint hash
- PASS epoch 8 Monero: reserve tx mined at height 3694232, block hash = pinned output block
- PASS epoch 8 Monero: key image unspent today, so unspent at the checkpoint head
- PASS epoch 8 XMR/USD latestRoundData: answer 36553759000 = the leg's archived transmission answer
- PASS epoch 8: six legs sum to the qualification's gross_assets 2859789254961
- PASS epoch 8: liabilities sum to the qualification's total_liabilities 20094965843
- PASS epoch 8: tier totals and location totals each sum to gross to the unit

## Inputs (sha256)

- `inputs/epoch-7/aave-arbitrum.json` 0c3af45c15c6b54639883ba0419c461c3d3fc5aabfcb5f1ec48e1f1dd219c27a
- `inputs/epoch-7/ethereum-spot.json` d258474900cefb8203756f213af8c59a368746f4edfac2899c5eee1cf9c4c422
- `inputs/epoch-7/hyperliquid.json` bed99bd5673469b746c42472e8fd083e3bc94c6a338a70da0e676cb296d1b92d
- `inputs/epoch-7/near-stake.json` b408c4bc90a3f07bc6ed47904308fb5e753f3e49ba1c192a84eb039b4be9cfa6
- `inputs/epoch-7/solana-stake.json` 27d063606a753833f4c078d8c580ae39dfa84cdfe8b580399868fac9429c39d8
- `inputs/epoch-7/xmr-reserve.json` d31f7f651a4cb7dc8a7912b3565f6e90a7b2db8e691a5180ec95cc4d8863f802
- `inputs/epoch-8/aave-arbitrum.json` 943af79761b91fd03479795acabd6898dc6a2e2d2837370957add90b25bb53e1
- `inputs/epoch-8/ethereum-spot.json` 7a142c923a345b3c223296b2a47258ef7e3121b8f8f4235599f4481f04e7475c
- `inputs/epoch-8/hyperliquid.json` 59fb601c80917c5b29db6856f77ae8f0aa662864b27bee97dcad26b96a3f83d6
- `inputs/epoch-8/near-stake.json` 6e4d776cf52c8e9ffcc8ff7429fc1a341242ac4e0555dfc73fea70dfc9de062d
- `inputs/epoch-8/solana-stake.json` 078fb3dd57875cbd3d5155615132ddc0fb867675d4da5644da2fe93348b799ab
- `inputs/epoch-8/xmr-reserve.json` c467ebb78cb1a2bc308a45621c1b4d8ae422d87de09278331fc4280b56307600
- `inputs/expected-results.json` 2ffc795a86c922db05882a12901befe66891e37a776beaa7f99f1705f507f5ab
