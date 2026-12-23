---
id: "glue-ink-overlap-corrugated-board"
title: "Ink onto the glue flap, corrugated board"
object_type: "limit"
status: "active"
value: "6.35"
unit: "mm"
compare: "at-least"
basis: "printer-practice"
applies_to: "corrugated-board"
link_types:
  - link_type: "limit-from"
    target_id: "glue-area-bleed-onto-flap"
---

## Notes

Decision: read this number both ways. Ink must run that far onto the glue flap, and any ink beyond it is a finding. `test_ink_on_the_glue_flap` tests the ink beyond it, and `test_ink_that_stops_at_the_seam` the ink that stops short.
