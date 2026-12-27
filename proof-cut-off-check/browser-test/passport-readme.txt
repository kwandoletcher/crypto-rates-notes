What the page showed in a real browser. Printed by `node browser.js chrome text`, and compared byte for byte in the public run.

index.html opened from disk. Item 1: Text. Item 2: URL https://github.com/kwandoletcher/crypto-rates-notes/blob/8a07e42140c35ba62f0edb78b026d50f7ba1ea95/navcoin-passport/README.md
Lines typed in: "Can I lend against this NAVCoin, how much, and until when?" and "43 tests, no network"

RESULT
1 of your 2 lines is cut off before the reviewer reads that far.
Kept: Can I lend against this NAVCoin, how much, and until when? First found at character 23 of the link suggested for item 2.
Cut: 43 tests, no network First found at character 7,666 of the link suggested for item 2. That is after the cut. Move it nearer the top, or link something shorter.

SHOW THE TEXT, LINE BY LINE (mark, character, text; > is a line that was typed in)
  kept      1 | # NAVCoin passport
  kept     20 |
> kept     21 | **Can I lend against this NAVCoin, how much, and until when?**
  kept     84 |
  kept     85 | You write a credit policy. The tool reads the coin's published state and prints a passport: a status, a loan limit capped by what redemption can pay, the block it expires after, and what would have to change for the coin to pass.
          ... 74 more lines ...
  kept  5,825 | ## Passport fields, schema `navcoin-passport.v1`
  kept  5,874 |
  kept  5,875 | | Field | Meaning |
  kept  5,895 | |---|---|
  kept  5,905 | | `observed` | What the record says: assets, debts, coins here and on other chains, price, block
---------------- The reviewer stops here ----------------
  cut   6,001 | s, redemption, NAV policy ids |
  cut   6,033 | | `policy` | Your policy, in full |
  cut   6,069 | | `result` | Status, limits, last good block, `failures` with what would fix each, `exceptions`, allowed actions |
  cut   6,184 | | `evidence_root`, `policy_root`, `passport_id` | sha3-384 of the evidence file, the policy, and everything else in the passport |
          ... 15 more lines ...
  cut   7,615 |
  cut   7,616 | ```
> cut   7,620 | python -m unittest test_navcoin_passport    # 43 tests, no network
  cut   7,687 | python knockout.py                          # takes out each of 58 refusals; a test must fail every time
  cut   7,792 | python damage.py                            # 9,594 damaged records; no crash, no refusal turned into a pass, no limit raised
          ... 17 more lines ...

125 lines shown: 84 marked kept, 41 marked cut.
