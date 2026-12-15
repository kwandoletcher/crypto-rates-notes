import json, urllib.request, time, collections
N = "https://gateway.tenderly.co/public/mainnet"
def rpc(m, p):
    for i in range(4):
        try:
            r = urllib.request.Request(N, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(),
                                       headers={"Content-Type": "application/json", "User-Agent": "probe"})
            j = json.loads(urllib.request.urlopen(r, timeout=90).read())
            return j
        except Exception as e:
            time.sleep(2 + 2 * i)
    return {"error": "exc"}
T = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
Z = "0x" + "0" * 64
toks = {"OUSG": ("0x1b19c19393e2d034d8ff31ff34c81252fcbbee92", 18), "USTB": ("0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e", 6),
        "USYC": ("0x136471a34f6ef19fe571effc1ca711fdb8e49f2b", 6), "BUIDL": ("0x7712c34205737192402172409a8f7ccef8aa2aec", 6)}
# close block: last block with ts <= 2026-12-14 21:00:00 UTC
CL = 1797282000
def ts(b):
    return int(rpc("eth_getBlockByNumber", [hex(b), False])["result"]["timestamp"], 16)
head = int(rpc("eth_blockNumber", [])["result"], 16)
lo, hi = head - 3000, head
while lo < hi:
    mid = (lo + hi + 1) // 2
    time.sleep(0.5)
    if ts(mid) <= CL: lo = mid
    else: hi = mid - 1
close = lo
print("close block", close, ts(close), "next", ts(close + 1))
start = close - 200000
for k, (a, d) in toks.items():
    time.sleep(0.7)
    sup = int(rpc("eth_call", [{"to": a, "data": "0x18160ddd"}, hex(close)])["result"], 16) / 10 ** d
    print("==", k, "supply at close", round(sup, 2))
    for lab, topics, idx in (("mint", [T, Z], 2), ("burn", [T, None, Z], 1)):
        time.sleep(0.7)
        j = rpc("eth_getLogs", [{"address": a, "fromBlock": hex(start), "toBlock": hex(close), "topics": topics}])
        if "error" in j:
            print(k, lab, "ERR", j["error"]); continue
        L = j["result"]
        by = collections.Counter(); cnt = collections.Counter(); sizes = []
        for x in L:
            v = int(x["data"], 16) / 10 ** d if len(x["data"]) > 2 else 0
            cp = "0x" + x["topics"][idx][26:]
            by[cp] += v; cnt[cp] += 1; sizes.append(v)
        sizes.sort()
        tot = sum(sizes)
        print(" ", lab, len(L), "logs total", round(tot, 2), "| pct of supply", round(100 * tot / sup, 2),
              "| median", round(sizes[len(sizes) // 2], 2) if sizes else None, "max", round(sizes[-1], 2) if sizes else None,
              "| counterparties", len(by))
        for cp, v in by.most_common(4):
            print("     ", cp, cnt[cp], "logs", round(v, 2), f"{100 * v / tot:.1f}%")
# one-year-back chunk test
time.sleep(1)
a = toks["USYC"][0]
j = rpc("eth_getLogs", [{"address": a, "fromBlock": hex(close - 2600000), "toBlock": hex(close - 2400000), "topics": [T, Z]}])
print("year-back USYC mint chunk:", ("ERR " + str(j["error"])) if "error" in j else len(j["result"]))
