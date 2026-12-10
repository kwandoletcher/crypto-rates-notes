# Aave v3 USDC, Spark Lend USDC and Sky sUSDS net of Nexus Mutual cover, against the 3-month bill (Dec 10, 2026 close)

**No insured leg beat the bill, at any size or term.** At the 4:00 PM ET close on December 10, 2026 (Ethereum block 26602351), the 13-week bill paid 4.432% a year (4.36% coupon equivalent). All three legs sat below it before any cover was bought:

| Leg | Supply rate at the block (APY) | vs bill, no cover |
|---|---|---|
| Spark Lend USDC | 4.271% | -16.1 bp |
| Sky sUSDS | 3.800% | -63.2 bp |
| Aave v3 USDC | 3.353% | -107.9 bp |

Cover widened every gap. Across the 56 accepted quotes for these three products:

- **Sky sUSDS with USDS depeg cover (product 261):** -108.2 bp to -128.1 bp. The best cell in the grid is 90 days at $100,000 to $250,000.
- **Spark Lend USDC with protocol cover (115):** -127.1 bp at the spot rate. Spark's own rate falls as money comes in, so after the deposit it is -131.9 bp at $100,000 and -249.3 bp at $4,132,000.
- **Aave v3 USDC with protocol cover (97):** -195.9 bp to -210.1 bp at the spot rate, and down to -211.3 bp after the deposit.

On our reading of the wording, none of the three covers pays for a withdrawal freeze. Spark Lend USDC was 98.0% lent out at the block, with $0.46M of cash against $23.15M supplied.

**Who uses this:** a network treasury holding USDC, choosing between bills and insured on-chain lending. At this close, insurance took a shortfall of 16 bp to 108 bp to one of 108 bp or more, and bought no protection against being unable to withdraw.

**Scope:** one close; Ethereum; USDC deposits; Nexus Mutual products 97, 115 and 261 at 90 and 365 days, from $100,000 up to the largest size each would sell.

## Snapshot at block 26602351 (mined 20:59:59 UTC)

```
Pin 2026-12-10 21:00:00 UTC (4:00 PM ET close) | block 26602351 at 2026-12-10 20:59:59 UTC
Bill: 13-week 4.36% coupon-equivalent (12/10/2026) = 4.432% annual effective
Rates at the close block: Aave v3 USDC 3.353% APY (3.298% APR); Spark Lend USDC 4.271% APY (4.182% APR); sUSDS 3.800% APY
Uninsured, before any cover: Aave v3 USDC 3.353% = -107.9 bp vs bill; Spark Lend USDC 4.271% = -16.1 bp vs bill; Sky sUSDS 3.800% = -63.2 bp vs bill
Depth at the close block, Aave v3 USDC: supplied $3,024.22M, borrowed $2,510.87M (83.0% utilized), cash $513.37M, supply cap field 5,000,000,000 USDC; supply APY 3.353% with no deposit, 3.351% after +$1M, 3.343% after +$5M
Depth at the close block, Spark Lend USDC: supplied $23.15M, borrowed $22.69M (98.0% utilized), cash $0.46M, supply cap field 68,719,476,735 USDC; supply APY 4.271% with no deposit, 3.908% after +$1M
Pool prices behind the 56 accepted quotes (158 pool legs): 3 at decaying bumped price, 155 at target; the close-block reads of the same 14 pool/product pairs give the same prices; quotes priced at block 26602351 x9, 26602352 x25, 26602353 x22
Commission listed by the API (product types 0 and 21): {'0': 1000, '21': 1000} bp; buyCover adds it on top: premium x 10000/(10000 - ratio)
Cover cost is a simple annual rate. Compounded to an annual effective rate it would be at most 0.47 bp higher (90-day terms; 0 at 365 days)
Sky Protocol (product 45) coverAssets bitmap 0x81: USDC not offered
```

| Leg (cover) | Term | Quotes | Sizes | Cover cost | vs bill, direct | vs bill, 10% commission | vs bill, after deposit | Largest accepted | First refused |
|---|---|---|---|---|---|---|---|---|---|
| Aave v3 USDC (97) | 90d | 10 | $100,000 to $5,985,000 | 0.880% to 1.022% | -210.1 bp to -195.9 bp | -221.4 bp to -205.7 bp | -211.3 bp to -196.0 bp | $5,985,000 | $5,995,000 |
| Aave v3 USDC (97) | 365d | 10 | $100,000 to $1,492,000 | 0.900% to 0.933% | -201.2 bp to -197.9 bp | -211.5 bp to -207.9 bp | -201.5 bp to -198.0 bp | $1,492,000 | $1,500,000 |
| Spark Lend USDC (115) | 90d | 10 | $100,000 to $4,132,000 | 1.110% | -127.1 bp | -139.4 bp | -249.3 bp to -131.9 bp | $4,132,000 | $4,138,000 |
| Spark Lend USDC (115) | 365d | 8 | $100,000 to $1,335,000 | 1.110% | -127.1 bp | -139.4 bp | -174.2 bp to -131.9 bp | $1,335,000 | $1,343,000 |
| Sky sUSDS (261) | 90d | 11 | $100,000 to $4,911,000 | 0.450% to 0.583% | -121.5 bp to -108.2 bp | -128.0 bp to -113.2 bp | -121.5 bp to -108.2 bp | $4,911,000 | $4,917,000 |
| Sky sUSDS (261) | 365d | 7 | $100,000 to $1,273,000 | 0.639% to 0.649% | -128.1 bp to -127.1 bp | -135.3 bp to -134.2 bp | -128.1 bp to -127.1 bp | $1,273,000 | $1,281,000 |

## Inputs the close block can't show

- **Nexus quotes are live only.**
  - The capture asked the public API at the close and kept every raw response. It took 91 responses between 21:00:02.000 and 21:00:34.915 UTC: 57 accepted quotes (56 for these products, 1 for product 45), 26 refusals and 8 capacity reads.
  - Each quote is priced at the block current when it was fetched: 9 at the close block 26602351, 25 at 26602352 and 22 at 26602353. The build reads every pool price at the quote's block and again at the close block. All 158 pool legs give the same price at both.
  - The quotes can't be replayed: the API answers with today's prices.
- **The bill is published after the close.** Treasury's 13-week coupon-equivalent rate is dated December 10.
- **Product 45 (Sky Protocol cover) is not priced.**
  - The quote endpoint returned a USDC price for it: entries[90], annualPrice 120 at $1,000,000 for 365 days.
  - The product's on-chain coverAssets bitmap is 0x81 (ETH and cbBTC), and the API's own /v2/products listing also names only ETH and cbBTC.
  - So this note treats it as not sold in USDC.

## Assumptions (labelled)

- **Cover cost** is the quote's premium as a simple annual rate (premium / size x 365 / term), subtracted from the supply APY. Compounding a 90-day cover to an annual effective rate would add at most 0.47 bp.
- **Rounding:** yield, cost and bill are rounded to three decimals (in %) first, and net and spread come from those figures, so every row adds up as printed. No printed spread is more than 0.088 bp from the unrounded arithmetic.
- **The supply rate** is held at its close-block value for the whole cover term.
- **"After deposit"** is the reserve's own interest-rate strategy, called at the close block with the deposit added and everything else held. It moves Aave by about 1 bp even at $5,985,000, and Spark by 36 bp at $1,000,000. The sUSDS rate is set by `ssr()` and doesn't move with size.
- **Commission:** a quote is the pool premium only. `buyCover` adds a commission the buyer sets. The API lists 10% for both product types, so the tables show both: no commission ("direct") and the listed 10%.

## Inputs

| Input | Value | Source |
|---|---|---|
| Close | 2026-12-10 21:00:00 UTC (4:00 PM ET) | |
| Block | 26602351, mined 20:59:59 UTC; next block after 21:00:00 | [gateway.tenderly.co](https://gateway.tenderly.co/public/mainnet) archive node |
| 3-month bill | 13-week coupon equivalent 4.36%, row dated 12/10/2026 | [Treasury daily bill rates CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv) |
| Aave v3 USDC | `getReserveData(USDC)` currentLiquidityRate 3.2977% APR | [Pool 0x87870Bca...](https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2) |
| Spark Lend USDC | `getReserveData(USDC)` currentLiquidityRate 4.1818% APR | [Pool 0xC13e21B6...](https://etherscan.io/address/0xC13e21B648A5Ee794902342038FF3aDAB66BE987) |
| Sky sUSDS | `ssr()` | [sUSDS 0xa3931d71...](https://etherscan.io/address/0xa3931d71877c0e7a3148cb7eb4463524fec27fbd) |
| Deposit impact | each reserve's `calculateInterestRates`, and aToken, debt and cash reads | the strategy addresses are in `nexus_inputs_2026-12-10.json` |
| Cover quotes and capacity | `/v2/quote`, `/v2/capacity` | [api.nexusmutual.io/v2](https://api.nexusmutual.io/v2/products), archived raw in `nexus_capture_2026-12-10.json` |
| Pool prices | `StakingProducts.getProduct(pool, product)` at each quote's block and the close block | [StakingProducts 0xcafea573...](https://etherscan.io/address/0xcafea573fBd815B5f59e8049E71E554bde3477E4) |
| Cover products | `CoverProducts.getProduct(id)`: type, minimum price, cover-asset bitmap | [CoverProducts 0xcafead81...](https://etherscan.io/address/0xcafead81a2c2508e7344155eB0DA67a3a487AA8d) |
| Products, product types, commission | `/v2/products`, `/v2/product-types` | archived raw in `nexus_static_2026-12-10.json` |
| Cover wording | four PDFs by IPFS CID, sha256 recorded | `api.nexusmutual.io/ipfs/<CID>`; CIDs in `nexus_inputs_2026-12-10.json` |

## Cover wording: perils, deductibles, and what a withdrawal freeze gets

Retrieved 2026-12-10 from the documents the Nexus API names for each product. `check_wording.py` refetches each PDF, matches it to the sha256 the build recorded, and confirms every quote below appears word for word (24/24 checks pass). Spark Lend (115) has no annex. The Aave annex says "The Aave v3 Single Protocol Cover exclusively applies to deposits of crypto assets made into the Designated Markets noted below," and lists Aave Core.

**Aave v3 USDC (97) and Spark Lend USDC (115): Single Protocol Cover.**

- **Peril (clause 2):**
  - "2.1. a smart contract code bug or error resulting in the Designated Protocol being used in an unintended way; or"
  - "2.2. A sudden and widespread economic event that is clearly outside the normal or intended operation of the Designated Protocol and affects multiple users where the Loss is caused by: 2.2.1. Oracle Failure; or 2.2.2. Oracle Manipulation; or 2.2.3. Liquidation Failure; or 2.2.4. Governance Takeovers."
- **The loss must be a loss of funds:**
  - "2.4. the Impacted Account has suffered a Material Loss."
  - "\"Material Loss\" means a loss of funds where the Claim Amount after subtracting the Deductible, exceeds gas related costs involved in operating the contract."
- **Exclusions that leave a freeze unpaid:**
  - "10.2. any losses due to phishing, private key security breaches, malware, miner behaviour or any other activity where the Designated Protocol continues to act as intended."
  - "10.11. any losses where the Designated Protocol Team Member uses any administrative controls in the Designated Protocol, including but not limited to pausing any Designated protocol functions, that leads to loss of User funds."
- **Deductible:** "For the purpose of this Cover, Deductible is five percent (5%) of the Cover Amount unless stated otherwise in the Annex." Neither annex states another.
- **Payment is discretionary and voted:**
  - "\"Cover\" means collectively the matters which are the subject of the discretionary cover provided by the Mutual as set out in the Member Smart Contract Data and these Cover Terms."
  - "7.1. Nexus Mutual may pay the Claim Amount subject to the following conditions: 7.1.1. compliance with these Cover Terms; and 7.1.2. Claim Assessors vote; and"

**Sky sUSDS (261): Crypto Cover, Part C (depeg).**

- **Peril (clause 8):** "a. the Market Value of the Covered Token is below the Reference Value by more than the Depeg Percentage for a continuous period of at least the Depeg Time; or"
- **The annex sets the terms:**
  - "Depeg Time Seven (7) consecutive days"
  - "Depeg Percentage 10% of the Reference Value"
  - "For Sky USDS, the Unit of Claim is set at 97.5% of the Reference Value for every one (1) Covered Token"
  - It lists "Sky Savings Rate (sUSDS)" as an Approved Covered Token Derivative.
- **Exclusion (clause 12):** "a. Any smart contract or other technical issue related to the Covered Token or any Approved Covered Token Derivative unless that specifically results in a Covered Event as per clause 8 (Part C Covered Event)."
- **Deductible: 2.5% per token, by the annex.**
  - The annex sets the Unit of Claim at 97.5% of the Reference Value, and the terms define the Unit of Claim as "inclusive of the Deductible": "\"Unit of Claim\" means the exchange rate inclusive of the Deductible specified in the Annex for each Covered Token, representing the value received when one Covered Token is swapped."
  - The terms' 5% default applies only "unless stated otherwise in the Annex": "For the purpose of this Cover, Deductible is five percent (5%) of the Cover Amount unless stated otherwise in the Annex."
- **Withdrawal restriction:**
  - The only withdrawal-restriction cover in the Crypto Cover terms is Part A (custody): "b. Extended Withdrawal Restriction Loss: i. The Designated Custodian imposes a complete restriction on User withdrawals without prior notice; and ii. This restriction remains in effect continuously for 100 days or more if the restriction initially commenced during the Cover Period."
  - The annex switches Part A off for this cover: "Part A Not applicable for Sky USDS".

**No clause names a withdrawal freeze as a covered event for 97, 115 or 261 (a search result, and our reading).**

- `check_wording.py` searched all four documents for freez*, paus*, suspen* and withdraw* and lists every hit in `nexus_wording_2026-12-10.json`.
- Neither "freeze" nor "suspend" appears anywhere.
- "Pausing" appears only in exclusion 10.11, in the Protocol Cover terms and in Crypto Cover Part B, which the annex marks not applicable to Sky USDS.
- "Withdraw" appears only in Crypto Cover Part A and in the definition of "Rug Pull".

## Method

1. **Capture at the close** (`capture` step, run at 21:00:02 UTC):
   - For each product and term, quote a ladder of sizes from $100,000 up.
   - Then bisect between the largest accepted and the first refused size, down to $10,000.
   - Read `/v2/capacity` and the product listings, and keep every raw response with its HTTP status, local fetch time and the API's own Date header.
   - Only HTTP 400 "Not enough capacity for the cover amount" counts as a refusal.
2. **Read Ethereum at the close block:** the three supply rates, the cover products' on-chain settings, and each reserve's depth and rate strategy.
3. **Recompute every accepted premium.**
   - Read each allocated pool's price with `StakingProducts.getProduct` at the quote's block.
   - Apply Nexus's base price: max(target price, bumped price less 2% a day since the bump), with the product's floor.
   - Sum allocation x price x term / 365. Every quote recomputes exactly, three pool legs among them on a decaying bumped price.
   - Then read the same prices at the close block.
4. **Cover-net yield** = supply APY minus cover cost. The spread is that minus the bill APY. The same is computed with the 10% commission (cost x 10000/9000), and with the supply rate after a deposit of the cover size.
5. **Bill APY** = (1 + CEY x 91/365)^(365/91) - 1.
6. **Run 36 checks:**
   - close block;
   - rate decodes;
   - cover assets on-chain against the API;
   - bisection brackets and `/v2/capacity` inside them;
   - API clock;
   - every premium recomputed;
   - close-block pool prices;
   - each rate strategy reproducing the stored rate with no deposit;
   - reserve flags;
   - every printed row adding up exactly;
   - rounding within 0.2 bp of the unrounded arithmetic.

## Results

**Largest cover sold, and the first size refused (every refusal: HTTP 400 "Not enough capacity for the cover amount"):**

| Cover | Term | Largest accepted | First refused | /v2/capacity USDC | Refusal message |
|---|---|---|---|---|---|
| 97 | 90d | $5,985,000 | $5,995,000 | $5,991,899 | Not enough capacity for the cover amount |
| 97 | 365d | $1,492,000 | $1,500,000 | $1,493,373 | Not enough capacity for the cover amount |
| 115 | 90d | $4,132,000 | $4,138,000 | $4,134,239 | Not enough capacity for the cover amount |
| 115 | 365d | $1,335,000 | $1,343,000 | $1,336,943 | Not enough capacity for the cover amount |
| 261 | 90d | $4,911,000 | $4,917,000 | $4,915,078 | Not enough capacity for the cover amount |
| 261 | 365d | $1,273,000 | $1,281,000 | $1,273,055 | Not enough capacity for the cover amount |

**Every accepted quote:**

| Leg | Cover | Term | Size | Cover cost | Net (direct) | vs bill | Net (10% commission) | vs bill | Yield after deposit | Net after deposit | vs bill |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Aave v3 USDC 3.353% | 97 | 90d | $100,000 | 0.880% | 2.473% | -195.9 bp | 2.375% | -205.7 bp | 3.352% | 2.472% | -196.0 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $250,000 | 0.880% | 2.473% | -195.9 bp | 2.375% | -205.7 bp | 3.352% | 2.472% | -196.0 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $500,000 | 0.880% | 2.473% | -195.9 bp | 2.375% | -205.7 bp | 3.352% | 2.472% | -196.0 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $1,000,000 | 0.880% | 2.473% | -195.9 bp | 2.375% | -205.7 bp | 3.351% | 2.471% | -196.1 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $2,000,000 | 0.888% | 2.465% | -196.7 bp | 2.367% | -206.5 bp | 3.349% | 2.461% | -197.1 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $5,000,000 | 0.976% | 2.377% | -205.5 bp | 2.268% | -216.4 bp | 3.343% | 2.367% | -206.5 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $5,625,000 | 0.990% | 2.363% | -206.9 bp | 2.253% | -217.9 bp | 3.341% | 2.351% | -208.1 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $5,937,000 | 1.016% | 2.337% | -209.5 bp | 2.224% | -220.8 bp | 3.341% | 2.325% | -210.7 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $5,976,000 | 1.020% | 2.333% | -209.9 bp | 2.219% | -221.3 bp | 3.341% | 2.321% | -211.1 bp |
| Aave v3 USDC 3.353% | 97 | 90d | $5,985,000 | 1.022% | 2.331% | -210.1 bp | 2.218% | -221.4 bp | 3.341% | 2.319% | -211.3 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $100,000 | 0.900% | 2.453% | -197.9 bp | 2.353% | -207.9 bp | 3.352% | 2.452% | -198.0 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $250,000 | 0.900% | 2.453% | -197.9 bp | 2.353% | -207.9 bp | 3.352% | 2.452% | -198.0 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $500,000 | 0.900% | 2.453% | -197.9 bp | 2.353% | -207.9 bp | 3.352% | 2.452% | -198.0 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,000,000 | 0.900% | 2.453% | -197.9 bp | 2.353% | -207.9 bp | 3.351% | 2.451% | -198.1 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,250,000 | 0.900% | 2.453% | -197.9 bp | 2.353% | -207.9 bp | 3.350% | 2.450% | -198.2 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,375,000 | 0.918% | 2.435% | -199.7 bp | 2.333% | -209.9 bp | 3.350% | 2.432% | -200.0 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,437,000 | 0.926% | 2.427% | -200.5 bp | 2.324% | -210.8 bp | 3.350% | 2.424% | -200.8 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,468,000 | 0.930% | 2.423% | -200.9 bp | 2.320% | -211.2 bp | 3.350% | 2.420% | -201.2 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,484,000 | 0.932% | 2.421% | -201.1 bp | 2.318% | -211.4 bp | 3.350% | 2.418% | -201.4 bp |
| Aave v3 USDC 3.353% | 97 | 365d | $1,492,000 | 0.933% | 2.420% | -201.2 bp | 2.317% | -211.5 bp | 3.350% | 2.417% | -201.5 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $100,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.223% | 3.113% | -131.9 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $250,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.167% | 3.057% | -137.5 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $500,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.078% | 2.968% | -146.4 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $1,000,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.908% | 2.798% | -163.4 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $2,000,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.598% | 2.488% | -194.4 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $3,500,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.198% | 2.088% | -234.4 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $3,875,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.108% | 1.998% | -243.4 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $4,062,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.065% | 1.955% | -247.7 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $4,109,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.054% | 1.944% | -248.8 bp |
| Spark Lend USDC 4.271% | 115 | 90d | $4,132,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.049% | 1.939% | -249.3 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $100,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.223% | 3.113% | -131.9 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $250,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.167% | 3.057% | -137.5 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $500,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 4.078% | 2.968% | -146.4 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $1,000,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.908% | 2.798% | -163.4 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $1,250,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.827% | 2.717% | -171.5 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $1,312,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.807% | 2.697% | -173.5 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $1,327,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.802% | 2.692% | -174.0 bp |
| Spark Lend USDC 4.271% | 115 | 365d | $1,335,000 | 1.110% | 3.161% | -127.1 bp | 3.038% | -139.4 bp | 3.800% | 2.690% | -174.2 bp |
| Sky sUSDS 3.800% | 261 | 90d | $100,000 | 0.450% | 3.350% | -108.2 bp | 3.300% | -113.2 bp | 3.800% | 3.350% | -108.2 bp |
| Sky sUSDS 3.800% | 261 | 90d | $250,000 | 0.450% | 3.350% | -108.2 bp | 3.300% | -113.2 bp | 3.800% | 3.350% | -108.2 bp |
| Sky sUSDS 3.800% | 261 | 90d | $500,000 | 0.463% | 3.337% | -109.5 bp | 3.286% | -114.6 bp | 3.800% | 3.337% | -109.5 bp |
| Sky sUSDS 3.800% | 261 | 90d | $1,000,000 | 0.490% | 3.310% | -112.2 bp | 3.255% | -117.7 bp | 3.800% | 3.310% | -112.2 bp |
| Sky sUSDS 3.800% | 261 | 90d | $2,000,000 | 0.520% | 3.280% | -115.2 bp | 3.222% | -121.0 bp | 3.800% | 3.280% | -115.2 bp |
| Sky sUSDS 3.800% | 261 | 90d | $3,500,000 | 0.552% | 3.248% | -118.4 bp | 3.187% | -124.5 bp | 3.800% | 3.248% | -118.4 bp |
| Sky sUSDS 3.800% | 261 | 90d | $4,250,000 | 0.569% | 3.231% | -120.1 bp | 3.168% | -126.4 bp | 3.800% | 3.231% | -120.1 bp |
| Sky sUSDS 3.800% | 261 | 90d | $4,625,000 | 0.576% | 3.224% | -120.8 bp | 3.160% | -127.2 bp | 3.800% | 3.224% | -120.8 bp |
| Sky sUSDS 3.800% | 261 | 90d | $4,812,000 | 0.581% | 3.219% | -121.3 bp | 3.155% | -127.7 bp | 3.800% | 3.219% | -121.3 bp |
| Sky sUSDS 3.800% | 261 | 90d | $4,906,000 | 0.583% | 3.217% | -121.5 bp | 3.152% | -128.0 bp | 3.800% | 3.217% | -121.5 bp |
| Sky sUSDS 3.800% | 261 | 90d | $4,911,000 | 0.583% | 3.217% | -121.5 bp | 3.152% | -128.0 bp | 3.800% | 3.217% | -121.5 bp |
| Sky sUSDS 3.800% | 261 | 365d | $100,000 | 0.639% | 3.161% | -127.1 bp | 3.090% | -134.2 bp | 3.800% | 3.161% | -127.1 bp |
| Sky sUSDS 3.800% | 261 | 365d | $250,000 | 0.646% | 3.154% | -127.8 bp | 3.083% | -134.9 bp | 3.800% | 3.154% | -127.8 bp |
| Sky sUSDS 3.800% | 261 | 365d | $500,000 | 0.648% | 3.152% | -128.0 bp | 3.080% | -135.2 bp | 3.800% | 3.152% | -128.0 bp |
| Sky sUSDS 3.800% | 261 | 365d | $1,000,000 | 0.649% | 3.151% | -128.1 bp | 3.079% | -135.3 bp | 3.800% | 3.151% | -128.1 bp |
| Sky sUSDS 3.800% | 261 | 365d | $1,250,000 | 0.649% | 3.151% | -128.1 bp | 3.079% | -135.3 bp | 3.800% | 3.151% | -128.1 bp |
| Sky sUSDS 3.800% | 261 | 365d | $1,265,000 | 0.649% | 3.151% | -128.1 bp | 3.079% | -135.3 bp | 3.800% | 3.151% | -128.1 bp |
| Sky sUSDS 3.800% | 261 | 365d | $1,273,000 | 0.649% | 3.151% | -128.1 bp | 3.079% | -135.3 bp | 3.800% | 3.151% | -128.1 bp |

**Premium reconciliation (quoted vs recomputed from on-chain pool prices, USDC):**

| Cover | Term | Size | Quoted premium | Recomputed | Gap | Pools (price bp) |
|---|---|---|---|---|---|---|
| 97 | 90d | $100,000 | $216.99 | $216.99 | +0.0000 | 23: $100,000 @ 88 |
| 97 | 90d | $250,000 | $542.47 | $542.47 | +0.0000 | 23: $250,000 @ 88 |
| 97 | 90d | $500,000 | $1,084.93 | $1,084.93 | +0.0000 | 23: $500,000 @ 88 |
| 97 | 90d | $1,000,000 | $2,169.86 | $2,169.86 | +0.0000 | 23: $958,931 @ 88, 22: $41,069 @ 88 |
| 97 | 90d | $2,000,000 | $4,377.64 | $4,377.64 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $768,827 @ 90 |
| 97 | 90d | $5,000,000 | $12,033.75 | $12,033.75 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $1,743,939 @ 90, 2: $1,939,550 @ 110, 1: $85,338 @ 110 |
| 97 | 90d | $5,625,000 | $13,728.96 | $13,728.96 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $1,743,939 @ 90, 2: $1,939,550 @ 110, 1: $710,338 @ 110 |
| 97 | 90d | $5,937,000 | $14,869.81 | $14,869.81 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $1,743,939 @ 90, 2: $1,939,550 @ 110, 1: $835,651 @ 110, 8: $186,687 @ 174 |
| 97 | 90d | $5,976,000 | $15,037.14 | $15,037.14 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $1,743,939 @ 90, 2: $1,939,550 @ 110, 1: $835,651 @ 110, 8: $225,687 @ 174 |
| 97 | 90d | $5,985,000 | $15,075.75 | $15,075.75 | +0.0000 | 23: $958,931 @ 88, 22: $272,242 @ 88, 5: $1,743,939 @ 90, 2: $1,939,550 @ 110, 1: $835,651 @ 110, 8: $234,688 @ 174 |
| 97 | 365d | $100,000 | $899.70 | $899.70 | +0.0000 | 22: $1,514 @ 88, 5: $98,486 @ 90 |
| 97 | 365d | $250,000 | $2,249.70 | $2,249.70 | +0.0000 | 22: $1,514 @ 88, 5: $248,486 @ 90 |
| 97 | 365d | $500,000 | $4,499.70 | $4,499.70 | +0.0000 | 22: $1,514 @ 88, 5: $498,486 @ 90 |
| 97 | 365d | $1,000,000 | $8,999.70 | $8,999.70 | +0.0000 | 22: $1,514 @ 88, 5: $998,486 @ 90 |
| 97 | 365d | $1,250,000 | $11,253.07 | $11,253.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $1,686 @ 110 |
| 97 | 365d | $1,375,000 | $12,628.07 | $12,628.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $126,686 @ 110 |
| 97 | 365d | $1,437,000 | $13,310.07 | $13,310.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $188,686 @ 110 |
| 97 | 365d | $1,468,000 | $13,651.07 | $13,651.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $219,686 @ 110 |
| 97 | 365d | $1,484,000 | $13,827.07 | $13,827.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $235,686 @ 110 |
| 97 | 365d | $1,492,000 | $13,915.07 | $13,915.07 | +0.0000 | 22: $1,514 @ 88, 5: $1,246,799 @ 90, 2: $243,686 @ 110 |
| 115 | 90d | $100,000 | $273.70 | $273.70 | +0.0000 | 22: $100,000 @ 111 |
| 115 | 90d | $250,000 | $684.25 | $684.25 | +0.0000 | 22: $250,000 @ 111 |
| 115 | 90d | $500,000 | $1,368.49 | $1,368.49 | +0.0000 | 22: $500,000 @ 111 |
| 115 | 90d | $1,000,000 | $2,736.99 | $2,736.99 | +0.0000 | 22: $1,000,000 @ 111 |
| 115 | 90d | $2,000,000 | $5,473.97 | $5,473.97 | +0.0000 | 22: $1,022,503 @ 111, 2: $977,497 @ 111 |
| 115 | 90d | $3,500,000 | $9,579.45 | $9,579.45 | +0.0000 | 22: $1,022,503 @ 111, 2: $2,465,469 @ 111, 1: $12,028 @ 111 |
| 115 | 90d | $3,875,000 | $10,605.82 | $10,605.82 | +0.0000 | 22: $1,022,503 @ 111, 2: $2,465,469 @ 111, 1: $387,028 @ 111 |
| 115 | 90d | $4,062,000 | $11,117.64 | $11,117.64 | +0.0000 | 22: $1,022,503 @ 111, 2: $2,465,469 @ 111, 1: $574,028 @ 111 |
| 115 | 90d | $4,109,000 | $11,246.28 | $11,246.28 | +0.0000 | 22: $1,022,503 @ 111, 2: $2,465,469 @ 111, 1: $621,028 @ 111 |
| 115 | 90d | $4,132,000 | $11,309.23 | $11,309.23 | +0.0000 | 22: $1,022,503 @ 111, 2: $2,465,469 @ 111, 1: $644,028 @ 111 |
| 115 | 365d | $100,000 | $1,110.00 | $1,110.00 | +0.0000 | 22: $1,135 @ 111, 2: $98,866 @ 111 |
| 115 | 365d | $250,000 | $2,775.00 | $2,775.00 | +0.0000 | 22: $1,135 @ 111, 2: $248,866 @ 111 |
| 115 | 365d | $500,000 | $5,550.00 | $5,550.00 | +0.0000 | 22: $1,135 @ 111, 2: $498,866 @ 111 |
| 115 | 365d | $1,000,000 | $11,100.00 | $11,100.00 | +0.0000 | 22: $1,135 @ 111, 2: $998,866 @ 111 |
| 115 | 365d | $1,250,000 | $13,875.00 | $13,875.00 | +0.0000 | 22: $1,135 @ 111, 2: $1,248,865 @ 111 |
| 115 | 365d | $1,312,000 | $14,563.20 | $14,563.20 | +0.0000 | 22: $1,135 @ 111, 2: $1,310,866 @ 111 |
| 115 | 365d | $1,327,000 | $14,729.70 | $14,729.70 | +0.0000 | 22: $1,135 @ 111, 2: $1,325,866 @ 111 |
| 115 | 365d | $1,335,000 | $14,818.50 | $14,818.50 | +0.0000 | 22: $1,135 @ 111, 2: $1,333,866 @ 111 |
| 261 | 90d | $100,000 | $110.96 | $110.96 | +0.0000 | 22: $100,000 @ 45 |
| 261 | 90d | $250,000 | $277.40 | $277.40 | +0.0000 | 22: $250,000 @ 45 |
| 261 | 90d | $500,000 | $570.87 | $570.87 | +0.0000 | 22: $369,586 @ 45, 1: $130,415 @ 50 |
| 261 | 90d | $1,000,000 | $1,208.47 | $1,208.47 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $171,579 @ 55 |
| 261 | 90d | $2,000,000 | $2,564.63 | $2,564.63 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $1,171,578 @ 55 |
| 261 | 90d | $3,500,000 | $4,761.65 | $4,761.65 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $660,132 @ 65 |
| 261 | 90d | $4,250,000 | $5,963.70 | $5,963.70 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $1,410,132 @ 65 |
| 261 | 90d | $4,625,000 | $6,568.22 | $6,568.22 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $1,756,817 @ 65, 23: $28,315 @ 70 |
| 261 | 90d | $4,812,000 | $6,890.99 | $6,890.99 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $1,756,817 @ 65, 23: $215,315 @ 70 |
| 261 | 90d | $4,906,000 | $7,053.23 | $7,053.23 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $1,756,817 @ 65, 23: $309,315 @ 70 |
| 261 | 90d | $4,911,000 | $7,061.87 | $7,061.87 | +0.0000 | 22: $369,586 @ 45, 1: $458,836 @ 50, 2: $2,011,447 @ 55, 5: $1,756,817 @ 65, 23: $314,315 @ 70 |
| 261 | 365d | $100,000 | $638.99 | $638.99 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $89,740 @ 65 |
| 261 | 365d | $250,000 | $1,613.99 | $1,613.99 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $239,740 @ 65 |
| 261 | 365d | $500,000 | $3,238.99 | $3,238.99 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $489,740 @ 65 |
| 261 | 365d | $1,000,000 | $6,488.99 | $6,488.99 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $989,740 @ 65 |
| 261 | 365d | $1,250,000 | $8,113.99 | $8,113.99 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $1,239,740 @ 65 |
| 261 | 365d | $1,265,000 | $8,211.49 | $8,211.49 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $1,254,740 @ 65 |
| 261 | 365d | $1,273,000 | $8,263.49 | $8,263.49 | +0.0000 | 22: $755 @ 45, 2: $9,505 @ 55, 5: $1,262,740 @ 65 |

## Measured, and judgment

**Measured:**

- **Uninsured, all three legs were below the bill:** Spark -16.1 bp, sUSDS -63.2 bp, Aave -107.9 bp.
- **Cheapest cover per leg** (cost as a simple annual rate; the cheapest is the smallest size or the shorter term): Sky depeg 0.450%, Aave protocol 0.880%, Spark protocol 1.110% at every size and term.
- **Largest cover sold:**

  | Leg | 90 days | 365 days |
  |---|---|---|
  | Aave | $5,985,000 | $1,492,000 |
  | Spark | $4,132,000 | $1,335,000 |
  | Sky | $4,911,000 | $1,273,000 |

  `/v2/capacity` falls inside each bracket.
- **Spark Lend USDC depth:**
  - $23.15M supplied, $22.69M borrowed (98.0%) and $0.46M of cash.
  - A $1,000,000 deposit takes its rate from 4.271% to 3.908%.
- **Aave v3 USDC depth:** $3,024.22M supplied, 83.0% lent, $513.37M of cash.

**Judgment:**

- **Hold bills over any of these insured legs at this close.** The best insured cell, sUSDS for 90 days at up to $250,000, gives up 108.2 bp. The bill would have to fall below 3.350% for it to win.
- **Spark's spot rate overstates what a large deposit earns.** At 98.0% utilization the deposit itself lowers the rate. Read Spark on the after-deposit column.
- **Don't buy these covers for exit risk.** This is our reading of the wording, and payment is discretionary and voted by Claim Assessors (7.1) in any case:
  - A freeze from full utilization, like Spark's at this block, is none of the clause 2 events: no code bug, and no oracle failure or manipulation, liquidation failure or governance takeover.
  - It costs a depositor time, not funds. Clause 2.4 needs a Material Loss, which the terms define as "a loss of funds".
  - A freeze from a team pause is excluded outright (10.11). Exclusion 10.2's "continues to act as intended" points the same way.
  - The sUSDS cover pays only on a 7-day, 10% USDS depeg. Its annex switches off the one withdrawal-restriction cover, Part A.

## What would change the call

- **Bills below 3.350%:** the cheapest insured sUSDS cell would beat them. Spark at the spot rate needs bills below 3.161%.
- **A higher Sky Savings Rate:** sUSDS insured beats the bill if its APY exceeds 4.882% (bill plus 0.450% cover).
- **Cheaper Spark cover:** its 1.110% cost is a single price, 111 bp in every pool that sold it.
- **Spark utilization falling:** more cash in Spark both raises exit capacity and flattens the after-deposit drop.

## Reproduce

```
python build_nexus_cover_net.py build --date 2026-12-10          # 36 checks; writes the inputs JSON, CSV and RAW_PROOF.md
pip install pypdf && python check_wording.py --date 2026-12-10   # 24 clause checks
```

- **Requirements:** Python 3.9 or later. The build uses the standard library only, with no keys. It re-reads Ethereum from the free archive node above, and Treasury's CSV.
- **The capture can't be rerun for December 10:** the quotes are live only. `nexus_capture_2026-12-10.json` is the archived raw record, and the build reads it.
- **Provenance:**
  - The capture ran with `build_nexus_cover_net_as_captured.py`, sha256 `6fbe951df91582a8d014cd61b13e89b8779e32bfe18457e510dff7f3d788b258`.
  - The build step was extended afterwards. It gained the check-line format, the deposit-impact reads, the close-block pool-price reads, the uninsured line, rounding on printed figures, the range table and the RAW_PROOF writer.
  - Diff the two files to see that `capture()` and everything above `reserve_rate` are identical, apart from the added selectors.
- **Determinism:** two runs produce byte-identical outputs.

| File | What it holds |
|---|---|
| `build_nexus_cover_net.py` | The script (capture and build) |
| `build_nexus_cover_net_as_captured.py` | The script as it ran the Dec 10 capture (sha256 above) |
| `check_wording.py` | Clause checks against the wording PDFs (needs `pypdf`) |
| `RAW_PROOF.md` | Raw reads, decodes and replays behind the headline figures |
| `nexus_capture_2026-12-10.json` | Every raw Nexus API response at the close |
| `nexus_static_2026-12-10.json` | `/v2/products` and `/v2/product-types`, raw |
| `nexus_inputs_2026-12-10.json` | Every on-chain read (block, contract, calldata, raw), the bill row, rates, depth, reconciliation |
| `nexus_cover_net_2026-12-10.csv` | One row per accepted quote |
| `nexus_wording_2026-12-10.json`, `wording_text/` | Clause checks, search hits, and the extracted text of each PDF |
| `run_output_2026-12-10.txt`, `wording_check_2026-12-10.txt` | Printed output of the two scripts |

Built with AI assistance and checked by hand. Not a trade recommendation.
