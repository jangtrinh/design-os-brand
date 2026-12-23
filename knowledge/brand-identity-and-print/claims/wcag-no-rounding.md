---
id: "wcag-no-rounding"
title: "Contrast ratios are thresholds and must not be rounded up: 4.499:1 fails 4.5:1 and 2.999:1"
object_type: "claim"
status: "active"
statement: "Contrast ratios are thresholds and must not be rounded up: 4.499:1 fails 4.5:1 and 2.999:1 fails 3:1."
claim_type: "FAILURE_MODE"
confidence: "HIGH"
atom_ids: ["a-021", "a-022"]
evidence:
  - atom: "a-021"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-w3c-wcag-main-understanding-20"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-understanding-contrast-minimum.txt"
    quote: "the computed values should not be rounded (e.g., 4.499:1 would not meet the 4.5:1 threshold)."
  - atom: "a-022"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-w3c-wcag-main-understanding-21-non"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-understanding-non-text-contrast.txt"
    quote: "the computed values should not be rounded (e.g. 2.999:1 would not meet the 3:1 threshold)."
link_types:
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-w3c-wcag-main-understanding-20"
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-w3c-wcag-main-understanding-21-non"
  - link_type: "about"
    target_id: "wcag-2-2"
---

## Statement

Contrast ratios are thresholds and must not be rounded up: 4.499:1 fails 4.5:1 and 2.999:1 fails 3:1.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
