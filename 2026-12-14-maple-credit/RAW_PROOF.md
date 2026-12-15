# Raw proof: Maple syrupUSDC and syrupUSDT, Dec 14, 2026 close block

"L" means a line of `reads_key.jsonl` ([file](https://github.com/kwandoletcher/crypto-rates-notes/blob/474abd7e603d011a55a856f7a4681cce79ae082f/2026-12-14-maple-credit/reads_key.jsonl)) at results commit 474abd7e603d011a55a856f7a4681cce79ae082f. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt to 474abd7. Rules first: RULES.md was committed in 53ef74d at 01:22:05 UTC; the first read of the 90 earlier days is stamped 01:22:25 UTC (`pulled_utc`); the only earlier reads are the close-block test RULES.md discloses (01:18 UTC). Keyless replay:
`N=https://gateway.tenderly.co/public/mainnet; c(){ curl -s $N -H 'Content-Type: application/json' -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_call\",\"params\":[{\"to\":\"$1\",\"data\":\"$2\"},\"$3\"]}"; }`

## Blocks
Close block `0x1965b9c` (26631068), timestamp `0x6b2058cf` = 2026-12-14 20:59:59 UTC; the next block is at 21:00:11. 90-day-back block `0x18c8056` (25985110), `0x6aa9a3bf` = 2026-09-15 19:59:59 UTC (4:00 PM EDT). Replay: `eth_getBlockByNumber` `["0x1965b9c",false]`, field `timestamp`.

## 90-day yields
`convertToAssets(1e12)`, calldata `0x07a2d13a000000000000000000000000000000000000000000000000000000e8d4a51000` (result / 1e12 = $/share):
- syrupUSDC `0x80ac24aa929eaf5013f6436cda2a7ba190f5cc0b`: [L1](https://github.com/kwandoletcher/crypto-rates-notes/blob/474abd7e603d011a55a856f7a4681cce79ae082f/2026-12-14-maple-credit/reads_key.jsonl#L1) close `…116f1aee4ba` = 1198055679162; L27 back `…113807c75a9` = 1183271646633. (1.198055679162/1.183271646633 − 1) × 365/90 = **5.067092%**.
- syrupUSDT `0x356b8d89c1e1239cbbb9de4815c39a1474d5ba7d`: L4 `…10d6e8b6a1d` = 1157200833053; L30 `…10a34c46f53` = 1143346589523 → **4.914228%**.
- eth-pokt.nodies.app returned the same hex (L9, L10, L35, L36). Replay for syrupUSDC (use `0x356b8d89c1e1239cbbb9de4815c39a1474d5ba7d` for syrupUSDT):

```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x80ac24aa929eaf5013f6436cda2a7ba190f5cc0b","data":"0x07a2d13a000000000000000000000000000000000000000000000000000000e8d4a51000"},"0x1965b9c"]}'
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x80ac24aa929eaf5013f6436cda2a7ba190f5cc0b","data":"0x07a2d13a000000000000000000000000000000000000000000000000000000e8d4a51000"},"0x18c8056"]}'
```

**Bill:** Treasury Daily Bill Rates CSV row `09/14/2026,3.80,3.86,3.82,3.89,3.88,3.96,3.97,4.07,…`; field 9 = `13 WEEKS COUPON EQUIVALENT` = 4.07%. Spreads **+99.7 bp**, **+84.4 bp**. Replay: `curl -s 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv' | grep 09/14/2026`.

## Losses, queue, cover
`unrealizedLosses()` `0x67e2ba23` = 0 at both blocks: L2, L5, L28, L31. Queue `totalShares()` `0x3a98ef39` = 0 at the close: L3, L6. Delegate cover: `c 0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48 0x70a082310000000000000000000000009e62fe15d0e99ce2b30ce0d256e9ab7b6893aff5 0x1965b9c` = 0; USDT: token `0xdac17f958d2ee523a2206206994597c13d831ec7`, cover `0x610d99d86d48b385b2ed17a0063e53b5c98e15a1` = 0.

## Tiers and the 25% case (close block)
Reads [L37-L44](https://github.com/kwandoletcher/crypto-rates-notes/blob/474abd7e603d011a55a856f7a4681cce79ae082f/2026-12-14-maple-credit/reads_key.jsonl#L37-L44):

| Read | syrupUSDC | syrupUSDT |
| --- | --- | --- |
| `totalAssets()` `0x01e1d114` on the manager | L37 `0x2240c51b18965` = $602,585,282.22 | L41 `0xbf77743e8f34` = $210,519,772.27 |
| pool cash `balanceOf(pool)` | L38 `0x593b91674` = $23,953.22 | L42 `0x11457253756` = $1,186,873.03 |
| Aave V3 strategy `assetsUnderManagement()` `0xf6de0bd2` | L39 `0x22685673fb4e` = $37,831,522.38 | L43 `0x4d4f53d9daab` = $85,003,104.54 |
| loan manager, same call | L40 `0x1a95d0dd02311` = $467,692,105.51 | L44 `0x636f53a2dd25` = $109,329,795.70 |

USDC: T0+T1 = $37,855,475.60 = 6.28%; 25% exiting first = $150,646,320.55 > T0+T1, so **100% uncovered** at every size. USDT: T0+T1 = $86,189,977.57 = 40.94%; Q = $52,629,943.07; (86,189,977.57 − 52,629,943.07)/50M = 0.671 → **32.9%** uncovered at $50M, **66.4%** at $100M. Replay: `c 0x7ad5ffa5fdf509e30186f4609c2f6269f4b6158f 0x01e1d114 0x1965b9c`.

## Longest wait
syrupUSDC request 19402 (`0x4bca`): `RequestCreated` in block 26311186 (2026-10-31 07:15:11 UTC), `RequestProcessed` in block 26326635 (2026-11-02 10:55:47 UTC) = **51.68 h**. Replay: `eth_getLogs` `{"address":"0x1bc47a0dd0fdab96e9ef982fdf1f34dc6207cfe3","fromBlock":"0x1917a12","toBlock":"0x191b66b","topics":[null,"0x0000000000000000000000000000000000000000000000000000000000004bca"]}`; topic0 `0x0f07843f…` = created, `0x9fa30b5e…` = processed; a third log, `0x5fa4d824…` = `RequestRemoved`, follows in the processed block. syrupUSDT request 7260: blocks 26302043 to 26327902, **86.50 h**.

## Pre-registered check that fails
Cash + each strategy's `assetsUnderManagement()` vs `totalAssets()`: +$6.313737 (USDC), +$7.004335 (USDT), over the $1 rule. Maple counts `assetsOf(poolManager)` for strategy managers (pool-v2 d7e04b4, MaplePoolManager.sol lines 544-547); on that rule the gap is $0.000000.
