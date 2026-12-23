---
id: "dtcg-colour-value-object"
title: "A DTCG colour value is an object with a required colorSpace and components array, an optio"
object_type: "claim"
status: "active"
statement: "A DTCG colour value is an object with a required colorSpace and components array, an optional alpha from 0 to 1 (default 1) and an optional 6-digit hex fallback."
claim_type: "FACT"
confidence: "HIGH"
atom_ids: ["a-000", "a-001"]
evidence:
  - atom: "a-000"
    run: "brand-identity-and-print-261223"
    source: "www-designtokens-org-tr-2025-10-color"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-color-2025-10.txt"
    quote: "colorSpace (required): A string that specifies the color space or color model."
  - atom: "a-001"
    run: "brand-identity-and-print-261223"
    source: "www-designtokens-org-tr-2025-10-color"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-color-2025-10.txt"
    quote: "The fallback color MUST be formatted in 6 digit CSS hex color notation format"
link_types:
  - link_type: "supported-by"
    target_id: "www-designtokens-org-tr-2025-10-color"
  - link_type: "about"
    target_id: "dtcg-color-2025-10"
---

## Statement

A DTCG colour value is an object with a required colorSpace and components array, an optional alpha from 0 to 1 (default 1) and an optional 6-digit hex fallback.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
