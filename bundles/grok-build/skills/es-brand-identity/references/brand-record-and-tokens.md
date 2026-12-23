<!-- Made by scripts/skill_files.py from knowledge/brand-identity-and-print/brand-record-and-tokens.md. Do not edit. -->
# One brand record and the token file made from it

An id in square brackets is a claim in `knowledge/brand-identity-and-print/claims/`, with its quote, address and hash.

## Purpose
A brand value written in two places will differ in one of them. Keep every value in the brand record, and make each other file from it. This page says what the shared token format accepts, so the made file is valid.

## When to Use / When NOT
- Use it when exporting tokens, or when reading a token file from another tool.
- Do not use tokens for print sizes. The format has no millimetre, so a mark width or a box size stays in the brand record.

## Core Knowledge Content
### Status of the format
The 2025.10 text is a stable Final Community Group Report dated 28 October 2025, not a W3C Standard. [dtcg-2025-10-status]
Token files should use the media type application/design-tokens+json and the extension .tokens or .tokens.json. [dtcg-media-type-extensions]

### Shapes of the values
- A DTCG colour value is an object with a required colorSpace and components array, an optional alpha from 0 to 1 (default 1) and an optional 6-digit hex fallback. [dtcg-colour-value-object]
- A DTCG dimension value is an object holding a numeric value and a unit, and the only units are "px" and "rem". [dtcg-dimension-value-unit]
- A DTCG typography value is an object with fontFamily, fontSize, fontWeight, letterSpacing (a dimension) and lineHeight (a number that multiplies the font size). [dtcg-typography-value]
- An alias written {group.token} resolves to the whole $value of another token; reaching a single property needs a JSON Pointer $ref. [dtcg-alias-reference]

### What the tool does with this
Decision: `design-os-brand tokens` writes colours as sRGB components with a hex fallback, and points semantic names at base colours with aliases. CMYK and spot values go under `$extensions`, because the format has no print colour of its own in common use.

## Failure Modes (Mandatory)
- A group is an object without $value, and an object that has both $value and child tokens or groups is invalid and must be reported as an error. [dtcg-group-and-token-conflict]
- A dimension whose number is written as a string instead of a JSON number is an invalid token. [dtcg-dimension-string-invalid]
- A plain hex string as a colour $value is invalid under 2025.10, yet Style Dictionary documentation still shows a DTCG-style file written that way. Check which form the reader accepts before handing the file over. [style-dictionary-hex-string-values]
