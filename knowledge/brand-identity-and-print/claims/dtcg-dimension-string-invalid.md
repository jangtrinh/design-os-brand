---
id: "dtcg-dimension-string-invalid"
title: "A dimension whose number is written as a string instead of a JSON number is an invalid tok"
object_type: "claim"
status: "active"
statement: "A dimension whose number is written as a string instead of a JSON number is an invalid token."
claim_type: "FAILURE_MODE"
confidence: "HIGH"
atom_ids: ["a-007"]
evidence:
  - atom: "a-007"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-design-tokens-community-group-main"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-test-dimension-string.txt"
    quote: "\"$description\": \"NEGATIVE: Dimension value must be a number, not a string\""
link_types:
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-design-tokens-community-group-main"
  - link_type: "about"
    target_id: "dtcg-format-2025-10"
---

## Statement

A dimension whose number is written as a string instead of a JSON number is an invalid token.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
