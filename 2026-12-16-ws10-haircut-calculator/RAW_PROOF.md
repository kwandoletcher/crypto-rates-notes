# WS10 haircut calculator: if WS10's proposed limits applied to it, the pfUSDC vault alone would count at a 5025 bp haircut on a single pass and at 0 at the fixed point

WS10 is an unsigned proposal and is not claimed to govern the pfUSDC vault. Nothing upstream was changed; no issue or PR was opened. WS10 = postfiatorg/postfiatl1v2 docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md at 2449b304.

- Folder: https://github.com/kwandoletcher/crypto-rates-notes/tree/b9817a52ce84fe2fff9ecd04ed52750fa3b511dc/2026-12-16-ws10-haircut-calculator ; results commit `b9817a5`. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt to `b9817a5`.
- The one evidence file is `EVIDENCE.md` (results commit): this same core, then notes and the full calculator source. Calculator sha256 `855e7d3c33e056dbb28240de026b3e0d6849bb2d6d8412a6f68610bde3cafdc0`. Below, "L" means a line of `run_output_2026-12-16.txt`.

## pfUSDC vault (live), both readings (L4-L11, verbatim)
```
== pfUSDC vault (live, one leg) ==
  pfusdc-vault: circle_usdc primary, ethereum, vault 0xe7a4..7a2c, amount 452612524, readback clean (isBlacklisted=0), bps 50, counted 450349461
  post-haircut total T0 450349461; shares of T0 (bps, limit):
    issuer circle_usdc: 10000 / 7000 BREACH
    vault 0xe7a4..7a2c: 10000 / 5000 BREACH
    chain ethereum: 10000 / 8000 BREACH
  reading A, single pass vs T0: pfusdc-vault 225174730 (eff bps 5025); total 225174730
  reading B, fixed point (30 passes): pfusdc-vault 0 (eff bps 10000); total 0
```
The vault is treated here as a one-leg reserve; WS10's shares are of a NAVCoin's whole counted backing, and other legs would enter the denominator. Reading A caps each bucket once at its limit x T0. Reading B repeats against each new total; the excess is counted at 0 (WS10 line 92), so a one-vault reserve goes to 0 (WS10 lines 60 and 76). Reading A is the more natural reading of "measured on counted (post-haircut) value".

## Fixtures (one row each)
| Tier row | line | amount | implied bps | counted |
|---|---|---:|---:|---:|
| 99.5% primary, clean | L14 | 1000000000 | 50 | 995000000 |
| 98.5% secondary, clean | L15 | 1000000000 | 150 | 985000000 |
| 50%, empty answer `0x` | L16 | 1000000000 | 5000 | 500000000 |
| 50%, RPC error | L17 | 1000000000 | 5000 | 500000000 |
| 50%, no readback | L18 | 1000000000 | 5000 | 500000000 |
| 0%, isBlacklisted=1 (synthetic) | L19 | 1000000000 | 10000 | 0 |
| 0%, Circle-blacklisted control (live) | L20 | 62019000000 | 10000 | 0 |

| Reserve (synthetic legs) | reading A total | reading B total |
|---|---|---|
| R1 two issuers, counted 70/30: no breach | L34 9950000000 | L35 9950000000 |
| R2 issuer breach, Circle 8016/7000 bps | L49 8921000000 | L50 6566666660 |
| R3 vault breach, one vault 5500/5000 | L64 9452500000 | L65 7462500000 |
| R4 chain breach, Ethereum 10000/8000 | L78 7960000000 | 0 (all legs 0; line quoted below) |

L79, verbatim: `  reading B, fixed point (99 passes): r4-circle-eth-1 0 (eff bps 10000); r4-circle-eth-2 0 (eff bps 10000); r4-tether-eth 0 (eff bps 10000); total 0`

## Raw reads, block 26639680 (2026-12-16T01:45:47Z), hash 0x1c1e0adf4c109440eaf789f24e200afe223ff02317775b2d5a400525eac77fc1 (`reads_ws10.json`); each request is the replay, its response follows
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a87000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000000000000"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0x70a08231000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x000000000000000000000000000000000000000000000000000000001afa51ac"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0xfe575a870000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000000000001"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","data":"0x70a082310000000000000000000000002b2a970c3c9bf0b7721564abb76b324d497df448"},"0x1967d40"]}'
{"id":1,"jsonrpc":"2.0","result":"0x0000000000000000000000000000000000000000000000000000000e709ed6c0"}
```
Decode: 0 = clean (50 bps); 0x1afa51ac = 452612524 atoms; 1 = frozen (10000 bps); 0xe709ed6c0 = 62019000000 atoms.

## Checks and tests
```
9 PASS, 0 FAIL
Ran 14 tests in 0.007s
OK
```
Clean clone from GitHub of `b9817a5` on Linux (`clean_clone_rerun.txt`): `python3 -m unittest -v test_ws10_calc` gives Ran 14 tests OK; `python3 ws10_calc.py run` twice gives `rerun_1 == rerun_2: True | rerun_1 == committed run_output: True`.
