#!/usr/bin/env bash
# Rebuilds every file in logs/ except deps_check.txt and tool_lockfiles.txt. Linux (or WSL2) with git, curl, python3 and rustup.
# Post Fiat pins rustc 1.95.0 in rust-toolchain.toml; rustup installs it on first use.
# The advisory check needs cargo-deny 0.20.2, the version Post Fiat's product-security CI pins:
#   cargo install --locked cargo-deny --version 0.20.2
# Usage: bash run_all.sh   (WORK=/some/dir to choose where Post Fiat is fetched)
set -u
PF_COMMIT=5119754781f4fbdc0f1d84fe2acfde0b76fee4fb
PF_REPO=https://github.com/postfiatorg/postfiatl1v2.git
RAW=https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/$PF_COMMIT/crates/execution/testdata
# Program vkeys: market_nav_execution_tests.rs L4267 and nav_sp1_verifier.rs L893 at $PF_COMMIT.
VKEY1=0x000c7271e0711abce0c61d293222fd4a144599a779db8cadadc4df35e31a4100
VKEY2=0x007e32678376339d48df4db28a9825d5fb229cedb8b2e5c92295d4580c9d32f8
HERE="$(cd "$(dirname "$0")" && pwd)"
LOGS="$HERE/logs"
WORK="${WORK:-$HERE/work}"
mkdir -p "$LOGS" "$WORK/fixture1" "$WORK/fixture2"
export PFT_TEST_ROOT_ACCOUNTS=1 RAYON_NUM_THREADS=8

{ echo "machine: x86-64 desktop, Ubuntu under WSL2"; echo "kernel: $(uname -srm)"
  echo "bench: $(cd "$HERE/bench" && rustc --version)"; } > "$LOGS/env.txt"

# 1. Standalone bench: timing, verifying-key points, differential test on both NAV reserve fixtures.
cd "$HERE/bench" && cargo build --release --locked 2>&1 | tail -1
BENCH="$HERE/bench/target/release/g16bench"
cd "$WORK/fixture1"
curl -fsS "$RAW/nav-reserve-v1-qualified-proof-calldata.hex" -o proof.hex
curl -fsS "$RAW/nav-reserve-v1-qualified-public-values.hex" -o pv.hex
"$BENCH" 30 > "$LOGS/timing.txt"
"$BENCH" vk > "$LOGS/vk_check.txt"
G16_VKEY=$VKEY1 "$BENCH" diff 4000 exhaustive-pv > "$LOGS/diff_fixture1.txt"
cd "$WORK/fixture2"
curl -fsS "$RAW/a666-nav-reserve-v1-shadow-proof-calldata.hex" -o proof.hex
curl -fsS "$RAW/a666-nav-reserve-v1-shadow-public-values.hex" -o pv.hex
G16_VKEY=$VKEY2 "$BENCH" diff 1000 exhaustive > "$LOGS/diff_fixture2.txt"
sha256sum "$WORK"/fixture*/*.hex | sed "s|$WORK/||" > "$LOGS/fixtures.sha256"

# 2. Post Fiat's own fee benchmark, execution tests and checks, before and after the patch.
mkdir -p "$WORK/pf" && cd "$WORK/pf"
[ -d .git ] || git init -q
git fetch -q --depth 1 "$PF_REPO" "$PF_COMMIT" && git checkout -q --detach FETCH_HEAD
git checkout -q -- . && git clean -fdq
git rev-parse HEAD > "$LOGS/pf_commit.txt"
echo "post fiat: $(rustc --version)" >> "$LOGS/env.txt"
T="cargo test --release --locked -p postfiat-execution --features new-devnet-accounts --lib"
FEE="empirical_fee_tests:: -- --ignored --nocapture --test-threads=1"
checks() {  # $1 = before | after
  cargo tree --locked -p postfiat-execution -e normal,build --format '{p}' --prefix none 2>&1 \
    | sed -E 's| \(\*\)$||' | sort -u > "$LOGS/tree_$1.txt"
  { cargo fmt --all -- --check 2>&1 | grep -v "^Warning: can't set"; echo "EXIT=${PIPESTATUS[0]}"; } > "$LOGS/fmt_$1.txt"
  C="cargo clippy --locked -p postfiat-execution --all-targets -- -D warnings"
  { echo "\$ $C"; $C 2>&1; echo "EXIT=$?"; } > "$LOGS/clippy_$1.txt"
  if [ "$(cargo deny --version 2>/dev/null)" = "cargo-deny 0.20.2" ]; then
    { echo "\$ cargo deny --locked check --hide-inclusion-graph advisories licenses bans   (cargo-deny 0.20.2)"
      cargo deny --locked check --hide-inclusion-graph advisories licenses bans 2>&1; echo "EXIT=$?"; } > "$LOGS/deny_$1.txt"
  else
    echo "not run: cargo-deny 0.20.2 is not installed" > "$LOGS/deny_$1.txt"
  fi
}
$T > "$LOGS/before_lib_tests.log" 2>&1; echo "EXIT=$?" >> "$LOGS/before_lib_tests.log"
$T $FEE > "$LOGS/before_fee.log" 2>&1; echo "EXIT=$?" >> "$LOGS/before_fee.log"
checks before
git apply "$HERE/nav_reserve_arkworks.patch"
$T $FEE > "$LOGS/after_fee.log" 2>&1; echo "EXIT=$?" >> "$LOGS/after_fee.log"
$T > "$LOGS/after_lib_tests.log" 2>&1; echo "EXIT=$?" >> "$LOGS/after_lib_tests.log"
checks after
for c in derivative paste; do
  { echo "\$ cargo tree -p postfiat-execution -e normal,build -i $c"
    cargo tree --locked -p postfiat-execution -e normal,build -i $c 2>&1; } > "$LOGS/tree_after_inverted_$c.txt"
done
git diff --stat Cargo.lock > "$LOGS/lock_stat.txt"
git diff Cargo.lock | grep '^[+-]name' >> "$LOGS/lock_stat.txt"
git checkout -q -- . && git clean -fdq
diff "$LOGS/tree_before.txt" "$LOGS/tree_after.txt" > "$LOGS/tree_diff.txt"

# 3. Summaries: each fee row (p50 wall and CPU, ms), test counts, diff results, check results.
cd "$LOGS"
for f in before_fee after_fee; do
  echo "== $f"
  grep -h '"family"' $f.log | python3 -c 'import json,sys
for l in sys.stdin:
    r=json.loads(l); print("%-13s p50 %11.6f  cpu_p50 %11.6f" % (r["family"], r["p50_ms"], r["cpu_p50_ms"]))'
  grep -h '^test result\|^EXIT' $f.log
done > fee_summary.txt
for f in before_lib_tests after_lib_tests; do echo "== $f"; grep -h '^test result\|^EXIT' $f.log; done >> fee_summary.txt
grep -h '^RESULT\|^structured\|^exhaustive\|^accepted\|^mismatches' diff_fixture*.txt >> fee_summary.txt
for s in before after; do
  echo "== checks $s"
  echo "crates in postfiat-execution's normal and build graph: $(wc -l < tree_$s.txt)"
  echo "cargo fmt --check: $(tail -1 fmt_$s.txt)"
  echo "cargo clippy -p postfiat-execution --all-targets -D warnings: $(tail -1 clippy_$s.txt)"
  echo "cargo deny: $(grep -E '^(advisories|bans|licenses)|^not run' deny_$s.txt | tr '\n' ' ')$(tail -1 deny_$s.txt)"
  grep -hE '^error\[|^    ├ ID: ' deny_$s.txt
done > checks_summary.txt
# Cargo prints absolute paths; replace the local work folder with <work> and the home folder with ~.
sed -i "s|$WORK|<work>|g; s|$HOME|~|g" "$LOGS"/*.log "$LOGS"/*.txt
cat fee_summary.txt checks_summary.txt
