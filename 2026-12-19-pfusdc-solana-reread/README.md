# The Solana leg of pfUSDC backing, read again

**Finalized Solana slot 483294168 (2026-12-19T05:58:58Z).** All eight accounts below come from one finalized
`getMultipleAccounts` call whose context slot is 483294168 [K02, K05]. Source map:
[`docs/status/bridge-audit-map.md`](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/docs/status/bridge-audit-map.md)
in postfiatorg/postfiatl1v2 at `276b64cb` (whole file sha256 `f87a9efd…1784`, 26,414 bytes). Read ids in brackets are
labels in this folder's archives. Every figure here is printed by `solana_reread.py` in `run_output.txt`,
`programs.csv`, `ledger.csv` or `reconciliation.txt`.

**Result.** The code of all three programs is what the map last recorded:
- the vault and recorder match the map's table (L43, L44);
- the egress verifier matches the map's note on its 24 November upgrade (L15-L22).

One upgrade authority, `4JJEuaYtJvgtMVixTbXfppHJPh6tcU5g7g7UtkvxK3sB`, can still upgrade all three programs. It is a
system-owned account with no data.

The custody account holds 6.437035 USDC. 49 movements since its creation (42 in, 7 out) reconcile to that balance
exactly: unexplained delta 0 atoms.

**Who uses this.** Holders and reviewers of pfUSDC, to judge how much USDC backs it on Solana and who can
change the code that holds it.

## Comparison with the 25 November map

| Program | Read at 483294168 | Map | Same |
|---|---|---|---|
| Vault `GFkpeTib…6z1G` | 85,784 bytes, last deploy 471290952, sha256 `75371e9a…95aa` | L43 table: 85,784 / 471290952 / `75371e9a…95aa` | yes |
| Recorder `2fWk8a86…Haem6` | 66,488 bytes, last deploy 471291424, sha256 `d6400718…577c` | L44 table: 66,488 / 471291424 / `d6400718…577c` | yes |
| Egress verifier `8Dxp8bfg…GAF` | 127,168 bytes, last deploy 473433318, sha256 `3406becc…5fdf`; first 123,152 bytes `4091ee16…5b21`; rest zero | L15-L22 note (upgrade of 24 November): 127,168 bytes, slot 473433318, `3406becc…5fdf`, first 123,152 bytes `4091ee16…5b21`, rest zero fill | yes |

- **How the hash is taken.** The SHA-256 covers every byte after the 45-byte ProgramData header, the map's own rule (L39). Each program account is owned by the upgradeable BPF loader, is executable, and points at the ProgramData address the map gives [K02]. Full hashes are in `programs.csv`.
- **The L45 table row is the earlier verifier image.** It records 116,928 bytes, slot 471292217 and `3b16fc30…354c`, and calls itself "This image, replaced on 24 November".
- **Upgrade authority.** The map says all three accounts "had an upgrade authority at the time of the read, and still had one on 25 November" (L39) and gives no address. At the pin all three still have one: the same address, `4JJEuaYtJvgtMVixTbXfppHJPh6tcU5g7g7UtkvxK3sB`, a system-owned account with no data [K03]. The repo's runbook names this address as the upgrade authority ([ops/sol-live/RUNBOOK-LIVE.md L465](https://github.com/postfiatorg/postfiatl1v2/blob/276b64cbdb77b1e8acfc6445669561dc461f0d20/ops/sol-live/RUNBOOK-LIVE.md#L465)). Under the upgradeable loader, the holder of that key can replace each program's code.
- **Vault config `JByQZxAC…i6WG`.** It is owned by the vault program, 96 bytes [K02].
  - Bytes 0-31 are the USDC mint `EPjFWdd5…Dt1v`, as L94 states.
  - Bytes 32-63 are `e34b1b03a04b54eab4fbc229c3bc75051ed8ce7374939c968e44c04050370628`, byte for byte the "stable vault binding" L194 states.
- **Custody `AhmUaCij…QTCi`.** It is a USDC token account owned by the config PDA, as L94 states, holding 6,437,035 atoms = 6.437035 USDC [K02]. The map gives no custody balance to compare.

## Changes

None in the code or the config since the map's last records:
- the vault and recorder are unchanged from the map's table (L43-L44, read at slot 472294460);
- the egress verifier is unchanged since its 24 November upgrade;
- the authority is still set;
- the mint and binding are unchanged.

The custody account moved on 7 days, 2026-11-19 to 2026-11-26. The last movement is at 2026-11-26T03:22:35Z (ledger row 49), and none since.

L45 says of the verifier's earlier image that "exit setup and rehearsal refuse it (`VERIFIER_UNPINNED` in `ops/sol-live/exit_setup.py`) until the rebuilt custody-route verifier's hash is pinned." This note quotes it and makes no statement on exits.

## Reconciliation

`reconciliation.txt`, verbatim:
```
pfUSDC Solana custody AhmUaCijypvcbYMDxeXVbUPqjPX1tiHfLH6NWkYnQTCi at finalized slot 483294168
signatures to the pin: 51 (50 successful, 1 failed)
movements: 49 (in 42, out 7)
in: 12007035 atoms (12.007035 USDC)
out: 5570000 atoms (5.570000 USDC)
net: 6437035 atoms (6.437035 USDC)
custody balance at 483294168: 6437035 atoms; unexplained delta: 0 atoms
continuity breaks: 0
7 of 7 outflows invoke the vault program
coverage gaps: one RPC backend (https://api.mainnet-beta.solana.com); 1 failed transaction(s) read and found to move nothing
```

- **The amounts.** Each movement is the change in the custody account's token balance between the transaction's own pre and post balances [T01-T51].
- **Where the list starts.** The first transaction creates the account at 0 [T01].
- **Continuity.** In slot order, every successful transaction's pre balance equals the previous one's post balance. A movement missing from the signature list would break that chain.
- **Invoked programs.**
  - All 42 inflows call the vault program at the top level.
  - All 7 outflows invoke it as an inner instruction under a top-level call to the egress verifier `8Dxp8bfg…GAF`, with the Associated Token and Compute Budget programs.
  - 4 inflows also call `L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95`, a program not named in the repo at `276b64cb`.

Every custody movement (`ledger.csv`, verbatim; `vault_invoked` says whether the vault program is called at the top
level or inside another program's instruction):
```
row,tx_read,slot,block_time_utc,signature,direction,amount_usdc,pre_usdc,post_usdc,top_level_programs,vault_invoked
1,T02,471335610,2026-11-19T12:27:30Z,58uQnAuKgEyn1NchJgsjCrg68EZuDPfvwj1PEsMPiUt1tVrWvSSj49NG5W8j3tRcpxnSuWkTVhUFd7e1bsMELwf8,in,0.100000,0.000000,0.100000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
2,T03,471338458,2026-11-19T12:37:41Z,4oWrrhHcUMZdBuFCSRpw3fEoKLHMDwBp6TFeNdXrEzJmHRsEjjEGC8WdXwUu8m2hjCKpC9Kk6FDmdJcagUT3Uxih,in,0.250000,0.100000,0.350000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
3,T04,471341753,2026-11-19T12:49:34Z,4WYg8a1yueCnKGuCgM822keSuexiYokaC6tXW8Xi98FCRws1jjGozjeEWrDcSQ2vGenuLPeVeRGRYR4Ww4bKMfZw,in,0.050000,0.350000,0.400000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
4,T05,471351092,2026-11-19T13:23:07Z,4GbmybGWK4rLHqz5HVQU1acitWB8wmsFuiYuSn7CXw4GtcHf6XNvSBcvpBJLLtz2F6VKLAREFxfJWC1Dq6meAbpc,in,0.030000,0.400000,0.430000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
5,T06,471354745,2026-11-19T13:36:12Z,bMzTW5NL6uVizGMxLdzvWHpZn2SihALznGGwcnUtUWG9vrWGBZBCS3vXdxQjxRLW4M4kZhMRk9FcsK4AA2vCvUD,in,0.031000,0.430000,0.461000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
6,T07,471383060,2026-11-19T15:17:47Z,MvATuTXysgUNAwxuYfHNixLRShQzqM3jWFcVUKZJK3fU6B5rNrhB1nMpoQWijqc3JotT6C35YfRj6cnepoDkYPt,in,0.032000,0.461000,0.493000,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
7,T08,471384712,2026-11-19T15:23:45Z,3AwsCA4B6uHS7x1Xpuo5NRa6S65smghMSYmaYYGoeYhmKKGmpv8mufrXKoN4zC5DMYJVp8di7YzXrUgGqvbDe1Xu,in,0.032001,0.493000,0.525001,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
8,T09,471385646,2026-11-19T15:27:03Z,3RGDU9vWsVxgaiGezFDm9t82Nah2HvXCftTg76R3NGaSTti7MYC5M8tc8LZqHCUoEXd4ZNdqbD8xh16SJVbhWCpF,in,0.032002,0.525001,0.557003,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
9,T10,471452732,2026-11-19T19:27:56Z,24LeqZXGYprC4vy58oCgXs5M97SSMAPaZtT1MLxeSjGZLDs69MSRMHhMg9bkdmni3q3HeENNhHcnXF3rdTkkfW9f,in,0.020000,0.557003,0.577003,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
10,T11,471454691,2026-11-19T19:34:57Z,56nt3rZtvqjKLsGac6nBvbqkHTgoJnRicwypABiDDMUb1RcrXGAA68cWFXt85tx9Xrfh2he5bbJtaeZQ41sKF5ie,in,0.020001,0.577003,0.597004,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
11,T12,471496497,2026-11-19T22:05:08Z,5or3y8XoBXHhHoGxR3jD9mvEW6sDAUjRywWLAy47yKzTkX2wtiNg6VcX5iJDyxTdYrrAYxFvRhXAapFy4f96ATp7,in,0.020002,0.597004,0.617006,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
12,T13,471498661,2026-11-19T22:12:57Z,ZLAiooxDL23bRYA3Cw3NaqH3jwJhX36VaxGevcNK6FZY6dsXT9Yrfw9efTMUF1VHVWJMikYSSRwP1DKe1aYgF4y,in,0.020003,0.617006,0.637009,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
13,T14,471502220,2026-11-19T22:25:43Z,dqKgxLeYNTMvaR5S1jB4dqvJa2NimJ2KDu8VuJwCW8eiwjeTcPPFLLhUcY7AkBaEgqC1QsZ5HduowZJUduTcsqE,in,0.020005,0.637009,0.657014,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
14,T15,471503769,2026-11-19T22:31:16Z,4UshS9JpcHqVEUaQnAHy7xeCkpHNnPfDkMUgq1yyPk2yZ6RaBuPxnoLgdTxUnGK9NEqJWEFLyuRzAFx8Vhro3kKT,in,0.020006,0.657014,0.677020,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
15,T16,471505929,2026-11-19T22:39:02Z,5ZzVkLt4sCDN3qUZ68RytbBAFeimvnWnRZLDjgM5KavSdDDuGeapeTippG7QbSQXATPV5sjiaPLkbEgEejTWBK4t,in,0.020007,0.677020,0.697027,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
16,T17,471510528,2026-11-19T22:55:30Z,54aDW4bBsCGHLWA5KJaxJKB69J9MdJ1KAd5q1FxjWz4er8CNqXutyjmWFZMCSXirGGrtvhtsTSKsAdGeUWqPLqKY,in,0.020008,0.697027,0.717035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
17,T18,471549258,2026-11-20T01:14:37Z,4Sz1BVy3e1ik9q6w4hMVmQszTJBhvTu2adhoDnzw7tLB8wAmPNEVSbVuTapeoKqBqabNZG61NjgWnSq1cLTSWjLt,in,0.020000,0.717035,0.737035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
18,T19,471558234,2026-11-20T01:46:52Z,5fxddoriArNgBkCyWL26Bk1gKsKQGvPWrGw4RsdWFWqiVxDvY1HGsfq7ae3Y6vpkoWD2Rmnrush2wWXZaNmSLGU8,in,0.020000,0.737035,0.757035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
19,T20,471560352,2026-11-20T01:54:28Z,4p3RmxwSph43JgbfD56NAKdQCQVtcKRwZR2A8qYn9cqcbWT1iLysrC9ZVQ8HZKwDHi2dDCAiy7p4aiDHEHPGZj56,in,0.010000,0.757035,0.767035,11111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
20,T21,471772585,2026-11-20T14:34:49Z,3nNgmW7FnDExVgeJs6owPECsbkXuKDrucP1yShrwYq3BzTTEXtkTgj8maR3zxXYaLFdtwRYU4nNfC7yqUKtFYy3X,in,0.020000,0.767035,0.787035,11111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
21,T22,471868663,2026-11-20T20:19:05Z,2HroguzRWj8g3nMniuCZEFK7jFW7kopLNsXPbo331igi18LXva61CVX6AuAQnCzZr8R77CHXuEcVNdZTiKVKMWvt,in,0.020000,0.787035,0.807035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
22,T24,471871249,2026-11-20T20:28:18Z,SutpgYyG6rNLFfka4GFveLqwhLbzo6p73RS6aPbLt4CajSTnCJk6B8wqbGzpSjokfSXMDTUjg2FFn98AFwdjVGW,in,0.020000,0.807035,0.827035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
23,T25,471936663,2026-11-21T00:23:04Z,jfSs8Hwy9W8CmKKe2U6g4syu3CDiUhYLDA4wrqg2pzgqQjNPMGCNXfu7Bz4oT2Mr4pbydv3kwzpvtw9uUQLcvSe,in,0.020000,0.827035,0.847035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
24,T26,471941894,2026-11-21T00:41:52Z,4K47JDSMMffhcY76xLZLhiAyvDC6grseTuWBn1vDZMqDUsguC3RmX2ZEiaLYhuYVf5UM11vHhyMD1pxKoNmwHu5m,in,5.000000,0.847035,5.847035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
25,T27,471943519,2026-11-21T00:47:39Z,wEiX5BRQmknVugEdcuei5JgDDKXMeToXDcqCT6K5VqQ8wmGhwJnGKqyzAe8WW9adR1KUyg3CNpqMJQqw4643byh,in,0.020000,5.847035,5.867035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
26,T28,471946637,2026-11-21T00:58:51Z,4s1rrueYcAKxXVAWEqG2LBKWSkcR9ubJtU2ZuTXm7VHBUqjiTRFio2u1Sxs6P5oxsZZCxfb6nHQqiyGw6ovJdtvF,in,0.020000,5.867035,5.887035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
27,T29,471949613,2026-11-21T01:09:29Z,2p12y5apav2QR2LgRrSarjmLxTiM9tMFZZs6Nkuhn3XHCBr1Vu7iMrCh6ixn3ymxQKED7jVRAb137T9pKuVEw2mn,in,0.020000,5.887035,5.907035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
28,T30,471950830,2026-11-21T01:13:52Z,No8nyUTRy3GfL1sCmrQxe7cxGTJTDRSJk4yp64qxxk8qJs4gvNz6tRy2fgPj3R65PFLxQeCRhGBjj6WRSBKfE3i,in,0.020000,5.907035,5.927035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
29,T31,471953855,2026-11-21T01:24:45Z,5jNh7SNFX4qC2gg3m6dZWRPvxWqdkiD51HWZXss1ZoYkoEwGECXhWHLGjtchDQdLeWgVTUHCsSCbRuM4qv4E337h,in,0.020000,5.927035,5.947035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
30,T32,472233780,2026-11-21T18:07:56Z,y8jj1hDx46y6pMDR5sp6PEtCy7A1UbTW3MQ6Jbm5mtvuxc1JUNaU15nL93BYnteEKP7eLPy62xEhuAQHmXZmH65,in,0.020000,5.947035,5.967035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
31,T33,472247810,2026-11-21T18:58:23Z,4pAoEwJBdRPQaZApFDpgX3wvqetGwGH5PMSd5TgMbDmbNUuA21qDyva1J8GjogsUh1FPGBq59H7DQx4gnSJKHQDE,in,0.020000,5.967035,5.987035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
32,T34,472271164,2026-11-21T20:21:59Z,4FB48GMEb2z8MDyGiBTFPUP4P4ZU4MCnvuoFSEGf9i2fcz9uR9e8Tb54xZGK3xRS6AUjs6qjfTzKzb9EQS7gJMoz,in,0.020000,5.987035,6.007035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
33,T35,472293095,2026-11-21T21:40:27Z,e5LnxwocepxENpNaQV6zS6uzG98fWphiPHHCQSGAVphz4uPZmctToiUy98ez5pp4f1D8jdfFsAdgu8izRsDoyVS,in,0.020000,6.007035,6.027035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
34,T36,472734635,2026-11-23T00:02:49Z,2QjcRwHoAYVFXg3eycRyH5jKhsbL1C3RjyMkZfnhRVqHBKRe69UecAvajf3phEadbRMJUrkkxu9SnPus2JyQSxF,in,0.020000,6.027035,6.047035,11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
35,T37,472740027,2026-11-23T00:22:10Z,WPYypZ7L9S9Gk5eQTR3Qi7W5LEcK5CAKEXgkoDTvpoajDKnhZKh7vdRqA6yLdeHA2fD2eMTUVueQUoKxPAmotUv,in,1.610000,6.047035,7.657035,ComputeBudget111111111111111111111111111111 L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
36,T38,473106126,2026-11-23T22:14:26Z,3WHB6tfBmC5nPDpSMKGJDrBDJT62b4hZa9Jw6qBTeaCUEQuk4BWKeXhKYzPdtqHKavdbQsb7WZ9qYAkMWwhPSx9n,out,0.020000,7.657035,7.637035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
37,T39,473119220,2026-11-23T23:01:22Z,531UMzn8XpzaBcNBWuGVW4NHCUJyttViyLzdoGknhyVMte5UvvmvBSPYTfZqZJZEhYS8YxNmRgtvLegPg1s7L1bx,out,0.500000,7.637035,7.137035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
38,T40,473131710,2026-11-23T23:45:58Z,6ot6ReSL4zM2n37oVeEwqCYuGf31zV3Wu4cdv3ZbzjUB6s11KubR1cYGQtpe6w5pHV6Ts2qvSfaypzwTpxSECD8,out,0.150000,7.137035,6.987035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
39,T41,473153123,2026-11-24T01:02:48Z,GgQx2DHUSZZ4y1LFVCgnE7FeieE6V6vJuHJjRaiwgLiPYQoWYW8BLHGqYMugAR3HnimEhK4AkWUx9GKTej1MUCU,in,0.050000,6.987035,7.037035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
40,T42,473279818,2026-11-24T08:36:52Z,52JAS15acywtLBPNqtfW3aJb65n75C74xyXpMoEMvCBekWXgMKGA8RZ7fND75frr7opoRiKPV5RV6mQjgyzX3kjc,in,0.050000,7.037035,7.087035,ComputeBudget111111111111111111111111111111 L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
41,T43,473411503,2026-11-24T16:28:55Z,55oxt39X43yT4nnHJCzPK8SbZ11VsXWyRkMvbkRUf2h79S8QRad2TiwWajTNDEPk7WZAJJp11q429tQbAVjynLmW,in,3.000000,7.087035,10.087035,ComputeBudget111111111111111111111111111111 L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
42,T44,473438585,2026-11-24T18:05:55Z,2FPtYZCcUD4k8KK1GK2oCYnDU4fYEYX469WY7eYjiBDXYdQNHSDCMYBSnvPLXzcBQKefBsdf1VRgSNzejC9otV36,in,0.350000,10.087035,10.437035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
43,T45,473460911,2026-11-24T19:25:58Z,4oWaSF2eSrGJjqV1NspmwszNxHFLYyGFvxZjFvXoL27GhT6thFYmsN1ixnnvhzn1dnQkudkGZTiTvSvNwBr5LY2X,out,0.300000,10.437035,10.137035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
44,T46,473478876,2026-11-24T20:30:19Z,2Rnnvf5acc6Vk74YFiihhhkiixJyvry5j4KMWeUrzDG7qmBwgqbtPMhty7jwGWMV6wZHsqhWQXQhCv1skrPzZqFH,out,0.300000,10.137035,9.837035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
45,T47,473489695,2026-11-24T21:09:04Z,8XXzNq8eV7tRo24wa8h7jE3WBAXBd2o9M9ucyy691eUbirUNZh1qeuMKiWSnGN6ZhhBxoZqyUtZCKnhLuNfEufF,out,4.000000,9.837035,5.837035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
46,T48,473713299,2026-11-25T10:29:43Z,3UcHrsNwLpRVcL7SBnHZcDrM4TBn9zpU58okZ26h89XS5wVPuibgcAW7oQL1v29miDFVv7nQu1JEVU96uy56DeUC,in,0.300000,5.837035,6.137035,ComputeBudget111111111111111111111111111111 L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
47,T49,473715672,2026-11-25T10:38:12Z,4NJjoVB55o2Ar7ospthZ8Emmg1RCoJZnitziThJNE8ZeLvwisBQ7kd2XphxH171DvgZNWjF47QwaW5i2Fd5GsGtc,out,0.300000,6.137035,5.837035,ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF,inner
48,T50,473947118,2026-11-26T00:28:10Z,46kdr5ETeQ1V2qLdPuFuqbt6vuxLeQ4CJB46Da4rpr6dcRewPpvXTnJ1J71bdpdXKH19veB8DUiZP1owTQnTsrNP,in,0.300000,5.837035,6.137035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
49,T51,473995808,2026-11-26T03:22:35Z,Sm1Mo4BPRfbRHsvb5VGT8CimPq3uHtFn1Fg3de1AwAzhhJRKxPVQ9jzmo55NYPqSGtna5tr8zpTGpnrvhEuHPsx,in,0.300000,6.137035,6.437035,GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G,top level
```

## Limitations

- **One RPC backend.** `https://api.mainnet.solana.com` returned the same 51 signatures in the same order; it is not counted as independent. Keyless endpoints that refused:
  - `solana-rpc.publicnode.com`: TLS error from here;
  - `solana.drpc.org`: HTTP 400;
  - `rpc.ankr.com/solana`: 403, key required;
  - `solana.api.onfinality.io/public`: 429;
  - `endpoints.omniatech.io`: 521;
  - `solana-mainnet.public.blastapi.io`: DNS failure.

  The continuity chain is this note's check on completeness from that one source.
- **A failed transaction.** One transaction to the custody account failed [T23]. It is in the archive and moved nothing.
- **Scope.** Proof validity and the PFTL side are out of scope, and the programs were not rebuilt from source.
- **Derived addresses.** The config and custody addresses are taken from the map (L94). Their derivation from the seeds `config` and `custody` was not recomputed.
- **Another recorder.** `docs/review/solana-live-history/task-m-orders.md` L6 names a different recorder address. This note reads the one in the audit map (L44) and did not examine the other.
- **One slot.** Solana RPC serves account state at the current slot only, so a rerun with `--live` reads a later slot. Transactions are final and do not change.

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes && cd crypto-rates-notes/2026-12-19-pfusdc-solana-reread
python3 -I solana_reread.py          # offline, from the committed archives
python3 -I solana_reread.py --live   # re-reads from the keyless public Solana RPC at a new finalized slot
```

The CI workflow `.github/workflows/solana-reread.yml` runs the offline rebuild and checks each output's sha256.
