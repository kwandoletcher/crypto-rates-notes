#!/usr/bin/env python3
"""A666 NAVCoin counterparty-exposure split: which share of the proven reserve an outsider can re-read from public
chains, and where the assets sit.

For epochs 7 and 8 of postfiatl1v2's nav-reserve-proof qualification a666-public-successor-20260802 (commit db159c4),
the script re-derives each leg's published gross_assets and total_liabilities (USD e8 atoms) from keyless public reads
at the leg's own checkpoint. It then splits gross assets two ways: by how an outsider can recheck each leg (recheck
tier) and by where the assets sit (counterparty location).

  python a666_exposure_split.py
      replays the archived reads in reads_a666.json against the committed leg files in inputs/; no network
  python a666_exposure_split.py --fetch
      re-reads every public source (EVM archive nodes, HyperEVM, Solana, NEAR archival, a Monero daemon) and rewrites
      reads_a666.json
  python a666_exposure_split.py --download-legs
      re-downloads the twelve leg files from postfiatl1v2 at db159c4 into inputs/ (sha256 printed)

Python 3.9+, standard library only, no API keys. Exit code 1 if any check fails.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.request

L1V2_COMMIT = "db159c4e1ab2c84f4ade3bad07a0671ba6effac1"
QUAL = "tools/nav-reserve-proof/qualifications/a666-public-successor-20260802"
RAW_BASE = f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{L1V2_COMMIT}/{QUAL}"
LEGS = ["aave-arbitrum", "ethereum-spot", "hyperliquid", "near-stake", "solana-stake", "xmr-reserve"]
EPOCHS = (7, 8)
NODES = {
    "eip155:1": "https://gateway.tenderly.co/public/mainnet",
    "eip155:10": "https://mainnet.optimism.io",
    "eip155:42161": "https://arbitrum-one.public.blastapi.io",
    "eip155:999": "https://rpc.hyperliquid.xyz/evm",
    "solana:mainnet": "https://api.mainnet-beta.solana.com",
    "near:mainnet": ["https://archival-rpc.mainnet.near.org", "https://archival-rpc.mainnet.fastnear.com"],
    "monero:mainnet": "https://xmr-node.cakewallet.com:18081",
    "hyperliquid:info": "https://api.hyperliquid.xyz/info",
}
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
HL_EVENT = b"HyperCoreSnapshot(bytes32,uint64,bytes)"
SOL_MAGIC = b"PFSNAP01"
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

# Recheck tiers and counterparty locations (labels used in the report)
TIER_DIRECT = "A. direct state read at the checkpoint"
TIER_READER = "B. on-chain reader output, reproduced to the unit"
TIER_PARTIAL = "C. partly rechecked (amount not decoded)"
CARD_CLASS = {"aave-arbitrum": "publicly rechecked", "ethereum-spot": "publicly rechecked",
              "near-stake": "publicly rechecked", "hyperliquid": "venue-attested",
              "solana-stake": "custodian-attested", "xmr-reserve": "custodian-attested"}
LOCATION = {"hyperliquid": "Hyperliquid exchange account (HyperCore margin and spot)",
            "near-stake": "NEAR staking pool astro-stakers.poolv1.near",
            "solana-stake": "Solana stake accounts (3, deactivated at epoch 985: liquid SOL, no validator exposure)",
            "ethereum-spot": "self-custody wallet (Ethereum and Arbitrum)",
            "xmr-reserve": "self-custody wallet (Monero)",
            "aave-arbitrum": "Aave v3 pool on Arbitrum (collateral; the USDC debt is the only liability)"}

# ---------------------------------------------------------------- keccak-256 (event topics, selectors, commitments)
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def keccak256(data):
    rate = 136
    p = bytearray(data) + b"\x01"
    p += b"\x00" * ((-len(p)) % rate)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        for rc in _RC:
            c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
            a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
            a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            a[0][0] ^= rc
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def sel(signature):
    return "0x" + keccak256(signature.encode()).hex()[:8]


# ---------------------------------------------------------------- small codecs
def b58encode(raw):
    raw = bytes(raw)
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + s


def b58decode(s):
    n = 0
    for ch in s:
        n = n * 58 + B58.index(ch)
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * (len(s) - len(s.lstrip("1"))) + body


def word(data, offset):
    return int.from_bytes(data[offset:offset + 32], "big")


def signed(v, bits=256):
    return v - (1 << bits) if v >= 1 << (bits - 1) else v


def chainlink_answer(raw_hex):
    """latestRoundData() returns (roundId, answer, startedAt, updatedAt, answeredInRound); answer is word 1."""
    data = bytes.fromhex(raw_hex[2:])
    return signed(word(data, 32)), word(data, 96)


def value_floor(quantity, price_e8, quantity_decimals):
    """USD e8 atoms = floor(quantity x price_e8 / 10^quantity_decimals) (the kit's token_units_to_usd_e8_floor)."""
    return quantity * price_e8 // 10 ** quantity_decimals


# ---------------------------------------------------------------- Hyperliquid reader payload (kit: hyperliquid_receipt.rs)
def hl_decode_event(data):
    """Event data = abi.encode(uint64 block_time_ms, bytes payload)."""
    block_time_ms = word(data, 0)
    off = word(data, 32)
    if off != 64:
        raise ValueError("unexpected ABI offset in HyperCoreSnapshot data")
    length = word(data, off)
    return block_time_ms, data[off + 32:off + 32 + length]


def hl_decode_payload(p):
    head = 8 * 32
    out = {"account": "0x" + p[12:32].hex(), "account_value_e6": signed(word(p, 32)), "margin_used_e6": word(p, 64),
           "ntl_pos_e6": word(p, 96), "raw_usd_e6": signed(word(p, 128)), "withdrawable_e6": word(p, 160)}
    po, so = word(p, 192), word(p, 224)
    if po < head or so < head:
        raise ValueError("bad payload offsets")
    out["perps"] = [{"perp": word(p, po + 32 + 96 * i), "szi": signed(word(p, po + 64 + 96 * i)),
                     "mark_px": word(p, po + 96 + 96 * i)} for i in range(word(p, po))]
    out["spots"] = [{"token": word(p, so + 32 + 160 * i), "total": word(p, so + 64 + 160 * i),
                     "hold": word(p, so + 96 + 160 * i), "wei_decimals": word(p, so + 128 + 160 * i),
                     "price_usd_e8": word(p, so + 160 + 160 * i)} for i in range(word(p, so))]
    return out


def hl_values(snap):
    """The kit's compute_values: gross = spot (locked + unlocked, each floored) + account value as cash (e6 x 100)."""
    av, wd = snap["account_value_e6"], snap["withdrawable_e6"]
    if av < 0 or wd > av:
        raise ValueError("negative account value or withdrawable above account value")
    perp_notional = sum(abs(r["szi"]) * r["mark_px"] * 100 for r in snap["perps"])
    spot_locked = sum(value_floor(s["hold"], s["price_usd_e8"], s["wei_decimals"]) for s in snap["spots"])
    spot_unlocked = sum(value_floor(s["total"] - s["hold"], s["price_usd_e8"], s["wei_decimals"]) for s in snap["spots"])
    cash_unlocked, cash_locked = wd * 100, (av - wd) * 100
    return {"spot_usd_e8": spot_locked + spot_unlocked, "cash_usd_e8": cash_locked + cash_unlocked,
            "cash_locked_usd_e8": cash_locked, "perp_notional_usd_e8": perp_notional,
            "perp_notional_matches_account": perp_notional == snap["ntl_pos_e6"] * 100,
            "gross_usd_e8": spot_locked + spot_unlocked + cash_locked + cash_unlocked}


# ---------------------------------------------------------------- Solana reader payload (kit: solana_stake.rs reader_payload)
def sol_decode_payload(p):
    p = bytes(p)
    if p[:8] != SOL_MAGIC:
        raise ValueError("not a PFSNAP01 payload")
    out = {"version": int.from_bytes(p[8:10], "little"), "slot": int.from_bytes(p[10:18], "little"),
           "epoch": int.from_bytes(p[18:26], "little"), "positions": []}
    n = int.from_bytes(p[58:60], "little")
    o = 60
    for _ in range(n):
        out["positions"].append({"address": b58encode(p[o:o + 32]), "lamports": int.from_bytes(p[o + 32:o + 40], "little"),
                                 "owner_program": b58encode(p[o + 40:o + 72]),
                                 "delegated_lamports": int.from_bytes(p[o + 200:o + 208], "little"),
                                 "activation_epoch": int.from_bytes(p[o + 208:o + 216], "little"),
                                 "deactivation_epoch": int.from_bytes(p[o + 216:o + 224], "little")})
        o += 224
    if o != len(p):
        raise ValueError("trailing bytes in PFSNAP01 payload")
    return out


# ---------------------------------------------------------------- archived public reads
class Source:
    def __init__(self, archive, fetch):
        self.fetch = fetch
        self.archive = archive
        self.archive.setdefault("reads", [])
        self.index = {self.key(r["net"], r["path"], r["body"]): r for r in self.archive["reads"]}

    @staticmethod
    def key(net, path, body):
        return f"{net}|{path}|{json.dumps(body, sort_keys=True)}"

    def post(self, net, body, label, path=""):
        k = self.key(net, path, body)
        if k in self.index:          # identical request already made this run (e.g. metadata shared by both epochs)
            return self.index[k]["response"]
        if not self.fetch:
            if k not in self.index:
                raise SystemExit(f"replay: no archived read for {label} ({k[:120]})")
            return self.index[k]["response"]
        nodes = NODES[net] if isinstance(NODES[net], list) else [NODES[net]]
        err, resp = None, None
        for attempt in range(6):   # retry with backoff, rotating through the net's keyless nodes
            node = nodes[attempt % len(nodes)]
            try:
                req = urllib.request.Request(node + path, data=json.dumps(body).encode(), headers=HEADERS)
                resp = json.loads(urllib.request.urlopen(req, timeout=90).read())
                if isinstance(resp, dict) and resp.get("error"):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep(3 + 4 * attempt)
        else:
            raise SystemExit(f"{label}: {nodes} failed: {err}")
        time.sleep(0.5)   # stay polite to public nodes
        rec = {"label": label, "net": net, "node": node, "path": path, "body": body,
               "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": resp}
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def rpc(self, net, method, params, label):
        return self.post(net, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, label)["result"]

    def eth_call(self, net, to, data, height, label):
        return self.rpc(net, "eth_call", [{"to": to, "data": data}, hex(height)], label)

    def evm_block(self, net, height, label):
        return self.rpc(net, "eth_getBlockByNumber", [hex(height), False], label)


# ---------------------------------------------------------------- per-leg recomputation
def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def evm_block_check(res, src, net, cp, label):
    b = src.evm_block(net, int(cp["source_height"]), label)
    check(res, f"{label}: {net} block {cp['source_height']} hash = checkpoint hash",
          b["hash"].lower() == cp["source_block_hash"].lower())
    check(res, f"{label}: block time = checkpoint time ({int(b['timestamp'], 16)} s)",
          int(b["timestamp"], 16) * 1000 == int(cp["source_timestamp_ms"]))


def price(src, net, proxy, height, label, published=None, res=None):
    raw = src.eth_call(net, proxy, sel("latestRoundData()"), height, label)
    ans, updated = chainlink_answer(raw)
    if published is not None:
        check(res, f"{label}: answer {ans} = the leg's archived transmission answer", ans == published)
    return ans, updated


def published_answers(leg):
    out = {}
    for f in leg["valuation_evidence"]["proof"]["feeds"]:
        t = int(f["transmission"]["value"], 16)
        out[f["proxy_account"]["address"].lower()] = signed(t & ((1 << 192) - 1), 192)
    return out


def leg_aave(leg, src, res):
    p = leg["quantity_evidence"]["proof"]
    cp, pol = p["checkpoint_certificate"]["checkpoint"], p["policy"]
    evm_block_check(res, src, "eip155:42161", cp, "Aave")
    raw = src.eth_call("eip155:42161", pol["pool_address"], sel("getUserAccountData(address)") + p["owner"][2:].lower().rjust(64, "0"),
                       int(cp["source_height"]), "Aave Pool getUserAccountData(owner)")
    d = bytes.fromhex(raw[2:])
    res.update(gross=word(d, 0), liabilities=word(d, 32),
               detail=f"collateral {word(d, 0)} and debt {word(d, 32)} (base currency, USD e8) at Arbitrum block {cp['source_height']}",
               heights=f"Arbitrum {cp['source_height']}")


def leg_evm_spot(leg, src, res):
    q = leg["quantity_evidence"]["proof"]
    owner = q["owner"].lower()
    names = {"eip155:1": "ethereum", "eip155:42161": "arbitrum"}
    qty, heights = {}, []
    for c in q["chains"]:
        cp = c["checkpoint_certificate"]["checkpoint"]
        net, h, name = cp["source_domain"], int(cp["source_height"]), names[cp["source_domain"]]
        evm_block_check(res, src, net, cp, f"EVM spot {name}")
        bal = int(src.rpc(net, "eth_getBalance", [owner, hex(h)], f"EVM spot {name} eth_getBalance(owner)"), 16)
        check(res, f"EVM spot {name}: native balance {bal} wei = proof balance", bal == int(c["native_account"]["balance"], 16))
        qty[f"{name}-native-eth"] = bal
        heights.append(f"{name.capitalize()} {h}")
        for t in c["tokens"]:
            raw = src.eth_call(net, t["token_account"]["address"], sel("balanceOf(address)") + owner[2:].rjust(64, "0"), h,
                               f"EVM spot {name} USDC balanceOf(owner)")
            amt = int(raw, 16)
            check(res, f"EVM spot {t['position_id']}: balance {amt} = proof balance", amt == int(t["balance"]["value"], 16))
            qty[t["position_id"]] = amt
    vp = leg["valuation_evidence"]["proof"]
    vcp, pub = vp["checkpoint_certificate"]["checkpoint"], published_answers(leg)
    total, prices = 0, {}
    for row in vp["policy"]["rows"]:
        proxy = row["proxy_address"].lower()
        if proxy not in prices:
            prices[proxy] = price(src, vcp["source_domain"], proxy, int(vcp["source_height"]),
                                  f"EVM spot price {proxy[:10]} latestRoundData", pub[proxy], res)[0]
        total += value_floor(qty[row["position_id"]], prices[proxy], row["quantity_decimals"])
    res["long_units"] = {"ETH": (qty["ethereum-native-eth"] + qty["arbitrum-native-eth"]) / 1e18}
    res["eth_price_e8"] = prices[next(r["proxy_address"].lower() for r in vp["policy"]["rows"] if r["position_id"].endswith("native-eth"))]
    res.update(gross=total, liabilities=0, heights=", ".join(heights),
               detail="per-position floor of quantity x Chainlink answer on Arbitrum: " +
                      ", ".join(f"{k} {v}" for k, v in sorted(qty.items())))


def leg_near(leg, src, res):
    q = leg["quantity_evidence"]["proof"]
    cp, pol = q["checkpoint_certificate"]["checkpoint"], q["policy"]
    snap_h = int(q["proof"]["block_header_lite"]["inner_lite"]["height"])
    head = src.rpc("near:mainnet", "block", {"block_id": int(cp["source_height"])}, "NEAR head block")
    check(res, f"NEAR: head block {cp['source_height']} hash = checkpoint hash",
          "0x" + b58decode(head["header"]["hash"]).hex() == cp["source_block_hash"].lower())
    args = base64.b64encode(json.dumps({"account_id": pol["reader_account_id"]}, separators=(",", ":")).encode()).decode()
    r = src.rpc("near:mainnet", "query", {"request_type": "call_function", "block_id": snap_h, "account_id": pol["pool_id"],
                                           "method_name": "get_account", "args_base64": args}, "NEAR pool get_account(reader)")
    acct = json.loads(bytes(r["result"]).decode())
    staked = int(acct["staked_balance"])
    va = src.rpc("near:mainnet", "query", {"request_type": "view_account", "block_id": snap_h, "account_id": pol["pool_id"]},
                 "NEAR pool view_account (code hash)")
    check(res, f"NEAR: pool code hash {va['code_hash']} = policy pool_code_hash", va["code_hash"] == pol["pool_code_hash"])
    ev = json.loads(q["proof"]["outcome_proof"]["outcome"]["logs"][0][len("EVENT_JSON:"):])
    b = base64.b64decode(ev["data"][0]["payload"])
    o = 0
    for _ in range(2):  # Borsh: account string, pool string, then u128 staked
        o += 4 + int.from_bytes(b[o:o + 4], "little")
    check(res, f"NEAR: pool staked_balance {staked} at block {snap_h} = the proof's snapshot event",
          staked == int.from_bytes(b[o:o + 16], "little"))
    vp = leg["valuation_evidence"]["proof"]
    vcp, row = vp["checkpoint_certificate"]["checkpoint"], vp["policy"]["rows"][0]
    px = price(src, vcp["source_domain"], row["proxy_address"].lower(), int(vcp["source_height"]), "NEAR/USD latestRoundData",
               published_answers(leg)[row["proxy_address"].lower()], res)[0]
    res["long_units"] = {"NEAR": staked / 1e24}
    res.update(gross=value_floor(staked, px, row["quantity_decimals"]), liabilities=0,
               heights=f"NEAR {snap_h} (head {cp['source_height']}), Arbitrum {vcp['source_height']}",
               detail=f"staked {staked} yocto x NEAR/USD {px} / 1e24; pool unstaked {acct['unstaked_balance']}")


def leg_hyperliquid(leg, src, res):
    p = leg["quantity_evidence"]["proof"]
    cp, pol = p["checkpoint_certificate"]["checkpoint"], p["policy"]
    h, reader = int(cp["source_height"]), pol["reader_contract"].lower()
    evm_block_check(res, src, "eip155:999", cp, "Hyperliquid")
    receipts = src.rpc("eip155:999", "eth_getBlockReceipts", [hex(h)], "Hyperliquid HyperEVM eth_getBlockReceipts")
    rc = receipts[int(p["receipt_index"])]
    logs = [lg for lg in rc["logs"] if lg["address"].lower() == reader and lg["topics"][0] == "0x" + keccak256(HL_EVENT).hex()]
    check(res, f"Hyperliquid: exactly one HyperCoreSnapshot log from reader {reader[:10]} in receipt {p['receipt_index']}", len(logs) == 1)
    data = bytes.fromhex(logs[0]["data"][2:])
    t_ms, payload = hl_decode_event(data)
    check(res, f"Hyperliquid: event block_time_ms {t_ms} = checkpoint time", t_ms == int(cp["source_timestamp_ms"]))
    commit = "0x" + keccak256(payload + bytes.fromhex(p["salt"][2:])).hex()
    check(res, "Hyperliquid: topic1 = keccak256(payload || proof salt)", logs[0]["topics"][1] == commit)
    snap = hl_decode_payload(payload)
    check(res, f"Hyperliquid: payload account = reserve owner {p['owner'][:10]}", snap["account"] == p["owner"].lower())
    v = hl_values(snap)
    check(res, "Hyperliquid: sum |szi| x mark_px = the account's ntl_pos", v["perp_notional_matches_account"])
    # Asset names: Hyperliquid's public metadata as served at fetch time (index -> name today)
    meta = src.post("hyperliquid:info", {"type": "meta"}, "Hyperliquid info meta (perp index -> name)")["universe"]
    tokens = {x["index"]: x for x in src.post("hyperliquid:info", {"type": "spotMeta"}, "Hyperliquid info spotMeta")["tokens"]}
    v["perp_rows"] = [{"name": meta[r["perp"]]["name"], "size": r["szi"] / 10 ** meta[r["perp"]]["szDecimals"],
                       "mark": r["mark_px"] / 10 ** (6 - meta[r["perp"]]["szDecimals"]),
                       "notional_usd_e8": abs(r["szi"]) * r["mark_px"] * 100} for r in snap["perps"]]
    v["spot_rows"] = [{"name": tokens[s["token"]]["name"], "full_name": tokens[s["token"]].get("fullName") or "",
                       "units": s["total"] / 10 ** s["wei_decimals"], "price": s["price_usd_e8"] / 1e8,
                       "usd_e8": value_floor(s["total"] - s["hold"], s["price_usd_e8"], s["wei_decimals"])
                                 + value_floor(s["hold"], s["price_usd_e8"], s["wei_decimals"])} for s in snap["spots"]]
    check(res, "Hyperliquid: perp notionals by name sum to the account's ntl_pos",
          sum(x["notional_usd_e8"] for x in v["perp_rows"]) == snap["ntl_pos_e6"] * 100)
    shorts = sum(1 for r in snap["perps"] if r["szi"] < 0)
    res.update(gross=v["gross_usd_e8"], liabilities=0, heights=f"HyperEVM {h}", hl=dict(snap, **v),
               detail=f"account value ${snap['account_value_e6'] / 1e6:,.2f} (withdrawable ${snap['withdrawable_e6'] / 1e6:,.2f}) "
                      f"+ spot ${v['spot_usd_e8'] / 1e8:,.2f}; {shorts} short perps, notional ${v['perp_notional_usd_e8'] / 1e8:,.2f}")


def leg_solana(leg, src, res):
    p = leg["quantity_evidence"]["proof"]
    cp, pol = p["checkpoint_certificate"]["checkpoint"], p["policy"]
    sig = b58encode(p["transaction_signature"])
    tx = src.rpc("solana:mainnet", "getTransaction", [sig, {"encoding": "json", "maxSupportedTransactionVersion": 0,
                                                             "commitment": "finalized"}], "Solana getTransaction(reader tx)")
    rd = tx["meta"]["returnData"]
    payload = bytes(p["reader_payload"])
    check(res, f"Solana: reader tx in slot {tx['slot']} = checkpoint slot, no error",
          tx["slot"] == int(cp["source_height"]) and tx["meta"]["err"] is None)
    check(res, f"Solana: return data program = reader program {pol['reader_program'][:8]}", rd["programId"] == pol["reader_program"])
    check(res, "Solana: on-chain return data = sha256(published reader payload)",
          base64.b64decode(rd["data"][0]) == hashlib.sha256(payload).digest())
    snap = sol_decode_payload(payload)
    addrs = [x["address"] for x in pol["positions"]]
    check(res, "Solana: payload slot, epoch and stake accounts = policy", snap["slot"] == int(p["reader_slot"])
          and snap["epoch"] == int(p["reader_epoch"]) and [x["address"] for x in snap["positions"]] == addrs)
    keys = tx["transaction"]["message"]["accountKeys"]
    check(res, "Solana: the reader tx loads all three stake accounts", all(a in keys for a in addrs))
    # Kit rule (solana_stake.rs): liquid when deactivation_epoch is set and below the reader epoch
    liquid = all(q["deactivation_epoch"] != (1 << 64) - 1 and q["deactivation_epoch"] < snap["epoch"] for q in snap["positions"])
    check(res, f"Solana: all three accounts deactivated at epoch {snap['positions'][0]['deactivation_epoch']} < reader epoch "
               f"{snap['epoch']}, so liquid (no active stake)", liquid)
    lamports = sum(x["lamports"] for x in snap["positions"])
    vp = leg["valuation_evidence"]["proof"]
    vcp, row = vp["checkpoint_certificate"]["checkpoint"], vp["policy"]["rows"][0]
    px = price(src, vcp["source_domain"], row["proxy_address"].lower(), int(vcp["source_height"]), "SOL/USD latestRoundData",
               published_answers(leg)[row["proxy_address"].lower()], res)[0]
    res["long_units"] = {"SOL": lamports / 1e9}
    res.update(gross=value_floor(lamports, px, row["quantity_decimals"]), liabilities=0, sol=snap,
               heights=f"Solana slot {tx['slot']}, Ethereum {vcp['source_height']}",
               detail=f"{len(snap['positions'])} stake accounts, {lamports} lamports (aggregate floor) x SOL/USD {px}; activation and "
                      f"deactivation epoch {snap['positions'][0]['activation_epoch']}/{snap['positions'][0]['deactivation_epoch']}, "
                      f"reader epoch {snap['epoch']}")


def leg_monero(leg, src, res):
    q = leg["quantity_evidence"]["proof"]
    cp = q["checkpoint_certificate"]["checkpoint"]
    entry = q["reserve"]["entries"][0]
    head = src.post("monero:mainnet", {"jsonrpc": "2.0", "id": "0", "method": "get_block_header_by_height",
                                        "params": {"height": int(cp["source_height"])}}, "Monero head block header",
                    path="/json_rpc")["result"]["block_header"]
    check(res, f"Monero: head block {cp['source_height']} hash = checkpoint hash", "0x" + head["hash"] == cp["source_block_hash"].lower())
    txr = src.post("monero:mainnet", {"txs_hashes": [entry["txid"][2:]]}, "Monero get_transactions(reserve output tx)",
                   path="/get_transactions")["txs"][0]
    ob = src.post("monero:mainnet", {"jsonrpc": "2.0", "id": "0", "method": "get_block_header_by_height",
                                      "params": {"height": txr["block_height"]}}, "Monero output block header",
                  path="/json_rpc")["result"]["block_header"]
    check(res, f"Monero: reserve tx mined at height {txr['block_height']}, block hash = pinned output block",
          "0x" + ob["hash"] == entry["block_anchor"]["PinnedOutputBlock"]["pinned_output_block_hash"].lower()
          and txr["block_height"] <= int(cp["source_height"]))
    ki = src.post("monero:mainnet", {"key_images": [entry["key_image"][2:]]}, "Monero is_key_image_spent (current)",
                  path="/is_key_image_spent")
    check(res, "Monero: key image unspent today, so unspent at the checkpoint head", ki["spent_status"] == [0])
    vp = leg["valuation_evidence"]["proof"]
    vcp, row = vp["checkpoint_certificate"]["checkpoint"], vp["policy"]["rows"][0]
    px = price(src, vcp["source_domain"], row["proxy_address"].lower(), int(vcp["source_height"]), "XMR/USD latestRoundData",
               published_answers(leg)[row["proxy_address"].lower()], res)[0]
    implied = int(leg["gross_assets"]) * 10 ** 12 // px
    res["long_units"] = {"XMR": implied / 1e12}
    res.update(gross=None, liabilities=0, heights=f"Monero {cp['source_height']}, Optimism {vcp['source_height']}",
               detail=f"price XMR/USD {px} rechecked; amount not decoded (published gross implies about {implied / 1e12:.6f} XMR)")


LEG_FUNCS = {"aave-arbitrum": leg_aave, "ethereum-spot": leg_evm_spot, "near-stake": leg_near,
             "hyperliquid": leg_hyperliquid, "solana-stake": leg_solana, "xmr-reserve": leg_monero}
TIER = {"aave-arbitrum": TIER_DIRECT, "ethereum-spot": TIER_DIRECT, "near-stake": TIER_DIRECT,
        "hyperliquid": TIER_READER, "solana-stake": TIER_READER, "xmr-reserve": TIER_PARTIAL}
MISSING = {
    "aave-arbitrum": "none: archive state at the checkpoint block is served keyless",
    "ethereum-spot": "none: archive balances on both chains and the price at the checkpoint are served keyless",
    "near-stake": "none: archival RPC serves the pool's get_account at the snapshot block",
    "hyperliquid": "HyperCore account state at block 42138107 / 42133747: the info API (clearinghouseState, "
                   "spotClearinghouseState) serves current state only. The recheck reproduces the reader contract's "
                   "public log, whose values the HyperCore precompiles report (venue-reported).",
    "solana-stake": "stake-account data at the reader slot: getAccountInfo serves current state only. The published "
                    "payload is bound by sha256 to the reader program's on-chain return data.",
    "xmr-reserve": "the output amount: Monero encrypts amounts on chain. Decoding it needs the reserve proof's shared "
                   "secret and ed25519 point arithmetic (RingCT amount and commitment check), which this stdlib script "
                   "does not implement. Spent status at the head is read as current status (unspent now, so unspent then).",
}


# ---------------------------------------------------------------- run
def load_inputs(inputs_dir):
    legs, shas = {}, {}
    for e in EPOCHS:
        for name in LEGS:
            path = os.path.join(inputs_dir, f"epoch-{e}", f"{name}.json")
            with open(path, "rb") as fh:
                raw = fh.read()
            legs[(e, name)] = json.loads(raw)
            shas[f"epoch-{e}/{name}.json"] = hashlib.sha256(raw).hexdigest()
    with open(os.path.join(inputs_dir, "expected-results.json"), "rb") as fh:
        raw = fh.read()
    shas["expected-results.json"] = hashlib.sha256(raw).hexdigest()
    expected = {int(x["observation_epoch"]): x for x in json.loads(raw)["epochs"]}
    return legs, shas, expected


def pct(part, whole):
    return f"{part * 100 / whole:.2f}%"


def run(legs, expected, src):
    out = {}
    for e in EPOCHS:
        rows, checks = [], []
        for name in LEGS:
            leg = legs[(e, name)]
            res = {"leg": name, "checks": [], "published_gross": int(leg["gross_assets"]),
                   "published_liabilities": int(leg["total_liabilities"])}
            LEG_FUNCS[name](leg, src, res)
            if res["gross"] is not None:
                check(res, f"{name}: recomputed gross {res['gross']} = published {res['published_gross']}",
                      res["gross"] == res["published_gross"])
                check(res, f"{name}: recomputed liabilities {res['liabilities']} = published {res['published_liabilities']}",
                      res["liabilities"] == res["published_liabilities"])
            checks += [(f"epoch {e} {t}", ok) for t, ok in res["checks"]]
            rows.append(res)
        gross = sum(r["published_gross"] for r in rows)
        liab = sum(r["published_liabilities"] for r in rows)
        ex = expected[e]
        checks.append((f"epoch {e}: six legs sum to the qualification's gross_assets {ex['gross_assets']}", gross == int(ex["gross_assets"])))
        checks.append((f"epoch {e}: liabilities sum to the qualification's total_liabilities {ex['total_liabilities']}",
                       liab == int(ex["total_liabilities"])))
        tiers, places, card = {}, {}, {}
        for r in rows:
            tiers[TIER[r["leg"]]] = tiers.get(TIER[r["leg"]], 0) + r["published_gross"]
            cls = "publicly rechecked" if CARD_CLASS[r["leg"]] == "publicly rechecked" else "venue- or custodian-attested"
            card[cls] = card.get(cls, 0) + r["published_gross"]
            if r["leg"] == "hyperliquid":   # one venue account, two exposures: margin cash and each spot token
                hl = r["hl"]
                places["Hyperliquid account: USDC margin equity (backs the short perps)"] = hl["cash_usd_e8"]
                for s in hl["spot_rows"]:
                    if s["usd_e8"]:
                        places[f"Hyperliquid account: spot {s['name']} ({s['full_name']})"] = s["usd_e8"]
            else:
                places[LOCATION[r["leg"]]] = places.get(LOCATION[r["leg"]], 0) + r["published_gross"]
        checks.append((f"epoch {e}: tier totals and location totals each sum to gross to the unit",
                       sum(tiers.values()) == gross == sum(places.values())))
        out[e] = {"rows": rows, "gross": gross, "liabilities": liab, "tiers": tiers, "places": places, "card": card,
                  "checks": checks}
    return out


def report_md(res, shas):
    L = ["# A666 NAVCoin counterparty-exposure split, epochs 7 and 8", "",
         f"Qualification `a666-public-successor-20260802`, postfiatl1v2 commit `{L1V2_COMMIT[:7]}`. Amounts are USD e8 atoms "
         "(1e8 = $1). Shares are of gross assets.", ""]
    for e in EPOCHS:
        r = res[e]
        L += [f"## Epoch {e}: per-leg reconciliation", "",
              "| Leg | Card class | Recheck tier | Checkpoint | Published gross | Recomputed | Diff | Liabilities (pub / recomputed) | Share of gross |",
              "|---|---|---|---|---:|---:|---:|---|---:|"]
        for x in r["rows"]:
            rec = "not decoded" if x["gross"] is None else f"{x['gross']:,}"
            diff = "n/a" if x["gross"] is None else f"{x['gross'] - x['published_gross']:,}"
            liab = f"{x['published_liabilities']:,} / {x['liabilities']:,}"
            L.append(f"| {x['leg']} | {CARD_CLASS[x['leg']]} | {TIER[x['leg']][:1]} | {x['heights']} | {x['published_gross']:,} | {rec} | "
                     f"{diff} | {liab} | {pct(x['published_gross'], r['gross'])} |")
        L.append(f"| **Total** | | | | **{r['gross']:,}** | | | **{r['liabilities']:,}** | 100.00% |")
        L += ["", "| Card class (the task card's split) | Gross | Share |", "|---|---:|---:|"]
        L += [f"| {k} | {v:,} | {pct(v, r['gross'])} |" for k, v in sorted(r["card"].items(), key=lambda kv: -kv[1])]
        L += ["", "| Recheck tier | Gross | Share |", "|---|---:|---:|"]
        L += [f"| {k} | {v:,} | {pct(v, r['gross'])} |" for k, v in sorted(r["tiers"].items())]
        L += ["", "| Counterparty location | Gross | Share |", "|---|---:|---:|"]
        L += [f"| {k} | {v:,} | {pct(v, r['gross'])} |" for k, v in sorted(r["places"].items(), key=lambda kv: -kv[1])]
        hl = next(x for x in r["rows"] if x["leg"] == "hyperliquid")["hl"]
        longs = {}
        for x in r["rows"]:
            for k, u in x.get("long_units", {}).items():
                longs.setdefault(k, []).append((x["leg"], u))
        eth_px = next(x for x in r["rows"] if x["leg"] == "ethereum-spot")["eth_price_e8"]
        aave = next(x for x in r["rows"] if x["leg"] == "aave-arbitrum")
        # Aave collateral is WETH; its USD e8 value / the same Chainlink ETH/USD answer gives units (the USDC debt is separate)
        longs["ETH"].append(("aave-arbitrum WETH collateral, USD / ETH price", aave["gross"] / eth_px))
        for s in hl["spot_rows"]:
            if s["units"]:
                longs.setdefault(s["name"].rstrip("1"), []).append((f"hyperliquid spot {s['name']}", s["units"]))
        L += ["", "Hedge map: the Hyperliquid short perps against the same asset held in the reserve (units).", "",
              "| Asset | Held in the reserve (where) | Short on Hyperliquid | Mark | Short notional | Net units |",
              "|---|---|---:|---:|---:|---:|"]
        for pr in hl["perp_rows"]:
            held = longs.get(pr["name"], [])
            where = "; ".join(f"{u:,.6f} ({leg})" for leg, u in held) or "none of the six legs"
            implied = " (native XMR implied from the published gross)" if any(l == "xmr-reserve" for l, _ in held) else ""
            L.append(f"| {pr['name']} | {where}{implied} | {pr['size']:,.4f} | ${pr['mark']:,.4f} | "
                     f"${pr['notional_usd_e8'] / 1e8:,.2f} | {sum(u for _, u in held) + pr['size']:,.4f} |")
        L += ["", f"Hyperliquid snapshot (decoded from the public log): account value {hl['account_value_e6']:,} e6, withdrawable "
                  f"{hl['withdrawable_e6']:,} e6, margin used {hl['margin_used_e6']:,} e6, perp notional {hl['ntl_pos_e6']:,} e6; "
                  "perps (asset id, szi, mark_px): " + ", ".join(f"({p['perp']}, {p['szi']}, {p['mark_px']})" for p in hl["perps"]) +
                  "; spots (token, total, hold, decimals, price e8): " +
                  ", ".join(f"({s['token']}, {s['total']}, {s['hold']}, {s['wei_decimals']}, {s['price_usd_e8']})" for s in hl["spots"]) + ".", ""]
        L += ["Leg details:", ""] + [f"- {x['leg']}: {x['detail']}" for x in r["rows"]] + [""]
    L += ["## Missing public historical read, per leg", "", "| Leg | Missing read |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in MISSING.items()]
    L += ["", "## Checks", ""]
    for e in EPOCHS:
        L += [f"- {'PASS' if ok else 'FAIL'} {t}" for t, ok in res[e]["checks"]]
    L += ["", "## Inputs (sha256)", ""] + [f"- `inputs/{k}` {v}" for k, v in sorted(shas.items())]
    return "\n".join(L) + "\n"


META_ARCHIVE = "reads_hl_metadata.json"   # Hyperliquid name lookups (large, current metadata), kept apart from chain reads


def write_archive(path, archive):
    """One read per line so line numbers can be cited. Hyperliquid metadata goes to its own file."""
    head = {k: v for k, v in archive.items() if k != "reads"}
    split = {path: [r for r in archive["reads"] if r["net"] != "hyperliquid:info"],
             os.path.join(os.path.dirname(path), META_ARCHIVE): [r for r in archive["reads"] if r["net"] == "hyperliquid:info"]}
    for target, reads in split.items():
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, sort_keys=True)}" for k, v in head.items()) + ",\n")
            fh.write('"reads": [\n' + ",\n".join(json.dumps(r, sort_keys=True) for r in reads) + "\n]}\n")


def read_archive(path):
    with open(path, encoding="utf-8") as fh:
        archive = json.load(fh)
    with open(os.path.join(os.path.dirname(path), META_ARCHIVE), encoding="utf-8") as fh:
        archive["reads"] += json.load(fh)["reads"]
    return archive


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--inputs", default="inputs")
    ap.add_argument("--archive", default="reads_a666.json")
    ap.add_argument("--report", default="report_a666_exposure_split.md")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--download-legs", action="store_true")
    a = ap.parse_args()
    if a.download_legs:
        for e in EPOCHS:
            os.makedirs(os.path.join(a.inputs, f"epoch-{e}"), exist_ok=True)
            for name in LEGS:
                url = f"{RAW_BASE}/epoch-{e}/inputs/{name}.json"
                raw = urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90).read()
                with open(os.path.join(a.inputs, f"epoch-{e}", f"{name}.json"), "wb") as fh:
                    fh.write(raw)
                print(hashlib.sha256(raw).hexdigest(), url)
        raw = urllib.request.urlopen(urllib.request.Request(f"{RAW_BASE}/expected-results.json", headers=HEADERS), timeout=90).read()
        with open(os.path.join(a.inputs, "expected-results.json"), "wb") as fh:
            fh.write(raw)
        print(hashlib.sha256(raw).hexdigest(), f"{RAW_BASE}/expected-results.json")
        return 0
    legs, shas, expected = load_inputs(a.inputs)
    archive = {}
    if not a.fetch:
        archive = read_archive(a.archive)
        if archive.get("inputs_sha256") != shas:
            raise SystemExit("committed leg files differ from the ones the archive was read against")
    else:
        archive = {"source": RAW_BASE, "inputs_sha256": shas, "nodes": NODES,
                   "note": "Raw JSON-RPC/REST responses, one per line, in read order."}
    src = Source(archive, a.fetch)
    res = run(legs, expected, src)
    if a.fetch:
        write_archive(a.archive, archive)
    md = report_md(res, shas)
    with open(a.report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for e in EPOCHS for t, ok in res[e]["checks"] if not ok]
    print(f"\n{sum(len(res[e]['checks']) for e in EPOCHS) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
