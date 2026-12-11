# Raw proof: xyz:BMNR hedge leg, close of 2026-12-11 (21:00:00 UTC)
`L<n>` = line n of `bmnr_close_reads_2026-12-11.json`: verbatim Hyperliquid responses copied from `bmnr_capture_2026-12-11.json` (sha256 `452439de30bf33400abb615ed6e42b04153b1f2d5b3a751aee6e8ebd1859f05c`). Pool reads: `bmnr_chain_2026-12-11.json`.

## 1. Close book and banded depth (Hyperliquid books are live-only)
L105: `{"type":"l2Book","coin":"xyz:BMNR"}`, server Date `Fri, 11 Dec 2026 21:00:02 GMT`, book `time` 1797022802629 = 2026-12-11 21:00:02 UTC (2.6 s after the close).
- Best bid 11.297 / ask 11.318: mid 11.3075, spread 18.6 bp. Band = levels with |px - mid|/mid <= band; notional = sum px x sz.
- Levels as px x sz, both strings verbatim from L105. Bids within 50 bp: 11.297x88.52 11.295x88.53 11.283x88.63 11.282x443.18 11.279x88.66 11.278x443.34 11.276x443.41 11.274x443.49 11.27x443.65 11.264x26.56
- Asks the headline exit consumes: 11.318x441.77 11.319x88.35 11.32x489.25
- Bid within 10 bp = 11.297x88.52 = $1,000. Within 10/25/50 bp: bid $1,000/$8,000/$29,299, ask $5,000/$36,078/$37,078 (ask levels: L105).
- Headline: sell every bid within 25 bp: $8,000 for 708.86 BMNR, VWAP 11.28562, (mid - VWAP)/mid = 19.3 bp; buy the same dollar amount back on the asks above: 9.8 bp; + 2 x 0.090% taker = 47.2 bp round trip.
- Anchor, the 1-minute candle holding the book time: `{"t":1797022800000,"o":"11.315","h":"11.315","l":"11.315","c":"11.315"}`: low 11.315, high 11.315; book mid 11.3075, best bid 11.297, best ask 11.318. Replay (Hyperliquid keeps ~5,000 1-minute candles, about 3.5 days): `curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"candleSnapshot","req":{"coin":"xyz:BMNR","interval":"1m","startTime":1797022800000,"endTime":1797022859999}}'`

## 2. 15 bp basis gate (postfiatl1v2 handoff: "Entry gates: basis ≤ 15 bps"; no price definition given)
- Nasdaq quote record (`bmnr_nasdaq_r1_2026-12-11.json`, server Date `Fri, 11 Dec 2026 21:05:03 GMT`) secondaryData: `{"lastSalePrice":"$11.305","lastTradeTimestamp":"Closed at Dec 11, 2026 4:00 PM ET"}`
- Nasdaq's daily history row for 2026-12-11 was not posted when read; once posted, its Close/Last is the official close to compare: `curl -s -A 'Mozilla/5.0' 'https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks&fromdate=2026-12-11&todate=2026-12-11'`
- L125 `"markPx": "11.305"`, L124 `"oraclePx": "11.305"`, book mid 11.3075: mark vs Nasdaq quote record close: (11.3050/11.3050 - 1) x 1e4 = +0.0 bp; oracle vs Nasdaq quote record close: (11.3050/11.3050 - 1) x 1e4 = +0.0 bp; book mid vs Nasdaq quote record close: (11.3075/11.3050 - 1) x 1e4 = +2.2 bp. Result: **PASS** (one cent = 8.8 bp).

## 3. Open interest against the post's $10 million order
- L120 `"openInterest": "195185.72"` x oraclePx 11.305 = $2,206,575. $10,000,000 / that = 4.5x; / bid depth within 50 bp $29,299 = 341x.

## 4. wBMNRC/USDC Uniswap v4 pool at block 26609525
- Block 26609525 time 1797022799 (2026-12-11 20:59:59 UTC) <= close < block 26609526 time 1797022811 (2026-12-11 21:00:11 UTC).
- StateView `0x7ffe42c4a5deea5b0fec41c94c136cf115597227` `getSlot0(bytes32)` `0xc815641c` + poolId -> `0x0000000000000000000000000000000000000001003af6a6453f521921f542370000000000000000000000000000000000000000000000000000000000000011000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4`: word 0 sqrtPriceX96 79299444981106085434232226359, price = (sqrtPriceX96/2^96)^2 = 1.001800 USDC per wBMNRC (both 6 decimals); word 3 lpFee 500; word 2 protocolFee 512125 = 125 pips each way.
- `getLiquidity(bytes32)` `0xfa6793d5` + poolId -> `0x00000000000000000000000000000000000000000000000000000010fb082782` = 72,931,092,354. Single position, ticks -110..100 (ModifyLiquidity in tx `0xda63cb0d1ebf2fb06abbd64c40fe07b3f50cb820782f132bf844dcdfe7e486dd`): holds 298.169261 wBMNRC + 465.616922 USDC.
- Replay: `curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x7ffe42c4a5deea5b0fec41c94c136cf115597227","data":"0xfa6793d547d8e921dbf0e4d6072005085d00c40d709bf1d2b1e9367dd955ea0b33675a04"},"0x1960775"]}'` (same hex from `https://1rpc.io/eth`, `https://eth-pokt.nodies.app`); swap 0xfa6793d5 for 0xc815641c for getSlot0.

## 5. 30-day funding carry, xyz:BMNR
- 720 hourly rows, close - 30 d < time <= close; sum of fundingRate 0.0139298791; / 720 x 8,760 = 16.95%/yr. First `{"coin":"xyz:BMNR","fundingRate":"0.0000106383","premium":"0.0004702131","time":1794430800006}`, last `{"coin":"xyz:BMNR","fundingRate":"0.0000267292","premium":"0.0007276674","time":1797019200055}`.
- Replay (500 rows a call; repeat from the last row's time + 1): `curl -s https://api.hyperliquid.xyz/info -H 'Content-Type: application/json' -d '{"type":"fundingHistory","coin":"xyz:BMNR","startTime":1794430800006,"endTime":1797022800000}'`
