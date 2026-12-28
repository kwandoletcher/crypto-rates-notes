# Proof cut-off check

**Which lines of your linked proof does Task Node's reviewer get, and which are cut off first?**

Task Node's reviewer opens the links you send as proof and keeps the first 6,000 characters of each (30,000 for a gist). From a pull request or commit it reads the state, the size, how many checks passed, the first 40 checks by name, and only the first 2,000 characters of the description. A result further down is never read. [This page](https://kwandoletcher.github.io/crypto-rates-notes/) shows you where the cut falls before you submit.

For example, [this guide](https://github.com/kwandoletcher/crypto-rates-notes/blob/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md) is 9,114 characters long. Sent as proof, its opening question gets through and its test count does not:

```
KEPT    Can I lend against this NAVCoin, how much, and until when?
        First found at character 23 of item 2.
CUT     43 tests, no network
        First found at character 7,666 of item 2. That is after the cut. Move it nearer the top, or link something shorter.
```

In Chrome, given the guide's ordinary GitHub address:

![The page in Chrome: one line kept at character 23, one cut at 7,666, and a bar where the reviewer stops](browser-test/passport-readme.png)

## Use the page

1. Open **https://kwandoletcher.github.io/crypto-rates-notes/**. There is nothing to install and no account. To keep your own copy, open [index.html](index.html), press **Download raw file**, and open the saved file in your browser.
2. Say whether you submit with the website form or a connected agent.
3. Paste your links in order, then the lines your proof depends on.
4. Press **Check**. Each line comes back kept, can be cut, cut or not found, with its position. **Show the text** marks the whole text line by line.

**For a pull request or commit page** it shows the text the reviewer gets from GitHub. Comments and code are not part of that. Descriptions often run past the 2,000 characters: on 28 December 2026, 152 of the 300 newest pull requests in tasknode, postfiatl1v2 and CorbanuTerminal did. If your proof is a comment, a test run or a file, the page reads the public record or raw file behind the address and shows what the reviewer gets if you send that instead.

**How many items:** the website form takes two. A connected agent can send its written summary and two more. With a third, Task Node refuses the submission, or quietly drops one that the summary also contains.

## Use the command

It needs Node 20 or newer and the one file [check.js](check.js).

```
node check.js agent LINK LINK --need "43 tests passed"
node check.js website text LINK --need "43 tests passed" --need "58 of 58"
node check.js agent LINK --show     every line of the text, marked
node check.js agent LINK --kept     only the exact text the reviewer keeps
```

For the website form, list your items in order. Items that are not sent as URL are written `text`, `file`, `screenshot`, `code`, `commit:LINK` or `pr:LINK`. The last two are opened only when they hold a GitHub commit or pull request.

Exit code: 0 all links open and all lines kept, 1 something to fix, including a line that can be cut, 2 wrong usage, 3 part of it could not be checked.

## "Can be cut"

GitHub sends the same public record (an `api.github.com` link) in different forms: on one line, spaced out, or spaced out with empty lists opened up. The reviewer cannot choose. On 26 December 2026 the same request for one test run got the one-line form (3,986 characters) at 23:51 UTC and a spaced-out one (5,566) a few minutes later.

The longer the form, the sooner the cut. So the text shown is exactly what arrived, and a line in a record is marked:

- **kept** if all three forms keep it,
- **can be cut** if some lose it,
- **cut** if all lose it.

Raw files and gists have one form.

## What it cannot tell you

- It reads GitHub's public records, raw files and gists. For any other address it says so and does not guess.
- It shows what opens now, from your connection. The reviewer opens the link later, from its own address, and GitHub allows 60 signed-out reads an hour from each address.
- It finds the first place a line appears. If a word or number is only part of a longer one, that does not count: `0 failed` is not found in `10 failed`.
- It says nothing about whether your work is good or what it will be paid.
- The rules come from postfiatorg/tasknode at [9d24f47e](https://github.com/postfiatorg/tasknode/blob/9d24f47e98b286b20a1498b22c4819f65fbefe8a/server/github-evidence.js), read on 2026-12-28. If that code changes, this can be out of date.
- Checks can still be running when you look, so it says "can't tell" until they finish.
- If GitHub does not answer the reviewer's request for a pull request or commit, the reviewer reads the ordinary web page instead. This checker does not show that page.

This is not made by the Post Fiat team. The page contacts only GitHub, and stores nothing.

## How it is checked

[RAW_PROOF.md](RAW_PROOF.md) holds the printed results. The public run repeats all of this:

| File | What it does |
|---|---|
| `test.js` | 33 tests of the rules, the line search and the wording |
| `compare.js` | Gives this checker and Task Node's own review code the same input: 28,560 mixes of items, 20,000 links buried in text, 2,000 made-up files, 1,000 gists, 300 records in all three forms, 1,500 pull request and commit pages, five saved GitHub answers, and a pull request as it is that day |
| `browser.js` | Opens `index.html` from disk in Chrome and reads what it shows. One result is saved as [browser-test/passport-readme.txt](browser-test/passport-readme.txt) |
| `breaks.js` | Breaks 26 rules one at a time and expects a test to fail each time |
| `proof.js` | Prints `RAW_PROOF.md` from the saved answers in `captures/`, listed in `captures.js` |
| `build.js` | Puts `check.js` inside `page.html` to make `index.html`. The web address serves that file, published only after all of the above passes |

```
node --test test.js
node breaks.js
node compare.js PATH_TO_TASKNODE
```

`compare.js` needs a checkout of tasknode at the commit above, with `npm ci --ignore-scripts` run in it. `browser.js` needs `playwright-core` 1.61 and Chrome.

Tasknode issue [#390](https://github.com/postfiatorg/tasknode/issues/390) describes the cut. Task Node [#602](https://github.com/postfiatorg/tasknode/pull/602) changed the rules on 28 December 2026, and this follows them.

Built with AI assistance.
