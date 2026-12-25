---
id: "flash-count"
title: "Most flashes in one second"
object_type: "limit"
status: "active"
value: "3"
unit: "count"
compare: "at-most"
basis: "standard"
applies_to: "screen"
link_types:
  - link_type: "limit-from"
    target_id: "wcag-flash-count"
  - link_type: "limit-from"
    target_id: "wcag-flash-two-changes"
---

## Notes

One flash is two changes, so a seventh change inside one second is too many.
