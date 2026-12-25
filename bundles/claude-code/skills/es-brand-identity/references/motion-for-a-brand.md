<!-- Made by scripts/skill_files.py from knowledge/brand-launch-and-goods/motion-for-a-brand.md. Do not edit. -->
# Motion for a brand

An id in square brackets is a claim in `knowledge/brand-launch-and-goods/claims/`, with its quote, address and hash.

## Purpose
This guide gives durations, easing curves and safety rules for motion in a brand's screens and films.

## When to Use / When NOT
- Use it before writing a motion rule or animating a logo, a screen or a transition.
- The values come from interface design systems. They are a starting point for film, not a rule for it.
- A product that already uses one of these systems follows that system alone. Do not mix their numbers.

## Core Knowledge Content
### Duration follows the size of the change
- In Carbon, a larger move or change of size takes longer. [carbon-duration-grows]
- Material says the same for the area an animation covers. [material-duration-grows]
- Fluent gives large elements more time than small ones. [fluent-size-and-distance]

### Carbon's steps
- 70 ms for buttons and toggles. [carbon-duration-70]
- 110 ms for fades. [carbon-duration-110]
- 150 ms for small expansions and short moves. [carbon-duration-150]
- 240 ms for expansion and toasts. [carbon-duration-240]
- 400 ms for large expansion and important notices. [carbon-duration-400]
- 700 ms for background dimming. [carbon-duration-700]

### Other ranges
- Material's short steps run from 50 to 200 ms. [material-duration-short]
- Its medium steps run from 250 to 400 ms. [material-duration-medium]
- Its long steps run from 450 to 600 ms. [material-duration-long]
- web.dev gives about 200 to 500 ms for ease-outs. [webdev-ease-out-range]

Derived: from the values above. Small changes of state sit at about 70 to 200 ms. Panels and larger expansions sit at about 240 to 500 ms. Anything near 700 ms is for a whole background. These bands are this guide's reading, not one source's rule.

### Easing
- Ease-out is a good default. [webdev-ease-out-default]
- Material uses cubic-bezier(0.2, 0, 0, 1) for something that stays on screen. [material-standard-curve]
- It uses (0, 0, 0, 1) for entering. [material-enter-curve]
- It uses (0.3, 0, 1, 1) for leaving. [material-exit-curve]
- Carbon's plain curve is (0.2, 0, 0.38, 0.9). [carbon-standard-productive]
- Its entrance curve is (0, 0, 0.38, 0.9). [carbon-entrance-productive]
- Its exit curve is (0.2, 0, 1, 0.9). [carbon-exit-productive]
- Carbon keeps its stronger, expressive motion for rare important moments. [carbon-expressive-use]

### Purpose
- Motion supports the experience and has a reason. [apple-motion-purpose]
- Actions that happen often need little or no added motion. [apple-frequent-interactions]
- People do not have to wait for an animation to end before acting. [apple-cancel-motion]

### Reduced motion and flashes
- On the web, a query tells whether the person asked for less motion. [mdn-reduced-motion-query]
- Not playing video by itself is one way to respect that. [webdev-autoplay-reduced]
- An app or site offers a way to turn motion off. [fluent-no-motion-setting]
- A control that stops non-essential animation is one WCAG way. [wcag-interaction-motion]
- Nothing flashes more than three times in a second, unless it stays under the WCAG flash thresholds. [wcag-flash-limit]
- A flash is a change of light and the change back. [wcag-flash-two-changes]
- A change counts when the relative luminance moves by 10% or more and the darker side is below 0.80. [wcag-general-flash]
- Red has its own rule: a change to or from a red share of 0.8 or more, with a clear change of colour. [wcag-red-flash]
- Three such flashes in one second pass; a fourth does not. [wcag-flash-count]
- More flashes pass only when they cover less than a quarter of a 10 degree field of view. [wcag-flash-area]
- That field is about 341 by 256 pixels of a picture seen at 1024 by 768. [wcag-flash-field]
- Motion that starts by itself, lasts over five seconds and sits beside other content can be paused, stopped or hidden. [wcag-pause-five-seconds]

## Failure Modes (Mandatory)
- Using motion as the only way to say something important. [apple-motion-only-signal]
- Scaling or panning large objects without thought for people who get dizzy from it. [mdn-motion-triggers]
- Sudden flashes or jarring moves. [fluent-flashes]
- Moving everything at a constant speed, which can feel unnatural. [fluent-linear]
- In visionOS, letting an object swing slowly, at about 0.2 Hz. [apple-oscillation]

### Not known
- No source here gives durations for logo stings, film cuts or social video.
- Material's own guidance site was not read. The values come from its Android library's notes.
- Fluent's page gave no duration numbers that could be read.
- The flash rules assume usual screens and viewing distances. A projector or a wall of screens is not covered.
