---
id: "contrast-and-colour-vision"
title: "Readable colour pairs and colour blindness"
object_type: "guide"
domain: "colour"
description: "The contrast each kind of use needs, what a logo is excused from, and how to check for colour blindness."
when:
  - "Two brand colours will be used together for text, buttons or graphics."
trust_tier: "draft"
version: "1.0.0"
source_attribution:
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-apca-nutshell.txt"
    sha256: "90244cf72c0f6024c626aa352e9128ed58033eefb89f5949cf3e41346454ffd9"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-birch-prevalence-abstract.txt"
    sha256: "bc77baf8aaf10bd8bc9722bf279c9a29d024ecfe387350a8ba82416b2645ea93"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-colour-machado.txt"
    sha256: "58b8280b062eb6baeb1cfc4116a37e2d04a582630883d372138af2673009bdd6"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-daltonlens-review.txt"
    sha256: "f4eb45dac28f76cf30da9eeacf5dabe9385c48fb052fc6a687d06231e0ec42d7"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-medlineplus-cvd.txt"
    sha256: "4f8143d43c7c856aa7739aec10c0b0c21f403d4aac619941eee3ffd7863efdd2"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-sc-contrast-minimum.txt"
    sha256: "991e1a041e1c1d0e2e03597ecf5b56cb3f3b945bd2db8a25062e1e50a8cb8a12"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-sc-non-text-contrast.txt"
    sha256: "b7bd46fa64e68b2fc6bc98f323e8f83ca12436deaf634aa4f58622c3b36f690a"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-sc-use-of-color.txt"
    sha256: "b0273feb8856ca3f219aa80017051f7bb377dc66a2fa76cb8164b316bec1dfc5"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-terms-large-scale.txt"
    sha256: "403638270713d1d05ac8253ca211a46f389a7b65f868549426d6f6caf8171680"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-understanding-contrast-minimum.txt"
    sha256: "e80dc737b93ec6a97d6907e25b7f636815c721574879187ce170ee4f09b45812"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag-understanding-non-text-contrast.txt"
    sha256: "7bf90007fb5d16e71d76f5d01afe7832eccedff6df54ac4b68bce1ce883225b9"
  - uri: "_evidence/brand-identity-and-print-261223/sources/a-wcag3-text-contrast-minimum.txt"
    sha256: "ff59c173d287e268d1ad691c3b7ae1879e0ca78c48b6b58f8b75931d7b1db311"
  - uri: "_evidence/brand-identity-and-print-261223/sources/c-decree-37-2026-goods-labels.txt"
    sha256: "f04379af58f30b7f87425675deb88871445121452ea657e7a7e5a46478aba414"
link_types:
  - link_type: "cites"
    target_id: "wcag-text-contrast-min"
  - link_type: "cites"
    target_id: "wcag-large-text-contrast"
  - link_type: "cites"
    target_id: "wcag-non-text-contrast"
  - link_type: "cites"
    target_id: "wcag-logo-exemption"
  - link_type: "cites"
    target_id: "wcag-use-of-colour"
  - link_type: "cites"
    target_id: "cvd-prevalence-red-green"
  - link_type: "cites"
    target_id: "apca-not-a-requirement"
  - link_type: "cites"
    target_id: "vn-contrast-no-ratio"
  - link_type: "cites"
    target_id: "wcag-no-rounding"
  - link_type: "cites"
    target_id: "cvd-simulation-method-and-limits"
  - link_type: "about"
    target_id: "wcag-2-2"
---

# Readable colour pairs and colour blindness

## Purpose
A palette is approved as pairs, not as single colours. Each pair gets a use, and each use has a lowest contrast.

## When to Use / When NOT
- Use it for every pair of text and background on screen. On a pack it is a borrowed guide, not a standard.
- Do not use it to judge the mark itself. The mark has its own checks for size and shape.

## Core Knowledge Content
### The lowest contrast
- WCAG AA requires a contrast ratio of at least 4.5:1 for text and images of text.
<!-- ease:claim id=wcag-text-contrast-min -->
- Large text, at least 18 point or 14 point bold, needs a contrast ratio of at least 3:1.
<!-- ease:claim id=wcag-large-text-contrast -->
- UI components and the parts of graphics needed to understand content need at least 3:1 against adjacent colours.
<!-- ease:claim id=wcag-non-text-contrast -->
- Text that is part of a logo or brand name has no WCAG contrast requirement, but other brand-guideline text is not exempt.
<!-- ease:claim id=wcag-logo-exemption -->

### Colour is never the only sign
Colour must not be the only visual means of conveying information, indicating an action, prompting a response or distinguishing an element (Level A).
<!-- ease:claim id=wcag-use-of-colour -->
Red-green colour vision deficiency affects about 8% of men (about 1 in 12) and under 1% of women in populations of European ancestry.
<!-- ease:claim id=cvd-prevalence-red-green -->

### A newer method exists
APCA is not a current requirement, although its authors call it the candidate contrast method for WCAG 3. Use it as a second opinion, never as the pass mark.
<!-- ease:claim id=apca-not-a-requirement -->

### Printed text
Mandatory letters and numbers must be in a colour that contrasts with the label background; the decree gives no contrast ratio. Decision: the tool borrows the screen ratios for printed text, because no source gives a ratio for ink on board. The number is advice for print, and the owner may set another.
<!-- ease:claim id=vn-contrast-no-ratio -->

## Failure Modes (Mandatory)
- Contrast ratios are thresholds and must not be rounded up: 4.499:1 fails 4.5:1 and 2.999:1 fails 3:1.
<!-- ease:claim id=wcag-no-rounding -->
- One practitioner review advises simulating protanopia and deuteranopia with Vienot 1999 (or Brettel 1997) and tritanopia with Brettel 1997, because Machado 2009 does not model tritanopia.
<!-- ease:claim id=cvd-simulation-method-and-limits -->
