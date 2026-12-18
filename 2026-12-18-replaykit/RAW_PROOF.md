# replaykit: raw proof for the shared read layer and the four identical offline reruns

Disclosure: the Pendle spreads, Deribit carry and bridged-haircut notes were rewarded as earlier tasks. Nothing is claimed again for their results; this covers only the shared module, the migration and the identical reruns.

Three notes, four result CSVs: Deribit carry has two committed dates (2026-12-11 and 2026-12-10). The card's three comparisons are step 5 (Pendle spreads), steps 6-7 (Deribit carry) and step 8 (bridged haircut).

Commit A: https://github.com/kwandoletcher/crypto-rates-notes/commit/d3fd0337c9ddcad5f4687c60b91281be720e9847
Workflow at A: https://github.com/kwandoletcher/crypto-rates-notes/blob/d3fd0337c9ddcad5f4687c60b91281be720e9847/.github/workflows/replay-notes.yml
Run 50368582184 on A: https://github.com/kwandoletcher/crypto-rates-notes/actions/runs/50368582184
Jobs JSON (public, keyless): https://api.github.com/repos/kwandoletcher/crypto-rates-notes/actions/runs/50368582184/jobs

## The run, from the jobs JSON
Each line verbatim as curl prints the JSON (other clients get the same fields minified); lines between them omitted. Each compare step deletes the committed CSV, reruns the note offline from its committed archive, and fails unless the new CSV hashes to the sha256 in the step's name and `git diff --exit-code` shows it unchanged. The tests step fails unless each suite reports the count in its name.
```
      "run_id": 50368582184,
      "head_sha": "d3fd0337c9ddcad5f4687c60b91281be720e9847",
      "status": "completed",
      "conclusion": "success",
      "started_at": "2026-12-18T19:11:31Z",
      "completed_at": "2026-12-18T19:11:39Z",
      "name": "replay",
          "name": "python3 and the commit under test",
          "conclusion": "success",
          "number": 3,
          "name": "unit tests (replaykit 13, pendle_spreads 8, deribit_carry 11, bridged_haircut 8)",
          "conclusion": "success",
          "number": 4,
          "name": "compare pendle_spreads_2026-12-11.csv sha256 76ea3c2bb0f533356d01774201748210536316dcaf45582683b22cc4a11a0c3c",
          "conclusion": "success",
          "number": 5,
          "name": "compare deribit_carry_2026-12-11.csv sha256 d64977a0441b583cd646c8fab854daf1f0c0d4c25a045b5623111025e6fa5f3a",
          "conclusion": "success",
          "number": 6,
          "name": "compare deribit_carry_2026-12-10.csv sha256 a14c346958e0491aafc0c5f4e3ea56aede92d1d9c020411b31c0d814d847ae93 (run exits 1, as committed)",
          "conclusion": "success",
          "number": 7,
          "name": "compare bridged_haircut_2026-12-11.csv sha256 dcddddb5cca340c9a4d192b38b8f2da129c293ee03c0b87de9a787dc967d4f74",
          "conclusion": "success",
          "number": 8,
```

The deribit 2026-12-10 rerun must exit with code 1 (the step fails on any other code): its committed output already has one FAIL check, run_output_2026-12-10.txt L95 and its last line:
```
- FAIL 'Fees' (article 25944746248989) last updated 2026-12-11T05:52:45Z, before the close
83 PASS, 1 FAIL
```

## What commit A changed (`git diff --stat A^ A`); no archive or result CSV changed
```
 .github/workflows/replay-notes.yml            |  68 +++++++++++++++++
 2026-12-11-bridged-haircut/README.md          |   4 +-
 2026-12-11-bridged-haircut/SHA256SUMS.txt     |   2 +-
 2026-12-11-bridged-haircut/bridged_haircut.py |  75 ++++---------------
 2026-12-11-bridged-haircut/test_output.txt    |   2 +-
 2026-12-11-deribit-carry/README.md            |   4 +-
 2026-12-11-deribit-carry/SHA256SUMS.txt       |   2 +-
 2026-12-11-deribit-carry/deribit_carry.py     |  74 +++----------------
 2026-12-11-deribit-carry/test_output.txt      |   2 +-
 2026-12-11-pendle-spreads/README.md           |   4 +-
 2026-12-11-pendle-spreads/SHA256SUMS.txt      |   2 +-
 2026-12-11-pendle-spreads/pendle_spreads.py   |  71 +++---------------
 2026-12-11-pendle-spreads/test_output.txt     |   2 +-
 README.md                                     |   1 +
 replaykit/replaykit.py                        | 132 +++++++++++++++++++++++++++++++++
 replaykit/test_output.txt                     |  18 +++++
 replaykit/test_replaykit.py                   | 183 ++++++++++++++++++++++++++++++++++++++++++++++
 17 files changed, 455 insertions(+), 191 deletions(-)
```
Each SHA256SUMS.txt changed only its script (.py) line. The four CSV lines are identical at A^ (6befbd7) and A, and equal the sha256 in the step names.
`--fetch` (live re-reads) was not run for this work; the fetch path is covered by the replaykit unit tests with the network stubbed.

## Replay
```
curl -s https://api.github.com/repos/kwandoletcher/crypto-rates-notes/actions/runs/50368582184/jobs | grep -E '"(head_sha|name|conclusion)"'
git clone https://github.com/kwandoletcher/crypto-rates-notes && cd crypto-rates-notes && git checkout d3fd0337c9ddcad5f4687c60b91281be720e9847
git diff HEAD^ HEAD -- '*SHA256SUMS.txt' | grep '^[+-][0-9a-f]'   # six lines, all .py
cd 2026-12-11-pendle-spreads && rm pendle_spreads_2026-12-11.csv && python3 pendle_spreads.py > /dev/null && sha256sum -c SHA256SUMS.txt
```
