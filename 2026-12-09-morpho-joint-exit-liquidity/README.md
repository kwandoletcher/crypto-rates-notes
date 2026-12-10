# Joint USDC exit from Morpho's two largest listed USDC vaults, Steakhouse Prime USDC and Gauntlet USDC Prime (Dec 9, 2026 close)

**Cap a same-day exit at the joint figure.** At the 4:00 PM ET close on December 9, 2026 (Ethereum block 26595172), a plain withdraw could pay out $21.60M from each vault. Both vaults route withdrawals to the same cbBTC market, so both figures are the same $21.60M. The two vaults hold $172.86M between them. Counting each shared market once:

- A plain withdraw from both vaults together reaches **$21.60M (12.5%)**.
- Adding the permissionless `forceDeallocate` reaches **$36.40M (21.1%)**.
- Adding the per-vault figures gives $72.32M, which double-counts $35.92M.

If other lenders in the same markets withdraw first, both vaults together get **$0 by plain withdraw and $0.32M forced**.

**Who uses this:** anyone holding shares in either vault. They cap a same-day exit at the joint figure, not at either vault's own liquidity.

**Scope:** one block, Ethereum, USDC. It covers the exits a depositor can make through the vault: `withdraw`/`redeem`, and `forceDeallocate` followed by a withdraw. It leaves out flash loans, repaying borrowers' debt to free cash, and any later block.

## Snapshot at block 26595172 (mined 20:59:59 UTC; next block 21:00:11)

| Vault | Total assets | Idle USDC | Plain withdraw reaches | Forced exit (gross) | forceDeallocate penalty | Penalty in $ | Forced exit (net) |
|---|---|---|---|---|---|---|---|
| Steakhouse Prime USDC | $100.10M | $0.00M | $21.60M | $36.38M | 0.001% | $148 | $36.38M |
| Gauntlet USDC Prime | $72.76M | $0.00M | $21.60M | $35.95M | 0.010% | $1,434 | $35.94M |

The penalty applies only to the forced amount outside the withdraw market; a plain withdraw reaches that market with no penalty. The penalty doesn't reduce the cash that leaves. It burns the depositor's shares, so the net column is the value the depositor keeps.

| Joint, both vaults | Ceiling (vaults exit first) | Floor (other suppliers exit first) | Sum of standalone figures | Combined assets |
|---|---|---|---|---|
| Plain withdraw | $21.60M | $0.00M | $43.21M | $172.86M |
| With forceDeallocate | $36.40M | $0.32M | $72.32M | $172.86M |

Each per-vault leg was simulated at the block. A `forceDeallocate` `eth_call` from a real share holder succeeds at each market's exit amount and reverts one unit above it, in all 16 vault-market pairs. In the shared cbBTC market, both vaults pull exactly 21,603,591.192007 USDC, and 21,603,591.192008 reverts with `insufficient liquidity`. The raw reads are in [RAW_PROOF.md](RAW_PROOF.md).

## What the reads at the close can't show

- **Vault choice and simulation holders:**
  - These came from Morpho's public API, which serves live state only (pulled 2026-12-10 02:10 UTC).
  - [morpho_api_selection_2026-12-10.json](morpho_api_selection_2026-12-10.json) archives the raw API answers with each query and pull time.
  - The script rechecks the choice at the block. Both vaults hold more than the 17 other listed Ethereum USDC vaults the API showed above $10M; the next largest is Steakhouse USDC (V1) at $52.61M.
  - The rule is "the largest listed USDC vaults on Ethereum." The API also shows unlisted vaults with larger balances, which Morpho's app doesn't list.
- **Collateral per market:** Morpho stores collateral per borrower position, not as a market total, so this note gives no loan-to-value or distance-to-liquidation figures.
- **The joint exit:** one `eth_call` can't run two vaults' exits in sequence. The joint figures are arithmetic on per-market reads; each vault's own legs are simulated.
- **Two accounting bases:**
  - Market totals are as of each market's last update. Vault supply is `expectedSupplyAssets`, which accrues interest to the block. The two differ by at most 1.67 ppm.
  - Free cash (supply minus borrow) is the same on both bases, because accrual adds the same interest to supply and to borrow.

## Inputs

| Input | Value at the block | Source |
|---|---|---|
| Close | 2026-12-09 21:00:00 UTC (4:00 PM ET). This was the latest completed close when the task was requested. | |
| Block | 26595172, the last at or before the close | [gateway.tenderly.co](https://gateway.tenderly.co/public/mainnet) archive node, `eth_getBlockByNumber` |
| Steakhouse Prime USDC (Vault V2) | `totalAssets` $100.10M, 9 markets, adapter `0x2b9681015a1fa2225d1fc8ae40538d3d64c58290` | [0xbeef0880...](https://etherscan.io/address/0xbeef088055857739c12cd3765f20b7679def0f51) |
| Gauntlet USDC Prime (Vault V2) | `totalAssets` $72.76M, 7 markets, adapter `0xdf62f57ea333a842db200d4892c90f98204fa22f` | [0x8c106eed...](https://etherscan.io/address/0x8c106eedad96553e64287a5a6839c3cc78afa3d0) |
| Morpho Market V1 | `market(id)`, `idToMarketParams(id)`, `position(id, adapter)` for the 9 markets | [0xbbbbbbbb...](https://etherscan.io/address/0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb) |
| USDC | `balanceOf(vault)` = 0 for both vaults | [0xa0b86991...](https://etherscan.io/address/0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48) |
| Fees | `performanceFee` and `managementFee` read 0 for both vaults | vault reads |
| Gates | All four gates read `address(0)` for both vaults | vault reads |
| Deployed source | Sourcify "match" for both vaults and both adapters | [Sourcify v2 API](https://sourcify.dev/server/v2/contract/1/0xbeef088055857739c12cd3765f20b7679def0f51?fields=sources,compilation), one URL per contract in `morpho_inputs_2026-12-09.json` |

[morpho_close_reads_2026-12-09.jsonl](morpho_close_reads_2026-12-09.jsonl) holds all 148 reads at the block, one per line: label, contract, calldata, raw return. [morpho_simulations_2026-12-09.jsonl](morpho_simulations_2026-12-09.jsonl) holds the 32 simulations.

## The exit rules, quoted from the deployed code

Quoted from the Sourcify-verified `VaultV2.sol` and `MorphoMarketV1AdapterV2.sol` the vaults were compiled from (retrieved 2026-12-10). The two vaults use different copies of `VaultV2.sol`, but their `exit`, `withdraw`, `deallocateInternal` and `forceDeallocate` match once comments and whitespace are stripped. The script checks this.

- **Plain withdraw.** `exit()` takes idle USDC first, then pulls the shortfall from one market only:
  `if (assets > idleAssets && liquidityAdapter != address(0)) { deallocateInternal(liquidityAdapter, liquidityData, assets - idleAssets); }`
- **Forced exit.** `forceDeallocate(adapter, data, assets, onBehalf)` has no role check. Anyone can move a vault's supply out of any of its markets into idle cash, then withdraw it. It charges `uint256 penaltyAssets = assets.mulDivUp(forceDeallocatePenalty[adapter], WAD);`. The vault takes that penalty as a withdrawal of `onBehalf`'s shares and keeps the assets, so the penalty costs the depositor part of their claim without cutting the cash that leaves.
- **The standard ERC-4626 max functions report zero.** `maxWithdraw` returns 0, with the comment "Gross underestimation because being revert-free cannot be guaranteed when calling the gate." An integrator can't read exit cash from them.
- **The market sets the limit.** The adapter's `deallocate` calls `IMorpho(morpho).withdraw(marketParams, assets, 0, address(this), address(this))`. The simulations show it reverting with `insufficient liquidity` one unit past the free cash.
- **Who can change what:**
  - An allocator can repoint `liquidityAdapter`/`liquidityData` at once (`setLiquidityAdapterAndData` has no timelock).
  - `setForceDeallocatePenalty` and the gate setters call `timelocked()`, and the penalty is capped at `MAX_FORCE_DEALLOCATE_PENALTY = 0.02e18` (2%).

## Method

1. Find the last block at or before 21:00 UTC and check it against the next block.
2. For each vault, read:
   - `asset`, `totalAssets`, `totalSupply`, the adapters, `liquidityAdapter`, `liquidityData`, `forceDeallocatePenalty`, the four gates, the two fees, and idle USDC;
   - from each adapter, its market ids, `supplyShares`, `expectedSupplyAssets` and `realAssets`;
   - from Morpho, `market`, `idToMarketParams`, and both adapters' `position` in every market either vault supplies.
3. Match `liquidityData` word for word to `idToMarketParams` to find each vault's withdraw market. Both match `0x64d65c9a...`, the cbBTC/USDC 86% LLTV market.
4. Per vault:
   - **Plain withdraw** = idle + min(supply in the withdraw market, that market's free cash).
   - **Forced exit** = idle + the sum over its markets of min(supply, free cash).
   - **Penalty** = the vault's penalty rate x the forced amount outside the withdraw market, the part a plain withdraw can't reach.
5. Joint, per market:
   - **Ceiling** = min(both vaults' supply, free cash).
   - **Floor** = max(0, free cash - other suppliers' supply).
   - **Other suppliers' supply** = market supply - both vaults' supply.
   - The joint figures add idle cash and sum over markets; the plain-withdraw joint figure uses the withdraw market only.
6. Simulate `forceDeallocate` from a share holder of each vault, at each market's exit amount and one unit above, and check that the simulated amounts sum to the forced-exit figure. The simulations call `forceDeallocate` in every market, the withdraw market included, so each one returns penalty shares. The figures charge no penalty in the withdraw market, because a plain withdraw reaches it without one.
7. Print 45 checks. All pass.

## Per market

| Market | Collateral | LLTV | Supplied | Borrowed | Free cash | Utilization | Steakhouse Prime USDC | Gauntlet USDC Prime | Other suppliers | Vaults' share | Joint ceiling | Joint floor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0x64d65c9a (liquidity market) | cbBTC | 86.0% | $231.44M | $209.83M | $21.60M | 90.7% | $36.59M | $39.02M | $155.83M | 32.7% | $21.60M | $0.00M |
| 0x3a85e619 | WBTC | 86.0% | $71.08M | $64.55M | $6.53M | 90.8% | $19.92M | $17.69M | $33.47M | 52.9% | $6.53M | $0.00M |
| 0x7e585a93 | wstETH | 86.0% | $31.43M | $28.55M | $2.88M | 90.8% | $24.58M | $4.29M | $2.56M | 91.8% | $2.88M | $0.32M |
| 0xb323495f | wstETH | 86.0% | $32.89M | $29.84M | $3.05M | 90.7% | $8.24M | $7.33M | $17.32M | 47.3% | $3.05M | $0.00M |
| 0xbc99de6a | cbBTC | 86.0% | $9.93M | $9.05M | $0.88M | 91.1% | $4.72M | $1.87M | $3.34M | 66.3% | $0.88M | $0.00M |
| 0x94b823e6 | WETH | 86.0% | $10.31M | $9.36M | $0.95M | 90.8% | $2.75M | $2.41M | $5.14M | 50.1% | $0.95M | $0.00M |
| 0x85252bb8 | weETH | 86.0% | $4.91M | $4.46M | $0.45M | 90.8% | $3.25M | $0.00M | $1.66M | 66.2% | $0.45M | $0.00M |
| 0x09dc9e7e | WBTC | 86.0% | $0.63M | $0.57M | $0.06M | 90.7% | $0.04M | $0.16M | $0.44M | 30.6% | $0.06M | $0.00M |
| 0x34377fc4 | weETH | 77.0% | $0.00M | $0.00M | $0.00M | 91.5% | $0.00M | $0.00M | $0.00M | 25.7% | $0.00M | $0.00M |

| Vault | Collateral mix (share of supplied USDC) |
|---|---|
| Steakhouse Prime USDC | cbBTC 41.3%, wstETH 32.8%, WBTC 19.9%, weETH 3.3%, WETH 2.8% |
| Gauntlet USDC Prime | cbBTC 56.2%, WBTC 24.5%, wstETH 16.0%, WETH 3.3% |

All nine markets lend USDC through Morpho's AdaptiveCurveIrm (`0x870ac11d...`). Its verified source sets `TARGET_UTILIZATION = 0.9 ether`.

## Results

**Measured:**
- Both vaults send plain withdrawals to the same market. Its free cash is $21.60M, and the vaults supply $75.61M of its $231.44M.
- The eight markets with real supply sat between 90.7% and 91.1% utilization, just above the rate model's 90% target, with free cash about 9% of supply in each. The ninth, weETH market 0x34377fc4 at 77% LLTV, holds $3,165.
- Other suppliers hold $155.83M in the shared cbBTC market. Only wstETH market 0x7e585a93, where the two vaults hold 91.8% of supply, has free cash beyond other suppliers' claims ($0.32M).
- The same script at the December 8 close (block 26588012, in [second-date-2026-12-08/](second-date-2026-12-08/)) gives:
  - a joint ceiling of $40.31M by plain withdraw and $62.07M forced (36.0% of $172.46M).
  - Between the two closes, Steakhouse Prime USDC's supply in the shared cbBTC market fell from $60.73M to $36.59M, and its supply in wstETH market 0x7e585a93 rose from $4.12M to $24.58M. Borrowing in that market rose from $8.35M to $28.55M.
  - The joint forced ceiling fell $25.67M in one day.
  - The two block reads show these balances, not the transactions between them, so this note doesn't say who moved the funds or why.

**Judgment:**
- Size a same-day exit from either vault on the joint ceiling: $21.60M if you only call `withdraw`, $36.40M if you also call `forceDeallocate`. A depositor in both vaults, or two depositors who move together, can't add the vault figures.
- The penalty doesn't bind. It costs $148 and $1,434 on the forced legs, against millions in free cash. Free cash binds.
- Read the floor as what's left if other suppliers withdraw first: $0 by plain withdraw. New borrowing can take the same free cash, so nothing in this note holds past this block.
- Check the figure on the day you exit. The joint ceiling fell $25.67M between two closes, and an allocator can repoint the withdraw market with no timelock.

## What would change the call

- **An allocator repoints `liquidityData`:** if either vault points it at a different market, the two plain-withdraw figures stop overlapping.
- **Idle USDC:** a vault keeping idle cash raises its plain-withdraw figure one for one. Both held none at this block.
- **Lower utilization:** with any market below 90%, free cash rises and the ceilings rise with it.
- **Curator settings:** a curator could raise `forceDeallocatePenalty` (up to 2%) or set a gate. Both go through the timelock, so a depositor sees them coming.
- **A run elsewhere:** if other suppliers in the cbBTC market ($155.83M) exit first, the plain-withdraw figure goes to zero.

## Reproduce

```
python build_morpho_joint_exit.py --date 2026-12-09
```

- **Requirements:** Python 3.9 or later, standard library only, no keys. It reads from the free archive node above, with a fallback node.
- **Output:** it writes the JSONL, JSON and CSV files and `RAW_PROOF.md`, and prints the tables above and 45 PASS/FAIL checks. Two runs produced byte-identical files.
- **Other dates:** `--date 2026-12-08 --out second-date-2026-12-08` rebuilds the second date.
- **Refreshing the selection:** `fetch_selection.py` repulls Morpho's API listing. The API serves live state and Morpho has scheduled it for retirement on 2027-01-31, so the archived pull is the record.

| File | What it holds |
|---|---|
| `build_morpho_joint_exit.py` | The script |
| `RAW_PROOF.md` | Raw reads, decodes and `curl` replays behind the headline figures |
| `morpho_close_reads_2026-12-09.jsonl` | All 148 reads at the block |
| `morpho_simulations_2026-12-09.jsonl` | 32 `forceDeallocate` simulations |
| `morpho_inputs_2026-12-09.json` | Decoded state, source pins, every figure, check results |
| `morpho_joint_exit_2026-12-09.csv` | The per-market table |
| `run_output_2026-12-09.txt` | Printed output |
| `morpho_api_selection_2026-12-10.json`, `fetch_selection.py` | Archived API pull for the vault choice and simulation holders |
| `second-date-2026-12-08/` | The same build at the December 8 close |

Built with AI assistance and checked by hand. Not a trade recommendation.
