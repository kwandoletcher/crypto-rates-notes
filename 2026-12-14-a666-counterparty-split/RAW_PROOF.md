# Raw proof: A666 epochs 7 and 8, every leg but Monero (0.20%) re-derived to the unit from keyless public reads; 62.80% of gross sits in one Hyperliquid account

USD e8 atoms throughout. "L" means a line of `reads_a666.json` (raw responses, one per line). The leg files are in `inputs/`, byte for byte from postfiatl1v2 db159c4.

**The card's split (epoch 8):** 33.32% publicly rechecked (Aave, EVM spot, NEAR) and 66.68% venue- or custodian-attested (Hyperliquid, Solana, Monero). Epoch 7 is 33.20% and 66.80%.

The recheck tiers refine that split:
- **Tier A:** a direct state read at the checkpoint, 33.32%.
- **Tier B:** an on-chain reader output reproduced to the unit, 66.48%. Hyperliquid's values are venue-reported by the HyperCore precompiles. Solana's lamports come from the leg-file payload, hash-bound on chain.
- **Monero:** 0.20%, partial.

**1. Hyperliquid, 62.80% (epoch 8, L39) and 62.92% (epoch 7, L17).** `eth_getBlockReceipts` on rpc.hyperliquid.xyz/evm, in blocks whose hashes equal the checkpoints.

| | Epoch 8 | Epoch 7 |
|---|---|---|
| Block | 42138107 | 42133747 |
| Transaction | 0xc8ba8381…8651 | 0xf7b179a2…87f4 |
| Log topic1 = keccak256(payload ‖ salt) | 0x80e29286…a41a | 0x0b820dad…2e33 |
| Event word 0 (ms), equal to the checkpoint time | 0x19fc435ec00 | 0x19fc3f47a18 |
| Account value (e6) | 9,303,620,301 | 9,298,720,992 |
| XMR1 price (e8) | 36,407,800,000 | 36,467,000,000 |
| Gross = account value × 100 + floor(2,377,334,700 × price / 10^8) | 930,362,030,100 + 865,535,262,906 = **1,795,897,293,006** | 929,872,099,200 + 866,942,645,049 = **1,796,814,744,249** |

- Both logs come from reader 0xddb4ed1e…a2cb with topic0 = keccak256("HyperCoreSnapshot(bytes32,uint64,bytes)"). Both payloads give account 0x1455bd7f…d8c0, the reserve owner.
- Both gross figures equal the published `gross_assets`.
- At epoch 8 the five short perps (ETH, SOL, NEAR, HYPE, XMR) sum to ntl_pos 22,296,061,569 e6.

Replay. Use 0x282f9fb for epoch 8 or 0x282e8f3 for epoch 7; it prints account value, withdrawable and the (token, total, price) rows:
```
curl -s https://rpc.hyperliquid.xyz/evm -H 'content-type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_getBlockReceipts","params":["0x282f9fb"]}' | python3 -c "import json,sys;l=[l for x in json.load(sys.stdin)['result'] for l in x['logs'] if l['address'].lower()=='0xddb4ed1edf1f0d81f7531cddb27810080601a2cb'][0];d=bytes.fromhex(l['data'][2:]);p=d[96:96+int.from_bytes(d[64:96],'big')];w=lambda o:int.from_bytes(p[o:o+32],'big');s=w(224);print(w(32),w(160),[(w(s+32+160*i),w(s+64+160*i),w(s+160+160*i)) for i in range(w(s))])"
```

**2. Solana, 3.68% (L44, L45).**
- `getTransaction(4NZ71xeo…Mu6PY)`: slot 436837482, `err` null, returnData `Xl8RMuJbE5fmsgIxQ9A3UFLvytBbuEnCiOG23r1D3G4=` from Gp2oTn6V…PF36. That equals base64(sha256(`reader_payload`)) in `inputs/epoch-8/solana-stake.json`.
- The payload gives 3 × 4,833,000,000 lamports, deactivated at epoch 985 (the reader epoch is 1011), so liquid.
- SOL/USD (L45) = 0x1b11307fd = 7,265,781,757, so floor(14,499,000,000 × 7,265,781,757 / 10^9) = **105,346,569,694**.

**3. Tier A, 952,909,159,388.**
- **Aave (L30):** `getUserAccountData`. Word 0 = 0xd25a6458c = **56,466,228,620**; word 1 = 0x4adc0d853 = **20,094,965,843** (the only liability).
- **EVM spot:**
  - balances: L32 0x405831bc6d99614 wei; L33 USDC 0x50433a3; L34 0x13bde370b488c0 wei; L35 0;
  - prices: L36 ETH/USD 0x2bc353cc64; L37 USDC/USD 0x5f59aa4;
  - floored per position: **63,926,683,144**.
- **NEAR (L41, L43):** staked 4,885,632,639,079,020,712,717,133,038 yocto × 0xa281c8e (170,400,910) / 10^24 = **832,516,247,624**.

**4. Sums.**
- The six legs total **2,859,789,254,961**, the epoch-8 `gross_assets` in `expected-results.json`.
- Inside Hyperliquid: margin 930,362,030,100 (32.53%) and XMR1 865,535,262,906 (30.27%). XMR1 is labelled "XMR - Wagyu.xyz" in spotMeta, and its redemption path is not verified.
- The HYPE short, 7,128 × 524,850 × 100 = 374,113,080,000 (13.08%), is unhedged within the six legs.

**5. Monero, partial.**
- The head 3731575 hash matches (L46). The reserve tx is in pinned block 3694232 (L25, L26), and its key image is unspent now (L27).
- XMR/USD on Optimism (L47) = 36,553,759,000.
- The amount is not decoded: that needs ed25519.

**6. Runs.** The offline replay prints "96 PASS, 0 FAIL", and the tests give "Ran 16 tests", "OK". `clean_clone_rerun.txt` records a fresh clone reproducing both.
