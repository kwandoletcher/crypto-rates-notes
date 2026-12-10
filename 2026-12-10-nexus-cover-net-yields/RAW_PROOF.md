# Raw reads behind the cover-net figures (2026-12-10 close)
Block 26602351 (mined 2026-12-10 20:59:59 UTC), last at or before 2026-12-10 21:00:00 UTC. reads[n] = item n of `reads` in `nexus_inputs_2026-12-10.json`; entries[n] = item n of `entries` in `nexus_capture_2026-12-10.json`. Rates are ray (1e27).

## 1. Bill
Treasury bill CSV, row 12/10/2026, verbatim: `12/10/2026,4.11,4.18,4.12,4.20,4.19,4.28,4.25,4.36,4.33,4.45,4.39,4.55,4.47,4.69`. 13-week coupon equivalent 4.36% -> (1 + 0.0436 x 91/365)^(365/91) - 1 = 4.432%.

## 2. Supply rates at the close block, no cover
- sUSDS ssr(), reads[2], verbatim:
```
{"label": "sUSDS ssr()", "block": 26602351, "block_time_utc": "2026-12-10 20:59:59", "contract": "0xa3931d71877c0e7a3148cb7eb4463524fec27fbd", "calldata": "0x03607ceb", "raw": "0x0000000000000000000000000000000000000000033b2e3cb03a167c715dfc4f"}
```
  1000000001182641576793209935 / 1e27, ^31536000 - 1 = 3.800%; vs bill -63.2 bp.
- Aave v3 getReserveData(USDC) reads[0] word 2 32976812569342035472606211 = 3.2977% APR -> 3.353% APY; -107.9 bp. Spark Lend reads[1] word 2 41818357689324486453381901 = 4.1818% APR -> 4.271% APY; -16.1 bp.
- Spark depth: aToken totalSupply reads[200] 23149147000422, debt reads[199] 22686880987985, cash reads[201] 462627235060 (98.0% lent). Its strategy's calculateInterestRates word 0: no deposit reads[204] 41819258675327430845425319 (4.181926% APR vs stored 4.181836%); +$1,000,000 reads[208] 38332917354869668315987619 -> 3.908% APY.

## 4. Best cell: product 261, 90 days, $100,000
entries[60], 2026-12-10 21:00:25.405 UTC (API Date Thu, 10 Dec 2026 21:00:25 GMT), HTTP 200, verbatim:
```
{"quote":{"totalCoverAmountInAsset":"100000346959","annualPrice":"45","premiumInNXM":"2442061232876712328","premiumInAsset":"110959289","refundInNXM":"0","refundInAsset":"0","premiumInNXMWithRefund":"2442061232876712328","premiumInAssetWithRefund":"110959289","poolAllocationRequests":[{"poolId":"22","coverAmountInAsset":"100000346959"}],"asset":{"id":6,"symbol":"USDC","decimals":6}}}
```
- Pool 22 getProduct(22, 261) at quote block 26602353, reads[106]: targetPrice 45, bumpedPrice 65, bumped at 1796916719 -> 45 bp (target); at the close block, reads[174]: 45 bp.
- Premium 100,000.346959 x 45/10000 x 90/365 = 110.959289 = premiumInAsset 110959289. Cost 110.959289/100,000 x 365/90 = 0.450%.
- Net 3.800 - 0.450 = 3.350%; vs bill 3.350 - 4.432 = -108.2 bp.

## 5. Spark cell: product 115, 90 days, $1,000,000
entries[34], 2026-12-10 21:00:16.658 UTC (API Date Thu, 10 Dec 2026 21:00:16 GMT), HTTP 200, verbatim:
```
{"quote":{"totalCoverAmountInAsset":"1000000289023","annualPrice":"111","premiumInNXM":"60237318821917808219","premiumInAsset":"2736987092","refundInNXM":"0","refundInAsset":"0","premiumInNXMWithRefund":"60237318821917808219","premiumInAssetWithRefund":"2736987092","poolAllocationRequests":[{"poolId":"22","coverAmountInAsset":"1000000289023"}],"asset":{"id":6,"symbol":"USDC","decimals":6}}}
```
- Pool 22 getProduct(22, 115) at quote block 26602352, reads[69]: targetPrice 111, bumpedPrice 174, bumped at 1784238059 -> 111 bp (target); at the close block, reads[171]: 111 bp.
- Premium 1,000,000.289023 x 111/10000 x 90/365 = 2,736.987092 = premiumInAsset 2736987092. Cost 2,736.987092/1,000,000 x 365/90 = 1.110%.
- Net 4.271 - 1.110 = 3.161%; vs bill 3.161 - 4.432 = -127.1 bp. After the deposit 3.908 - 1.110 = 2.798% = -163.4 bp.

## 6. Capacity, product 115, 90 days: largest accepted $4,132,000; first refused $4,138,000
entries[45], HTTP 400, body verbatim: `{"message":"Not enough capacity for the cover amount"}`

## 7. The lines that compute cost and spread (build_nexus_cover_net.py)
```
486: cost = quoted / usd * 365 / period              # annual cover cost, simple rate, as Nexus quotes it
491: y3, c3, ca3, b3 = round(yld * 100, 3), round(cost * 100, 3), round(cost_app * 100, 3), round(bill * 100, 3)
494: "net_direct_pct": round(y3 - c3, 3), "net_app_pct": round(y3 - ca3, 3),
495: "spread_direct_bp": round((y3 - c3 - b3) * 100, 1), "spread_app_bp": round((y3 - ca3 - b3) * 100, 1),
```

## Replay (keyless)
reads[106]: `curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xcafea573fBd815B5f59e8049E71E554bde3477E4","data":"0x24f346ab00000000000000000000000000000000000000000000000000000000000000160000000000000000000000000000000000000000000000000000000000000105"},"0x195eb71"]}'` returns its `raw`; any read: its contract, calldata and block. Bill: `curl -s 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv' | grep 12/10/2026`. Nexus quotes are live only, so they can't be replayed; the capture keeps each raw response with HTTP status, fetch time and the API's Date header.
