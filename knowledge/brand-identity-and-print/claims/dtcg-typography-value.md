---
id: "dtcg-typography-value"
title: "A DTCG typography value is an object with fontFamily, fontSize, fontWeight, letterSpacing "
object_type: "claim"
status: "active"
statement: "A DTCG typography value is an object with fontFamily, fontSize, fontWeight, letterSpacing (a dimension) and lineHeight (a number that multiplies the font size)."
claim_type: "FACT"
confidence: "HIGH"
atom_ids: ["a-003", "a-004"]
evidence:
  - atom: "a-003"
    run: "brand-identity-and-print-261223"
    source: "www-designtokens-org-tr-2025-10-format"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-format-2025-10.txt"
    quote: "lineHeight: The vertical spacing between lines of typography. The value of this property MUST be a valid number value or a reference to a number token."
  - atom: "a-004"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-design-tokens-community-group-main-2"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-schema-typography.txt"
    quote: "\"required\": [\n\"fontFamily\",\n\"fontSize\",\n\"fontWeight\",\n\"letterSpacing\",\n\"lineHeight\"\n],\n\"additionalProperties\": false"
link_types:
  - link_type: "supported-by"
    target_id: "www-designtokens-org-tr-2025-10-format"
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-design-tokens-community-group-main-2"
  - link_type: "about"
    target_id: "dtcg-format-2025-10"
---

## Statement

A DTCG typography value is an object with fontFamily, fontSize, fontWeight, letterSpacing (a dimension) and lineHeight (a number that multiplies the font size).

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
