# Raw proof: OUSG 6.59% posted share, 29.2 bp idle and 6.9 bp lent drag (Dec 11, 2026 close)

Close block 26609525 (0x1960775), mined 2026-12-11 20:59:59 UTC; next block 21:00:11 UTC. Each raw below is verbatim from `sleeve_inputs_2026-12-11.json` in this folder (line numbers given). We set the 25 bp threshold after the data check and did not pre-register it. Scenarios as we read the card: (a) sleeve in 3-month bills at h, (b) idle USDC at 1.0, (c) Aave v3 USDC at h; drag always against the bill. We read the 10-25 bp band as a yearly budget (one round trip of primary volume per unit of AUM per year; scales with turnover; AUM fees not counted).

**1. OUSG instant USDC** (L120-L125)
```
"contract": "0x99b8d1d1c17a10cd1a878d1a44c11fd7e4dad7bc",
"function": "availableToWithdraw(address,address,bytes32)",
"calldata": "0x6cde714a0000000000000000000000001b19c19393e2d034d8ff31ff34c81252fcbbee92000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb480000000000000000000000000000000000000000000000000000000000000000",
"raw": "0x000000000000000000000000000000000000000000000000000007bb0f7b0143"
```
0x7bb0f7b0143 = 8,499,999,998,275 / 1e6 = **$8,499,999.998275** (USDC, 6 decimals).

**2. OUSG supply** (L8-L13): `totalSupply()` (calldata `0x18160ddd`) on 0x1b19c19393e2d034d8ff31ff34c81252fcbbee92, raw `0x00000000000000000000000000000000000000000000e87bf64b74ae5310bae0` = 1,097,875,720,953,872,614,734,560 / 1e18 = **1,097,875.720954**.

**3. OUSG NAV** (L16-L21): `getAssetPrice(OUSG)` (calldata `0xb3596f070000000000000000000000001b19c19393e2d034d8ff31ff34c81252fcbbee92`) on 0x9cad45a8bf0ed41ff33074449b357c7a1fab4094, raw `0x0000000000000000000000000000000000000000000000065fa654d5fa632000` = 117,572,754,000,000,000,000 / 1e18 = **$117.572754**.

AUM = 1,097,875.720954 x 117.572754 = $129,080,272.06. **s = 8,499,999.998275 / 129,080,272.06 = 6.5850%** (printed 6.59%). Ethereum supply only (other chains not read), so s is an upper bound; the idle sleeve fits 25 bp if OUSG's all-chain AUM is above $150.7M.

**4. 3-month bill** (L426-L441, Treasury CSV row `12/10/2026`, published before the close): `"13 WEEKS COUPON EQUIVALENT": "4.36"`. APY = (1 + 0.0436 x 91/365)^(365/91) - 1 = **4.4319%**.

**5. Aave v3 USDC** (L400-L405): `getReserveData(USDC)` (calldata `0x35ea6a75000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48`) on 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2. Word 2 of the raw (currentLiquidityRate) is `0x1b90d42d1fdb3ece382b73` = 33,324,931,864,430,361,831,811,955 / 1e27 = 3.332493% APR; (1 + APR/31,536,000)^31,536,000 - 1 = **3.388643% APY**. Word 8 is `0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c`, the aUSDC token (decode check).

**Arithmetic**
- Idle drag = 6.5850% x 4.4319% = **29.18 bp** (printed 29.2; fails 10 and 25 bp, and is the floor for any rho_min).
- Lent drag = 6.5850% x (4.4319% - 3.3886%) = 6.5850% x 104.32 bp = **6.87 bp** (printed 6.9; passes 10 and 25 bp).
- Largest floor position for 25 bp lent: delta = (25/104.32 - 0.065850) / (1 - 0.065850) = 0.1860. At h_core 0.99: rho_min <= 0.99 + 0.1860 x 0.01 = **0.99186**.
- Sleeve formula: c = delta + s(1 - delta), delta = (rho_min - h_core)/(h_sleeve - h_core); with h_sleeve = 1 this is the white paper's r_max = (V_liq - rho_min V_NAV)/(1 - rho_min) solved for r_max = s.

**USTB** (L192-L197): `maxUstbRedemptionAmount()` (calldata `0x7faea7f1`) on 0x4c21b7577c8fe8b0b0669165ee7c8f67fa1454cf, raw `0x00000000000000000000000000000000000000000000000000000092267235380000000000000000000000000000000000000000000000000000000000ac977a` = 627,710.244152 USTB at $11.310970 = $7,100,011.74. Supply (L152-L157): `totalSupply()` (calldata `0x18160ddd`) on 0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e, raw ends `2c628220843b` = 48,801,601.586235 USTB x $11.310970 = $551,993,451 -> **1.29%**.

**BUIDL** (L384-L397): Circle settlement 0x57dd4e92712b0fbc8d3f3e3645eebcf2600acef0 `paused()` (calldata `0x5c975abb`) raw ends `...0001` (true), `availableLiquidity()` (calldata `0x74375359`) raw `0x` + 64 zeros: **no instant facility**.

**Clean-clone rerun** (`clean_clone_rerun.txt`): a fresh LF clone of dfd4793 ran `python build_navcoin_sleeve_carry.py` (exit code 0, 02:52:46-02:53:08 UTC Dec 13). `cmp rerun.txt run_output_2026-12-11.txt` printed `identical`; `git status --porcelain` printed nothing after the script rewrote its four data files; 25 checks PASS.

**Replay (keyless, any Ethereum archive node)**
```
curl -s -X POST https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x99b8d1d1c17a10cd1a878d1a44c11fd7e4dad7bc","data":"0x6cde714a0000000000000000000000001b19c19393e2d034d8ff31ff34c81252fcbbee92000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb480000000000000000000000000000000000000000000000000000000000000000"},"0x1960775"]}'
```
returns `0x...07bb0f7b0143`. Swap in the contract and calldata from the JSON for any other read. Bill row:
```
curl -s 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv' | grep '^12/10/2026'
```
