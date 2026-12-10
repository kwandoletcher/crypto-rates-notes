# Raw reads behind the calls (2026-12-09 close)
Block 26595172 (mined 20:59:59 UTC), the last at or before the 21:00 UTC close. (n) = line n of `marking_close_reads_2026-12-09.jsonl`, verbatim. `0xSEL+X` = selector, X padded to 32 bytes.

| Instrument | Contract `calldata` (line) | Raw word | Chain | Published (effective) | g bp | Call at $100K |
|---|---|---|---|---|---|---|
| PT-sUSDe Feb-2027 | 0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2 `0xc3fb90d6` (1) | 0x9997510044857a (w2) | 4.418% | 4.418% | +0.0 | reject |
| PT-sUSDS May-2027 | 0x50d24456ed009a1461a159a2b4dcd12adfe6a60b `0xc3fb90d6` (11) | 0x7631fc132df8f6 (w2) | 3.383% | 3.383% | +0.0 | reject |
| PT-USDe Feb-2027 | 0xf1f53912c156a8c06927746cb20ba11ecec526ce `0xc3fb90d6` (21) | 0xb732b082b53336 (w2) | 5.292% | 5.250% | -4.2 | reject |
| PT-USDe May-2027 | 0x00b0d4645233b74fd84f39ea3df52bd0202a1448 `0xc3fb90d6` (31) | 0xc5e5290d1230aa (w2) | 5.728% | 5.513% | -21.5 | reject |
| PT-USDe Aug-2027 | 0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9 `0xc3fb90d6` (41) | 0xdecb9ccbb0c97c (w2) | 6.472% | 5.848% | -62.4 | reject |
| PT-USDe Nov-2027 | 0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b `0xc3fb90d6` (51) | 0xcd4d2bc22dfcf0 (w2) | 5.949% | 6.000% | +5.1 | reject |
| BUIDL | 0x9c303927dC4939692CC60641D6ceABa9185d687a `0xfeaf968c` (95) | 0x257d (w1) | 3.581% | 3.569% (3.569%) | -1.2 | mark 0 |
| USYC | 0x74f2199AEb743f68f05943e5715A33EaF2b61f53 `0xfeaf968c` (96) | 0xfe8cd28da244b16 (w1) | 3.587% | 3.673% (3.736%) | +14.9 | haircut 18 |
| OUSG | 0x9Cad45a8BF0Ed41Ff33074449B357C7a1fAb4094 `0xb3596f07+1b19c19393e2d034d8ff31ff34c81252fcbbee92` (98) | 0x65f52db592cbea000 (w0) | 3.763% | 3.920% (3.920%) | +15.7 | haircut 16 |
| USTB | 0x289B5036cd942e619E1Ee48670F98d214E745AAC `0xfeaf968c` (97) | 0xac89a3 (w1) | 3.779% | 3.928% (4.000%) | +22.1 | haircut 23 |
| Aave v3 USDC | 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 `0x35ea6a75+a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48` (61) | 0x1b4e8152cada23cc67256f (w2) | 3.356% | 3.123% (3.173%) | -18.4 | mark 1 |
| Aave v3 USDT | 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 `0x35ea6a75+dac17f958d2ee523a2206206994597c13d831ec7` (68) | 0x188370d487f42cea9acfb9 (w2) | 3.008% | 2.763% (2.802%) | -20.6 | mark 1 |
| Compound v3 USDC | 0xc3d688B66703497DAA19211EEdff47f25384cdc3 `0xd955759d+8973e4fede14b5a` (77) | 0x2a1ebcee (w0) | 2.254% | 2.240% (2.266%) | +1.2 | mark 2 |
| Compound v3 USDT | 0x3Afdc9BCA9213A35503b077a6072F3D0d5AB0840 `0xd955759d+99fa4a1bcee2a0e` (87) | 0x2f2f1244 (w0) | 2.528% | 2.487% (2.518%) | -0.9 | mark 1 |

Decode: Pendle APY = exp(w2/1e18)-1. Aave APR = w2/1e27, effective (1+APR/31536000)^31536000-1. Compound (1+w0/1e18)^31536000-1. BUIDL w1 = daily accrual x 1e8. Price: USYC w1/1e18, USTB w1/1e6, OUSG w0/1e18.

**PT-sUSDe Feb-2027 at $100,000** (reject, L 34.1 bp). RouterStatic 0x263833d47eA3fA4a30f269323aba6a107f9eB14C. SY rate 1.2625756 (4), 77.125 days to expiry (2), chain 4.418%.
- Buy (7): `0xb1f36065000000000000000000000000643c3a3ba7af0151ad7e1ab5873a32aa197fd0a20000000000000000000000000000000000000000000010c59cdca6bdb3000000` -> w0 `0x155afb26fca5c756bd10` = 100,848.00 PT for 79,203.18 SY ($100,000): (100,848.00/100,000.00)^(365/77.125)-1 = 4.077%, 34.1 bp below chain.
- Sell (8): `0x1e0b8294000000000000000000000000643c3a3ba7af0151ad7e1ab5873a32aa197fd0a200000000000000000000000000000000000000000000155ec235849861000000` -> w0 `0x10c2cb8f7ed71197a1b8` = 79,151.20 SY for 100,917.68 PT: (100,917.68/99,934.38)^(365/77.125)-1 = 4.743%, 32.5 bp above chain.
- No fill, PT-USDe Feb-2027 buy quote $100,000 (27): `0xb1f36065000000000000000000000000f1f53912c156a8c06927746cb20ba11ecec526ce00000000000000000000000000000000000000000000152d02c7e14af6000000` -> `execution reverted: Slippage: APPROX_EXHAUSTED`

**USTB, haircut 23 bp.** Chain 3.779% (table row). 7-day chain yield: `0xfeaf968c` at 0x289B5036cd942e619E1Ee48670F98d214E745AAC, w1: block 26595172 (97) `0xac89a3` = 11.307427; block 26544984 (= 0x1950b58, `marking_inputs_2026-12-09.json` other_reads) `0xac6a3a` = 11.299386; (11.307427/11.299386)^(365/7)-1 = 3.779%. Published 3.92826% simple over 30 days: (1+0.0392826*30/365)^(365/30)-1 = 4.000% effective; g +22.1, m +0.0, L 0.0: h = ceil(22.1 + 0.0) = 23. Record, https://yields.llama.fi/chart/1910847a-f8b5-40ce-a1ab-1dafdded5fbb:
`{"timestamp": "2026-12-08T23:01:08.758Z", "tvlUsd": 595940836, "apy": 3.92826, "apyBase": 3.92826, "apyReward": null, "il7d": null, "apyBase7d": 3.68518, "pricePerShare": 11.30622}`

**Aave v3 USDC, mark 1 bp.** (61) w2/1e27 = 3.301173% APR = 3.356% effective. Published apyBase 3.12336% (https://yields.llama.fi/chart/aa70268e-4b52-42bf-a116-608b370f9501, 12-08 23:01) = 3.173% effective, g -18.4 bp, so max(0, g) = 0. L: strategy 0x9ec6f08190dea04a54f8afc53db96134e5e3fdfb calculateInterestRates +$0 (64) w0 0x1b4e815564dc14a69d1106, +$100,000 (66) w0 0x1b4e1871417fe03680a3e8: 0.020 bp. Cash (63) 0x1d1c3f7f95eec = $512.1M. h = ceil(0.0 + 0.020) = 1.

Replay any read with no key (block 26595172 = 0x195cf64):
```
curl -s -X POST https://gateway.tenderly.co/public/mainnet -H "Content-Type: application/json" --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2","data":"0xc3fb90d6"},"0x195cf64"]}'
```
It returns line 1's "raw" verbatim; word w2 is 0x9997510044857a. Thresholds: `marking_params.json`, sha256 57d0cb3eeea4bbaa, pre-registered in commit caa71e6.
