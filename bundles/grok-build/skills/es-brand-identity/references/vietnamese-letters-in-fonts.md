<!-- Made by scripts/skill_files.py from knowledge/brand-identity-and-print/vietnamese-letters-in-fonts.md. Do not edit. -->
# Can this font write Vietnamese

An id in square brackets is a claim in `knowledge/brand-identity-and-print/claims/`, with its quote, address and hash.

## Purpose
Many fonts claim Vietnamese and miss some letters, or draw the marks badly. Test the file itself, letter by letter, before anyone falls in love with it.

## When to Use / When NOT
- Use it on each font file, because two weights of one family can differ.
- Do not use it as a judge of taste. It proves that letters exist and fit, not that they look good.

## Core Knowledge Content
### The letters
Full Vietnamese coverage needs 134 upper and lower case letters beyond plain ASCII vowels, including Đ, Ơ, Ư and every toned form of them. [vi-134-letters]
Vietnamese text may arrive precomposed (NFC), fully decomposed (NFD) or with the vowel letter composed and the tone mark separate. The tool joins split accents before it checks or draws anything. [vi-nfc-nfd-both-occur]

### Room for the marks
Marks stacked above capitals are prone to collide because leading leaves little room, so capital marks need their own shorter, flatter or closer design that still does not touch the letter. [vi-capital-marks-need-room]
Decision: the tool measures the tallest and the lowest letter in the file and gives the line height they need. No source gives one line height for Vietnamese, so it is measured for each font.

### Spelling
When the main vowel is one letter, the Ministry of Education rule for schools puts the tone mark on it, giving "hoà" and "thuỷ". Pick one style and keep it across the whole brand. [vi-tone-placement-school-rule]

### Licence
- The OFL allows using an OFL font for any kind of design work, including logos and objects based on its outlines, without restricting the licence of the artwork or requiring credit. [ofl-artwork-and-outlines]
- An OFL font may be embedded in a document in full or as a subset, and this does not change the licence of the document. [ofl-embedding-allowed]

## Failure Modes (Mandatory)
- Glyph parts above the usWinAscent value can be clipped on Windows, so it should cover the tallest glyph (yMax) of a Vietnamese font. [vi-winascent-clipping]
- A coverage check built only on the CLDR main exemplar set for vi misses toned capitals, because that set is lowercase and the capital index list has no toned letters. [vi-cldr-exemplars-lowercase]
- U+0340 and U+0341 are not recommended for Vietnamese tones; use U+0300, U+0301, U+0303, U+0309 and U+0323. [vi-deprecated-tone-code-points]
