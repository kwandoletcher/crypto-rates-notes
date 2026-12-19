"""PR #832 review (postfiatorg/postfiatl1v2): date the stale BMNRon price from the numbers the PR's own run
printed, set it against the price venue's documented trading hours, and check every cited line against the
pinned sources. Python standard library only, no keys.

  python3 bmnrc_price_age_check.py                    fetch the pinned sources and check everything
  python3 bmnrc_price_age_check.py --offline          arithmetic from excerpts.txt only; source checks skipped
  python3 bmnrc_price_age_check.py --write-excerpts   rebuild excerpts.txt from the pinned sources

Online mode makes three unauthenticated GitHub API calls (the pull, the compare and one directory listing),
fetches ten raw files at the pinned head and the venue's page. Exit status 1 if any check fails.
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HEAD = "fd4a1ead5b7d8bb339680f8cc50b39b83f15da75"
BASE = "73e34bebbc17c9bea4621129bb97e158ed1d95f4"
REPO = "postfiatorg/postfiatl1v2"
RAW = f"https://raw.githubusercontent.com/{REPO}/{HEAD}/"
PULL = f"https://api.github.com/repos/{REPO}/pulls/832"
COMPARE = f"https://api.github.com/repos/{REPO}/compare/{BASE}...{HEAD}"
LISTING = f"https://api.github.com/repos/{REPO}/contents/ops/b24-live?ref={HEAD}"
BODY_SHA = "f2e5c7e36dce74d8a81116ace8b47b13c9b0fc9b25e6976909d082dc5de200fb"
BODY_LINES = [3, 10, 13, 15, 25, 82, 83, 84, 85]

# path, whole-file sha256 at HEAD, cited lines (inclusive ranges)
FILES = [
    ("ops/b24-live/bmnrc_reading.py", "be1c41e3370676d2c7486b48ff933fb23abec75f4e7e2a789bd5df60c45d04b5", [(12, 12), (15, 15), (75, 86)]),
    ("docs/navcoins/navcoin-create-and-swap-spec.md", "d8b5f1eac183437ee4fa44876d43606d6562b216a9fe5397a9748fe712632f11", [(298, 298), (305, 305), (587, 587), (596, 596)]),
    ("docs/runbooks/b24-schwab-nav-reading.md", "66d3f419342e910e49eaa6f22c4db3b04b726330c48f4844d032b1e2d0ff3913", [(57, 57), (66, 71)]),
    ("ops/b24-live/b24-tee-nav-daily.timer", "26f260b725c990f79cd793ef681e9ba09e6f719cd1d1a0cb3b815f709719b843", [(5, 5), (9, 9)]),
    ("ops/b24-live/b24-tee-nav-daily.service", "8f29e5ddfb600e06a508fed0b043014220b57d16881cdbc5963199a9c5d2e7d4", [(11, 11)]),
    ("ops/b24-live/daily.py", "58f00d80f62ccc51952e739a80ed01055b4a6f87941575e138567821603c8c2a", [(19, 20), (26, 27)]),
    ("ops/b24-live/nav_issuer.py", "b8ad9b03464fd0893af4b2f24a2ffaf7143fea2232ced87f02c55e3203e77861", [(15, 15), (107, 109), (207, 207), (300, 302)]),
    ("ops/b24-live/test_nav_issuer.py", "b7fa249157856bde7fa64128385863dea748e091ae66199d4d58c0725a8bd824", [(58, 62), (69, 73), (121, 128)]),
    ("ops/b24-live/test_r14_limits.py", "5ab4472430932f6c7103fe0fc3a5702b14f011aa7fe7e930e427b0e2b47c56bc", []),
    ("ops/b24-live/r14_daily.py", "9a63200f0077ddd6821944232748d65a4963bf3a777427ff404ebb6fed8c4828", []),
]

# The venue's page: its hash as fetched, and the line numbers cited. Only line numbers and the times each line
# must contain are kept here; the page's text is not archived.
VENUE = "https://usefelix.gitbook.io/docs/trading-products/spot-equities.md"
VENUE_SHA = "41dae063b8a3cd83d29a099c53904dadaec4c0d9d091135df8cdfb21e7342711"
VENUE_FETCHED = "2026-12-19T21:46:44Z"
VENUE_LINES = {
    24: ("8:05:00pm ET", "Sunday", "7:59:00pm ET", "Friday"),
    28: ("Pause", "3:55 AM ET", "4:01 AM ET"),
    30: ("Pause", "9:29 AM ET", "9:31 AM ET"),
    32: ("Pause", "3:59 PM ET", "4:01 PM ET"),
    34: ("Pause", "7:59 PM ET", "8:05 PM ET"),
    40: ("7:59:01pm ET", "Friday", "8:04:59pm ET", "Sunday"),
}

HERE = Path(__file__).resolve().parent
EXCERPTS = HERE / "excerpts.txt"
fails = []


def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-rates-notes-review", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def build_excerpts(body, raws):
    o = [f"# Cited lines of postfiatorg/postfiatl1v2 PR #832 at head {HEAD} (base {BASE}), verbatim with line numbers.",
         "# Built and checked by bmnrc_price_age_check.py. Lines are split on \\n; nothing else is changed.", ""]
    o.append(f"## PR #832 body ({PULL}, field body; sha256 {BODY_SHA}, {len(body)} characters)")
    lines = body.split("\n")
    o += [f"L{n} {lines[n - 1]}" for n in BODY_LINES]
    for path, sha, ranges in FILES:
        if not ranges:
            continue
        raw = raws[path]
        lines = raw.decode("utf-8").split("\n")
        o += ["", f"## {path} ({RAW}{path}; sha256 {sha}, {len(raw)} bytes)"]
        for a, b in ranges:
            o += [f"L{n} {lines[n - 1]}" for n in range(a, b + 1)]
    return "\n".join(o) + "\n"


def parse_excerpts(text):
    sections, cur = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            cur = line[3:].split(" (")[0]
            sections[cur] = {}
        elif cur and re.match(r"L\d+ ", line):
            n, rest = line.split(" ", 1)
            sections[cur][int(n[1:])] = rest
        elif cur and re.fullmatch(r"L\d+", line):
            sections[cur][int(line[1:])] = ""
    return sections


def us_eastern_offset(t):
    """US rule since 2007: daylight time from the second Sunday of March 02:00 local to the first Sunday of
    November 02:00 local. Returns the UTC offset in hours for instant t."""
    def nth_sunday(year, month, n):
        d = datetime(year, month, 1, tzinfo=timezone.utc)
        d += timedelta(days=(6 - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    start = nth_sunday(t.year, 3, 2) + timedelta(hours=7)   # 02:00 EST = 07:00 UTC
    end = nth_sunday(t.year, 11, 1) + timedelta(hours=6)    # 02:00 EDT = 06:00 UTC
    return (-4 if start <= t < end else -5), start, end


def et(t):
    off, _, _ = us_eastern_offset(t)
    local = (t + timedelta(hours=off)).replace(tzinfo=None)
    return local, off


def fmt(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def fmt_et(t):
    local, off = et(t)
    return local.strftime("%a %Y-%m-%d %H:%M:%S.") + f"{local.microsecond // 1000:03d} ET (UTC{off:+03d}:00)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--write-excerpts", action="store_true")
    a = ap.parse_args()
    print(f"PR #832 head {HEAD}, base {BASE}")

    if not a.offline:
        pull = json.loads(get(PULL))
        body = pull["body"]
        print(f"pull: head {pull['head']['sha']} draft {pull['draft']} state {pull['state']} updated {pull['updated_at']}")
        check(pull["head"]["sha"] == HEAD, f"PR #832 head is still {HEAD[:8]}")
        check(hashlib.sha256(body.encode()).hexdigest() == BODY_SHA, f"PR body sha256 is {BODY_SHA[:12]}... ({len(body)} chars)")
        raws = {}
        for path, sha, _ in FILES:
            raws[path] = get(RAW + path)
            check(hashlib.sha256(raws[path]).hexdigest() == sha, f"{path} sha256 {sha[:12]}... ({len(raws[path])} bytes)")
        built = build_excerpts(body, raws)
        if a.write_excerpts:
            EXCERPTS.write_text(built, encoding="utf-8", newline="\n")
            print(f"wrote {EXCERPTS.name} ({len(built)} chars)")
        check(EXCERPTS.read_text(encoding="utf-8") == built, "excerpts.txt is byte-identical to the lines rebuilt from the pinned sources")
    ex = parse_excerpts(EXCERPTS.read_text(encoding="utf-8"))
    B = ex["PR #832 body"]

    print("\n# 1. The run's printed numbers (PR body)")
    for n in (13, 15, 82, 83):
        print(f"  body L{n}: {B[n][-118:] if n == 15 else B[n]}")
    day = datetime.strptime(re.search(r"Live result on (\d+ \w+ \d{4}) UTC", B[13]).group(1), "%d %B %Y")
    h, m, s, ms = map(int, re.search(r"BMNRon timestamp of (\d\d):(\d\d):(\d\d)\.(\d{3}) UTC", B[15]).groups())
    age_ms, limit_s = map(int, re.fullmatch(r"Felix age_ms (\d+) limit_s (\d+)", B[82]).groups())
    check(B[83] == "ValueError: stale or future token price", "body L83 is the refusal the run printed")
    price = datetime(day.year, day.month, day.day, h, m, s, ms * 1000, tzinfo=timezone.utc)
    checked = price + timedelta(milliseconds=age_ms)
    off, dst_start, dst_end = us_eastern_offset(price)
    print(f"  price time  {fmt(price)} = {fmt_et(price)}")
    print(f"              US daylight time {price.year}: {fmt(dst_start)} to {fmt(dst_end)}, so this date is UTC{off:+03d}:00")
    print(f"  check time  price + {age_ms / 1000:,.3f} s = {fmt(checked)} = {fmt_et(checked)}")
    check(checked.date() == day.date(), "the check time falls on the body's L13 date, 19 December 2026 UTC")
    check(age_ms / 1000 > limit_s == 120, f"age {age_ms / 1000:,.3f} s exceeds the {limit_s} s limit ({age_ms / 1000 / limit_s:.2f} times)")

    print("\n# 2. The venue's documented hours (page " + VENUE + f", sha256 {VENUE_SHA[:12]}... as fetched {VENUE_FETCHED})")
    if not a.offline:
        page = get(VENUE)
        same = hashlib.sha256(page).hexdigest() == VENUE_SHA
        print(f"  page now: {len(page)} bytes, sha256 {'unchanged' if same else 'CHANGED since ' + VENUE_FETCHED}")
        pl = page.decode("utf-8").split("\n")
        for n, tokens in VENUE_LINES.items():
            check(all(t in pl[n - 1] for t in tokens), f"venue page L{n} contains {', '.join(tokens)}")
    fri_close = datetime(2026, 12, 18, 19, 59, 0)       # Friday 7:59:00pm ET, last documented trading second
    closed_from = datetime(2026, 12, 18, 19, 59, 1)     # Friday 7:59:01pm ET
    closed_to = datetime(2026, 12, 20, 20, 4, 59)       # Sunday 8:04:59pm ET
    reopen_local = datetime(2026, 12, 20, 20, 5, 0)     # Sunday 8:05:00pm ET
    reopen = (reopen_local - timedelta(hours=et(price)[1])).replace(tzinfo=timezone.utc)
    p_local, c_local = et(price)[0], et(checked)[0]
    after = (p_local - fri_close).total_seconds()
    check(closed_from <= p_local <= closed_to + timedelta(seconds=0.999),
          f"price time is {after:.3f} s after the documented Friday 7:59:00pm ET end, inside the documented closed window (L40)")
    check(closed_from <= c_local <= closed_to, "check time is inside the same closed window (L40)")
    print(f"  next documented open  Sun 2026-12-20 20:05:00 ET = {fmt(reopen)} (L24, UTC{et(reopen)[1]:+03d}:00)")
    age_at_open = (reopen - price).total_seconds()
    print(f"  the {fmt(price)} price would be {age_at_open:,.3f} s old at that open ({age_at_open / 3600:.4f} h)")

    print("\n# 3. When a check can pass under the limit (derived; no price feed was read)")
    print(f"  a check at time T passes only with a price stamped at or after T - {limit_s} s.")
    print(f"  under the documented hours no trading session runs from {fmt(price)} to {fmt(reopen)},")
    print(f"  so a check can first pass at or after {fmt(reopen)}, and only if the feed then publishes a new price.")
    pauses = {28: (3, 55, 4, 1), 30: (9, 29, 9, 31), 32: (15, 59, 16, 1), 34: (19, 59, 20, 5)}
    for n, (h1, m1, h2, m2) in pauses.items():
        length = (h2 * 60 + m2) - (h1 * 60 + m1)
        print(f"  documented pause L{n}: {h1:02d}:{m1:02d}-{h2:02d}:{m2:02d} ET, {length} min = {length * 60} s "
              f"({'longer than' if length * 60 > limit_s else 'equal to'} the {limit_s} s limit)")

    print("\n# 4. Code and tests at the head")
    R = ex["ops/b24-live/bmnrc_reading.py"]
    check("/v1/market/prices/BMNRon" in R[77], "bmnrc_reading.py L77 reads /v1/market/prices/BMNRon")
    check('policy["max_price_age_seconds"]' in R[83] and 'policy["max_price_age_seconds"]' in R[86], "L83 prints and L86 applies max_price_age_seconds through te.price_row")
    check(R[12] == "from stakehub import tokenized_equity as te", "L12 imports te from stakehub.tokenized_equity, a package outside the repository")
    check(R[15] == 'TEMPLATE = nav.BASE / "bmnrc-epoch1"' and "Path.home()" in ex["ops/b24-live/nav_issuer.py"][15], "L15 loads the policy template from nav.BASE, which nav_issuer.py L15 sets under the operator's home directory")
    S = ex["docs/navcoins/navcoin-create-and-swap-spec.md"]
    check("Felix `GET /v1/market/status/{sym}`" in S[305], "spec L305 (section 3.2) names Felix GET /v1/market/status/{sym} as the calendar's one source")
    check('"stock_weekend_trading": false' in S[596] and '"calendar": "felix /v1/market/status"' in S[596], "spec L596 records stock_weekend_trading false and calendar felix /v1/market/status")
    if not a.offline:
        cmp = json.loads(get(COMPARE))
        added = [l for f in cmp["files"] for l in f.get("patch", "").split("\n") if l.startswith("+") and not l.startswith("+++")]
        nopatch = [f["filename"] for f in cmp["files"] if "patch" not in f]
        print(f"  compare {BASE[:8]}...{HEAD[:8]}: {cmp['status']}, ahead {cmp['ahead_by']}, behind {cmp['behind_by']}, {len(cmp['files'])} files, {len(added)} added lines in patches"
              + (f"; no patch for {nopatch}" if nopatch else ""))
        check(not any(re.search(r"market/status|market_status", l, re.I) for l in added), "no added line references market status")
        tests = sorted(e["name"] for e in json.loads(get(LISTING)) if re.fullmatch(r"test_.*\.py", e["name"]))
        hits = [t for t in tests if re.search(rb"bmnrc_reading|price_check|max_price_age_seconds|price_row|BMNRon", get(RAW + "ops/b24-live/" + t))]
        check(not hits, f"no test file in ops/b24-live ({', '.join(tests)}) names the price-age path")
        check(not re.search(rb"bmnrc|felix|bmnron", raws["ops/b24-live/r14_daily.py"], re.I), "r14_daily.py, which the timer's daily.py --execute runs, names neither BMNRC nor Felix")
    N, T = ex["ops/b24-live/nav_issuer.py"], ex["ops/b24-live/test_nav_issuer.py"]
    rows = [
        ("stale price", "bmnrc_reading.py L75-L86 (check inside te.price_row)", None, "coverage absent"),
        ("unresolved intent", "nav_issuer.py L207", (N[207], "outstanding intent, reconcile before retry"), "test_nav_issuer.py L58-L62"),
        ("conflicting profile or halt", "nav_issuer.py L107-L109", (N[109], "halted or ambiguous NAV"), "test_nav_issuer.py L69-L73"),
        ("old packet", "nav_issuer.py L300-L302", (N[302], "unexpected epoch"), "test_nav_issuer.py L121-L128"),
    ]
    tests_at = {"test_nav_issuer.py L58-L62": (T[58], "test_unresolved_intent_blocks_repeat_even_without_reply"),
                "test_nav_issuer.py L69-L73": (T[69], "test_conflicting_active_profile_or_halt"),
                "test_nav_issuer.py L121-L128": (T[121], "test_old_packet_blocks_the_next_submission")}
    for name, code, need, test in rows:
        ok = (need is None or need[1] in need[0]) and (test not in tests_at or tests_at[test][1] in tests_at[test][0])
        check(ok, f"refusal '{name}': code {code}; test {test}")
    print("\n" + ("ALL CHECKS PASS" if not fails else f"{len(fails)} CHECK(S) FAILED"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
