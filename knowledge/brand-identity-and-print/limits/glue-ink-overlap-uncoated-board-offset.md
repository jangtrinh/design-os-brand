---
id: "glue-ink-overlap-uncoated-board-offset"
title: "Ink onto the glue flap, uncoated board, offset"
object_type: "limit"
status: "active"
value: "3.175"
unit: "mm"
compare: "at-least"
basis: "printer-practice"
applies_to: "uncoated-board"
link_types:
  - link_type: "limit-from"
    target_id: "glue-area-bleed-onto-flap"
---

## Notes

Decision: this limit applies only when the brand record names offset as the printing process.

Observed: the number here is Quad's 0.125 inch for offset cartons. Box Genie's quote on the same fact speaks about its own corrugated boxes only.

Decision: read this number both ways. Ink must run that far onto the glue flap, and any ink beyond it is a finding.

Observed: the run captured as `x-glue-tests-both-ways` holds `test_ink_on_the_glue_flap`, for the ink beyond it, and `test_ink_that_stops_at_the_seam`, for the ink that stops short.
