---
id: "dtcg-group-and-token-conflict"
title: "A group is an object without $value, and an object that has both $value and child tokens o"
object_type: "claim"
status: "active"
statement: "A group is an object without $value, and an object that has both $value and child tokens or groups is invalid and must be reported as an error."
claim_type: "FAILURE_MODE"
confidence: "HIGH"
atom_ids: ["a-006"]
evidence:
  - atom: "a-006"
    run: "brand-identity-and-print-261223"
    source: "www-designtokens-org-tr-2025-10-format"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-format-2025-10.txt"
    quote: "If an object contains both $value and child tokens/groups, this creates an invalid structure"
link_types:
  - link_type: "supported-by"
    target_id: "www-designtokens-org-tr-2025-10-format"
  - link_type: "about"
    target_id: "dtcg-format-2025-10"
---

## Statement

A group is an object without $value, and an object that has both $value and child tokens or groups is invalid and must be reported as an error.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
