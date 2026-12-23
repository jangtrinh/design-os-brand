---
id: "vietnamese-letters-in-fonts"
title: "Can this font write Vietnamese"
object_type: "guide"
domain: "type"
description: "The letters a font must hold, what happens to tall marks, and what an open font licence allows in a logo."
when:
  - "A typeface is being chosen, or a font file is handed over for a Vietnamese brand."
trust_tier: "draft"
version: "1.0.0"
source_attribution:
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-cldr-vi.txt"
    sha256: "3f65780b5b4992535d29bc2eceaaabf41654ba66796f2b5f9e15678e199ad3c9"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-gf-glyphset-vietnamese-nam.txt"
    sha256: "3090915cd79f1c7683e6807eb258bfa01f5c4f845969b25f018db3a47f64ec1a"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-gf-guide-diacritics.txt"
    sha256: "342818342026514017668d44933a2b0db09b9734e3b61ed0059f6e8b63d7736f"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-gf-vertical-metrics.txt"
    sha256: "e60a34012f16e36fc1a46ed36d5cc68f83a20bd4c8f9a20f16a76aa6011647c5"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-moet-1989-orthography.txt"
    sha256: "3353a36a3ee72bdf490186622ebdde345093e0197fbefa6f4853344a93f6a6d8"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-ms-opentype-os2.txt"
    sha256: "e98723acb9cdff07cb4dc3c2ed82b4e97ac37b851a06c44b0e8e43e826c8bed5"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-ofl-faq.txt"
    sha256: "b12dce73fd059b2956dc0e2237c18c920ab9681f2484418b7a96e5559a49c9e2"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-unicode-core-ch7.txt"
    sha256: "be1149b44a132dc8ab49001d64b285ad9a1bcabb91735352ececd9beb7cda179"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-vntype-alphabet.txt"
    sha256: "497a0413832f319740f215f377cbab3c352e09c20662a7d2829c885f1ee948c6"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-vntype-design-challenges.txt"
    sha256: "28c83f6517ded65f77207a253377b5d9f74a606ae8b4ae84da544dd89bcdc86f"
link_types:
  - link_type: "cites"
    target_id: "vi-134-letters"
  - link_type: "cites"
    target_id: "vi-nfc-nfd-both-occur"
  - link_type: "cites"
    target_id: "vi-capital-marks-need-room"
  - link_type: "cites"
    target_id: "vi-tone-placement-school-rule"
  - link_type: "cites"
    target_id: "ofl-artwork-and-outlines"
  - link_type: "cites"
    target_id: "ofl-embedding-allowed"
  - link_type: "cites"
    target_id: "vi-winascent-clipping"
  - link_type: "cites"
    target_id: "vi-cldr-exemplars-lowercase"
  - link_type: "cites"
    target_id: "vi-deprecated-tone-code-points"
  - link_type: "about"
    target_id: "opentype-os2"
  - link_type: "about"
    target_id: "sil-ofl-1-1"
---

# Can this font write Vietnamese

## Purpose
Many fonts claim Vietnamese and miss some letters, or draw the marks badly. Test the file itself, letter by letter, before anyone falls in love with it.

## When to Use / When NOT
- Use it on each font file, because two weights of one family can differ.
- Do not use it as a judge of taste. It proves that letters exist and fit, not that they look good.

## Core Knowledge Content
### The letters
Full Vietnamese coverage needs 134 upper and lower case letters beyond plain ASCII vowels, including Đ, Ơ, Ư and every toned form of them.
<!-- ease:claim id=vi-134-letters -->
Vietnamese text may arrive precomposed (NFC), fully decomposed (NFD) or with the vowel letter composed and the tone mark separate. The tool joins split accents before it checks or draws anything.
<!-- ease:claim id=vi-nfc-nfd-both-occur -->

### Room for the marks
Marks stacked above capitals are prone to collide because leading leaves little room, so capital marks need their own shorter, flatter or closer design that still does not touch the letter.
<!-- ease:claim id=vi-capital-marks-need-room -->
Decision: the tool measures the tallest and the lowest letter in the file and gives the line height they need. No source gives one line height for Vietnamese, so it is measured for each font.

### Spelling
When the main vowel is one letter, the Ministry of Education rule for schools puts the tone mark on it, giving "hoà" and "thuỷ". Pick one style and keep it across the whole brand.
<!-- ease:claim id=vi-tone-placement-school-rule -->

### Licence
- The OFL allows using an OFL font for any kind of design work, including logos and objects based on its outlines, without restricting the licence of the artwork or requiring credit.
<!-- ease:claim id=ofl-artwork-and-outlines -->
- An OFL font may be embedded in a document in full or as a subset, and this does not change the licence of the document.
<!-- ease:claim id=ofl-embedding-allowed -->

## Failure Modes (Mandatory)
- Glyph parts above the usWinAscent value can be clipped on Windows, so it should cover the tallest glyph (yMax) of a Vietnamese font.
<!-- ease:claim id=vi-winascent-clipping -->
- A coverage check built only on the CLDR main exemplar set for vi misses toned capitals, because that set is lowercase and the capital index list has no toned letters.
<!-- ease:claim id=vi-cldr-exemplars-lowercase -->
- U+0340 and U+0341 are not recommended for Vietnamese tones; use U+0300, U+0301, U+0303, U+0309 and U+0323.
<!-- ease:claim id=vi-deprecated-tone-code-points -->
