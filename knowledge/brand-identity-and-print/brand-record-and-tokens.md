---
id: "brand-record-and-tokens"
title: "One brand record and the token file made from it"
object_type: "guide"
domain: "brand-record"
description: "How a brand's colours, sizes and type are written once, and which token format other tools can read."
when:
  - "A brand record is being filled in, or its values must reach a website, an app or Figma."
trust_tier: "draft"
version: "1.0.0"
source_attribution:
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-color-2025-10.txt"
    sha256: "5075feff54b640f9b67e400e2bbebedb99d13068a20410d516e54a1a28de59fe"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-format-2025-10.txt"
    sha256: "d58295a36677fe61b20bd4c1ba2fca871d34128b4fabb7df17cf13f4b4b2b0d0"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-schema-color.txt"
    sha256: "a032b01ec08ad00b7e91d529c75dadb86e0db651d0890e8cbad08b99ba34da41"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-schema-typography.txt"
    sha256: "ae384ed93f5205e5548abe848acf574b745bffad63033dfef185de99258a75c8"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-dtcg-test-dimension-string.txt"
    sha256: "60f67d9889759fb31b3fbc8893c04489b0221b3bdffc7622f7d769148d02afa2"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-sd-dtcg.txt"
    sha256: "95f979d3d94d06962c5a379536cbae49b6a4ccb67551f0ea8b1a53896e2142f9"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-sd-tokens.txt"
    sha256: "4716fc6cdc3a0e85ba67c9b7496058487d455fd24a0814ba54faa11d9112275a"
link_types:
  - link_type: "cites"
    target_id: "dtcg-2025-10-status"
  - link_type: "cites"
    target_id: "dtcg-media-type-extensions"
  - link_type: "cites"
    target_id: "dtcg-colour-value-object"
  - link_type: "cites"
    target_id: "dtcg-dimension-value-unit"
  - link_type: "cites"
    target_id: "dtcg-typography-value"
  - link_type: "cites"
    target_id: "dtcg-alias-reference"
  - link_type: "cites"
    target_id: "dtcg-group-and-token-conflict"
  - link_type: "cites"
    target_id: "dtcg-dimension-string-invalid"
  - link_type: "cites"
    target_id: "style-dictionary-hex-string-values"
  - link_type: "about"
    target_id: "dtcg-format-2025-10"
  - link_type: "about"
    target_id: "dtcg-color-2025-10"
---

# One brand record and the token file made from it

## Purpose
A brand value written in two places will differ in one of them. Keep every value in the brand record, and make each other file from it. This page says what the shared token format accepts, so the made file is valid.

## When to Use / When NOT
- Use it when exporting tokens, or when reading a token file from another tool.
- Do not use tokens for print sizes. The format has no millimetre, so a mark width or a box size stays in the brand record.

## Core Knowledge Content
### Status of the format
The 2025.10 text is a stable Final Community Group Report dated 28 October 2025, not a W3C Standard.
<!-- ease:claim id=dtcg-2025-10-status -->
Token files should use the media type application/design-tokens+json and the extension .tokens or .tokens.json.
<!-- ease:claim id=dtcg-media-type-extensions -->

### Shapes of the values
- A DTCG colour value is an object with a required colorSpace and components array, an optional alpha from 0 to 1 (default 1) and an optional 6-digit hex fallback.
<!-- ease:claim id=dtcg-colour-value-object -->
- A DTCG dimension value is an object holding a numeric value and a unit, and the only units are "px" and "rem".
<!-- ease:claim id=dtcg-dimension-value-unit -->
- A DTCG typography value is an object with fontFamily, fontSize, fontWeight, letterSpacing (a dimension) and lineHeight (a number that multiplies the font size).
<!-- ease:claim id=dtcg-typography-value -->
- An alias written {group.token} resolves to the whole $value of another token; reaching a single property needs a JSON Pointer $ref.
<!-- ease:claim id=dtcg-alias-reference -->

### What the tool does with this
Decision: `design-os-brand tokens` writes colours as sRGB components with a hex fallback, and points semantic names at base colours with aliases. CMYK and spot values go under `$extensions`, because the format has no print colour of its own in common use.

## Failure Modes (Mandatory)
- A group is an object without $value, and an object that has both $value and child tokens or groups is invalid and must be reported as an error.
<!-- ease:claim id=dtcg-group-and-token-conflict -->
- A dimension whose number is written as a string instead of a JSON number is an invalid token.
<!-- ease:claim id=dtcg-dimension-string-invalid -->
- A plain hex string as a colour $value is invalid under 2025.10, yet Style Dictionary documentation still shows a DTCG-style file written that way. Check which form the reader accepts before handing the file over.
<!-- ease:claim id=style-dictionary-hex-string-values -->
