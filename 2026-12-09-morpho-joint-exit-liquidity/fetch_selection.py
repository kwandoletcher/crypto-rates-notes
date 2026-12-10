"""Archive the Morpho API pulls that chose the two vaults and the share holders used in the exit simulations.

The API (https://api.morpho.org/graphql, no key) serves live state only and is scheduled for retirement on
2027-01-31, so its answers are archived raw with the query and the pull time. Nothing in the figures comes from
it: the build script reads everything at the close block and checks the selection there.
"""
import datetime as dt
import json
import urllib.request

API = "https://api.morpho.org/graphql"
QUERIES = {
    "v1_usdc_vaults": '{ vaults(first: 40, orderBy: TotalAssetsUsd, orderDirection: Desc, where: { chainId_in: [1], '
                      'assetSymbol_in: ["USDC"] }) { items { address name listed state { totalAssetsUsd } } } }',
    "v2_vaults": '{ vaultV2s(first: 60, orderBy: TotalAssetsUsd, orderDirection: Desc, where: { chainId_in: [1] }) '
                 '{ items { address name listed totalAssetsUsd asset { symbol address } } } }',
    "holders_steakhouse_prime_usdc": '{ vaultV2ByAddress(address: "0xbeef088055857739C12CD3765F20b7679Def0f51", chainId: 1) '
                                     '{ positions(first: 3) { items { user { address } assets shares } } } }',
    "holders_gauntlet_usdc_prime": '{ vaultV2ByAddress(address: "0x8c106EEDAd96553e64287A5A6839c3Cc78afA3D0", chainId: 1) '
                                   '{ positions(first: 3) { items { user { address } assets shares } } } }',
}

out = {"source": API, "note": "live API state at pull time; selection and simulation holders only, no figure uses it", "pulls": {}}
for name, q in QUERIES.items():
    req = urllib.request.Request(API, data=json.dumps({"query": q}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (rates research script)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode("utf-8")
    out["pulls"][name] = {"query": q, "pulled_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                          "response": json.loads(body)}
tag = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
with open(f"morpho_api_selection_{tag}.json", "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, indent=1)
    f.write("\n")
print("wrote", f"morpho_api_selection_{tag}.json")
