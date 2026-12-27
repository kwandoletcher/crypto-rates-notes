# Raw proof: which lines of a linked proof the reviewer gets

Printed by `proof.js` from real GitHub answers saved in `captures/`. The public run prints it again and compares it byte for byte.

Use the page: open https://kwandoletcher.github.io/crypto-rates-notes/ (or a saved copy of `index.html`), paste your links and the lines that matter, press Check.
Use the command: `node check.js agent LINK --need "a line"`, or `node check.js website text LINK --need "a line"`.

## What the command prints, and what Task Node's own reader kept from the same bytes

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

```
$ node check.js agent https://api.github.com/repos/kwandoletcher/tasknode/actions/runs/51851649006/jobs --need 'Tests of the page, and of 10 copies with one check removed each' --need 'Commit the proof to evidence/proof-pages-RUN'
1 of your 2 lines can be cut off, depending on the form GitHub sends.

KEPT    Tests of the page, and of 10 copies with one check removed each
        First found at character 2,663 of item 2.
MAYBE   Commit the proof to evidence/proof-pages-RUN
        First found at character 5,286 of item 2. Some of the forms GitHub sends this record in keep it, and some lose it. Move it nearer the top, or link something shorter.

OK      1. your summary
        Your summary takes the first of the two places. It counts as your own statement.
OK      2. url https://api.github.com/repos/kwandoletcher/tasknode/actions/runs/51851649006/jobs
        Opens now, from your connection. The reviewer keeps 6,000 characters of it and cuts 66.
        GitHub sends a record like this in shorter and longer forms, and you cannot choose which. This one arrived in one of them. Only the first 4,274 characters here are kept in every form.
        Kept text: 6000 characters, sha256 0b3f6b98b72dc7e4e1738fe62a1b698730e5c3507ae4d17e1f29451eb3f777c7
```
Task Node's reader, test run, short form: kept 6000 characters, sha256 0b3f6b98b72dc7e4e1738fe62a1b698730e5c3507ae4d17e1f29451eb3f777c7. Those lines, in order: in it, in it.
Task Node's reader, test run, long form: kept 6000 characters, sha256 b21725466e7e330e0c72a9348cc2279040a8bf4e4dd79ff5af4550034a4e6931. Those lines, in order: in it, not in it.

```
$ node check.js website text https://gist.github.com/octocat/6cad326836d38bd3a7ae --need 'puts "Hello #{@name}!"'
The reviewer can open your links, and every line you listed is kept.

KEPT    puts "Hello #{@name}!"
        First found at character 98 of item 2, file hello_world.rb.

OK      1. text
        Nothing to open. It counts as your own statement.
OK      2. url https://gist.github.com/octocat/6cad326836d38bd3a7ae
        Opens now, from your connection. The reviewer keeps all 175 characters.
        Kept text: 278 characters, sha256 6303d9ea328e2e4ec03d9ac15d601bb8ea1b3c9b231dba4be5983ca458b607fd
```
Task Node's reader, gist: kept 278 characters, sha256 6303d9ea328e2e4ec03d9ac15d601bb8ea1b3c9b231dba4be5983ca458b607fd. Those lines, in order: in it.

## The page, in a real browser, given the file's ordinary address

`index.html` opened from disk, `https://github.com/kwandoletcher/crypto-rates-notes/blob/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md` pasted in. It read the raw file behind it and showed:

```
1 of your 2 lines is cut off before the reviewer reads that far.
Kept: Can I lend against this NAVCoin, how much, and until when? First found at character 23 of the link suggested for item 2.
Cut: 43 tests, no network First found at character 7,666 of the link suggested for item 2. That is after the cut. Move it nearer the top, or link something shorter.
...
kept 5,905 | `observed` | What the record says: assets, debts, coins here and on other chains, price, block
The reviewer stops here
cut 6,001 s, redemption, NAV policy ids |
(84 lines marked kept, 41 marked cut)
```

For the test run's ordinary address: 1 of your 2 lines can be cut off, depending on the form GitHub sends.

## Compared with Task Node's review code at b254743a764a8e971f2f73f6d704350e1243ce0e

- which items get opened: 516 of 516 the same
- text kept from a file: 2000 of 2000 the same
- text kept from a gist: 1000 of 1000 the same
- lines of 300 records in GitHub's three forms, kept, can be cut or cut: 13442 of 13442 the same
- text kept from real GitHub answers (test run, short form; test run, long form; file; gist): 4 of 4 the same

## One rule broken on purpose

Told to keep 6,001 characters, the tests fail: "space at both ends is dropped first, then exactly 6,000 characters are kept". `breaks.js` does this for 20 rules.
