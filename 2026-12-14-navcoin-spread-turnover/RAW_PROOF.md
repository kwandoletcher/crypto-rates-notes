# Raw proof: 50/5 bp primary spread income at OUSG, USTB, USYC and BUIDL turnover, 365 days to the Dec 14, 2026 close

- **Rules first:** RULES.md, commit 0404727fe43bc70c9a8423b6f51075bd642f60d9 (https://github.com/kwandoletcher/crypto-rates-notes/commit/0404727fe43bc70c9a8423b6f51075bd642f60d9), committed 02:15:01 UTC Dec 15. Two timestamps we did not set: GitHub's push log (repository activity API) shows the push at 02:15:02Z, and the Wayback Machine holds the raw file at 20261215021504 (sha256 dc291ad23fae8b3e…, the committed bytes). Every read the build uses was pulled after it, 02:16:14 to 02:51:53 UTC. Results commit e95440880f497d6d2d2b6238d6a8ed9cd756a6ea at 05:01:40 UTC. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt (a fresh clone of e954408 rerunning the build) to e954408.
- `python turnover.py` rebuilds from the archive files with no network or key and prints `27 PASS, 0 FAIL`. Output sha256: `logs_classified_2026-12-14.csv` 56c0ec14d5f797c4c5246754d01b1afc381a0e2c4088cd665776d69d762878f0, `turnover_summary_2026-12-14.csv` 0aa4bc5b8c0caf8914845800d5ae1581bc0ade8a99b6cf9f6c57105e0ee36628, `results_2026-12-14.json` 76f0398a858b886bb0166c9d11895d7d2ac5b6a1749a3b9e7f8f1486f278e1ca.

## OUSG at close block 26631068 (0x1965b9c), `reads_key.jsonl`
- `totalSupply()` on 0x1b19c19393e2d034d8ff31ff34c81252fcbbee92, calldata `0x18160ddd`, raw `0x00000000000000000000000000000000000000000000e6e7669fc695bfac548e` = 1,090,412.883788504939385998 OUSG (18 decimals).
- Ondo oracle 0x9cad45a8bf0ed41ff33074449b357c7a1fab4094 `getAssetPrice(OUSG)`, calldata `0xb3596f07` + the OUSG address, raw `0x0000000000000000000000000000000000000000000000065fd7beff66917000` = 117.586663.

```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x1b19c19393e2d034d8ff31ff34c81252fcbbee92","data":"0x18160ddd"},"0x1965b9c"]}'
```

## Result rows, verbatim (`turnover_summary_2026-12-14.csv` lines 6, 12, 13, 18, 19, 24)
Source file: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/e95440880f497d6d2d2b6238d6a8ed9cd756a6ea/2026-12-14-navcoin-spread-turnover/turnover_summary_2026-12-14.csv
Columns: fund, window, bound, mean supply × NAV, subscriptions, redemptions, turnover, annualized, subs and reds annualized, income $/yr, income bp, break-even for $36K, $100K, $250K, $500K, unclassified share.
```
OUSG,365,lower,303650794.020947,414101215.622565,1006084828.370801,4.677037,4.677037,1.363742,3.313296,2573548.49,84.7536,4247609,11798915,29497287,58994574,0.000000
USTB,365,lower,650020841.663417,240441042.121844,1978704282.843951,3.413960,3.413960,0.369897,3.044063,2191557.35,33.7152,10677681,29660225,74150563,148301125,0.756536
USTB,365,upper,650020841.663417,4534388258.612016,4580480838.515655,14.022426,14.022426,6.975758,7.046668,24962181.71,384.0213,937448,2604023,6510056,13020113,0.756536
USYC,365,lower,84059000.350615,15647653.533493,83434200.375363,1.178718,1.178718,0.186151,0.992567,119955.37,14.2704,25227083,70075230,175188076,350376152,0.762759
USYC,365,upper,84059000.350615,156018232.482881,261624747.285942,4.968450,4.968450,1.856056,3.112394,910903.54,108.3648,3322112,9228090,23070226,46140451,0.762759
BUIDL,365,lower,180535636.386272,128807675.000000,132697940.722800,1.448499,1.448499,0.713475,0.735024,710387.35,39.3489,9148928,25413690,63534225,127068449,0.000002
```
OUSG: 0.0050 × 414,101,215.62 + 0.0005 × 1,006,084,828.37 = $2,573,548.49 a year; ÷ 303,650,794.02 = 84.7536 bp; 36,000 × 303,650,794.02 / 2,573,548.49 = $4,247,609. Its 365-day mints minus burns, −5157561464307824705396318 raw, equal the `totalSupply` change (PASS).

## Two logs (`logs_classified_2026-12-14.csv`)
Line 76, the largest OUSG log, classed holder (rule 6): `OUSG,24435269,299,0x29f92dc80d0813853419c707434cfaac1ac2725c806fb82dd69d919dcd9fbea2,burn,0x72be8c14b7564f7a61ba2f6b7e50d18dc1d4b63d,1042595825469522190885932,1042595.825469522190885932,2026-02-10,114.239961,119106106.440401,holder,1,,,1,GnosisSafeProxy|GnosisSafe`. Raw log data `0x…dcc73ba29b1a5fc5642c`.

Lines 13415-13416, USYC's largest: tx 0x0e9b1714fd58fb592eac6ee7e61268ab4eecaf1d6c84a82b0259eacd06cc7a2d, block 26355851 (0x192288b). CrossChainTeller 0x231d51f23dad8a58b867c47884e88e6e122f3f12 mints 75,000,000 (log 83) and burns 75,000,000 (log 86), raw data `0x…44364c5bb000` both; class bridge (rule 1, by name).

Replayed 04:40 and 04:57 UTC Dec 15, same logs:
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_getLogs","params":[{"address":"0x1b19c19393e2d034d8ff31ff34c81252fcbbee92","fromBlock":"0x174da45","toBlock":"0x174da45","topics":["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",null,"0x0000000000000000000000000000000000000000000000000000000000000000"]}]}'
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_getLogs","params":[{"address":"0x136471a34f6ef19fe571effc1ca711fdb8e49f2b","fromBlock":"0x192288b","toBlock":"0x192288b","topics":["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"]}]}'
```

## USYC probe, raw to classified
Blocks 26431068-26631068: mints 450,019,729.10 and burns 465,675,630.54, equal to `probe2_out.txt` (PASS). Bridge 449,441,266.76 each way, churn 1.05, unclassified 578,461.29 / 3,138,163.11, holder 0.00 / 13,096,199.62.
