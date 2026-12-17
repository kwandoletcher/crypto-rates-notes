"""Read symbol() and decimals() of the venue tokens at one pinned block (keyless, one node)."""
import json
import urllib.request

NODE = "https://gateway.tenderly.co/public/mainnet"
BLOCK = 26646750
TOKENS = {
    "wA666": "0xee4c92edb03efdd9b519339edc19ad70c69a9be5",
    "a651": "0x1e55EDa7ce0788E8b624456C4d401A33bD83b62e",
}


def call(to, data):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": to, "data": data}, hex(BLOCK)]}).encode()
    req = urllib.request.Request(NODE, data=body, headers={
        "Content-Type": "application/json", "User-Agent": "venue-token-reads/1 (read-only)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())["result"]


for name, address in TOKENS.items():
    dec = call(address, "0x313ce567")
    sym = call(address, "0x95d89b41")
    raw = bytes.fromhex(sym[2:])
    text = raw[64:64 + int.from_bytes(raw[32:64], "big")].decode() if len(raw) >= 96 else "?"
    print(f"{name} {address} block {BLOCK} decimals() {dec} = {int(dec, 16)}; symbol() = {text}")
