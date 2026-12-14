#!/usr/bin/env python3
"""Re-derive the two NEAR deposit brackets used by a666_hedge_carry.py.

Bisects the reserve's staked balance in astro-stakers.poolv1.near (archival get_account) to find
  1. the first block with a nonzero stake (the book opens): between a block with 0 and a block with stake, and
  2. the main deposit: the first block above 100 NEAR, between the 3 NEAR test deposit and the full stake.
Every raw response is appended to bisection_log.jsonl. Keyless; the archival nodes throttle, so it paces itself.
Python 3.9+, standard library only.
"""
import base64
import json
import sys
import time
import urllib.request

NODES = ["https://archival-rpc.mainnet.fastnear.com", "https://archival-rpc.mainnet.near.org"]
POOL = "astro-stakers.poolv1.near"
ACCOUNT = "eed15bedebb4ac46d1528187a8c2f00aa59b441398d3e346c44eb2dcb2fc1d9a"
NEAR = 10 ** 24


def post(body, log):
    for attempt in range(20):
        node = NODES[attempt % 2]
        try:
            req = urllib.request.Request(node, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "User-Agent": "crypto-rates-notes research script (python urllib)"})
            resp = json.loads(urllib.request.urlopen(req, timeout=60).read())
            if "result" in resp or "error" in resp:
                log.write(json.dumps({"node": node, "body": body, "response": resp}) + "\n")
                log.flush()
                return resp
        except Exception:
            pass
        time.sleep(20 + 15 * attempt)
    raise SystemExit("the archival nodes did not answer")


def staked(height, log):
    args = base64.b64encode(json.dumps({"account_id": ACCOUNT}, separators=(",", ":")).encode()).decode()
    r = post({"jsonrpc": "2.0", "id": 1, "method": "query",
              "params": {"request_type": "call_function", "block_id": height, "account_id": POOL,
                         "method_name": "get_account", "args_base64": args}}, log)
    res = r.get("result", {})
    if "error" in r or "result" not in res:
        return None          # a skipped height
    return int(json.loads(bytes(res["result"]).decode())["staked_balance"])


def bisect(lo, hi, above, log):
    """lo: a block where staked <= above; hi: a block where staked > above. Returns the adjacent pair."""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        s = staked(mid, log)
        if s is None:
            mid += 1
            s = staked(mid, log)
        print(mid, s, flush=True)
        if s is not None and s > above:
            hi = mid
        else:
            lo = mid
        time.sleep(12)
    return lo, hi


def main():
    with open("bisection_log.jsonl", "a", encoding="utf-8", newline="\n") as log:
        # 201054573 (about Jun 2): 0 staked; 203654573 (about Jun 20): 4,858 NEAR staked
        lo, hi = bisect(201054573, 203654573, 0, log)
        print("first nonzero stake:", hi, "(last zero:", lo, ")")
        lo2, hi2 = bisect(hi, 203654573, 100 * NEAR, log)
        print("main deposit, first block above 100 NEAR:", hi2, "(last at or below:", lo2, ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
