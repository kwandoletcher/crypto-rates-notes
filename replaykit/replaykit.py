"""replaykit: the archive-or-fetch read layer shared by the close-pinned notes in this repo. Standard library only.

Every public read a note makes goes through Source.get(url, body, label). With fetch=False (the default way to run a
note) the answer comes only from the note's committed archive, keyed by URL and request body, and a read the archive
does not hold stops the run. With fetch=True a read the archive does not hold is fetched once, keyless, with retries,
and recorded with its pull time, so write_reads() can rewrite the archive in the order the note used it.

A note subclasses Source to set its request headers and retry settings and to add its own helpers (an eth_call wrapper,
an exchange endpoint), and keeps its own rule for which reads go in which archive file.

Used by: 2026-12-11-pendle-spreads, 2026-12-11-deribit-carry, 2026-12-11-bridged-haircut.
Tests: python -m unittest -v test_replaykit (in this folder).
"""
import gzip
import json
import time
import urllib.request

ARCHIVE_NOTE = "Raw public responses, one per line, in read order."
TEXT_FORMAT = "text response split on newline; join with newline to restore the bytes"


class Source:
    """Archived public reads, keyed by URL and request body.

    Class settings a note may override: headers (request headers), attempts (tries per read before giving up),
    pause (seconds slept after each fetched read), check_error (treat a JSON object with a truthy "error" as a failed
    try, as JSON-RPC nodes return).
    """

    headers = {}
    attempts = 8
    pause = 0.25
    check_error = True

    def __init__(self, archive, fetch):
        self.fetch, self.archive = fetch, archive
        archive.setdefault("reads", [])
        self.index = {self.key(r["url"], r["body"]): r for r in archive["reads"]}
        self.used = []

    @staticmethod
    def key(url, body):
        return f"{url}|{json.dumps(body, sort_keys=True)}"

    def get(self, url, body, label, text=False, nodes=None, allow_error=False):
        """Return the response for (url, body): from the archive, or, when fetching, from the network.

        text: archive the response as a list of lines instead of parsed JSON.
        nodes: URLs to rotate through for an RPC read whose archive key is url (a name such as "ethereum").
        allow_error: with check_error, accept an error response that mentions "revert" (a reverted eth_call).
        """
        k = self.key(url, body)
        if k not in self.used:
            self.used.append(k)
        if k in self.index:
            return self.index[k]["response"]
        if not self.fetch:
            raise SystemExit(f"replay: no archived read for {label}")
        err, node, resp = None, None, None
        for attempt in range(self.attempts):
            node = nodes[attempt % len(nodes)] if nodes else url
            try:
                req = urllib.request.Request(node, data=None if body is None else json.dumps(body).encode(),
                                             headers=self.headers)
                raw = urllib.request.urlopen(req, timeout=90).read()
                resp = raw.decode("utf-8").split("\n") if text else json.loads(raw)
                if (self.check_error and isinstance(resp, dict) and resp.get("error")
                        and not (allow_error and "revert" in json.dumps(resp["error"]))):
                    err = resp["error"]
                else:
                    break
            except Exception as e:
                err = e
            time.sleep(3 + 5 * attempt)
        else:
            raise SystemExit(f"{label}: {node} failed: {err}")
        time.sleep(self.pause)
        rec = {"label": label, "url": url, "body": body, "pulled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "response": resp}
        if nodes:
            rec["node"] = node
        if text:
            rec["format"] = TEXT_FORMAT
        self.archive["reads"].append(rec)
        self.index[k] = rec
        return resp

    def pulled(self, url, body=None):
        """Pull time (UTC) of the archived read for (url, body)."""
        return self.index[self.key(url, body)]["pulled_utc"]


def used_reads(archive, used):
    """The archive's reads in the order a run used them (Source.used), skipping keys the archive lacks."""
    keyed = {Source.key(r["url"], r["body"]): r for r in archive["reads"]}
    return [keyed[k] for k in used if k in keyed]


def reads_text(reads, note=ARCHIVE_NOTE):
    """An archive file's text: one read per line, keys sorted, so diffs stay line by line."""
    return ('{"note": ' + json.dumps(note) + ',\n"reads": [\n'
            + ",\n".join(json.dumps(r, sort_keys=True) for r in reads) + "\n]}\n")


def write_reads(path, reads, note=ARCHIVE_NOTE):
    """Write an archive file; a path ending in .gz is gzipped with a zero mtime, so the bytes are reproducible."""
    text = reads_text(reads, note)
    if path.endswith(".gz"):
        with open(path, "wb") as fh:
            with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
                gz.write(text.encode("utf-8"))
    else:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)


def read_reads(path):
    """Load one archive file (gzipped if the path ends in .gz)."""
    if path.endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_archive(paths):
    """Load a note's archive split across files: the first file's object, with the later files' reads appended."""
    a = read_reads(paths[0])
    for p in paths[1:]:
        a["reads"] += read_reads(p)["reads"]
    return a
