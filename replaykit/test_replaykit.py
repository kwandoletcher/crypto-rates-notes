"""Tests for replaykit.py. Run: python -m unittest -v test_replaykit (no network: urlopen and sleep are stubbed)."""
import gzip
import json
import os
import tempfile
import unittest
from unittest import mock

import replaykit as rk


class _Resp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data


def _opener(responses):
    """A stand-in for urlopen that returns (or raises) the given items in order and records each request."""
    calls = []
    items = list(responses)

    def urlopen(req, timeout=None):
        calls.append(req)
        item = items.pop(0)
        if isinstance(item, Exception):
            raise item
        return _Resp(item)
    return urlopen, calls


class Node(rk.Source):
    headers = {"User-Agent": "test"}


class NoErrorCheck(rk.Source):
    attempts = 6
    pause = 0.35
    check_error = False


class Offline(unittest.TestCase):
    def setUp(self):
        self.archive = {"reads": [
            {"label": "a", "url": "https://x/a", "body": None, "pulled_utc": "2026-12-11T21:00:05Z", "response": {"v": 1}},
            {"label": "b", "url": "rpc", "body": {"id": 1, "method": "m"}, "pulled_utc": "2026-12-11T21:00:06Z",
             "response": {"result": "0x2"}}]}

    def test_key_ignores_body_key_order(self):
        self.assertEqual(rk.Source.key("u", {"b": 1, "a": 2}), rk.Source.key("u", {"a": 2, "b": 1}))
        self.assertEqual(rk.Source.key("u", None), "u|null")

    def test_hit_returns_archived_response_and_records_use_order(self):
        s = rk.Source(self.archive, False)
        self.assertEqual(s.get("rpc", {"method": "m", "id": 1}, "b"), {"result": "0x2"})
        self.assertEqual(s.get("https://x/a", None, "a"), {"v": 1})
        s.get("rpc", {"id": 1, "method": "m"}, "b again")
        self.assertEqual(s.used, [rk.Source.key("rpc", {"id": 1, "method": "m"}), rk.Source.key("https://x/a", None)])
        self.assertEqual(s.pulled("https://x/a"), "2026-12-11T21:00:05Z")

    def test_miss_stops_the_run_and_names_the_read(self):
        s = rk.Source(self.archive, False)
        with mock.patch("urllib.request.urlopen") as op:
            with self.assertRaises(SystemExit) as cm:
                s.get("https://x/missing", None, "the missing read")
            op.assert_not_called()
        self.assertIn("the missing read", str(cm.exception))

    def test_used_reads_follow_use_order_and_skip_unknown_keys(self):
        s = rk.Source(self.archive, False)
        s.get("rpc", {"id": 1, "method": "m"}, "b")
        s.get("https://x/a", None, "a")
        s.used.append(rk.Source.key("https://x/never", None))
        self.assertEqual([r["label"] for r in rk.used_reads(self.archive, s.used)], ["b", "a"])


@mock.patch("time.sleep")
class Fetch(unittest.TestCase):
    def test_fetch_records_the_read_once(self, sleep):
        op, calls = _opener([b'{"v": 3}'])
        s = Node({}, True)
        with mock.patch("urllib.request.urlopen", op):
            self.assertEqual(s.get("https://x/c", {"q": 1}, "c"), {"v": 3})
            self.assertEqual(s.get("https://x/c", {"q": 1}, "c"), {"v": 3})
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].get_header("User-agent"), "test")
        self.assertEqual(calls[0].data, b'{"q": 1}')
        (rec,) = s.archive["reads"]
        self.assertEqual({k: rec[k] for k in ("label", "url", "body", "response")},
                         {"label": "c", "url": "https://x/c", "body": {"q": 1}, "response": {"v": 3}})
        self.assertRegex(rec["pulled_utc"], r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
        self.assertNotIn("node", rec)
        self.assertNotIn("format", rec)
        sleep.assert_called_once_with(0.25)

    def test_rpc_error_is_retried_on_the_next_node(self, sleep):
        op, calls = _opener([b'{"error": {"message": "rate limited"}}', b'{"result": "0x1"}'])
        s = Node({}, True)
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []}
        with mock.patch("urllib.request.urlopen", op):
            self.assertEqual(s.get("ethereum", body, "block", nodes=["https://n1", "https://n2"]), {"result": "0x1"})
        self.assertEqual([c.full_url for c in calls], ["https://n1", "https://n2"])
        self.assertEqual(s.archive["reads"][0]["node"], "https://n2")
        self.assertEqual(s.archive["reads"][0]["url"], "ethereum")
        self.assertEqual(sleep.call_args_list, [mock.call(3), mock.call(0.25)])

    def test_reverted_call_is_kept_when_allowed(self, sleep):
        reverted = {"jsonrpc": "2.0", "id": 1, "error": {"code": 3, "message": "execution reverted"}}
        op, calls = _opener([json.dumps(reverted).encode()])
        s = Node({}, True)
        with mock.patch("urllib.request.urlopen", op):
            self.assertEqual(s.get("ethereum", {"m": 1}, "call", nodes=["https://n1"], allow_error=True), reverted)
        self.assertEqual(len(calls), 1)

    def test_error_body_is_a_response_without_check_error(self, sleep):
        op, calls = _opener([b'{"error": "not found"}'])
        s = NoErrorCheck({}, True)
        with mock.patch("urllib.request.urlopen", op):
            self.assertEqual(s.get("https://x/e", {"type": "t"}, "e"), {"error": "not found"})
        self.assertEqual(len(calls), 1)
        sleep.assert_called_once_with(0.35)

    def test_text_mode_archives_lines(self, sleep):
        op, _ = _opener([b"Date,4 WEEKS\n12/11/2026,3.6\n"])
        s = Node({}, True)
        with mock.patch("urllib.request.urlopen", op):
            lines = s.get("https://x/bills.csv", None, "bills", text=True)
        self.assertEqual(lines, ["Date,4 WEEKS", "12/11/2026,3.6", ""])
        self.assertEqual("\n".join(lines), "Date,4 WEEKS\n12/11/2026,3.6\n")
        self.assertEqual(s.archive["reads"][0]["format"], rk.TEXT_FORMAT)

    def test_gives_up_after_the_set_number_of_attempts(self, sleep):
        op, calls = _opener([OSError("down")] * 6)
        s = NoErrorCheck({}, True)
        with mock.patch("urllib.request.urlopen", op):
            with self.assertRaises(SystemExit) as cm:
                s.get("https://x/down", None, "the down read")
        self.assertEqual(len(calls), 6)
        self.assertIn("the down read", str(cm.exception))
        self.assertIn("https://x/down", str(cm.exception))
        self.assertEqual(s.archive["reads"], [])


class Files(unittest.TestCase):
    reads = [{"label": "a", "url": "u", "body": None, "pulled_utc": "t", "response": [1, 2]},
             {"label": "b", "url": "v", "body": {"z": 1, "a": 2}, "pulled_utc": "t", "response": {"k": "é"}}]

    def test_archive_text_is_one_read_per_line_with_sorted_keys(self):
        self.assertEqual(rk.reads_text(self.reads),
                         '{"note": "Raw public responses, one per line, in read order.",\n"reads": [\n'
                         '{"body": null, "label": "a", "pulled_utc": "t", "response": [1, 2], "url": "u"},\n'
                         '{"body": {"a": 2, "z": 1}, "label": "b", "pulled_utc": "t", "response": {"k": "\\u00e9"}, '
                         '"url": "v"}\n]}\n')
        self.assertEqual(rk.reads_text([]), '{"note": "Raw public responses, one per line, in read order.",\n'
                                            '"reads": [\n\n]}\n')

    def test_write_then_read_round_trips_plain_and_gzipped(self):
        with tempfile.TemporaryDirectory() as d:
            plain, gz = os.path.join(d, "r.json"), os.path.join(d, "r_ledgers.json.gz")
            rk.write_reads(plain, self.reads[:1])
            rk.write_reads(gz, self.reads[1:], note="Ledger pages.")
            with open(plain, "rb") as fh:
                self.assertNotIn(b"\r", fh.read())
            with gzip.open(gz, "rt", encoding="utf-8") as fh:
                self.assertTrue(fh.read().startswith('{"note": "Ledger pages.",\n'))
            self.assertEqual(rk.read_reads(gz)["reads"], self.reads[1:])
            self.assertEqual(rk.read_archive([plain, gz])["reads"], self.reads)

    def test_gzipped_archive_bytes_are_reproducible(self):
        with tempfile.TemporaryDirectory() as d:
            p1, p2 = os.path.join(d, "a.json.gz"), os.path.join(d, "b.json.gz")
            rk.write_reads(p1, self.reads)
            rk.write_reads(p2, self.reads)
            with open(p1, "rb") as f1, open(p2, "rb") as f2:
                b1 = f1.read()
                self.assertEqual(b1, f2.read())
            self.assertEqual(b1[4:8], b"\x00\x00\x00\x00")     # gzip header mtime field is zero


if __name__ == "__main__":
    unittest.main()
