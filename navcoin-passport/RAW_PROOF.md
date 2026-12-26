# Raw proof: the numbers behind the three coins' answers

All amounts are integers. A666's value fields carry 8 decimals, coins and cash 6. Money is rounded down.

## A666, 11 November 2026, network treasury policy: ACTIVE

Post Fiat's own file, unchanged, `evidence/a666-2026-11-11.json`:
```
L26: "height": 1177,
L133: "policy_valid_from_height": 1110,
L134: "policy_expires_at_height": 10000,
L136: "redeem_multiplier_bps": 9995,
L140: "pricing_nav_epoch": 9,
L153: "live_value_enabled": true,
L154: "paused": false,
L155: "invariant_holds": true,
L156: "settlement_reserve_atoms": 140344262,
L157: "available_redeem_atoms": 101000000,
L186: "outstanding_supply": 101000000,
L189: "freeze_enabled": true,
L220: "nav_per_unit": 116736912,
L221: "circulating_supply": 31519438511,
L222: "verified_net_assets": 3679481931346,
L225: "submitted_at_height": 1108
L427: "total_supply_atoms": 31418438511
```
Read them at the source:
```
curl -s https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/81ce9a9fa9952f2d2982a76c1c32ec8e435fbb35/docs/status/z3-g2-selected-state-20261111.json | sed -n '26p;133,134p;136p;140p;153,157p;186p;189p;220,222p;225p;427p'
```
Policy, `policies/treasury.json`: unclassified assets at a 70% haircut, 2% for unreported debts, 1.1x coverage, at most 100 blocks old.

| Step | Arithmetic | Result |
|---|---|---|
| Coins add up | L186 + L427 = 101000000 + 31418438511 | 31519438511, equal to L221 |
| Age | 1177 - 1108 | 69 blocks, limit 100, good through 1208 |
| Counted | 30% of L222, less 2% of L222 | 1030254940776 = $10,302.54 |
| Per coin | counted / 31519.438511 coins / 1.1 | 29714850 = $0.2971 |
| Redemption open | live, not paused, adds up, blocks 1110 to 9998, priced on reading 9 | yes |
| Cash there | L156 | $140.34 |
| Redeemable coins | 101 x 1.16736912 x 0.9995 | 11784532897 = $117.84 |
| Redemption can pay | the smaller of the two | $117.84 |
| Total limit | 117.84532897 / 1.1 | 10713211724 = $107.13 |

What the tool prints:
```
A666, policy "network treasury": ACTIVE
  chain postfiat-wan-devnet-2, block 1,177; submitted at block 1,108, 69 blocks old (limit 100, set by the policy)
  observed: net assets $36,794.81 (100% unclassified), 31,519.438511 coins
  observed: 101.000000 coins on Post Fiat, 31,418.438511 on other chains; adds up to the reading
  observed: redemption open, can pay $117.84 (101.000000 coins redeemable, $140.34 of cash)
  policy: counts $10,302.54 after haircuts, debts and 2% for unreported debts
  limit: $0.2971 per coin, $107.13 in total, limited by what redemption can pay over 1.1x coverage
  good through block 1,208
  exception: the reading block is not published, so age counts from the submission block
  exception: assets the reading does not class count at a 70% haircut
  exception: the reading publishes net assets alone, so borrowing inside the reserve is unknown
  exception: the issuer can freeze or take back coins
  id sha3-384:8523f2ccd84a8a9f990d4838b0d19fbd1c2fb6935e35a9470fb1aa0cc028ede0faaf16ba5ac2dfff2850d0a33de877ed
  exit 0
```

## B24 and BMNRC, 26 December 2026, both policies: STALE

Fields picked from the saved pages, `evidence/b24-2026-12-26.json` and `evidence/bmnrc-2026-12-26.json`:
```
B24   {"current_height": 12134, "observation_not_after": 6778, "verified_net_assets": 423500110000, "attested_value": 423500110000, "circulating_supply": 0, "route": null, "coin.capabilities.cash_in.available": false}
BMNRC {"current_height": 12134, "observation_not_after": 5761, "verified_net_assets": 651427161, "attested_value": 651427161, "circulating_supply": 0, "route": null, "coin.capabilities.cash_in.available": false}
```
- Age: 12134 - 6778 = 5356 blocks and 12134 - 5761 = 6373, against the chain's 100.
- `circulating_supply` 0: no coins to pledge.
- `route` null: no way to cash in.
- `attested_value` equals net assets, so the cautious lender counts none of it.

Read them in the saved page: `grep -oE '"(current_height|observation_not_after|circulating_supply|route)":[^,]*' evidence/b24-2026-12-26.json | sort -u`. The live page: https://tasknode.postfiat.org/api/l1/navcoin/profiles/b24

## The answers are not written in

`--what-if` changes one input of the B24 record at a time. Each change removes its own reason only, and all three together turn it ACTIVE (marked hypothetical):

| Supposed | Reasons left |
|---|---|
| reading_block=12100 | no_coins, redemption_closed |
| supply=400000 | reading_too_old, redemption_closed |
| redemption_pays=50000 | reading_too_old, no_coins |
| all three | none |
