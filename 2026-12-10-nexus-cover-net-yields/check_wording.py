"""Check that every cover clause the note quotes appears word for word in the Nexus Mutual wording PDFs, and list every
place the wording mentions a freeze, pause, suspension or withdrawal.

Usage:  pip install pypdf          (the only dependency; PDF text extraction is not in the standard library)
        python check_wording.py [--date 2026-12-10]
Reads:  nexus_inputs_<date>.json   (the build's record of each PDF's IPFS CID and sha256)
Writes: nexus_wording_<date>.json  (each quoted clause, its document, whether it matched, and every search hit)
        wording_text/<doc>.txt     (the extracted text of each PDF, so anyone can diff the extraction)

The PDFs are fetched again from api.nexusmutual.io/ipfs/<CID> and must match the sha256 the build recorded.
Matching ignores PDF layout only: line breaks and runs of spaces, ligature glyphs (NFKC), list bullets, and a space
before punctuation. Every word and number must match.
"""
import argparse
import hashlib
import io
import json
import os
import re
import unicodedata
import urllib.request

from pypdf import PdfReader

UA = {"User-Agent": "Mozilla/5.0 (rates research script)"}
PROTOCOL = "Protocol Cover T&C (product type 0)"
AAVE = "Aave v3 annex (product 97)"
CRYPTO = "Crypto Cover T&C (product type 21)"
SKY = "Sky USDS Depeg annex (product 261)"
SEARCH = r"freez\w*|paus\w*|suspen\w*|withdraw\w*"

# (id, document, applies to, verbatim text)
CLAUSES = [
    ("P-2.1", PROTOCOL, "97, 115",
     "2.1. a smart contract code bug or error resulting in the Designated Protocol being used in an unintended way; or"),
    ("P-2.2", PROTOCOL, "97, 115",
     "2.2. A sudden and widespread economic event that is clearly outside the normal or intended operation of the Designated "
     "Protocol and affects multiple users where the Loss is caused by: 2.2.1. Oracle Failure; or 2.2.2. Oracle Manipulation; or "
     "2.2.3. Liquidation Failure; or 2.2.4. Governance Takeovers."),
    ("P-2.4", PROTOCOL, "97, 115", "2.4. the Impacted Account has suffered a Material Loss."),
    ("P-def-Material-Loss", PROTOCOL, "97, 115",
     "\"Material Loss\" means a loss of funds where the Claim Amount after subtracting the Deductible, exceeds gas related costs "
     "involved in operating the contract."),
    ("P-10.2", PROTOCOL, "97, 115",
     "10.2. any losses due to phishing, private key security breaches, malware, miner behaviour or any other activity where the "
     "Designated Protocol continues to act as intended."),
    ("P-10.11", PROTOCOL, "97, 115",
     "10.11. any losses where the Designated Protocol Team Member uses any administrative controls in the Designated Protocol, "
     "including but not limited to pausing any Designated protocol functions, that leads to loss of User funds."),
    ("P-7.1", PROTOCOL, "97, 115",
     "7.1. Nexus Mutual may pay the Claim Amount subject to the following conditions: 7.1.1. compliance with these Cover Terms; "
     "and 7.1.2. Claim Assessors vote; and"),
    ("P-def-Cover", PROTOCOL, "97, 115",
     "\"Cover\" means collectively the matters which are the subject of the discretionary cover provided by the Mutual as set out "
     "in the Member Smart Contract Data and these Cover Terms."),
    ("P-def-Deductible", PROTOCOL, "97, 115",
     "For the purpose of this Cover, Deductible is five percent (5%) of the Cover Amount unless stated otherwise in the Annex."),
    ("A-terms", AAVE, "97",
     "The Aave v3 Single Protocol Cover exclusively applies to deposits of crypto assets made into the Designated Markets noted below."),
    ("C-A-1b", CRYPTO, "Part A only",
     "b. Extended Withdrawal Restriction Loss: i. The Designated Custodian imposes a complete restriction on User withdrawals "
     "without prior notice; and ii. This restriction remains in effect continuously for 100 days or more if the restriction "
     "initially commenced during the Cover Period."),
    ("C-C-8a", CRYPTO, "261",
     "a. the Market Value of the Covered Token is below the Reference Value by more than the Depeg Percentage for a continuous "
     "period of at least the Depeg Time; or"),
    ("C-C-12a", CRYPTO, "261",
     "a. Any smart contract or other technical issue related to the Covered Token or any Approved Covered Token Derivative unless "
     "that specifically results in a Covered Event as per clause 8 (Part C Covered Event)."),
    ("C-def-Deductible", CRYPTO, "261",
     "For the purpose of this Cover, Deductible is five percent (5%) of the Cover Amount unless stated otherwise in the Annex."),
    ("C-def-Unit-of-Claim", CRYPTO, "261",
     "\"Unit of Claim\" means the exchange rate inclusive of the Deductible specified in the Annex for each Covered Token, "
     "representing the value received when one Covered Token is swapped."),
    ("S-PartA", SKY, "261", "Part A Not applicable for Sky USDS"),
    ("S-Depeg-Time", SKY, "261", "Depeg Time Seven (7) consecutive days"),
    ("S-Depeg-Percentage", SKY, "261", "Depeg Percentage 10% of the Reference Value"),
    ("S-Unit-of-Claim", SKY, "261",
     "For Sky USDS, the Unit of Claim is set at 97.5% of the Reference Value for every one (1) Covered Token"),
    ("S-sUSDS", SKY, "261", "Sky Savings Rate (sUSDS)"),
]


def norm(s):
    """PDF layout only: ligature glyphs to letters (NFKC), list bullets dropped, space before punctuation dropped,
    runs of whitespace to one space."""
    s = unicodedata.normalize("NFKC", s)
    s = re.sub("[●○•▪]", " ", s)
    s = re.sub(r"\s+([:;,.)])", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-10")
    a = ap.parse_args()
    with open(f"nexus_inputs_{a.date}.json", encoding="utf-8") as f:
        wording = json.load(f)["wording"]
    os.makedirs("wording_text", exist_ok=True)
    texts, docs = {}, {}
    for name, w in wording.items():
        with urllib.request.urlopen(urllib.request.Request(w["url"], headers=UA), timeout=60) as r:
            b = r.read()
        sha = hashlib.sha256(b).hexdigest()
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(b)).pages)
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        with open(f"wording_text/{slug}.txt", "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        texts[name] = norm(text)
        hits = [norm(text[max(0, m.start() - 120):m.end() + 120]) for m in re.finditer(SEARCH, text, re.I)]
        docs[name] = {"url": w["url"], "sha256": sha, "sha256_matches_build": sha == w["sha256"], "text_file": f"wording_text/{slug}.txt",
                      "search": SEARCH, "hits": hits}
    clauses = [{"id": cid, "document": doc, "applies_to": applies, "text": text, "found": norm(text) in texts[doc]}
               for cid, doc, applies, text in CLAUSES]
    with open(f"nexus_wording_{a.date}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"documents": docs, "clauses": clauses}, f, indent=1)
        f.write("\n")
    print("Checks")
    for name, d in docs.items():
        print(f"- {'PASS' if d['sha256_matches_build'] else 'FAIL'} {name}: refetched PDF sha256 {d['sha256'][:16]}... matches the build")
    for c in clauses:
        print(f"- {'PASS' if c['found'] else 'FAIL'} {c['id']} ({c['document']}) appears word for word")
    print(f"\nSearch /{SEARCH}/ (case-insensitive), every hit:")
    for name, d in docs.items():
        print(f"{name}: {len(d['hits'])} hits")
        for h in d["hits"]:
            print(f"  ...{h}...")
    bad = sum(not d["sha256_matches_build"] for d in docs.values()) + sum(not c["found"] for c in clauses)
    print(f"\n{len(docs) + len(clauses) - bad}/{len(docs) + len(clauses)} checks pass")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
