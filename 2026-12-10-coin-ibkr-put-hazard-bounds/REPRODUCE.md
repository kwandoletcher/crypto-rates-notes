# Reproduce: COIN and IBKR put-implied hazard bounds, close of Dec 10, 2026

Needs Python 3.9 or later (standard library only, no API keys) and internet access for the Treasury bill CSV.

## Rebuild every figure from the archives

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-10-coin-ibkr-put-hazard-bounds
python build_vcs_hazard_bounds.py build
```

It reads `vcs_quotes_2026-12-10.json` (the close capture) and `vcs_close_2026-12-10.json` (the official closes), and fetches the Treasury bill CSV. It prints the tables and 21 PASS/FAIL checks, then rewrites these files. On an unchanged checkout they come out byte-identical:

| File | sha256 |
|---|---|
| `vcs_inputs_2026-12-10.json` | `86e8a02ed5143d40841b6cad83129d780785225017479e63c2cd668b2b70af4e` |
| `vcs_bounds_2026-12-10.csv` | `bd5002c4a1e40e0f39fc8d392a749722fdeec9987b03529e2046721157dfb802` |
| `vcs_gate_grid_2026-12-10.csv` | `028508fa3d3c2658ab862a58b2f875605427294e9bbf94cda9e9a300d5c10a61` |
| `vcs_strikes_2026-12-10.csv` | `858dcc8aa0d2dcf2914d73964c8391e840a4de68f29630a084b2b159aa8f93da` |
| `RAW_PROOF.md` | `123e450bfecf4bbe73ef18713e600e192bea48db8acf1d9b1f88cee9b46b8294` |

`run_output_2026-12-10.txt` is the printed output of that command. The script hashes the archive with line endings normalized to LF, so a Windows checkout with CRLF endings passes the same check. Compare the output hashes on a checkout with LF endings.

## What each check covers

- **The archive.** The sha256 matches the hash recorded when it was copied from the capture folder. The capture is pinned to the close (`close_utc` 21:00:00, not a rehearsal), and all 12 responses are HTTP 200 with server Dates in their windows. Deribit is 0-10 s after the close. Nasdaq is 15-45 min after it, because its quotes are delayed 15 minutes.
- **The quotes are Dec 10's.**
  - Both quote records say "Closed at Dec 10, 2026 4:00 PM ET".
  - Read 1 and read 2 rows are identical.
  - The chain header's price equals the Dec 10 sale. That sale minus netChange equals Nasdaq's Dec 9 close, so the header's "AS OF DEC 9" is a stale label.
  - One-day put-call parity brackets the stock around the Dec 10 close and excludes Dec 9's.
  - Deribit rows are stamped within seconds of the close.
- **Identifiers.** Nasdaq's `drillDownURL` carries the call symbol, e.g. `coin--270319c00050000`. Each put id is derived from it (c becomes P, e.g. `COIN  270319P00050000`), and the expiry and strike are checked against the row's expiry group and strike.
- **The close.** The official close (Nasdaq daily history) and the 4:20 PM quote record's price select the same strikes at every barrier.
- **Arithmetic.**
  - Every expiry-level upper bound recomputes from the verbatim quotes, with lower bounds no higher than upper bounds and Q < 1.
  - The 90-day interpolation weights are in [0, 1].
  - Netting adds up on the printed figures.
  - The bill row is dated the close day.

## The two archives

- **`vcs_quotes_2026-12-10.json`** was written by `capture_vcs_quotes.py` (sha256 `9a4c14ccc3333f8a0d397356dfb70eb47822a0329a95d38ef0a26a0d7d6cb0a0`), run as a scheduled job at the close.
  - Deribit's BTC and ETH book summaries and index were read 2 s after the close.
  - Nasdaq's COIN and IBKR quote records and put chains were read at close + 20 and + 40 minutes.
  - Each response is kept raw, with its URL, HTTP status, the server's Date header and the local fetch time.
  - Both sources serve live state only, so this file is the record. It can't be refetched.
- **`vcs_close_2026-12-10.json`** is Nasdaq's daily price history for COIN and IBKR, fetched Dec 11, 2026 03:25 UTC by `python build_vcs_hazard_bounds.py close`. Rerunning that step fetches it again (it needs curl, because Nasdaq refuses Python's HTTP client). The Dec 10 and Dec 9 rows should match; only the fetch time changes. A one-line check:

```
curl -s -A 'Mozilla/5.0 (rates research script)' 'https://api.nasdaq.com/api/quote/COIN/historical?assetclass=stocks&fromdate=2026-12-07&todate=2026-12-10&limit=10'
```

## Finding a row

`vcs_inputs_2026-12-10.json` has one entry per line. Each `rows` entry gives the response it came from (`source`), its position in that response (`path`, e.g. `rows[686]` of `data.table.rows`) and the row verbatim (`raw`). To print the same row from the archive:

```
python -c "import json; b=json.loads(json.load(open('vcs_quotes_2026-12-10.json'))['nasdaq']['read_1_close_plus_20min']['COIN_puts']['body']); print(json.dumps(b['data']['table']['rows'][686]))"
```
