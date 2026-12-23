---
id: "vi-winascent-clipping"
title: "Glyph parts above the usWinAscent value can be clipped on Windows, so it should cover the "
object_type: "claim"
status: "active"
statement: "Glyph parts above the usWinAscent value can be clipped on Windows, so it should cover the tallest glyph (yMax) of a Vietnamese font."
claim_type: "FAILURE_MODE"
confidence: "HIGH"
atom_ids: ["a-037", "a-038"]
evidence:
  - atom: "a-037"
    run: "brand-identity-and-print-261223"
    source: "learn-microsoft-com-en-us-typography-opentype-spec-os2"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-ms-opentype-os2.txt"
    quote: "If any clipping is unacceptable, then the value should be set greater than or equal to yMax."
  - atom: "a-038"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-googlefonts-gf-docs-main"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-gf-vertical-metrics.txt"
    quote: "WinAscent and WinDescent values must be the same as the family's tallest/deepest yMin and yMax bbox values"
link_types:
  - link_type: "supported-by"
    target_id: "learn-microsoft-com-en-us-typography-opentype-spec-os2"
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-googlefonts-gf-docs-main"
  - link_type: "about"
    target_id: "opentype-os2"
---

## Statement

Glyph parts above the usWinAscent value can be clipped on Windows, so it should cover the tallest glyph (yMax) of a Vietnamese font.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
