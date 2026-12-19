# pfUSDC vault flow ledger: raw proof for the reconciliation, the handoff rows and A4

Commit A: https://github.com/kwandoletcher/crypto-rates-notes/commit/5ba07196ed4ba51755122d8199cb91fbb5cb4cd9
Jobs JSON of run 50448647306 on A (keyless): https://api.github.com/repos/kwandoletcher/crypto-rates-notes/actions/runs/50448647306/jobs

## CI run 50448647306, step names and conclusions verbatim from the jobs JSON, layout condensed (steps 3-10)
Each step reruns or checks the offline rebuild and fails unless the assertion in its name holds.
```
"head_sha": "5ba07196ed4ba51755122d8199cb91fbb5cb4cd9", "conclusion": "success", "completed_at": "2026-12-19T05:24:44Z"
3  "python3 and the commit under test"  success
4  "offline rebuild, no network (34 PASS / 0 FAIL)"  success
5  "run output identical to the committed run_output.txt"  success
6  "ledger.csv sha256 30396f0e28654e897d4291ed9be87789e3e4d0742f80d6a8c6c666b62ea96360"  success
7  "reconciliation.txt sha256 99063d46c4f8db77907f479fae5b319eded09fd2e5888372575ffd03e8f11ca9"  success
8  "in 17 / out 9; net 452612524 == balanceOf == totalObligations at 26661974"  success
9  "9 of 9 outflows via withdrawWithProof"  success
10  "A4: checker pins keccak256(postfiat-wan-devnet-2), route epoch 10, genesis and route profile as PUSH32 immutables"  success
```

## Reconciliation at pinned finalized block 26661974 (0x196d456), hash 0x8bd5fbf052369c0565be278fcc89a93980e3a43ce816248fdc79838b58091c5e
reconciliation.txt L6-L8:
```
net: 452612524 atoms (452.612524 USDC)
balanceOf(vault) at 26661974: 452612524 atoms; unexplained difference: 0 atoms
totalObligations() at 26661974: 452612524 atoms; unexplained difference: 0 atoms
```
balanceOf(vault) on USDC [K06], raw result and replay:
```
0x000000000000000000000000000000000000000000000000000000001afa51ac  = 452612524 atoms
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"id":1,"jsonrpc":"2.0","method":"eth_call","params":[{"data":"0x70a08231000000000000000000000000e7a432a28b20621a70e845c7f202004cf98e7a2c","to":"0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"},"0x196d456"]}'
```
totalObligations() on the vault [K07]:
```
0x000000000000000000000000000000000000000000000000000000001afa51ac  = 452612524 atoms
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"id":1,"jsonrpc":"2.0","method":"eth_call","params":[{"data":"0xfbe1f9eb","to":"0xe7a432a28b20621a70e845c7f202004cf98e7a2c"},"0x196d456"]}'
```

## The handoff's three withdrawals (L108-L110), raw USDC Transfer logs [K05]
topic0 = Transfer, topic1 = the vault, topic2 = 0xf77b...f7e1 ("Operator wallet (Ethereum)", handoff L77). Each transaction calls withdrawWithProof (selector 0xb8e3ec32) on the vault [T].
```
block 26429177 tx 0xcc9cb36bb55e7a97524205d173b126162d93dc61ea18d2113a04b4d7b1f9c86b logIndex 471 data 0x000000000000000000000000000000000000000000000000000000000007a120 = 500000 atoms
block 26429211 tx 0x4bf76a06a761214302a74e0a2d097a9740ed021c685b591fa0e0361ad8665800 logIndex 733 data 0x000000000000000000000000000000000000000000000000000000000003d090 = 250000 atoms
block 26430718 tx 0x21bbaf84293965d73644a7700941ff3e9969862afc7e010f3b74f768a2bf718b logIndex 1044 data 0x000000000000000000000000000000000000000000000000000000000003d090 = 250000 atoms
```

## The largest outflow, raw USDC Transfer log [K05]
topic2 = 0x1455...d8c0, the vault's `owner()` [K10]. The largest outflow, a verified proof withdrawal at PFTL height 2272.
```
block 26579485 tx 0x710747c57956b67c6a6e9d8353ab576b3de8f5b9478edfe3b8f4e35254a22080 logIndex 133 data 0x000000000000000000000000000000000000000000000000000000012a72d4ce = 5007135950 atoms
```

## A4: the chain id is a PUSH32 immutable in the checker's deployed code
pftlChainIdHash() at the pin [G01] = 0xe61f64cfb4299057c29b1c1dbf031c81beeb1b016878f4a087824eaa14c2cc00 = keccak256("postfiat-wan-devnet-2"). In eth_getCode of the checker at the pin [C01] (11319 bytes), byte 548 is 0x7f (PUSH32) and bytes 549-580 are that hash:
```
code[548:581] = 0x7fe61f64cfb4299057c29b1c1dbf031c81beeb1b016878f4a087824eaa14c2cc00
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"id":1,"jsonrpc":"2.0","method":"eth_getCode","params":["0xc398a26bd997168c3c966763b0a97829d14db655","0x196d456"]}' | python3 -c "import json,sys; c=json.load(sys.stdin)['result']; print(c[2+2*548:2+2*581])"
```
The other pins, as PUSH32 byte offsets: genesis 1062/5720/9142, route epoch 10 at 927/6002, route profile 857/5911 (run_output.txt). All four equal ops/withdraw/fixtures/audit.json L67-L72 at 276b64cb.
