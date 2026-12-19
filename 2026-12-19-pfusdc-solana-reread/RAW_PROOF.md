# Solana pfUSDC re-read: raw proof for the verifier code, two movements, the config and the reconciliation

Run 50452114284 on commit A (672d9e6dbf118967bce6f99ef596859229c81566); its keyless jobs JSON is the evidence URL.

## CI run 50452114284, step names and conclusions verbatim from the jobs JSON, layout condensed (steps 3-11)
```
"head_sha": "672d9e6dbf118967bce6f99ef596859229c81566", "conclusion": "success", "completed_at": "2026-12-19T06:03:12Z"
3  "python3 and the commit under test"  success
4  "offline rebuild, no network (23 PASS / 0 FAIL)"  success
5  "run output identical to the committed run_output.txt"  success
6  "programs.csv sha256 ea0d08fca20d8e3ee27cf0690379081a29e0f9499a2b8cb9c4bb5bc41f67315b"  success
7  "ledger.csv sha256 871dec9844616e0b79ccbe7bb90709fc53ea6d2975fe38a46c855438970926e8"  success
8  "reconciliation.txt sha256 b709dc54dc09dec2eac5849aeb38533d3b761b75e67be335c77dba4eedde6039"  success
9  "vault 75371e9a and recorder d6400718 = map table; egress verifier 3406becc = map 24 Nov note"  success
10  "49 movements (42 in / 7 out); net 6437035 == custody balance at 483294168; unexplained delta 0 atoms; 0 continuity breaks"  success
11  "7 of 7 outflows invoke the vault program"  success
```

## Reconciliation at finalized slot 483294168 (reconciliation.txt L4-L7)
```
in: 12007035 atoms (12.007035 USDC)
out: 5570000 atoms (5.570000 USDC)
net: 6437035 atoms (6.437035 USDC)
custody balance at 483294168: 6437035 atoms; unexplained delta: 0 atoms
```

## Egress verifier ProgramData `D7YLTGrEHo3aLeREBtX5ZBXwSaWKyndPXzuJYQ5HDFmN` [K02]
Header bytes 4-11 (last deploy slot, little-endian) = 0xe604381c00000000 = 473433318; byte 12 = 0x01 (authority set); bytes 13-44 = 4JJEuaYtJvgtMVixTbXfppHJPh6tcU5g7g7UtkvxK3sB. Code = every byte after the 45-byte header (map L39): 127168 bytes.
```
sha256(code)          = 3406becc6db7ba7c250f8db55dc43965656093bb4ceb3e330d2f452edd465fdf
sha256(code[:123152]) = 4091ee16db29154e7aae642b637320c0a0d0cdee110da88d07416ab7b1c15b21   bytes 123152.. all zero: True
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getAccountInfo","params":["D7YLTGrEHo3aLeREBtX5ZBXwSaWKyndPXzuJYQ5HDFmN",{"encoding":"base64","commitment":"finalized"}]}' | python3 -c "import json,sys,base64,hashlib; d=base64.b64decode(json.load(sys.stdin)['result']['value']['data'][0]); c=d[45:]; print(int.from_bytes(d[4:12],'little'), hashlib.sha256(c).hexdigest(), hashlib.sha256(c[:123152]).hexdigest())"
```

## Config `JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG` bytes 0-63 [K02]
```
0xc6fa7af3bedbad3a3d65f36aabc97431b1bbe4c2d2f6e0e47ca60203452f5d61  = mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v (map L94)
0xe34b1b03a04b54eab4fbc229c3bc75051ed8ce7374939c968e44c04050370628  = route binding (map L194)
```

## The largest outflow: ledger row 45 [T47]
slot 473489695, signature 8XXzNq8eV7tRo24wa8h7jE3WBAXBd2o9M9ucyy691eUbirUNZh1qeuMKiWSnGN6ZhhBxoZqyUtZCKnhLuNfEufF, custody at account index 3:
```
preTokenBalances  {"accountIndex":3,"mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","owner":"JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG","amount":"9837035"}
postTokenBalances {"accountIndex":3,"mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","owner":"JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG","amount":"5837035"}
top-level programs: ComputeBudget111111111111111111111111111111 ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL 8Dxp8bfgEh6ankapfBdkTds5cebqrtPdFxpZSP6JsGAF
vault program GFkpeTib...: inner instruction under top-level index 2
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["8XXzNq8eV7tRo24wa8h7jE3WBAXBd2o9M9ucyy691eUbirUNZh1qeuMKiWSnGN6ZhhBxoZqyUtZCKnhLuNfEufF",{"encoding":"jsonParsed","maxSupportedTransactionVersion":0}]}'
```

## The largest inflow: ledger row 24 [T26]
slot 471941894, signature 4K47JDSMMffhcY76xLZLhiAyvDC6grseTuWBn1vDZMqDUsguC3RmX2ZEiaLYhuYVf5UM11vHhyMD1pxKoNmwHu5m, custody at account index 4:
```
preTokenBalances  {"accountIndex":4,"mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","owner":"JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG","amount":"847035"}
postTokenBalances {"accountIndex":4,"mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","owner":"JByQZxACTnFXQDGLBUKAfTysSuqtpoLHoAWqUh4ri6WG","amount":"5847035"}
top-level programs: 11111111111111111111111111111111 ComputeBudget111111111111111111111111111111 GFkpeTibgdRAAAndgUMYsJnSTck91tUbrpuWBWan6z1G
vault program GFkpeTib...: top level
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["4K47JDSMMffhcY76xLZLhiAyvDC6grseTuWBn1vDZMqDUsguC3RmX2ZEiaLYhuYVf5UM11vHhyMD1pxKoNmwHu5m",{"encoding":"jsonParsed","maxSupportedTransactionVersion":0}]}'
```
