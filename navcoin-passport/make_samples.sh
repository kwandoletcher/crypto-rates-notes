#!/usr/bin/env bash
# Rebuild samples/: both policies on all three coins. No network. Exit 1 (refused) is an expected answer here.
set -euo pipefail
cd "$(dirname "$0")"
out="${1:-samples}"; mkdir -p "$out"; : > "$out/output.txt"
for policy in lender treasury; do
  for coin in b24-2026-12-26 bmnrc-2026-12-26 a666-2026-11-11; do
    code=0
    python3 navcoin_passport.py issue --evidence "evidence/$coin.json" --policy "policies/$policy.json" \
      --out "$out/$coin-$policy.json" >> "$out/output.txt" || code=$?
    test "$code" -le 1
    echo "  exit $code" >> "$out/output.txt"
  done
done
