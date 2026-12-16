#!/usr/bin/env bash
# Fresh-clone test runs in WSL (Linux), for the freeze-gate evidence.
# Usage: wsl_clean_runs.sh <dir with freeze_gate.patch and tests_only.patch> [fork_head_sha]
# Prints a transcript whose "$ " lines are the exact commands run.
set -u
SRC="$1"; HEAD_SHA="${2:-}"
BASE=2449b304bb087eac56c1e31291bc5eea5d4d7a68
W=/tmp/fg; rm -rf "$W"; mkdir -p "$W"; cp "$SRC/freeze_gate.patch" "$SRC/tests_only.patch" "$W/"
cd "$W"
run() { echo "\$ $*"; eval "$@"; echo "[exit $?]"; }
echo "# $(date -u +%Y-%m-%dT%H:%M:%SZ) $(python3 --version 2>&1), $(git --version)"
echo "## A. upstream main $BASE with only the new tests (tests_only.patch): the gate's tests must fail"
run "git clone -q --filter=blob:none --sparse https://github.com/postfiatorg/postfiatl1v2.git a"
run "git -C a checkout -q $BASE && git -C a sparse-checkout set tools/nav-proof-watch"
run "git -C a apply $W/tests_only.patch"
run "cd a/tools/nav-proof-watch && python3 -m unittest test_nav_proof_watch 2>&1 | grep -E '^(FAIL|ERROR):|^Ran |^FAILED|^OK' ; cd $W"
echo "## B. upstream main $BASE plus the full patch (freeze_gate.patch): the whole suite must pass"
run "git clone -q --filter=blob:none --sparse https://github.com/postfiatorg/postfiatl1v2.git b"
run "git -C b checkout -q $BASE && git -C b sparse-checkout set tools/nav-proof-watch"
run "git -C b apply $W/freeze_gate.patch"
run "cd b/tools/nav-proof-watch && python3 -m unittest -v test_nav_proof_watch 2>&1 | grep -E 'issuer_freeze|unreadable_freeze|selectors_match|^Ran |^FAILED|^OK' ; cd $W"
if [ -n "$HEAD_SHA" ]; then
  echo "## C. the PR head $HEAD_SHA from the fork: the whole suite must pass"
  run "git clone -q --filter=blob:none --sparse https://github.com/kwandoletcher/postfiatl1v2.git c"
  run "git -C c checkout -q $HEAD_SHA && git -C c sparse-checkout set tools/nav-proof-watch"
  run "git -C c rev-parse HEAD:tools/nav-proof-watch"
  run "git -C b add -A tools/nav-proof-watch && git -C b write-tree --prefix=tools/nav-proof-watch/"
  run "cd c/tools/nav-proof-watch && python3 -m unittest test_nav_proof_watch 2>&1 | grep -E '^Ran |^FAILED|^OK' ; cd $W"
fi
