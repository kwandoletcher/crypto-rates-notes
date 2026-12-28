# Raw proof: which lines of a linked proof the reviewer gets

Printed by `proof.js` from real GitHub answers saved in `captures/`. The pull request is shown as saved on 28 December 2026, when it was open. The public run prints it again and compares it byte for byte.

Use the page: open https://kwandoletcher.github.io/crypto-rates-notes/ (or a saved copy of `index.html`), paste your links and the lines that matter, press Check.
Use the command: `node check.js agent LINK --need "a line"`, or `node check.js website text LINK --need "a line"`.

## What the command prints, and what Task Node's own reader kept from the same bytes

```
$ node check.js agent https://github.com/postfiatorg/tasknode/pull/590 --need 'Contributors find out from their score' --need 'Not merged. State: open.' --need 'Reverting the commit removes them'
1 of your 3 lines is cut off before the reviewer reads that far.

KEPT    Contributors find out from their score
        First found at character 318 of item 2.
KEPT    Not merged. State: open.
        First found at character 173 of item 2.
CUT     Reverting the commit removes them
        First found at character 3,746 of item 2. That is after the cut. Move it nearer the top, or link something shorter.

OK      1. your summary
        Your summary is item 1. It counts as your own statement, and two more items are read after it.
OK      2. url https://github.com/postfiatorg/tasknode/pull/590
        The reviewer reads this pull request from GitHub: its title, author, state and size, how many checks passed and the first 40 by name, and the first 2,000 characters of its description. Comments and code are not read. Opens now, from your connection. The reviewer keeps 2,317 characters of it and cuts 1,462.
        Kept text: 2317 characters, sha256 3464b2d106408710f4080171a1f426bf79ec895b1a17902cd8c200ea08832e5b
```
Task Node's reader, pull request: kept 2317 characters, sha256 3464b2d106408710f4080171a1f426bf79ec895b1a17902cd8c200ea08832e5b. Those lines, in order: in it, in it, not in it.

```
$ node check.js website text https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md --need 'Can I lend against this NAVCoin, how much, and until when?' --need '43 tests, no network'
1 of your 2 lines is cut off before the reviewer reads that far.

KEPT    Can I lend against this NAVCoin, how much, and until when?
        First found at character 23 of item 2.
CUT     43 tests, no network
        First found at character 7,666 of item 2. That is after the cut. Move it nearer the top, or link something shorter.

OK      1. text
        Nothing to open. It counts as your own statement.
OK      2. url https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md
        Opens now, from your connection. The reviewer keeps 6,000 characters of it and cuts 3,114.
        Kept text: 6000 characters, sha256 15f7de7446fc06f9059e1019cc764c357c38da3465c0e15367bc49d294b66e4e
```
Task Node's reader, file: kept 6000 characters, sha256 15f7de7446fc06f9059e1019cc764c357c38da3465c0e15367bc49d294b66e4e. Those lines, in order: in it, not in it.

## The page, in a real browser, given the pull request's address

`index.html` opened from disk. It showed:

```
1 of your 3 lines is cut off before the reviewer reads that far.
Kept: Contributors find out from their score First found at character 318 of item 2.
Kept: Not merged. State: open. First found at character 173 of item 2.
Cut: Reverting the commit removes them First found at character 3,746 of item 2. That is after the cut. Move it nearer the top, or link something shorter.
...
kept 2,187 - It takes the evidence through the app's own storing step and then the worker's `processedEvidenceFromPayload`, so it follows thei
The reviewer stops here
cut 2,318 r rules. In the review files, the only change is an optional argument that the worker does not pass.
(33 lines marked kept, 18 marked cut)
```

Given the file's ordinary address: 1 of your 2 lines is cut off before the reviewer reads that far.
Given the test run's ordinary address: 1 of your 2 lines can be cut off, depending on the form GitHub sends.

## Compared with Task Node's review code at 9d24f47e98b286b20a1498b22c4819f65fbefe8a

- which links get opened: 28560 of 28560 the same
- links found inside text: 20000 of 20000 the same
- text kept from a file: 2000 of 2000 the same
- text kept from a gist: 1000 of 1000 the same
- lines of 300 records in GitHub's three forms, kept, can be cut or cut: 13925 of 13925 the same
- what is read from a pull request or commit page: 1500 of 1500 the same
- text kept from real GitHub answers (test run, short form; test run, long form; file; gist; pull request): 5 of 5 the same

## One rule broken on purpose

Told to keep 6,001 characters, the tests fail: "space at both ends is dropped first, then exactly 6,000 characters are kept". `breaks.js` does this for 26 rules.
