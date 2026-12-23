---
id: "style-dictionary-hex-string-values"
title: "A plain hex string as a colour $value is invalid under 2025.10, yet Style Dictionary docum"
object_type: "claim"
status: "active"
statement: "A plain hex string as a colour $value is invalid under 2025.10, yet Style Dictionary documentation still shows a DTCG-style file written that way."
claim_type: "CONTRADICTION"
confidence: "MEDIUM"
atom_ids: ["a-010", "a-011", "a-012", "a-013"]
evidence:
  - atom: "a-010"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-style-dictionary-style-dictionary"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-sd-tokens.txt"
    quote: "\"base\": { \"$value\": \"#111111\" },\n\"secondary\":"
  - atom: "a-011"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-style-dictionary-style-dictionary-2"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-sd-dtcg.txt"
    quote: "the latest format 2025.10 does not have full support yet in Style Dictionary"
  - atom: "a-012"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-design-tokens-community-group-main-3"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-schema-color.txt"
    quote: "\"description\": \"Value schema for color type tokens. Represents a color in a specific color space.\",\n\"type\": \"object\","
  - atom: "a-013"
    run: "brand-identity-and-print-261223"
    source: "www-designtokens-org-tr-2025-10-format"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-format-2025-10.txt"
    quote: "If an explicit type is set, but the value does not match the expected syntax then that token is invalid"
link_types:
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-style-dictionary-style-dictionary"
  - link_type: "contradicts"
    target_id: "dtcg-colour-value-object"
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-style-dictionary-style-dictionary-2"
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-design-tokens-community-group-main-3"
  - link_type: "supported-by"
    target_id: "www-designtokens-org-tr-2025-10-format"
  - link_type: "about"
    target_id: "dtcg-color-2025-10"
resolution: "Both stand. The 2025.10 report decides what is valid; the Style Dictionary page shows an older style that its reader still accepts. The tool writes the 2025.10 form."
---

## Statement

A plain hex string as a colour $value is invalid under 2025.10, yet Style Dictionary documentation still shows a DTCG-style file written that way.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
