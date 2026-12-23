---
id: "vi-cldr-exemplars-lowercase"
title: "A coverage check built only on the CLDR main exemplar set for vi misses toned capitals, be"
object_type: "claim"
status: "active"
statement: "A coverage check built only on the CLDR main exemplar set for vi misses toned capitals, because that set is lowercase and the capital index list has no toned letters."
claim_type: "FAILURE_MODE"
confidence: "MEDIUM"
atom_ids: ["a-032"]
evidence:
  - atom: "a-032"
    run: "brand-identity-and-print-261223"
    source: "raw-githubusercontent-com-unicode-org-cldr-main-common-main"
    evidence_uri: "_evidence/brand-identity-and-print-261223/sources/a-cldr-vi.txt"
    quote: "aàảãáạ ăằẳẵắặ âầẩẫấậ b c d đ eèẻẽéẹ êềểễếệ"
link_types:
  - link_type: "supported-by"
    target_id: "raw-githubusercontent-com-unicode-org-cldr-main-common-main"
---

## Statement

A coverage check built only on the CLDR main exemplar set for vi misses toned capitals, because that set is lowercase and the capital index list has no toned letters.

## Evidence

Quotes and captures are recorded in the evidence list of the frontmatter, one entry per ledger atom.
