#!/usr/bin/env python3
"""XMR1 (Hyperliquid spot @260, "XMR - Wagyu.xyz") on 2026-11-20: peg-based haircut vs realized price loss.

From public reads only: Hyperliquid candles, token details and the A666 reserve owner's fills; KuCoin XMR-USDT and
USDC-USDT candles as the Monero reference in USDC. Computes the hourly XMR1 basis to Monero before the break, the haircut
those statistics would have set, the break's hour, path and volume, the later Monero tokens' deployers and dates, the
A666 reserve's XMR1 exposure path, and a jump-risk term for NAVCoin profiles. See README.md.

  python xmr1_break.py            replay from the archived reads (no network)
  python xmr1_break.py --fetch    re-read every public source, keyless; rewrites the archives
Python 3.9+, standard library only. Exit code 1 if any check fails.
"""
import argparse
import json
import os
import sys
import time
import urllib.request

HL = "https://api.hyperliquid.xyz/info"
HYPEREVM = "https://rpc.hyperliquid.xyz/evm"
KUCOIN = "https://api.kucoin.com/api/v1/market/candles?type=1hour&symbol={sym}&startAt={s}&endAt={e}"
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
PAIR = "@260"                                   # XMR1/USDC spot pair
XMR1 = 404                                      # token index
LATER_TOKENS = [851, 1333, 1336, 1339]          # FXMR, XMR2, XMRN, HXMR: the other Monero-named spot tokens
OWNER = "0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0"   # A666 reserve owner (postfiatl1v2 nav-reserve-proof)
READER = "0xddb4ed1edf1f0d81f7531cddb27810080601a2cb"
EPOCH_BLOCKS = {7: 42133747, 8: 42138107}       # HyperEVM checkpoint blocks of the A666 epoch 7 and 8 proofs
EXPECTED_RESULTS = ("https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/"
                    "tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/expected-results.json")
H = 3_600_000
WINDOW_START = 1777500000000                    # before the first hourly candle Hyperliquid serves (2026-04-29 22:00 UTC)
EPOCH8_TIME_MS = 1785703296000                  # epoch-8 HyperEVM checkpoint time
FETCH_END = 1765670400000 + 365 * 86400 * 1000          # 2026-12-14 00:00 UTC
BAND = 0.005                                     # 50 bp


# ---------------------------------------------------------------- pure statistics
def quantile(xs, q):
    """Linear-interpolated quantile of a list (q in [0, 1])."""
    s = sorted(xs)
    pos = q * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def longest_run(flags):
    """Longest run of consecutive True values."""
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def basis(spot, ref):
    return spot / ref - 1


def jump_cap(v_liq, v_nav, rho_min, jump_loss):
    """Largest bridged-collateral value B whose jump loss jump_loss*B still leaves (V_liq - jump_loss B)/(V_NAV - jump_loss B) >= rho_min,
    when B counts in V_liq at full value: B_max = (V_liq - rho_min V_NAV) / ((1 - rho_min) jump_loss)."""
    return (v_liq - rho_min * v_nav) / ((1 - rho_min) * jump_loss)


def word(data, off):
    return int.from_bytes(data[off:off + 32], "big")


def signed(v):
    return v - (1 << 256) if v >= 1 << 255 else v


# ---------------------------------------------------------------- archived public reads
class Source:
    def __init__(self, archive, fetch):
        self.fetch, self.archive = fetch, archive
        archive.setdefault("reads", [])
        self.index = {self.key(r["url"], r["body"]): r for r in archive["reads"]}
        self.used = []

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label):
        k = self.key(url, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err = None
        for attempt in range(6):
            try:
                req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=HEADERS)
                resp = json.loads(urllib.request.urlopen(req, timeout=90).read())
                break
            except Exception as e:
                err = e
                time.sleep(3 + 5 * attempt)
        else:
            raise SystemExit(f"{label}: {url} failed: {err}")
        time.sleep(0.4)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def hl(self, body, label):
        return self.get(HL, body, label)


def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def ts(ms):
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(ms / 1000))


# ---------------------------------------------------------------- the study
def kucoin_hourly(src, sym, start_s, end_s):
    """KuCoin returns at most 1,500 candles per call, newest first: [time, open, close, high, low, volume, turnover]."""
    out, e = {}, end_s
    while e > start_s:
        s = max(start_s, e - 1500 * 3600)
        rows = src.get(KUCOIN.format(sym=sym, s=s, e=e), None, f"KuCoin {sym} 1h {s}-{e}")["data"]
        for r in rows:
            out[int(r[0]) * 1000] = float(r[2])        # close of the hour starting at r[0]
        e = s
    return out


def run(src):
    res = {"checks": []}
    # 1. Candles: XMR1 hourly (Hyperliquid serves the last 5,000 hours) and daily since listing
    hourly = {}
    t = WINDOW_START
    while t < FETCH_END:
        page = src.hl({"type": "candleSnapshot", "req": {"coin": PAIR, "interval": "1h", "startTime": t, "endTime": FETCH_END}},
                      f"Hyperliquid candleSnapshot {PAIR} 1h from {t}")
        if not page:
            break
        for c in page:
            hourly[c["t"]] = c
        if len(page) < 5000:
            break
        t = page[-1]["t"] + H
    daily = src.hl({"type": "candleSnapshot", "req": {"coin": PAIR, "interval": "1d", "startTime": 1765929600000,
                                                      "endTime": FETCH_END}}, f"Hyperliquid candleSnapshot {PAIR} 1d")
    first_h = min(hourly)
    xmr = kucoin_hourly(src, "XMR-USDT", first_h // 1000 - 3600, FETCH_END // 1000)
    usdc = kucoin_hourly(src, "USDC-USDT", first_h // 1000 - 3600, FETCH_END // 1000)
    # 2. Hourly basis to Monero in USDC (KuCoin XMR-USDT / USDC-USDT), traded XMR1 hours only
    rows = []
    for h in sorted(hourly):
        c = hourly[h]
        if c["n"] > 0 and h in xmr and h in usdc:
            ref = xmr[h] / usdc[h]
            rows.append((h, float(c["c"]), ref, basis(float(c["c"]), ref), float(c["v"]), c["n"]))
    brk = next(r for r in rows if r[3] < -0.5)                 # first traded hour more than 50% below Monero
    pre = [r for r in rows if r[0] < brk[0]]
    b = [r[3] for r in pre]
    res["window"] = (pre[0][0], pre[-1][0], len(pre))
    res["stats"] = {"median": quantile(b, 0.5), "mean": sum(b) / len(b), "p0.1": quantile(b, 0.001), "p1": quantile(b, 0.01),
                    "p5": quantile(b, 0.05), "p95": quantile(b, 0.95), "p99": quantile(b, 0.99), "p99.9": quantile(b, 0.999),
                    "min": min(b), "max": max(b), "share_beyond_50bp": sum(abs(x) > BAND for x in b) / len(b),
                    "longest_beyond_50bp_h": longest_run([abs(x) > BAND for x in b]),
                    "longest_below_minus_50bp_h": longest_run([x < -BAND for x in b])}
    ranked = sorted(pre, key=lambda r: r[3])
    def bracket(q):
        pos = q * (len(ranked) - 1)
        return {"q": q, "pos": pos, "lo": ranked[int(pos)], "hi": ranked[min(int(pos) + 1, len(ranked) - 1)]}
    res["order_stats"] = {"p0.1": bracket(0.001), "p1": bracket(0.01), "worst": ranked[0]}
    res["usdc_usdt"] = (min(usdc[h] for h in usdc if pre[0][0] <= h <= pre[-1][0]), max(usdc[h] for h in usdc if pre[0][0] <= h <= pre[-1][0]))
    check(res, f"pre-break window: {len(pre)} traded XMR1 hours from {ts(pre[0][0])} to {ts(pre[-1][0])} UTC, each with a "
               f"KuCoin XMR-USDT and USDC-USDT close", len(pre) > 2000)
    check(res, f"USDC-USDT stayed within 1% of par over the window ({res['usdc_usdt'][0]:.4f} to {res['usdc_usdt'][1]:.4f})",
          0.99 < res["usdc_usdt"][0] and res["usdc_usdt"][1] < 1.01)
    st = res["stats"]
    res["haircut_peg"] = {"99%": max(0.0, -st["p1"]), "99.9%": max(0.0, -st["p0.1"]), "worst": max(0.0, -st["min"])}
    # 3. The break
    last_pre = pre[-1]
    after = [r for r in rows if brk[0] <= r[0] < brk[0] + 96 * H]
    res["break"] = {"hour": brk[0], "last_pre": last_pre, "first": brk, "next96": after,
                    "loss_first_hour": 1 - brk[1] / last_pre[1], "loss_vs_monero": -brk[3]}
    def first_from(ms):
        nxt = [r for r in rows if r[0] >= ms]
        return nxt[0] if nxt else None
    res["break"]["after_1h"] = first_from(brk[0] + H)
    res["break"]["after_24h"] = first_from(brk[0] + 24 * H)
    res["break"]["after_7d"] = first_from(brk[0] + 7 * 86400 * 1000)
    br_hours = [hourly[h] for h in sorted(hourly) if brk[0] - 6 * H <= h <= brk[0] + 6 * H]
    res["break"]["window_candles"] = br_hours
    check(res, f"break hour {ts(brk[0])} UTC: close {brk[1]} against Monero {brk[2]:.2f} (basis {brk[3] * 100:.2f}%); "
               f"last pre-break traded hour {ts(last_pre[0])} closed {last_pre[1]} (basis {last_pre[3] * 100:+.2f}%)",
          brk[0] - last_pre[0] <= 6 * H and abs(last_pre[3]) < 0.05)
    # 4. Supply and the Monero-named tokens
    meta = src.hl({"type": "spotMeta"}, "Hyperliquid spotMeta")
    tok = {x["index"]: x for x in meta["tokens"]}
    pair = next(u for u in meta["universe"] if u["name"] == PAIR)
    check(res, f"{PAIR} trades token {XMR1} ({tok[XMR1]['name']}, \"{tok[XMR1].get('fullName')}\") against USDC; "
               f"isCanonical {tok[XMR1]['isCanonical']}", pair["tokens"] == [XMR1, 0] and not tok[XMR1]["isCanonical"])
    res["tokens"] = []
    for i in [XMR1] + LATER_TOKENS:
        d = src.hl({"type": "tokenDetails", "tokenId": tok[i]["tokenId"]}, f"Hyperliquid tokenDetails {tok[i]['name']}")
        res["tokens"].append({"index": i, "name": tok[i]["name"], "full_name": tok[i].get("fullName"),
                              "canonical": tok[i]["isCanonical"], "deployer": d["deployer"], "deploy_time": d["deployTime"],
                              "max_supply": d["maxSupply"], "total": d["totalSupply"], "circulating": d["circulatingSupply"],
                              "mark": d["markPx"]})
    hx = next(x for x in res["tokens"] if x["name"] == "HXMR")
    x1 = res["tokens"][0]
    check(res, f"HXMR (\"{hx['full_name']}\") was deployed {hx['deploy_time'][:16]} by {hx['deployer'][:10]}..., not XMR1's "
               f"deployer {x1['deployer'][:10]}...", hx["deployer"] != x1["deployer"])
    # 5. A666 exposure: holdings in the epoch 7 and 8 reader logs, then the owner's public fills
    exp = src.get(EXPECTED_RESULTS, None, "Post Fiat expected-results.json (postfiatl1v2 db159c4)")
    e8 = next(e for e in exp["epochs"] if int(e["observation_epoch"]) == 8)
    gross8, nav8 = int(e8["gross_assets"]) / 1e8, int(e8["verified_net_assets"]) / 1e8
    res["epoch8_gross"], res["epoch8_nav"] = gross8, nav8
    res["epochs"] = {}
    for ep, blk in EPOCH_BLOCKS.items():
        rc = src.get(HYPEREVM, {"jsonrpc": "2.0", "id": 1, "method": "eth_getBlockReceipts", "params": [hex(blk)]},
                     f"HyperEVM eth_getBlockReceipts (A666 epoch {ep})")["result"]
        lg = [x for r in rc for x in r["logs"] if x["address"].lower() == READER][0]
        d = bytes.fromhex(lg["data"][2:])
        p = d[word(d, 32) + 32:word(d, 32) + 32 + word(d, word(d, 32))]
        so = word(p, 224)
        spots = {word(p, so + 32 + 160 * i): (word(p, so + 64 + 160 * i), word(p, so + 160 + 160 * i)) for i in range(word(p, so))}
        res["epochs"][ep] = {"units": spots[XMR1][0] / 1e8, "price": spots[XMR1][1] / 1e8}
    fills = []
    t = 1780000000000
    while True:
        page = src.hl({"type": "userFillsByTime", "user": OWNER, "startTime": t, "endTime": FETCH_END},
                      f"Hyperliquid userFillsByTime(owner) from {t}")
        fills += page
        if len(page) < 2000:
            break
        t = page[-1]["time"] + 1
    xf = sorted((f for f in fills if f["coin"] == PAIR), key=lambda f: f["time"])
    res["fills"] = xf
    buys = [f for f in xf if f["side"] == "B" and f["time"] < EPOCH8_TIME_MS]
    # startPosition shows the first 0.16 lot had left the account before the next buy; the later buys net of their
    # XMR1-denominated fees make up the holding exactly
    net = sum(float(f["sz"]) - (float(f["fee"]) if f["feeToken"] == "XMR1" else 0.0) for f in buys[1:])
    res["buys_net"] = net
    check(res, f"the Jun 11-12 buys net of their XMR1 fees, after the first 0.16 lot (gone before the next fill: its "
               f"startPosition is {buys[1]['startPosition']}), sum to {net:.6f} XMR1 = the epoch holding",
          abs(net - res["epochs"][8]["units"]) < 1e-9 and float(buys[1]["startPosition"]) == 0.0)
    after8 = [f for f in xf if f["time"] > EPOCH8_TIME_MS]
    sold = sum(float(f["sz"]) for f in after8 if f["side"] == "A")
    bought = sum(float(f["sz"]) for f in after8 if f["side"] == "B")
    check(res, f"after the epoch-8 checkpoint the owner's {PAIR} fills sell {sold:.6f} and buy {bought:.6f} XMR1: the epoch-8 "
               f"holding {res['epochs'][8]['units']:.8f} - {sold:.6f} + {bought:.6f} = "
               f"{res['epochs'][8]['units'] - sold + bought:.8f}, the zero balance held now",
          abs(res["epochs"][8]["units"] - sold + bought) < 1e-9)
    spot_now = src.hl({"type": "spotClearinghouseState", "user": OWNER}, "Hyperliquid spotClearinghouseState(owner), now")
    res["owner_now"] = [b_ for b_ in spot_now["balances"] if float(b_["total"]) != 0]
    check(res, "the owner holds no XMR1 now", all(b_["coin"] != "XMR1" for b_ in res["owner_now"]))
    dep = src.hl({"type": "spotClearinghouseState", "user": x1["deployer"]}, "Hyperliquid spotClearinghouseState(XMR1 deployer), now")
    dep_bal = sum(float(b_["total"]) for b_ in dep["balances"] if b_["coin"] == "XMR1")
    res["supply"] = {"max": float(x1["max_supply"]), "total": float(x1["total"]), "circulating": float(x1["circulating"]),
                     "deployer_now": dep_bal, "outside_deployer": float(x1["total"]) - dep_bal}
    held = res["epochs"][8]["units"]
    a24 = res["break"]["after_24h"]
    res["counterfactual"] = {"units": held, "pre": last_pre[1], "post": a24[1], "post_hour": a24[0],
                             "loss_usd": held * (last_pre[1] - a24[1]),
                             "loss_nav_pct": held * (last_pre[1] - a24[1]) / nav8 * 100,
                             "share_gross_pct": held * res["epochs"][8]["price"] / gross8 * 100}
    # 6. The jump-risk term, worked with the white paper's sec. 1.5 example (V_liq 8.6M, V_NAV 10M, rho_min 0.85)
    jump_loss = -res["break"]["after_24h"][3]          # jump loss L: loss vs Monero one day after the break hour
    res["jump"] = {"jump_loss": jump_loss, "b_max_paper": jump_cap(8_600_000, 10_000_000, 0.85, jump_loss),
                   "b_max_paper_full": jump_cap(8_600_000, 10_000_000, 0.85, 1.0)}
    check(res, f"jump cap on the paper's example: B_max = (8.6M - 0.85 x 10M) / (0.15 x {jump_loss:.4f}) = "
               f"${res['jump']['b_max_paper']:,.0f}", abs(res["jump"]["b_max_paper"] - 100_000 / (0.15 * jump_loss)) < 1e-6)
    res["daily"] = daily
    return res


def report_md(res):
    st, hc, br = res["stats"], res["haircut_peg"], res["break"]
    L = ["# XMR1 on Hyperliquid: peg-based haircut vs the 2026-11-20 break", "",
         f"Hourly window {ts(res['window'][0])} to {ts(res['window'][1])} UTC: {res['window'][2]} traded XMR1 hours before the "
         "break (Hyperliquid serves the last 5,000 hourly candles). Basis = XMR1 close / (KuCoin XMR-USDT close / "
         "KuCoin USDC-USDT close) - 1.", "",
         "## Basis before the break", "", "| Statistic | Basis |", "|---|---:|"]
    for k in ("median", "mean", "p0.1", "p1", "p5", "p95", "p99", "p99.9", "min", "max"):
        L.append(f"| {k} | {st[k] * 1e4:+.1f} bp |")
    L += [f"| hours beyond +/-50 bp | {st['share_beyond_50bp'] * 100:.2f}% |",
          f"| longest run beyond +/-50 bp | {st['longest_beyond_50bp_h']} h |",
          f"| longest run below -50 bp | {st['longest_below_minus_50bp_h']} h |", "",
          "## Haircut the peg statistics would have set vs the realized price loss", "",
          "| Measure | Value |", "|---|---:|",
          f"| Peg haircut at 99% (minus the 1st-percentile basis) | {hc['99%'] * 100:.2f}% |",
          f"| Peg haircut at 99.9% | {hc['99.9%'] * 100:.2f}% |",
          f"| Worst pre-break hour | {hc['worst'] * 100:.2f}% |"]
    for k, lab in (("p0.1", "0.1st percentile"), ("p1", "1st percentile")):
        o = res["order_stats"][k]
        L.append(f"| {lab}: position {o['pos']:.2f} of 0..{res['window'][2] - 1}, between {ts(o['lo'][0])} (XMR1 {o['lo'][1]} vs "
                 f"Monero {o['lo'][2]:.3f}, {o['lo'][3] * 1e4:.1f} bp) and {ts(o['hi'][0])} (XMR1 {o['hi'][1]} vs Monero "
                 f"{o['hi'][2]:.3f}, {o['hi'][3] * 1e4:.1f} bp) | {quantile([r[3] for r in [o['lo'], o['hi']]], o['pos'] - int(o['pos'])) * 1e4:.1f} bp |")
    w_ = res["order_stats"]["worst"]
    L.append(f"| Worst hour: {ts(w_[0])} (XMR1 {w_[1]} vs Monero {w_[2]:.3f}) | {w_[3] * 1e4:.1f} bp |")
    L += [
          f"| Realized price loss, break-hour close vs the last pre-break close | {br['loss_first_hour'] * 100:.2f}% |"]
    for lab, r in (("break hour", br["first"]), ("1 hour later", br["after_1h"]), ("24 hours later (the jump loss L used below)", br["after_24h"]),
                   ("7 days later", br["after_7d"])):
        L.append(f"| Loss vs Monero, {lab} ({ts(r[0])} UTC: XMR1 {r[1]} vs Monero {r[2]:.2f}) | {-r[3] * 100:.2f}% |")
    L += ["",
          "## The break, hour by hour (Hyperliquid candles, verbatim fields)", "",
          "| Hour (UTC) | Open | High | Low | Close | Volume (XMR1) | Trades |", "|---|---:|---:|---:|---:|---:|---:|"]
    for c in br["window_candles"]:
        L.append(f"| {ts(c['t'])} | {c['o']} | {c['h']} | {c['l']} | {c['c']} | {c['v']} | {c['n']} |")
    L += ["", "## Monero-named tokens on Hyperliquid spot (tokenDetails)", "",
          "| Token | Name | Canonical | Deployer | Deployed (UTC) | Max supply | Circulating | Mark now |", "|---|---|---|---|---|---:|---:|---:|"]
    for x in res["tokens"]:
        L.append(f"| {x['index']} {x['name']} | {x['full_name']} | {x['canonical']} | {x['deployer']} | {x['deploy_time'][:19]} | "
                 f"{x['max_supply']} | {x['circulating']} | {x['mark']} |")
    cf = res["counterfactual"]
    L += ["", "## A666 reserve exposure path (public reads)", "",
          f"- Epoch 7 reader log: {res['epochs'][7]['units']:.8f} XMR1 at ${res['epochs'][7]['price']:,.3f}.",
          f"- Epoch 8 reader log: {res['epochs'][8]['units']:.8f} XMR1 at ${res['epochs'][8]['price']:,.3f}, "
          f"{cf['share_gross_pct']:.2f}% of epoch-8 gross.", "- Owner fills in XMR1 (verbatim fields: time, side, px, sz, dir):"]
    L += [f"  - {ts(f['time'])} {f['side']} {f['px']} {f['sz']} ({f.get('dir')})" for f in res["fills"]]
    L += [f"- Owner spot balances now: " + ", ".join(f"{b['coin']} {b['total']}" for b in res["owner_now"]) + ".",
          f"- The Jun 11-12 buys total {sum(float(f['sz']) for f in res['fills'] if f['side'] == 'B'):.2f} XMR1. The first "
          "0.16 lot had left the account before the next buy (that fill's startPosition is 0.0); the other three buys net of "
          f"their XMR1 fees sum to {res['buys_net']:.6f}, the holding at epochs 7 and 8.",
          f"- Had the epoch-8 holding been held through the break to {ts(cf['post_hour'])} UTC: {cf['units']:.6f} x "
          f"({cf['pre']} - {cf['post']}) = ${cf['loss_usd']:,.2f}. For scale only (Nov 20-21 prices against the Aug 2 NAV, "
          f"not a re-marked NAV): {cf['loss_nav_pct']:.2f}% of epoch-8 NAV ${res['epoch8_nav']:,.2f}.", "",
          "## XMR1 supply (tokenDetails and the deployer's balance, read now)", "",
          f"Max {res['supply']['max']:,.2f}; total {res['supply']['total']:,.8f}; circulating {res['supply']['circulating']:,.8f}; "
          f"held by the deployer now {res['supply']['deployer_now']:,.8f}; outside the deployer now "
          f"{res['supply']['outside_deployer']:,.8f}. Public reads give no supply at the break hour.", "",
          "## Jump-risk term", "",
          f"Jump loss from this one event: L = {res['jump']['jump_loss']:.4f}. Haircut: h_b = max(h_peg 99.9%, J x L), J = 1 for a "
          "non-canonical token whose reserve cannot be checked from public reads. Alternatively, cap bridged collateral that "
          "counts in V_liq at full value: B_max = (V_liq - rho_min V_NAV) / ((1 - rho_min) L). On the white paper's sec. 1.5 "
          f"example (V_liq 8.6M, V_NAV 10M, rho_min 0.85): B_max = ${res['jump']['b_max_paper']:,.0f} "
          f"(${res['jump']['b_max_paper_full']:,.0f} at L = 1).", "",
          "## Checks", ""] + [f"- {'PASS' if ok else 'FAIL'} {t}" for t, ok in res["checks"]]
    return "\n".join(L) + "\n"


BULK = "reads_xmr1_bulk.json"


def write_archives(path, archive, used):
    reads = [archive_index for archive_index in archive["reads"]]
    keyed = {Source.key(r["url"], r["body"]): r for r in reads}
    reads = [keyed[k] for k in used if k in keyed]
    big = [r for r in reads if "candleSnapshot" in json.dumps(r["body"]) and "1h" in json.dumps(r["body"])
           or r["url"].startswith("https://api.kucoin.com") or "userFillsByTime" in json.dumps(r["body"])
           or r["body"] == {"type": "spotMeta"}]
    small = [r for r in reads if r not in big]
    for target, rs in ((path, small), (os.path.join(os.path.dirname(path) or ".", BULK), big)):
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{"note": "Raw public responses, one per line, in read order.",\n"reads": [\n'
                     + ",\n".join(json.dumps(r, sort_keys=True) for r in rs) + "\n]}\n")


def read_archives(path):
    with open(path, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(os.path.join(os.path.dirname(path) or ".", BULK), encoding="utf-8") as fh:
        a["reads"] += json.load(fh)["reads"]
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archive", default="reads_xmr1.json")
    ap.add_argument("--report", default="report_xmr1_break.md")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    archive = read_archives(a.archive) if (not a.fetch or (a.resume and os.path.exists(a.archive))) else {}
    src = Source(archive, a.fetch)
    try:
        res = run(src)
    finally:
        if a.fetch:
            write_archives(a.archive, archive, src.used)
    md = report_md(res)
    with open(a.report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for t, ok in res["checks"] if not ok]
    print(f"\n{len(res['checks']) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
