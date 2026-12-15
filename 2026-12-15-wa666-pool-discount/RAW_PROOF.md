# RAW_PROOF: wA666 pool vs published NAV, review item E1, Dec 14, 2026 close

Results commit: https://github.com/kwandoletcher/crypto-rates-notes/commit/042f98a27a1c0e2fd8b94a51feae7943f60b7a16
R = https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/042f98a27a1c0e2fd8b94a51feae7943f60b7a16/2026-12-15-wa666-pool-discount/
Per-swap CSV: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/042f98a27a1c0e2fd8b94a51feae7943f60b7a16/2026-12-15-wa666-pool-discount/swaps_2026-12-14.csv
Also R+trace_pool.py, R+nav_gap_2026-12-14.csv, R+exit_haircut_2026-12-14.csv, R+E1_VERDICT.md, R+run_output_2026-12-14.txt, R+reads_key.jsonl

## 1. Close-block pool state: the replay must land here

reads_key.jsonl line 127: StateView 0x7ffe42c4a5deea5b0fec41c94c136cf115597227 getSlot0(pool 0xc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98) at block 0x1965b9c = 26631068 (lines 10-11: timestamp 0x6b2058cf = 20:59:59 UTC; next block 0x6b2058db = 21:00:11).

```
0x00000000000000000000000000000000000000013b3af462418ff68159e75adb
  0000000000000000000000000000000000000000000000000000000000001042
  000000000000000000000000000000000000000000000000000000000007d07d
  00000000000000000000000000000000000000000000000000000000000001f4
```

Decode: sqrtPriceX96 = 97559049861188350126961679067; tick 0x1042 = 4162; protocolFee 0x7d07d = 512125 (125 pips each way); lpFee 0x1f4 = 500. USDC is currency0, both tokens 6 decimals: price = 2^192 / sqrtPriceX96^2 = 0.659514 USDC per wA666, -43.50% vs NAV 1.16736912. getLiquidity (line 128) = 0xb2d05e00 = 3000000000.

```
curl -s https://gateway.tenderly.co/public/mainnet -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x7ffe42c4a5deea5b0fec41c94c136cf115597227","data":"0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98"},"0x1965b9c"]}'
```

run_output line 101: `[sqrtPriceX96 97559049861188350126961679067, tick 4162, L 3000000000]` (final replayed state = StateView).

## 2. Rows, verbatim

liquidity_events_2026-12-14.csv line 2 (seed):
```
wA666,25627679,2026-07-28T00:17:59Z,0xc9569c05f3582efc9266ae63b33fdd68145dcdaef732bc865e264a93fd7425e8,485,0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0,A666 deployer (pool-state.json),-887270,887270,3000000000,full range,3000.000000,3000.000000,1.000000,USDC
```
swaps_2026-12-14.csv lines 1, 55 (largest sale), 90 (Nov 15), 91 (last swap):
```
pool,block,block_time_utc,tx,log_index,tx_from,label,side,quote_into_pool,token_into_pool,price_before_usd,price_after_usd,sqrt_price_x96_before,sqrt_price_x96_after_event,liquidity_before,liquidity_event,tick_event,fee_pips,fee_paid_in,swap_fee_total,protocol_fee_part,recomputed_as,recompute,quote
wA666,25628723,2026-07-28T03:47:35Z,0x15c66f90acce4982d2cc20a0c3facf1ffecc8b695babe8d59f04b5ff814295f3,8,0xfde0d1575ed8e06fbf36256bcdfa1f359281455a,,sell,-1841.014687,1079.773658,2.717739,1.070987,48059106487795616994737130260,76557444746442759485822576586,3000000000,3000000000,-686,625,wrapped,0.674861,0.134971,exact input,PASS,USDC
wA666,26417823,2026-11-15T03:51:23Z,0x137d912800123af439a82ca92c3206af67483cb513dc7174d206d59a3b95f2e9,88,0x9b228b4f71b3bc7e4b478251f218060d7b70dc25,,sell,-193.213874,271.646609,0.768161,0.659415,90396861619414335493841247692,97566398395037385373068181861,3000000000,3000000000,4164,625,wrapped,0.169780,0.033955,exact input,PASS,USDC
wA666,26447772,2026-11-19T07:56:35Z,0x1cf76c2d4123bc36a558c5cf299c20ee53b69fea82834cbc81cbc32f5035f494,48,0x0c8c5891a41078cef36970932d5c05dc1de7288b,,buy,0.183614,-0.278254,0.659415,0.659514,97566398395037385373068181861,97559049861188350126961679067,3000000000,3000000000,4162,625,USDC,0.000115,0.000022,exact input,PASS,USDC
```

## 3. Nov 15 sale: raw log and hand recompute

```
curl -s https://gateway.tenderly.co/public/mainnet -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_getLogs","params":[{"address":"0x000000000004444c5dc75cb358380d2e3de08a90","fromBlock":"0x1931a9f","toBlock":"0x1931a9f","topics":["0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f","0xc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98"]}]}'
```
Data words: amount0 0x0b8435b2 = +193213874 USDC out, amount1 = -271646609 wA666 in, sqrtPriceX96 0x13b41087f13048f15bb924165 = 97566398395037385373068181861, tick 0x1044 = 4164, fee 0x271 = 625.
`python3 -c "print(90396861619414335493841247692+((271646609*999375//10**6)<<96)//3000000000)"` prints 97566398395037385373068181861 (run_output lines 19-21 also check the USDC out).

## 4. Headline rows

nav_gap_2026-12-14.csv lines 1 and 10 (USDC to lift the pool to the epoch 9 NAV):
```
epoch,submitted_at_height,nav_usd,pool_price_close_usd,discount_pct,usdc_in_before_fee,usdc_in_with_fee,wA666_out,avg_buy_price_usd,price_after_usd
9,1108,1.16736912,0.659514,-43.50,805.03,805.54,917.480458,0.877986,1.167369
```
exit_haircut_2026-12-14.csv lines 1, 4 and 7:
```
wA666_sold,usdc_received,avg_price_usd,price_after_usd,haircut_vs_latest_nav_pct,slippage_vs_close_price_pct
100,64.17,0.641741,0.625228,45.03,2.69
1000,518.76,0.518760,0.408557,55.56,21.34
```
run_output lines 162 `[balance 3738695766, ledgers 3699969477, claims 38726289 atoms]` (PoolManager wA666 = three pools + ERC-6909 claims), 166 `[123 vs 123]` (Tenderly node sweep = Routescan logs), 169 `94 PASS, 0 FAIL`. Clean-clone rerun of 042f98a: clean_clone_rerun.txt, next to this file. The commit that pins this file adds only RAW_PROOF.md and that transcript to 042f98a.
