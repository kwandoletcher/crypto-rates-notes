# Pendle dollar-stablecoin PT spreads over bills, by issuer, close of 2026-12-11 (Ethereum block 26609525, 2026-12-11 20:59:59 UTC)

Fixed yield = (1 / PT price - 1) x 365 / days, PT price = exp(-lastLnImpliedRate x days / 365). Spread = fixed - bill (Treasury bank discount converted to simple actual/365, interpolated by days). Realized = SY exchange-rate growth over the 30 days to the close, simple actual/365. Residual = fixed - realized: unexplained, not credit. Loss probability = spread / (1 - recovery).

## Ranked by spread over the bill

| Rank | PT market | Asset | Days | Liquidity | Fixed | Bill | **Spread** | Loss prob. R=0 / R=50% | Fixed after $250K |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | sUSDfr (2027-01-28) | USDfr | 47.1 | $6,377,281 | 21.242% | 4.220% | **+1702 bp** | 17.02% / 34.04% | 19.541% (170 bp lower) |
| 2 | apyUSD (2027-02-11) | apxUSD | 61.1 | $2,859,914 | 15.127% | 4.289% | **+1084 bp** | 10.84% / 21.67% | 13.608% (152 bp lower) |
| 3 | sUSDx (2027-03-25) | USDx | 103.1 | $2,954,778 | 12.487% | 4.404% | **+808 bp** | 8.08% / 16.17% | 9.249% (324 bp lower) |
| 4 | reUSDe (2027-05-20) | USDe | 159.1 | $2,118,725 | 12.248% | 4.523% | **+773 bp** | 7.73% / 15.45% | does not fill; $100,000 fills at 10.021% |
| 5 | strUSD (2027-02-25) | trUSD | 75.1 | $3,234,433 | 10.238% | 4.325% | **+591 bp** | 5.91% / 11.82% | 9.506% (73 bp lower) |
| 6 | reUSD (2027-05-20) | USDC-scaled18 | 159.1 | $2,715,379 | 7.246% | 4.523% | **+272 bp** | 2.72% / 5.45% | 3.850% (340 bp lower) |
| 7 | sUSDe (2027-02-25) | USDe | 75.1 | $3,769,396 | 4.456% | 4.325% | **+13 bp** | 0.13% / 0.26% | 3.803% (65 bp lower) |

## Ranked by residual (fixed minus realized underlying yield; unexplained, not credit)

| Rank | PT market | Fixed | Realized (window) | Realized - bill | **Residual** |
|---:|---|---:|---:|---:|---:|
| 1 | sUSDfr | 21.242% | 15.920% (30.0 d) | +1170 bp | **+532 bp** |
| 2 | apyUSD | 15.127% | 13.474% (30.0 d) | +918 bp | **+165 bp** |
| 3 | reUSD | 7.246% | 6.847% (14.0 d, SY younger than 30 d) | +232 bp | **+40 bp** |
| 4 | reUSDe | 12.248% | 11.887% (14.0 d, SY younger than 30 d) | +736 bp | **+36 bp** |
| 5 | strUSD | 10.238% | 10.060% (30.0 d) | +573 bp | **+18 bp** |
| 6 | sUSDx | 12.487% | 12.352% (30.0 d) | +795 bp | **+14 bp** |
| 7 | sUSDe | 4.456% | 5.017% (30.0 d) | +69 bp | **-56 bp** |

## Raw reads behind each row

- sUSDfr market 0x687dedecd5d2899ef497b3ff13af066ac3d152b0: _storage 0x00000000000000000000000000000000000000000002a6e7f503e669277ec2d50000000000000000000000000000000000000027150cbfeb70e1570b3cb70f2e00000000000000000000000000000000000000000000000002e882032baa2f8d... (totalPt, totalSy, lastLnImpliedRate = 209560332801814413); SY 0xa6e23d9a6f7f4fb5ec305b50b29418dd119eb692 exchangeRate 1051803632234 (close) and 1038218762345 (30.0 d earlier); RouterStatic SY in 237686952524595630136828261635 for $250,000 -> PT out 256307.282855; Pendle API implied APY at the close 23.314% vs on-chain 23.314%.
- apyUSD market 0x313826e7029fdf742f3076741ed220e0e7b4968d: _storage 0x000000000000000000000000000000000000000000016aab3aa3b501b1b93dfc00000000000000000000000000000000000000000000ab0683cf97f3a002c5a00000000000000000000000000000000000000000000000000212b5da77adbdad... (totalPt, totalSy, lastLnImpliedRate = 149381687572020653); SY 0x04f8dca7bccd8997ac57ca6fef7c705e17d6bcb6 exchangeRate 1472890049319180122 (close) and 1456756889527804692 (30.0 d earlier); RouterStatic SY in 169734326140337836633003 for $250,000 -> PT out 255697.241804; Pendle API implied APY at the close 16.112% vs on-chain 16.112%.
- sUSDx market 0x112cca7dd98fd26ff3cc8b873d15ee217eac8fc1: _storage 0x0000000000000000000000000000000000000000000056baf62fa48e7aac233b00000000000000000000000000000000000000000001ff2084633bb2f49f51a500000000000000000000000000000000000000000000000001b3fc13f45b818a... (totalPt, totalSy, lastLnImpliedRate = 122718777503351178); SY 0x3b184870f40ca026341593cedb37ab09e611e928 exchangeRate 1060252928864665173 (close) and 1049597306554807898 (30.0 d earlier); RouterStatic SY in 235792793581531314899299 for $250,000 -> PT out 256532.826618; Pendle API implied APY at the close 13.057% vs on-chain 13.057%.
- reUSDe market 0x899b60ae42ae741644bfad6040b4d26042ffaa68: _storage 0x00000000000000000000000000000000000000000000276536040268a0b8b99f000000000000000000000000000000000000000000011a128243c8ed9bb86c1200000000000000000000000000000000000000000000000001a7ec378c34a818... (totalPt, totalSy, lastLnImpliedRate = 119323638468225048); SY 0xbea4126f9e14a19462350786089167e3a403d826 exchangeRate 1457991409724428700 (close) and 1451374013402777300 (14.0 d earlier); RouterStatic SY in 68587509729498851587829 for $100,000 -> PT out 104368.952979; Pendle API implied APY at the close 12.673% vs on-chain 12.673%.
- strUSD market 0x4c01cb34f021751fe50d469b272612f982476ec8: _storage 0x00000000000000000000000000000000000000000000e05bf3a01c3997a9637900000000000000000000000000000000000000000001bc53505d41916e48de360000000000000000000000000000000000000000000000000167eea70d789a0b... (totalPt, totalSy, lastLnImpliedRate = 101311917892082187); SY 0x7e8a16e87fa6b0f2e657db47f3dbfe2e981ef211 exchangeRate 1046954702516163278 (close) and 1038369198776148356 (30.0 d earlier); RouterStatic SY in 238787790340089146848000 for $250,000 -> PT out 254891.257074; Pendle API implied APY at the close 10.662% vs on-chain 10.662%.
- reUSD market 0x081e16e607d66c87066ec56aa82dc98844bcb411: _storage 0x0000000000000000000000000000000000000000000044b0c56bbb428653426700000000000000000000000000000000000000000001c64c5a462f294056978100000000000000000000000000000000000000000000000000fd71a35a939b5c... (totalPt, totalSy, lastLnImpliedRate = 71338115521026908); SY 0xe57ba57c2392c89cbf04ea24a53308dad964ae1e exchangeRate 1119125768526970500 (close) and 1116194436585987700 (14.0 d earlier); RouterStatic SY in 223388654814961573539456 for $250,000 -> PT out 254196.116154; Pendle API implied APY at the close 7.404% vs on-chain 7.394%.
- sUSDe market 0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2: _storage 0x00000000000000000000000000000000000000000000ce01822bb6544ef0713900000000000000000000000000000000000000000001d66264affd0354198328000000000000000000000000000000000000000000000000009d9209b27da94a... (totalPt, totalSy, lastLnImpliedRate = 44352141690513738); SY 0xbf98480425a29197e5d99d003017f63a1e595d02 exchangeRate 1262938906053921898 (close) and 1257752877544669834 (30.0 d earlier); RouterStatic SY in 197950984645116402168203 for $250,000 -> PT out 251956.893413; Pendle API implied APY at the close 4.535% vs on-chain 4.535%.

## Universe and exclusions (on-chain at the close block)

| Market | Address | Asset | Days | Liquidity | Result |
|---|---|---|---:|---:|---|
| ONyc | 0xd25930b7502918625ee217f5284bac039f72af15 | USDC-scaled18 | 33.1 | $29,265 | on-chain liquidity 29,265 under 2,000,000 |
| PGNGI+ | 0xe9de2a4b90c731a09a03a8987b6ba9dc2de7686e | USDC-scaled18 | 117.1 | $55,529 | on-chain liquidity 55,529 under 2,000,000 |
| PPLUS | 0x2928811b5fb320cef61a86650899d055cb0512c4 | USDC-scaled18 | 47.1 | $49,867 | on-chain liquidity 49,867 under 2,000,000 |
| SIERRA | 0x398f873fc499a7e67afd3581c853a570bb3847ad | USDC | 75.1 | $1 | on-chain liquidity 1 under 2,000,000 |
| STRCx | 0x690ce8913005210281b674191b3be87148ea12f4 | STRCx | 75.1 | $6,180 | asset symbol STRCx has no USD; on-chain liquidity 6,180 under 2,000,000 |
| USD3 | 0x4a5067c3ff1abb7449244025b0e37feaf77d8e3e | USDC | 5.1 | $5,178,738 | 5.1 days to maturity, not more than 30 |
| USD3 | 0x386c162c69e984876c877cf6b75fc2ec507b247e | USDC | 215.1 | $931,662 | on-chain liquidity 931,662 under 2,000,000 |
| USDG | 0xb986fe3f6ecf16c13e769b0d6d2a0bc41449d54f | USDG | 103.1 | $352,908 | on-chain liquidity 352,908 under 2,000,000 |
| USDat | 0x4ccf6deb3d1895373f604b418ff55d8adae8b846 | USDat | 33.1 | $472,864 | on-chain liquidity 472,864 under 2,000,000 |
| USDe | 0xf1f53912c156a8c06927746cb20ba11ecec526ce | USDe | 78.1 | $34,033 | on-chain liquidity 34,033 under 2,000,000 |
| USDe | 0x00b0d4645233b74fd84f39ea3df52bd0202a1448 | USDe | 170.1 | $15,246 | on-chain liquidity 15,246 under 2,000,000 |
| USDe | 0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9 | USDe | 262.1 | $9,873 | on-chain liquidity 9,873 under 2,000,000 |
| USDe | 0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b | USDe | 353.1 | $44,053 | on-chain liquidity 44,053 under 2,000,000 |
| USDfr | 0xf3f7b3a8f2518603796dddb61392ad0e322118b6 | USDfr | 47.1 | $251,950 | on-chain liquidity 251,950 under 2,000,000 |
| USDfr | 0xfa443defac64189e7a3abcefeab585f3877d2815 | USDfr | 376.1 | $9,771 | on-chain liquidity 9,771 under 2,000,000 |
| USDx | 0x086ebbb744a8cd247e1606c5bec6d4cc54c25a6d | USDx | 103.1 | $476,493 | on-chain liquidity 476,493 under 2,000,000 |
| WOUSD | 0x30ee7618e0ef0682f0f354d6f84be87de6b8878c | OUSD | 5.1 | $106,975 | 5.1 days to maturity, not more than 30; on-chain liquidity 106,975 under 2,000,000 |
| aptUSD | 0xb94f1423b4a95b0115f913daa6c4b8744a74e3b2 | alqUSD | 33.1 | $105,880 | on-chain liquidity 105,880 under 2,000,000 |
| apxUSD | 0x99f8c4d0038cda3adcbcd78eb37fcb5916d23e7a | apxUSD | 61.1 | $517,096 | on-chain liquidity 517,096 under 2,000,000 |
| apyUSD | 0x313826e7029fdf742f3076741ed220e0e7b4968d | apxUSD | 61.1 | $2,859,914 | passes |
| fxSAVE | 0x9df10b8c99dc1a48dd7048a9a524bff9b54a0a30 | fxSP | 138.1 | $1,165,817 | asset symbol fxSP has no USD; on-chain liquidity 1,165,817 under 2,000,000 |
| jrUSDe | 0x64c809c69d8881341afe7d67c559a048ddd9d129 | USDe | 75.1 | $99,525 | on-chain liquidity 99,525 under 2,000,000 |
| mAPOLLO | 0xb8858f53f71a127a7a6e2d015c722bfbeb1810c3 | USDC | 96.1 | $1,634,972 | on-chain liquidity 1,634,972 under 2,000,000 |
| reUSD | 0x081e16e607d66c87066ec56aa82dc98844bcb411 | USDC-scaled18 | 159.1 | $2,715,379 | passes |
| reUSDe | 0x899b60ae42ae741644bfad6040b4d26042ffaa68 | USDe | 159.1 | $2,118,725 | passes |
| sAID | 0x50d746e1c7987396b47b0a95ebd94bccaaf7a2d9 | AID | 19.1 | $71,380 | asset symbol AID has no USD; 19.1 days to maturity, not more than 30; on-chain liquidity 71,380 under 2,000,000 |
| sUSD3 | 0x7972de1c2f9f11f622a188fbae8c0a943880424f | USDC | 5.1 | $1,071,721 | 5.1 days to maturity, not more than 30; on-chain liquidity 1,071,721 under 2,000,000 |
| sUSD3 | 0x762c652960afda4097b70f6084a0391bc516c84f | USDC | 215.1 | $64,971 | on-chain liquidity 64,971 under 2,000,000 |
| sUSDD | 0xd4be2148f177c538bedb438029662f97f6e7b06d | USDD | 75.1 | $1,021,990 | on-chain liquidity 1,021,990 under 2,000,000 |
| sUSDS | 0x50d24456ed009a1461a159a2b4dcd12adfe6a60b | USDS | 166.1 | $499,618 | on-chain liquidity 499,618 under 2,000,000 |
| sUSDat | 0xb6fe0f0811931a38aa97534bac3c147437223e38 | USDat | 33.1 | $1,138,600 | on-chain liquidity 1,138,600 under 2,000,000 |
| sUSDe | 0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2 | USDe | 75.1 | $3,769,396 | passes |
| sUSDf | 0x84cda226022b5d6012b418e76b815b967ecc785b | USDf | 5.1 | $238,015 | 5.1 days to maturity, not more than 30; on-chain liquidity 238,015 under 2,000,000 |
| sUSDfr | 0x687dedecd5d2899ef497b3ff13af066ac3d152b0 | USDfr | 47.1 | $6,377,281 | passes |
| sUSDfr | 0x2a9d1ab9856e7350c20c06258d35273a46ae2e14 | USDfr | 376.1 | $36,899 | on-chain liquidity 36,899 under 2,000,000 |
| sUSDx | 0x112cca7dd98fd26ff3cc8b873d15ee217eac8fc1 | USDx | 103.1 | $2,954,778 | passes |
| sUSN | 0x16d3126ee82ee36816499fb9db6f647c6addd09c | USN | 222.1 | $1,206,643 | asset symbol USN has no USD; on-chain liquidity 1,206,643 under 2,000,000 |
| siUSD | 0xd44f2630260ff3805d7cb317d4f6740b0044c408 | iUSD | 26.1 | $16,981,377 | 26.1 days to maturity, not more than 30 |
| siUSD | 0x40adecdbad25a002cdd8bc494b9f8d2aa839114f | iUSD | 110.1 | $4,273 | on-chain liquidity 4,273 under 2,000,000 |
| srUSDat | 0xdf2e3e0250f679d6284a39a0c1a16a850a9d7aa6 | USDat | 33.1 | $198,964 | on-chain liquidity 198,964 under 2,000,000 |
| srUSDe | 0xb7c7eafa97c0a2322c977576b88e71e6b8e8242d | USDe | 75.1 | $202,359 | on-chain liquidity 202,359 under 2,000,000 |
| srnOPAL | 0x3e81f92001cd428dd6f2ef1421939da6a3d9f1bd | USDC | 26.1 | $57,546 | 26.1 days to maturity, not more than 30; on-chain liquidity 57,546 under 2,000,000 |
| stcUSD | 0x0a215d6032a73c3fe9022365f10ff76a977b9dd0 | cUSD | 96.1 | $626,997 | on-chain liquidity 626,997 under 2,000,000 |
| strUSD | 0x4c01cb34f021751fe50d469b272612f982476ec8 | trUSD | 75.1 | $3,234,433 | passes |
| superUSDC | 0x3d070daecb2a22534ba02be70be860094b1a0019 | USDC | 166.1 | $42,051 | on-chain liquidity 42,051 under 2,000,000 |
| superWETH | 0xb42140a7e8d9b6f5dd0af431cff37fd5c33f157b | WETH | 166.1 | $123 | asset symbol WETH has no USD; on-chain liquidity 123 under 2,000,000 |
| trUSD | 0x5bcaed9fc1f605a7049058691cadd0935fa3164a | trUSD | 75.1 | $652,231 | on-chain liquidity 652,231 under 2,000,000 |
| wstETH | 0x34280882267ffa6383b363e278b027be083bbe3b | stETH | 383.1 | $2,158 | asset symbol stETH has no USD; on-chain liquidity 2,158 under 2,000,000 |

## Treasury bills (row 12/11/2026,4.11,4.18,4.11,4.19,4.19,4.28,4.26,4.36,4.33,4.45,4.40,4.56,4.47,4.68)

| Bill | Discount | Coupon equiv. | Simple act/365 |
|---|---:|---:|---:|
| 4 weeks | 4.11% | 4.18% | 4.1804% |
| 6 weeks | 4.11% | 4.19% | 4.1872% |
| 8 weeks | 4.19% | 4.28% | 4.2761% |
| 13 weeks | 4.26% | 4.36% | 4.3662% |
| 17 weeks | 4.33% | 4.45% | 4.4539% |
| 26 weeks | 4.40% | 4.56% | 4.5626% |
| 52 weeks | 4.47% | 4.68% | 4.7466% |

## Checks

- PASS Ethereum block 26609525 is the last block at or before the close (2026-12-11 20:59:59; next 2026-12-11 21:00:11)
- PASS Ethereum block 26394233 is the last block at or before the close - 30 d (2026-11-11 20:59:59; next 2026-11-11 21:00:11)
- PASS RouterStatic 0x263833d47ea3fa4a30f269323aba6a107f9eb14c taken from Pendle's deployments file at commit 82e69f0 (2026-11-16)
- PASS Treasury bill row dated 12/11/2026 present
- PASS apyUSD: PT price 0.975294 in (0, 1) and the $250K quote buys at a higher price (0.977719), so its yield is lower (13.608% vs 15.127%)
- PASS apyUSD: the quote spends $250,000.00 of apxUSD (target $250,000)
- PASS apyUSD: on-chain implied APY 16.112% within 50 bp of Pendle's API hourly record at the close (16.112%)
- PASS apyUSD: SY exchange rate read at the start of the realized window (30.0 days; realized 13.474%)
- PASS reUSD: PT price 0.969378 in (0, 1) and the $250K quote buys at a higher price (0.983493), so its yield is lower (3.850% vs 7.246%)
- PASS reUSD: the quote spends $250,000.00 of USDC-scaled18 (target $250,000)
- PASS reUSD: on-chain implied APY 7.394% within 50 bp of Pendle's API hourly record at the close (7.404%)
- PASS reUSD: SY exchange rate read at the start of the realized window (14.0 days, shorter than 30: SY younger, flagged; realized 6.847%)
- PASS reUSDe: PT price 0.949310 in (0, 1) and the $250K quote buys at a higher price (0.958139), so its yield is lower (10.021% vs 12.248%)
- PASS reUSDe: the quote spends $100,000.00 of USDe (target $100,000; $250,000 does not fill: execution reverted: Slippage: APPROX_EXHAUSTED)
- PASS reUSDe: on-chain implied APY 12.673% within 50 bp of Pendle's API hourly record at the close (12.673%)
- PASS reUSDe: SY exchange rate read at the start of the realized window (14.0 days, shorter than 30: SY younger, flagged; realized 11.887%)
- PASS sUSDe: PT price 0.990913 in (0, 1) and the $250K quote buys at a higher price (0.992233), so its yield is lower (3.803% vs 4.456%)
- PASS sUSDe: the quote spends $250,000.00 of USDe (target $250,000)
- PASS sUSDe: on-chain implied APY 4.535% within 50 bp of Pendle's API hourly record at the close (4.535%)
- PASS sUSDe: SY exchange rate read at the start of the realized window (30.0 days; realized 5.017%)
- PASS sUSDfr: PT price 0.973306 in (0, 1) and the $250K quote buys at a higher price (0.975392), so its yield is lower (19.541% vs 21.242%)
- PASS sUSDfr: the quote spends $250,000.00 of USDfr (target $250,000)
- PASS sUSDfr: on-chain implied APY 23.314% within 50 bp of Pendle's API hourly record at the close (23.314%)
- PASS sUSDfr: SY exchange rate read at the start of the realized window (30.0 days; realized 15.920%)
- PASS sUSDx: PT price 0.965922 in (0, 1) and the $250K quote buys at a higher price (0.974534), so its yield is lower (9.249% vs 12.487%)
- PASS sUSDx: the quote spends $250,000.00 of USDx (target $250,000)
- PASS sUSDx: on-chain implied APY 13.057% within 50 bp of Pendle's API hourly record at the close (13.057%)
- PASS sUSDx: SY exchange rate read at the start of the realized window (30.0 days; realized 12.352%)
- PASS strUSD: PT price 0.979364 in (0, 1) and the $250K quote buys at a higher price (0.980810), so its yield is lower (9.506% vs 10.238%)
- PASS strUSD: the quote spends $250,000.00 of trUSD (target $250,000)
- PASS strUSD: on-chain implied APY 10.662% within 50 bp of Pendle's API hourly record at the close (10.662%)
- PASS strUSD: SY exchange rate read at the start of the realized window (30.0 days; realized 10.060%)
- PASS 7 dollar PT markets pass the screen (at least 5)
- PASS every spread recomputes as fixed - bill and every residual as fixed - realized (to 1e-12)
