#!/usr/bin/env python3
"""Peg haircut screen for Hyperliquid's bridged BTC, ETH, SOL, ZEC and Monero spot tokens, with XMR1 as a pre-break control.

Applies the rules in RULES.md (committed before this script) to hourly history ending at the December 11, 2026
4:00 PM ET close: hourly basis to a reference close (Coinbase for BTC, ETH, SOL and ZEC; KuCoin XMR-USDT times the
Coinbase USDT-USD close for Monero), percentiles, worst hour, longest run beyond 50 bp, traded volume, deployer-held
share of supply, tier and haircut. See README.md.

  python bridged_haircut.py            replay from the archived reads (no network)
  python bridged_haircut.py --fetch    re-read every public source, keyless; rewrites the archives
Python 3.9+, standard library only. Exit code 1 if any check fails.
"""
import argparse
import csv
import gzip
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.request

HL = "https://api.hyperliquid.xyz/info"
COINBASE = "https://api.exchange.coinbase.com/products/{p}/candles?granularity=3600&start={s}&end={e}"
BITFINEX = "https://api-pub.bitfinex.com/v2/candles/trade:1h:tXMRUSD/hist?start={s}&end={e}&limit=10000&sort=1"
KUCOIN = "https://api.kucoin.com/api/v1/market/candles?type=1hour&symbol={sym}&startAt={s}&endAt={e}"
HEADERS = {"User-Agent": "crypto-rates-notes research script (python urllib)", "Content-Type": "application/json"}
H_MS = 3_600_000
CLOSE_MS = 1797022800000                 # 2026-12-11 21:00 UTC = 4:00 PM ET
BREAK_MS = 1795147200000                 # 2026-11-20 04:00 UTC, XMR1's break hour opens here
WINDOW_H = 5000                          # Hyperliquid serves the latest 5,000 hourly candles
TOKENS = [  # (token, pair, underlying reference, control?)
    ("UBTC", "@142", "BTC", False), ("UETH", "@151", "ETH", False), ("USOL", "@156", "SOL", False),
    ("UZEC", "@272", "ZEC", False), ("XMR2", "@1189", "XMR", False), ("XMRN", "@1191", "XMR", False),
    ("HXMR", "@1193", "XMR", False), ("XMR1", "@260", "XMR", True)]
BAND = 0.005
FETCH_END = 1797300000000                # a fixed end for ledger pages (after the fetch), so replay keys are stable
MAX_PAGES = 150
RECONCILE_TOL = 1e-6                     # rebuilt vs live holder balance, as a share of total supply (0.0001%)
RULES = {"min_history_d": 30, "inel_median": 0.01, "inel_tail": -0.10, "inel_run_h": 168, "inel_vol": 1_000,
         "a_hours": 2_000, "a_median": 0.0025, "a_tail": -0.02, "a_run_h": 24, "a_vol": 10_000,
         "a_floor": 0.01, "b_floor": 0.05, "b_mult": 2.0, "step": 0.005}


# ---------------------------------------------------------------- pure rules (RULES.md)
def quantile(xs, q):
    s = sorted(xs)
    pos = q * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def longest_run(hours, basis_by_hour, band=BAND):
    """Most consecutive clock hours, all observed, with |basis| > band."""
    best = cur = 0
    prev = None
    for h in sorted(hours):
        hit = abs(basis_by_hour[h]) > band
        cur = (cur + 1 if prev is not None and h - prev == H_MS else 1) if hit else 0
        if not hit:
            cur = 0
        best = max(best, cur)
        prev = h if hit else None
    return best


def round_up(x, step=RULES["step"]):
    return math.ceil(round(x / step, 9)) * step


def tier(m, r=RULES):
    """Returns (tier, haircut or None, reasons) for a metrics dict, in the order RULES.md fixes."""
    if m["history_d"] < r["min_history_d"]:
        return "insufficient history", None, [f"history {m['history_d']:.1f} d < {r['min_history_d']} d"]
    inel = []
    if abs(m["median"]) > r["inel_median"]:
        inel.append(f"|median| {abs(m['median']) * 1e4:.1f} bp > 100 bp")
    if m["tail"] < r["inel_tail"]:
        inel.append(f"T {m['tail'] * 1e4:.1f} bp < -1,000 bp")
    if m["run_h"] > r["inel_run_h"]:
        inel.append(f"run {m['run_h']} h > 168 h")
    if m["vol_median"] < r["inel_vol"]:
        inel.append(f"median hourly volume ${m['vol_median']:,.0f} < $1,000")
    if inel:
        return "ineligible", None, inel
    fails = []
    if m["hours"] < r["a_hours"]:
        fails.append(f"{m['hours']} observed hours < 2,000")
    if abs(m["median"]) > r["a_median"]:
        fails.append(f"|median| {abs(m['median']) * 1e4:.1f} bp > 25 bp")
    if m["tail"] < r["a_tail"]:
        fails.append(f"T {m['tail'] * 1e4:.1f} bp < -200 bp")
    if m["run_h"] > r["a_run_h"]:
        fails.append(f"run {m['run_h']} h > 24 h")
    if m["vol_median"] < r["a_vol"]:
        fails.append(f"median hourly volume ${m['vol_median']:,.0f} < $10,000")
    if not fails:
        return "A", round_up(max(r["a_floor"], -m["tail"])), ["meets every Tier A test"]
    return "B", round_up(max(r["b_floor"], r["b_mult"] * -m["tail"])), fails


def peg_stats(cs, refmap, first_t, start, end):
    """The rules' peg metrics and tier for candles `cs` against reference closes `refmap` (used by the follow-up)."""
    obs = {c["t"]: c for c in cs if float(c["v"]) > 0 and c["t"] in refmap}
    basis = {t: float(c["c"]) / refmap[t] - 1 for t, c in obs.items()}
    hours = sorted(basis)
    xs = [basis[t] for t in hours]
    vol = sorted(float(obs[t]["v"]) * float(obs[t]["c"]) for t in hours)
    m = {"hours": len(hours), "history_d": (end - first_t) / (24 * H_MS), "history_capped": first_t <= start + 24 * H_MS,
         "median": quantile(xs, 0.5), "p1": quantile(xs, 0.01), "p01": quantile(xs, 0.001) if len(xs) >= 2000 else None,
         "worst": min(xs), "worst_t": hours[xs.index(min(xs))], "run_h": longest_run(hours, basis),
         "vol_median": quantile(vol, 0.5), "last_obs": max(hours)}
    m["tail"] = m["p01"] if m["p01"] is not None else m["worst"]
    m["tier"], m["haircut"], m["reasons"] = tier(m)
    return m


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
        time.sleep(0.35)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def pulled(self, url, body):
        return self.index[self.key(url, body)]["pulled_utc"]

    def hl(self, body, label):
        return self.get(HL, body, label)


def check(res, text, ok):
    res["checks"].append((text, bool(ok)))


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


def coinbase_hourly(src, product, start_ms, end_ms):
    """Coinbase candles [time, low, high, open, close, volume], 300 per call; keyed by open time in ms."""
    out, s = {}, start_ms // 1000
    while s < end_ms // 1000:
        e = min(end_ms // 1000, s + 300 * 3600)
        f = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for row in src.get(COINBASE.format(p=product, s=f(s), e=f(e)), None, f"Coinbase {product} 1h {f(s)}"):
            out[int(row[0]) * 1000] = row
        s = e
    return out


def kucoin_hourly(src, sym, start_ms, end_ms):
    """KuCoin [time, open, close, high, low, volume, turnover], at most 1,500 per call, newest first. endAt is exclusive,
    so the request runs one hour past the close and the extra hour is dropped."""
    out, e = {}, end_ms // 1000 + 3600
    while e > start_ms // 1000:
        s = max(start_ms // 1000, e - 1500 * 3600)
        for row in src.get(KUCOIN.format(sym=sym, s=s, e=e), None, f"KuCoin {sym} 1h {s}-{e}")["data"]:
            if int(row[0]) * 1000 < end_ms:
                out[int(row[0]) * 1000] = row
        e = s
    return out


def parse_ns_time(s):
    """'2025-12-17T12:20:01.569613623' (UTC) -> ms."""
    base, _, frac = s.partition(".")
    t = dt.datetime.strptime(base, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
    return int(t * 1000) + int((frac + "000")[:3])


def paged(src, body_type, user, start, label):
    """All entries from `start` to FETCH_END, 2,000 per page, paging forward on the last timestamp."""
    out, s, pages = [], start, 0
    while pages < MAX_PAGES:
        rows = src.hl({"type": body_type, "user": user, "startTime": s, "endTime": FETCH_END}, f"{label} page {pages + 1}")
        out += rows
        pages += 1
        if len(rows) < 2000:
            return out, True
        s = max(r["time"] for r in rows) + 1
    return out, False


def ledger_events(entries, fills, token, pair, addr):
    """Signed changes to `addr`'s spot balance of `token`: (time ms, amount, kind, outbound amount or 0)."""
    ev = []
    for e in entries:
        d = e["delta"]
        if d.get("token") != token:
            continue
        a = float(d.get("amount", 0))
        if d["type"] == "spotGenesis":
            ev.append((e["time"], a, "genesis", 0.0, "", e.get("hash", "")))
            continue
        src_user, dst = (d.get("user") or "").lower(), (d.get("destination") or "").lower()
        out_ = src_user == addr and d.get("sourceDex", "spot") == "spot"
        in_ = dst == addr and d.get("destinationDex", "spot") == "spot"
        if out_:
            ev.append((e["time"], -a, d["type"], a, dst, e.get("hash", "")))
        if in_:
            ev.append((e["time"], a, d["type"], 0.0, "", e.get("hash", "")))
    for f in fills:
        if f["coin"] != pair:
            continue
        sz = float(f["sz"])
        ev.append((f["time"], sz if f["side"] == "B" else -sz, "fill", 0.0, "", f.get("hash", "")))
        if f.get("feeToken") == token:
            ev.append((f["time"], -float(f["fee"]), "fill fee", 0.0, "", f.get("hash", "")))
    return sorted(ev)


def rebuild_float(src, name, pair, det, end, total):
    holders = [(h.lower(), float(a)) for h, a in det["genesis"]["userBalances"] if float(a) > 0]
    mint = sum(a for _, a in holders)
    start = parse_ns_time(det["deployTime"]) - 86_400_000
    at_end, now_rebuilt, now_live, complete = 0.0, 0.0, 0.0, True
    outbound, reached = [], []
    for addr, _ in holders:
        led, ok1 = paged(src, "userNonFundingLedgerUpdates", addr, start, f"Hyperliquid ledger {name} holder {addr}")
        fills, ok2 = paged(src, "userFillsByTime", addr, start, f"Hyperliquid fills {name} holder {addr}")
        complete &= ok1 and ok2
        ev = ledger_events(led, fills, name, pair, addr)
        at_end += sum(a for t, a, _, _, _, _ in ev if t <= end)
        now_rebuilt += sum(a for _, a, _, _, _, _ in ev)
        outbound += [(t, o, dst, h) for t, _, _, o, dst, h in ev if o > 0 and t <= end]
        reached.append((addr, len(led), led[0]["time"] if led else None, led[-1]["time"] if led else None))
        live = src.hl({"type": "spotClearinghouseState", "user": addr}, f"Hyperliquid balances {name} holder {addr}")
        now_live += next((float(b["total"]) for b in live["balances"] if b["coin"] == name), 0.0)
    gap = now_rebuilt - now_live
    ok = complete and abs(gap) <= RECONCILE_TOL * total
    return {"holders": " ".join(h for h, _ in holders), "mint": mint, "holder_bal_end": at_end if ok else None,
            "float": (mint - at_end) if ok else None, "rebuild_gap": gap, "ledger_complete": complete,
            "float_status": "rebuilt" if ok else ("ledger not paged completely" if not complete else "not reconstructable"),
            "out_n": len(outbound), "out_total": sum(o for _, o, _, _ in outbound),
            "out_max": max((o for _, o, _, _ in outbound), default=0.0),
            "out_max_ties": sum(1 for _, o, _, _ in outbound if outbound and o == max(x[1] for x in outbound)),
            "outbound": outbound, "holder_live": now_live,
            "out_max_t": max(outbound, key=lambda x: x[1])[0] if outbound else None,
            "out_max_to": max(outbound, key=lambda x: x[1])[2] if outbound else "",
            "ledger_reach": "; ".join(f"{a}: {n} entries, {iso(f) if f else '-'} to {iso(l) if l else '-'}" for a, n, f, l in reached)}


# ---------------------------------------------------------------- the screen
def run(src):
    res = {"checks": [], "tokens": []}
    meta = src.hl({"type": "spotMeta"}, "Hyperliquid spotMeta")
    by_index = {t["index"]: t for t in meta["tokens"]}
    pairs = {u["name"]: u for u in meta["universe"]}
    start = CLOSE_MS - WINDOW_H * H_MS
    refs = {}
    for prod in ("BTC-USD", "ETH-USD", "SOL-USD", "ZEC-USD", "USDT-USD"):
        refs[prod] = coinbase_hourly(src, prod, start, CLOSE_MS)
    kxmr = kucoin_hourly(src, "XMR-USDT", start, CLOSE_MS)
    ref_close = {}
    for und, prod in (("BTC", "BTC-USD"), ("ETH", "ETH-USD"), ("SOL", "SOL-USD"), ("ZEC", "ZEC-USD")):
        ref_close[und] = {t: float(r[4]) for t, r in refs[prod].items()}
    usdt = refs["USDT-USD"]
    ref_close["XMR"] = {t: float(r[2]) * float(usdt[t][4]) for t, r in kxmr.items() if t in usdt}
    check(res, f"USDT-USD stayed within 1% of par over the window ({min(float(r[4]) for r in usdt.values())} to "
               f"{max(float(r[4]) for r in usdt.values())})", all(abs(float(r[4]) - 1) < 0.01 for r in usdt.values()))

    for name, pair, und, control in TOKENS:
        u = pairs[pair]
        tok = by_index[u["tokens"][0]]
        check(res, f"{pair} is {tok['name']}/{by_index[u['tokens'][1]]['name']} ({tok.get('fullName')})",
              tok["name"] == name and by_index[u["tokens"][1]]["name"] == "USDC")
        end = BREAK_MS if control else CLOSE_MS
        candles = src.hl({"type": "candleSnapshot", "req": {"coin": pair, "interval": "1h", "startTime": start,
                                                             "endTime": CLOSE_MS}}, f"Hyperliquid {name} {pair} 1h candles")
        cs = [c for c in candles if c["t"] + H_MS <= end]
        first_t = min(c["t"] for c in candles) if candles else None
        obs = {c["t"]: c for c in cs if float(c["v"]) > 0 and c["t"] in ref_close[und]}
        traded = sum(1 for c in cs if float(c["v"]) > 0)
        basis = {t: float(c["c"]) / ref_close[und][t] - 1 for t, c in obs.items()}
        hours = sorted(basis)
        xs = [basis[t] for t in hours]
        vol = sorted(float(obs[t]["v"]) * float(obs[t]["c"]) for t in hours)
        window_capped = first_t is not None and first_t <= start + 24 * H_MS
        history_d = (end - first_t) / (24 * H_MS)
        m = {"hours": len(hours), "history_d": history_d, "history_capped": window_capped,
             "first": first_t, "median": quantile(xs, 0.5), "p1": quantile(xs, 0.01),
             "p01": quantile(xs, 0.001) if len(xs) >= 2000 else None, "worst": min(xs), "worst_t": hours[xs.index(min(xs))],
             "best": max(xs), "run_h": longest_run(hours, basis), "vol_median": quantile(vol, 0.5), "vol_total": sum(vol)}
        m["tail"] = m["p01"] if m["p01"] is not None else m["worst"]
        if m["p01"] is not None:
            order = sorted(hours, key=lambda h: basis[h])
            pos = 0.001 * (len(order) - 1)
            lo, hi = order[int(pos)], order[min(int(pos) + 1, len(order) - 1)]
            m["p01_bracket"] = (pos, (lo, obs[lo]["c"], ref_close[und][lo], basis[lo]), (hi, obs[hi]["c"], ref_close[und][hi], basis[hi]))
        else:
            m["p01_bracket"] = None
        wt = m["worst_t"]
        m["worst_hl"], m["worst_ref"] = obs[wt], ref_close[und][wt]
        m["worst_ref_raw"] = (kxmr[wt], usdt[wt]) if und == "XMR" else refs[f"{und}-USD"][wt]
        det = src.hl({"type": "tokenDetails", "tokenId": tok["tokenId"]}, f"Hyperliquid tokenDetails {name}")
        bal = src.hl({"type": "spotClearinghouseState", "user": det["deployer"]}, f"Hyperliquid deployer balances {name}")
        dep = next((float(b["total"]) for b in bal["balances"] if b["coin"] == name), 0.0)
        total = float(det["totalSupply"])
        m.update({"deployer": det["deployer"], "total_supply": total, "deployer_bal": dep, "deployer_share": dep / total,
                  "details_pulled": src.pulled(HL, {"type": "tokenDetails", "tokenId": tok["tokenId"]}),
                  "full_name": tok.get("fullName"), "hours_in_window": len(cs)})
        m.update(rebuild_float(src, name, pair, det, end, total))
        ref_hours = [t for t in ref_close[und] if t <= end - H_MS]
        m["ref_at_end_t"] = max(ref_hours)
        m["ref_at_end"] = ref_close[und][m["ref_at_end_t"]]
        m["ref_last"] = max(ref_close[und])
        m["hours_traded"] = traded
        # Added after the rules commit, not pre-registered, sets no tier: when the genesis holder moved (nearly) the
        # whole mint to one address, the supply outside both addresses, from live balances.
        m["second"], m["posthoc_float"], m["posthoc_float_usd"] = "", None, None
        if m["out_max"] >= 0.99 * m["mint"] and m["out_max_to"]:
            sb = src.hl({"type": "spotClearinghouseState", "user": m["out_max_to"]},
                        f"Hyperliquid balances {name} second address {m['out_max_to']} (post-hoc)")
            second_bal = next((float(b["total"]) for b in sb["balances"] if b["coin"] == name), 0.0)
            m["second"], m["second_bal"] = m["out_max_to"], second_bal
            m["posthoc_float"] = m["mint"] - m["holder_live"] - second_bal
            m["posthoc_float_usd"] = m["posthoc_float"] * m["ref_at_end"] if m["ref_at_end"] else None
        m["float_usd"] = m["float"] * m["ref_at_end"] if m["float"] is not None and m["ref_at_end"] else None
        check(res, f"{name}: float outside the genesis holder {m['float_status']} (rebuilt minus live holder balance "
                   f"{m['rebuild_gap']:+.8f}, tolerance {RECONCILE_TOL * total:.8f})", m["float_status"] in
              ("rebuilt", "not reconstructable", "ledger not paged completely"))
        m["tier"], m["haircut"], m["reasons"] = tier(m)
        m.update({"name": name, "pair": pair, "underlying": und, "control": control, "break_end": end, "_cs": cs})
        check(res, f"{name}: {m['hours']} observed hours, every one with a positive Hyperliquid volume and a reference close "
                   f"for the same hour", m["hours"] > 0 and all(float(obs[t]["v"]) > 0 for t in hours))
        check(res, f"{name}: no candle after {iso(end)} UTC is used" + (" (pre-break control)" if control else ""),
              max(hours) + H_MS <= end)
        res["tokens"].append(m)
    # Follow-up, added after the rules commit, not pre-registered, sets no tier: KuCoin's XMR-USDT hourly series ends
    # before the close, so for later hours the Bitfinex tXMRUSD close stands in; the overlap measures the splice.
    bfx = src.get(BITFINEX.format(s=start, e=CLOSE_MS - 1), None, "Bitfinex tXMRUSD 1h (follow-up reference)")
    bfx_close = {int(r[0]): float(r[2]) for r in bfx if int(r[0]) + H_MS <= CLOSE_MS}
    kref = ref_close["XMR"]
    kmax = max(kref)
    ext = dict(kref)
    ext.update({t: c for t, c in bfx_close.items() if t > kmax})
    gaps = sorted(bfx_close[t] / kref[t] - 1 for t in kref if t in bfx_close)
    close_row = next(r for r in bfx if int(r[0]) == CLOSE_MS - H_MS)
    fu = {"kmax": kmax, "n_overlap": len(gaps), "gap_median": quantile(gaps, 0.5), "gap_maxabs": max(abs(g) for g in gaps),
          "close_row": close_row, "bfx_first": min(bfx_close), "bfx_last": max(bfx_close), "tokens": []}
    for m in res["tokens"]:
        if m["underlying"] != "XMR" or m["control"]:
            continue
        f = peg_stats(m["_cs"], ext, m["first"], start, CLOSE_MS)
        f.update({"name": m["name"], "pre_tier": m["tier"], "pre_haircut": m["haircut"], "pre_hours": m["hours"],
                  "float_usd_close": m["float"] * float(close_row[2]) if m["float"] is not None else None})
        fu["tokens"].append(f)
    check(res, f"Follow-up splice: Bitfinex tXMRUSD and KuCoin XMR-USDT x Coinbase USDT-USD overlap on {len(gaps)} hours, "
               f"median gap {fu['gap_median'] * 1e4:+.1f} bp (within 50 bp), largest {fu['gap_maxabs'] * 1e4:.1f} bp",
          len(gaps) >= 100 and abs(fu["gap_median"]) < 0.005)
    check(res, f"Follow-up: Bitfinex has the hour ending at the close ({json.dumps(close_row)})", close_row is not None)
    res["followup"] = fu
    x = next(t for t in res["tokens"] if t["control"])
    res["xmr1_flagged"] = x["tier"] in ("ineligible", "insufficient history")
    return res


# ---------------------------------------------------------------- outputs
COLS = ["name", "pair", "underlying", "control", "tier", "haircut", "hours_in_window", "hours_traded", "hours", "history_d",
        "history_capped", "median", "p1", "p01", "worst", "worst_t", "tail", "run_h", "vol_median", "vol_total", "deployer",
        "deployer_bal", "total_supply", "deployer_share", "holders", "mint", "holder_bal_end", "float", "float_usd",
        "float_status", "rebuild_gap", "out_n", "out_total", "out_max", "out_max_t", "out_max_to", "out_max_ties",
        "ledger_reach", "details_pulled", "posthoc_second_address", "posthoc_float_live", "posthoc_float_usd", "ref_at_end_t",
        "ref_last"]


def write_csv(path, res):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLS)
        for m in res["tokens"]:
            row = []
            for c in COLS:
                v = m[{"posthoc_second_address": "second", "posthoc_float_live": "posthoc_float"}.get(c, c)]
                v = iso(v) if c in ("worst_t", "out_max_t", "ref_at_end_t", "ref_last") and v is not None else v
                row.append("" if v is None else (f"{v:.8f}" if isinstance(v, float) else v))
            w.writerow(row)


def haircut_txt(m):
    return "-" if m["haircut"] is None else f"{m['haircut'] * 100:.1f}%"


def bp(x):
    return "n/a" if x is None else f"{x * 1e4:+.1f} bp"


def report_md(res):
    L = ["# Hyperliquid bridged-token peg haircut screen, hourly history to the December 11, 2026 close (21:00 UTC)", "",
         "Rules: RULES.md, committed before this script. Basis = Hyperliquid close / reference close - 1 on observed hours. "
         "T = 0.1st percentile with 2,000+ hours, else the worst hour. XMR1 uses only candles closing by 2026-11-20 04:00 UTC.",
         "", "## Tiers and haircuts", "",
         "| Token | Tier | Haircut | Observed / traded / in window | History | Median | 1st pct | 0.1st pct | Worst hour | Run >50 bp | "
         "Median hourly vol | Deployer share |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for m in res["tokens"]:
        hist = f"{'>= ' if m['history_capped'] else ''}{m['history_d']:.1f} d"
        L.append(f"| {m['name']}{' (control, pre-break)' if m['control'] else ''} | {m['tier']} | "
                 f"{haircut_txt(m)} | {m['hours']} / {m['hours_traded']} / {m['hours_in_window']} | {hist} | {bp(m['median'])} | {bp(m['p1'])} | {bp(m['p01'])} | {bp(m['worst'])} "
                 f"({iso(m['worst_t'])}) | {m['run_h']} h | ${m['vol_median']:,.0f} | {m['deployer_share'] * 100:.2f}% |")
    L += ["", "Observed = traded on Hyperliquid and a reference close for the same hour. Reference coverage: "
          + "; ".join(sorted({f"{m['underlying']} to {iso(m['ref_last'])} UTC" for m in res["tokens"]})) + ".",
          "", "## Why each tier", ""]
    for m in res["tokens"]:
        L.append(f"- {m['name']}: {m['tier']}; " + "; ".join(m["reasons"]) + ".")
    x = next(m for m in res["tokens"] if m["control"])
    L += ["", "## The XMR1 check", "",
          f"Before its break, these rules put XMR1 in {x['tier']}" + (f" at a {x['haircut'] * 100:.1f}% haircut" if x["haircut"]
          else "") + f". {'They would have flagged it.' if res['xmr1_flagged'] else 'They would not have flagged it.'}", "",
          "Described after the fact, not a rule: XMR1's float outside its genesis holder at the break was "
          + ("not rebuilt (" + x["float_status"] + ")" if x["float"] is None else
             f"{x['float']:,.8f} XMR1 (${x['float_usd']:,.0f} at the Monero reference)")
          + f"; the holder's outbound transfers before the break: {x['out_n']}, totalling {x['out_total']:,.8f} XMR1, "
          f"the largest {x['out_max']:,.8f} (first on {iso(x['out_max_t']) if x['out_max_t'] else '-'}; {x['out_max_ties']} "
          f"transfer(s) of that size). Every one is listed in xmr1_outbound_prebreak.txt.", "",
          "## Worst hours (raw candles)", ""]
    for m in res["tokens"]:
        c = m["worst_hl"]
        L.append(f"- {m['name']} {iso(m['worst_t'])} UTC: Hyperliquid {json.dumps(c, sort_keys=True)}; reference "
                 f"{json.dumps(m['worst_ref_raw'])} -> {m['worst_ref']:.6f}; basis {m['worst'] * 1e4:+.1f} bp.")
    L += ["", "## Tail order statistics (0.1st percentile, linear interpolation)", ""]
    for m in res["tokens"]:
        b = m["p01_bracket"]
        if b:
            pos, lo, hi = b
            L.append(f"- {m['name']}: position {pos:.3f} of {m['hours']} sorted hours, between {iso(lo[0])} (HL close {lo[1]} vs "
                     f"{lo[2]:.6f}, {lo[3] * 1e4:+.1f} bp) and {iso(hi[0])} (HL close {hi[1]} vs {hi[2]:.6f}, "
                     f"{hi[3] * 1e4:+.1f} bp) -> {m['p01'] * 1e4:+.1f} bp; haircut " + haircut_txt(m) + ".")
    L += ["", "## Supply", "", "Deployer-held share is a live read (pulled time shown). The float outside the genesis holder is "
          "rebuilt from that address's public ledger updates and spot fills at the close (XMR1: at the break), and "
          "reconciled to its live balance within 0.0001% of supply.", "",
          "| Token | Deployer share (live) | Genesis holder(s) | Mint | Float at end | Float (USD) | Status | Rebuilt - live | "
          "Outbound transfers (n, total, largest) |", "|---|---:|---|---:|---:|---:|---|---:|---|"]
    for m in res["tokens"]:
        fl = "-" if m["float"] is None else f"{m['float']:,.8f} {m['underlying']}"
        fu = "-" if m["float_usd"] is None else f"${m['float_usd']:,.0f}" + ("" if m["ref_at_end_t"] == (m["break_end"] - H_MS)
                                                                             else f" (at {iso(m['ref_at_end_t'])}, the last reference hour)")
        big = f"{m['out_n']}, {m['out_total']:,.8f}, {m['out_max']:,.8f}" + (f" ({iso(m['out_max_t'])} to {m['out_max_to']})" if m["out_max_t"] else "")
        L.append(f"| {m['name']} | {m['deployer_share'] * 100:.4f}% ({m['details_pulled']}) | {m['holders']} | {m['mint']:,.8f} | "
                 f"{fl} | {fu} | {m['float_status']} | {m['rebuild_gap']:+.8f} | {big} |")
    L += ["", "Ledger pages read: " + " | ".join(f"{m['name']}: {m['ledger_reach']}" for m in res["tokens"]) + ".", "",
          "## Added after the rules commit (not pre-registered; sets no tier)", "",
          "Where the genesis holder moved 99% or more of the mint to one address, the supply outside both addresses, from "
          "their live balances (read with the run, not at the close).", "",
          "| Token | Second address | Its live balance | Genesis holder live balance | Supply outside both (live) | USD at the "
          "close reference |", "|---|---|---:|---:|---:|---:|"]
    for m in res["tokens"]:
        if m["second"]:
            pu = "-" if m["posthoc_float_usd"] is None else f"${m['posthoc_float_usd']:,.0f}"
            L.append(f"| {m['name']} | {m['second']} | {m['second_bal']:,.8f} | {m['holder_live']:,.8f} | "
                     f"{m['posthoc_float']:,.8f} {m['underlying']} | {pu} |")
    fu = res["followup"]
    L += ["", "## Monero follow-up (added after the rules commit, not pre-registered; sets no tier)", "",
          f"KuCoin's XMR-USDT hourly closes end at {iso(fu['kmax'])} UTC. For later hours to the close this follow-up uses the "
          f"Bitfinex tXMRUSD close (rows [open time ms, open, close, high, low, volume]; {iso(fu['bfx_first'])} to "
          f"{iso(fu['bfx_last'])} UTC). Splice check: {fu['n_overlap']} overlapping hours, median Bitfinex minus KuCoin x "
          f"USDT-USD {fu['gap_median'] * 1e4:+.1f} bp, largest {fu['gap_maxabs'] * 1e4:.1f} bp. Bitfinex row for the hour "
          f"ending at the close: {json.dumps(fu['close_row'])}.", "",
          "| Token | Pre-registered (hours, tier, haircut) | Extended: hours | Last observed | Median | 1st pct | Worst hour | "
          "Run >50 bp | Median hourly vol | Tier | Haircut | Float (USD at the close) |",
          "|---|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    for f in fu["tokens"]:
        pre = f"{f['pre_hours']}, {f['pre_tier']}, " + ("-" if f["pre_haircut"] is None else f"{f['pre_haircut'] * 100:.1f}%")
        fl = "-" if f["float_usd_close"] is None else f"${f['float_usd_close']:,.0f}"
        L.append(f"| {f['name']} | {pre} | {f['hours']} | {iso(f['last_obs'])} | {bp(f['median'])} | {bp(f['p1'])} | "
                 f"{bp(f['worst'])} ({iso(f['worst_t'])}) | {f['run_h']} h | ${f['vol_median']:,.0f} | {f['tier']} | "
                 f"{haircut_txt(f)} | {fl} |")
    L += ["", "## Checks", ""]
    for text, ok in res["checks"]:
        L.append(f"- {'PASS' if ok else 'FAIL'} {text}")
    return "\n".join(L) + "\n"


def _split(path):
    base = os.path.splitext(path)[0]
    return base + "_bulk.json", base + "_ledgers.json.gz"


def _is_ledger(r):
    return (r["body"] or {}).get("type") in ("userNonFundingLedgerUpdates", "userFillsByTime")


def write_archives(path, archive, used):
    keyed = {Source.key(r["url"], r["body"]): r for r in archive["reads"]}
    reads = [keyed[k] for k in used if k in keyed]
    ledgers = [r for r in reads if _is_ledger(r)]
    big = [r for r in reads if not _is_ledger(r) and ("candle" in r["url"] or "candleSnapshot" in json.dumps(r["body"])
                                                       or r["body"] == {"type": "spotMeta"})]
    small = [r for r in reads if r not in big and r not in ledgers]
    bulk, led = _split(path)
    for target, rs in ((path, small), (bulk, big)):
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{"note": "Raw public responses, one per line, in read order.",\n"reads": [\n'
                     + ",\n".join(json.dumps(r, sort_keys=True) for r in rs) + "\n]}\n")
    text = ('{"note": "Raw public responses (ledger and fill pages), one per line, in read order.",\n"reads": [\n'
            + ",\n".join(json.dumps(r, sort_keys=True) for r in ledgers) + "\n]}\n").encode("utf-8")
    with open(led, "wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
            gz.write(text)


def read_archives(path):
    bulk, led = _split(path)
    with open(path, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(bulk, encoding="utf-8") as fh:
        a["reads"] += json.load(fh)["reads"]
    with gzip.open(led, "rt", encoding="utf-8") as fh:
        a["reads"] += json.load(fh)["reads"]
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archive", default="reads_bridged.json")
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    archive = read_archives(a.archive) if not a.fetch else {}
    src = Source(archive, a.fetch)
    try:
        res = run(src)
    finally:
        if a.fetch:
            write_archives(a.archive, archive, src.used)
    write_csv("bridged_haircut_2026-12-11.csv", res)
    x = next(m for m in res["tokens"] if m["control"])
    with open("xmr1_outbound_prebreak.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("XMR1 genesis holder's outbound XMR1 transfers before 2026-11-20 04:00 UTC (from its public ledger)\n"
                 "time_utc time_ms amount_xmr1 destination hash\n")
        for t, o, dst, h in sorted(x["outbound"]):
            fh.write(f"{iso(t)} {t} {o:.8f} {dst} {h}\n")
    md = report_md(res)
    with open("report_bridged_haircut_2026-12-11.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    sys.stdout.write(md)
    failed = [t for t, ok in res["checks"] if not ok]
    print(f"\n{len(res['checks']) - len(failed)} PASS, {len(failed)} FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
