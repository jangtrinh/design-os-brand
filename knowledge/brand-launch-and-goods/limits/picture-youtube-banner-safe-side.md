---
id: "picture-youtube-banner-safe-side"
title: "YouTube channel banner, free of words at each side"
object_type: "limit"
status: "active"
value: "19.9"
unit: "percent"
compare: "at-least"
basis: "standard"
applies_to: "screen"
link_types:
  - link_type: "limit-from"
    target_id: "youtube-banner-safe-area"
  - link_type: "limit-from"
    target_id: "youtube-banner-minimum"
---

## Notes
Calculated, not quoted. The platform keeps text and logos inside 1235 by 338 px on a banner of 2048 by 1152 px. In the middle of the banner that leaves (2048 - 1235) / 2 = 406.5 px of 2048, which is 19.85%, rounded up. That the area is in the middle is read from the layout of the banner, not from a sentence. Read on 2026-12-25.
