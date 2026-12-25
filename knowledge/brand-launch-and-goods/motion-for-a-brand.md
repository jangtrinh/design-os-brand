---
id: "motion-for-a-brand"
title: "Motion for a brand"
object_type: "guide"
domain: "interface"
description: "Durations, easing curves, reduced motion and flash rules taken from public design systems and WCAG."
when:
  - "A motion rule, transition or animated mark is about to be made."
trust_tier: "draft"
version: "1.0.0"
source_attribution:
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-apple.txt"
    sha256: "3515951d811ac4c01afb80226a1f800c5fc3f92c6c731a85399b122b81f62010"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-carbon.txt"
    sha256: "7dd935dff34604089a32f59a6588e1781833ecc13d6b0ae1c63bb8e14b2c7c3c"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-flash-thresholds.txt"
    sha256: "76445da3baa4abba45dbe255606fe0cd4a639f2260570db82018eeee61e388ad"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-fluent.txt"
    sha256: "921f9895a746ae96228f98660f4598fbdf13082c97da1ec16719761fc1aa456c"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-md.txt"
    sha256: "1e6157c203e795cf387d645c9a7372f88b79f396147e3cfdfa5252e8c7e2eb59"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-mdn.txt"
    sha256: "7d9c6d5897bc2c2bf9b861a17e8404573df19ae57e6fd21560555d41925763c1"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-sc-flash.txt"
    sha256: "05610d0c22adf5c679438a0bb91dcc147414fb7f9ecf6b8e0734505798c63e3d"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-sc-pause.txt"
    sha256: "8787a42951b356ec9076d606f77f403750f77157ba4366f1c8c0cc4e800d03b3"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-wcag-interaction.txt"
    sha256: "1c1cf6fc21cfac33786ec3c161942e9afd31e0a65686f50517e5254f153fd1ce"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-webdev-ease.txt"
    sha256: "77bfc06ea21ae80a148409e3cbc2332cc68295c4f5bb9d06e116549608627a5b"
  - uri: "_evidence/brand-launch-and-goods-261225/sources/m-webdev.txt"
    sha256: "dc3e2c3147953fbbfefb6d6353722b143b27cfe65356a1d581054fd2f0770aaf"
link_types:
  - link_type: "cites"
    target_id: "carbon-duration-grows"
  - link_type: "cites"
    target_id: "material-duration-grows"
  - link_type: "cites"
    target_id: "fluent-size-and-distance"
  - link_type: "cites"
    target_id: "carbon-duration-70"
  - link_type: "cites"
    target_id: "carbon-duration-110"
  - link_type: "cites"
    target_id: "carbon-duration-150"
  - link_type: "cites"
    target_id: "carbon-duration-240"
  - link_type: "cites"
    target_id: "carbon-duration-400"
  - link_type: "cites"
    target_id: "carbon-duration-700"
  - link_type: "cites"
    target_id: "material-duration-short"
  - link_type: "cites"
    target_id: "material-duration-medium"
  - link_type: "cites"
    target_id: "material-duration-long"
  - link_type: "cites"
    target_id: "webdev-ease-out-range"
  - link_type: "cites"
    target_id: "webdev-ease-out-default"
  - link_type: "cites"
    target_id: "material-standard-curve"
  - link_type: "cites"
    target_id: "material-enter-curve"
  - link_type: "cites"
    target_id: "material-exit-curve"
  - link_type: "cites"
    target_id: "carbon-standard-productive"
  - link_type: "cites"
    target_id: "carbon-entrance-productive"
  - link_type: "cites"
    target_id: "carbon-exit-productive"
  - link_type: "cites"
    target_id: "carbon-expressive-use"
  - link_type: "cites"
    target_id: "apple-motion-purpose"
  - link_type: "cites"
    target_id: "apple-frequent-interactions"
  - link_type: "cites"
    target_id: "apple-cancel-motion"
  - link_type: "cites"
    target_id: "mdn-reduced-motion-query"
  - link_type: "cites"
    target_id: "webdev-autoplay-reduced"
  - link_type: "cites"
    target_id: "fluent-no-motion-setting"
  - link_type: "cites"
    target_id: "wcag-interaction-motion"
  - link_type: "cites"
    target_id: "wcag-flash-limit"
  - link_type: "cites"
    target_id: "wcag-flash-two-changes"
  - link_type: "cites"
    target_id: "wcag-general-flash"
  - link_type: "cites"
    target_id: "wcag-red-flash"
  - link_type: "cites"
    target_id: "wcag-flash-count"
  - link_type: "cites"
    target_id: "wcag-flash-area"
  - link_type: "cites"
    target_id: "wcag-flash-field"
  - link_type: "cites"
    target_id: "wcag-pause-five-seconds"
  - link_type: "cites"
    target_id: "apple-motion-only-signal"
  - link_type: "cites"
    target_id: "mdn-motion-triggers"
  - link_type: "cites"
    target_id: "fluent-flashes"
  - link_type: "cites"
    target_id: "fluent-linear"
  - link_type: "cites"
    target_id: "apple-oscillation"
---

# Motion for a brand

## Purpose
This guide gives durations, easing curves and safety rules for motion in a brand's screens and films.

## When to Use / When NOT
- Use it before writing a motion rule or animating a logo, a screen or a transition.
- The values come from interface design systems. They are a starting point for film, not a rule for it.
- A product that already uses one of these systems follows that system alone. Do not mix their numbers.

## Core Knowledge Content
### Duration follows the size of the change
- In Carbon, a larger move or change of size takes longer.
<!-- ease:claim id=carbon-duration-grows -->
- Material says the same for the area an animation covers.
<!-- ease:claim id=material-duration-grows -->
- Fluent gives large elements more time than small ones.
<!-- ease:claim id=fluent-size-and-distance -->

### Carbon's steps
- 70 ms for buttons and toggles.
<!-- ease:claim id=carbon-duration-70 -->
- 110 ms for fades.
<!-- ease:claim id=carbon-duration-110 -->
- 150 ms for small expansions and short moves.
<!-- ease:claim id=carbon-duration-150 -->
- 240 ms for expansion and toasts.
<!-- ease:claim id=carbon-duration-240 -->
- 400 ms for large expansion and important notices.
<!-- ease:claim id=carbon-duration-400 -->
- 700 ms for background dimming.
<!-- ease:claim id=carbon-duration-700 -->

### Other ranges
- Material's short steps run from 50 to 200 ms.
<!-- ease:claim id=material-duration-short -->
- Its medium steps run from 250 to 400 ms.
<!-- ease:claim id=material-duration-medium -->
- Its long steps run from 450 to 600 ms.
<!-- ease:claim id=material-duration-long -->
- web.dev gives about 200 to 500 ms for ease-outs.
<!-- ease:claim id=webdev-ease-out-range -->

Derived: from the values above. Small changes of state sit at about 70 to 200 ms. Panels and larger expansions sit at about 240 to 500 ms. Anything near 700 ms is for a whole background. These bands are this guide's reading, not one source's rule.

### Easing
- Ease-out is a good default.
<!-- ease:claim id=webdev-ease-out-default -->
- Material uses cubic-bezier(0.2, 0, 0, 1) for something that stays on screen.
<!-- ease:claim id=material-standard-curve -->
- It uses (0, 0, 0, 1) for entering.
<!-- ease:claim id=material-enter-curve -->
- It uses (0.3, 0, 1, 1) for leaving.
<!-- ease:claim id=material-exit-curve -->
- Carbon's plain curve is (0.2, 0, 0.38, 0.9).
<!-- ease:claim id=carbon-standard-productive -->
- Its entrance curve is (0, 0, 0.38, 0.9).
<!-- ease:claim id=carbon-entrance-productive -->
- Its exit curve is (0.2, 0, 1, 0.9).
<!-- ease:claim id=carbon-exit-productive -->
- Carbon keeps its stronger, expressive motion for rare important moments.
<!-- ease:claim id=carbon-expressive-use -->

### Purpose
- Motion supports the experience and has a reason.
<!-- ease:claim id=apple-motion-purpose -->
- Actions that happen often need little or no added motion.
<!-- ease:claim id=apple-frequent-interactions -->
- People do not have to wait for an animation to end before acting.
<!-- ease:claim id=apple-cancel-motion -->

### Reduced motion and flashes
- On the web, a query tells whether the person asked for less motion.
<!-- ease:claim id=mdn-reduced-motion-query -->
- Not playing video by itself is one way to respect that.
<!-- ease:claim id=webdev-autoplay-reduced -->
- An app or site offers a way to turn motion off.
<!-- ease:claim id=fluent-no-motion-setting -->
- A control that stops non-essential animation is one WCAG way.
<!-- ease:claim id=wcag-interaction-motion -->
- Nothing flashes more than three times in a second, unless it stays under the WCAG flash thresholds.
<!-- ease:claim id=wcag-flash-limit -->
- A flash is a change of light and the change back.
<!-- ease:claim id=wcag-flash-two-changes -->
- A change counts when the relative luminance moves by 10% or more and the darker side is below 0.80.
<!-- ease:claim id=wcag-general-flash -->
- Red has its own rule: a change to or from a red share of 0.8 or more, with a clear change of colour.
<!-- ease:claim id=wcag-red-flash -->
- Three such flashes in one second pass; a fourth does not.
<!-- ease:claim id=wcag-flash-count -->
- More flashes pass only when they cover less than a quarter of a 10 degree field of view.
<!-- ease:claim id=wcag-flash-area -->
- That field is about 341 by 256 pixels of a picture seen at 1024 by 768.
<!-- ease:claim id=wcag-flash-field -->
- Motion that starts by itself, lasts over five seconds and sits beside other content can be paused, stopped or hidden.
<!-- ease:claim id=wcag-pause-five-seconds -->

## Failure Modes (Mandatory)
- Using motion as the only way to say something important.
<!-- ease:claim id=apple-motion-only-signal -->
- Scaling or panning large objects without thought for people who get dizzy from it.
<!-- ease:claim id=mdn-motion-triggers -->
- Sudden flashes or jarring moves.
<!-- ease:claim id=fluent-flashes -->
- Moving everything at a constant speed, which can feel unnatural.
<!-- ease:claim id=fluent-linear -->
- In visionOS, letting an object swing slowly, at about 0.2 Hz.
<!-- ease:claim id=apple-oscillation -->

### Not known
- No source here gives durations for logo stings, film cuts or social video.
- Material's own guidance site was not read. The values come from its Android library's notes.
- Fluent's page gave no duration numbers that could be read.
- The flash rules assume usual screens and viewing distances. A projector or a wall of screens is not covered.
