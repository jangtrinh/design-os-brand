# Rules and where each one is enforced

Each rule names its home: a check in [validate.py](validate.py), a measured item (L1 to L5) or an eye item (L6 and up) in [look.md](look.md).

## 1. Work from the contract this version makes
Statement: commands, fields and limits come from the generated contract, not from memory.
Keep it (API): read [contract.md](contract.md); `python3 scripts/skill_files.py` makes it again.
Rejected when: `contract` finds an edited copy or one from another version.

## 2. One record, and nothing in it is guessed
Statement: `brand.json` holds the whole brand. An unknown value stays open and is asked for.
Keep it (API): `design-os-brand init`, then fill it in with the owner; `design-os-brand status` names the next step.
Rejected when: `record` finds a missing part, a wrong type or two parts that disagree.

## 3. Every file it names is in the folder
Statement: fonts, drawings and the dieline travel with the record.
Keep it (API): use paths inside the brand folder.
Rejected when: `files` finds a missing file or a path that leaves the folder.

## 4. Only a person opens a gate
Statement: foundation, taste, mark, system, packaging and release each wait for an owner's own words.
Keep it (API): show the work, wait for the answer, and let the owner's words be recorded with `design-os-brand approve`. Never write them yourself.
Rejected when: `approvals` finds approved work that has changed since, or an approval that was edited.

## 5. The mark survives its smallest print
Statement: every part and every gap is wide enough for the material, the process and the number of inks.
Keep it (API): draw plain filled shapes; set `mark_width_mm` on each surface; run `design-os-brand mark`.
Rejected when: `mark` finds a thin part, a narrow gap, live text, a picture, a filter or a link in the SVG.

## 6. Printed colour is measured, not hoped for
Statement: each colour goes through a named press profile, or is a named spot ink. Pairs that carry text keep their contrast.
Keep it (API): choose `press` from `design-os-brand profiles`; list each pair with its use; run `design-os-brand colour`.
Rejected when: `colour` finds a large shift, too much ink, a weak pair, or a profile that is not on this machine.

## 7. The font has every letter
Statement: each language is proved in the font file itself, both cases, all marks.
Keep it (API): name the languages of each face; run `design-os-brand type`.
Rejected when: `type` finds a missing, empty or cut letter, or a font that forbids embedding.

## 8. Artwork comes from the layout
Statement: the layout is the source. Nobody edits the artwork file by hand.
Keep it (API): change the layout, then run `design-os-brand compose`.
Rejected when: `artwork-current` finds artwork that the layout does not make.

## 9. Design tokens come from the record
Statement: a website and a box use the same colours, sizes and font names.
Keep it (API): `design-os-brand tokens`.
Rejected when: `tokens` finds a missing or old token file.

## 10. Ink starts and stops in the right place
Statement: ink runs past each cut, content stays clear of cuts and folds, the glue flap stays bare, and a scene meets itself at the seam.
Keep it (API): use `floods` and `scenes` for backgrounds and `items` for content; `wraps` for a scene that goes round.
Rejected when: `artwork` finds a short bleed, content too near an edge, ink under glue, or a step at the seam.

## 11. Small text is printed in one ink
Statement: small letters and thin lines use one ink, or white on one ink.
Keep it (API): give small text a colour whose `cmyk` uses one ink, or a spot ink.
Rejected when: `artwork` finds text or detail below the limit for its number of inks, or below its contrast.

## 12. The label says what the law asks
Statement: a Vietnamese food or drink label shows each required field, in Vietnamese, large enough.
Keep it (API): mark each text item with `label`; fill in `label` on the surface; use the wording from the reference.
Rejected when: `artwork` finds a missing field, small letters, a vague amount or an unclear date. This is screening, not legal advice.

## 13. The mark on the pack is the approved mark
Statement: the pack carries the master, or the form that the record names for this surface, at the size it was checked at or larger, in the
record's colours.
Keep it (API): place it with `kind: mark`; name a form with `mark_form`; change its colours only with `recolour` and its angle only with `turn`.
Rejected when: `artwork` finds another drawing, a smaller mark or a colour outside the record.

## 14. What an owner sees is what a printer gets
Statement: the proof sheet and the print file are made from the current sources and show the same shapes.
Keep it (API): run `proof` and `print --draft` last; after the packaging gate is open, run `print`.
Rejected when: `proof-current` or `print-current` finds an old file, or L1 to L5 fail.

## 15. A stranger reads the mark and the name first
Statement: people who know nothing about the brand find no crude or unlucky reading.
Keep it (API): show `SURFACE-strangers.png` to two fresh viewers; have the name read aloud.
Rejected when: L6 or L7 fails. One crude reading is enough.

## 16. The pack is an idea
Statement: form, pattern and second use were researched, at least two forms were shown on the folded object, and the owner chose.
Keep it (API): follow [concepts.md](concepts.md), parts 1 and 2, before drawing.
Rejected when: L8 fails.

## 17. A drawn pack closes on its own lines
Statement: a form that opens in a new way is folded from its dieline in every position, and nothing cuts through anything.
Keep it (API): give the surface a `poses` file; put each glue joint in `glued`; run `design-os-brand artwork`.
Rejected when: `artwork` finds `fold-crossing` or `glue-misses`, or L14 fails.

## 18. Colours belong to one family
Statement: a colour from outside the picture's own family has a reason a stranger can see.
Keep it (API): take colours from one picture; look at the folded views.
Rejected when: L9 fails.

## 19. The pack works in a hand and on a shelf
Statement: the front says who, what and how much; the pattern survives every corner; the marks on the letters stay clear.
Keep it (API): judge the folded views and the print file on the look sheet.
Rejected when: L10, L11, L12 or L13 fails.

## 20. The goods look like the goods
Statement: without a single word, a stranger can say what kind of thing is inside and would use it for that.
Keep it (API): make the goods from the real thing, its colour, grain and moisture; blur the words in the picture and show it to fresh viewers.
Rejected when: L15 fails.

## 21. Every part has a place
Statement: whatever was made for the brand is seen somewhere, or the record says why not.
Keep it (API): put `data-part` on the element that shows a part, list the shots of a film, name both in `places`; run `design-os-brand kit`.
Rejected when: `kit` finds `no-place`, `unknown-part`, `no-such-file`, `old-picture` or `left-out-but-shown`.

## 22. The brand sounds like one person
Statement: each line could be said aloud by the owner, and no line needs a fact that nobody has.
Keep it (API): write `voice` with refused and better lines side by side; put exact words into `never`.
Rejected when: `kit` finds `refused-words`, or a claim has no number or source behind it (`contract`: a named blank stands where a fact is missing).

## 23. A pattern works and joins
Statement: each pattern does a job somebody can name, and two copies of it meet without a break.
Keep it (API): write the `job` into `drawings`; draw one SVG tile, and draw again at one edge what runs over the other.
Rejected when: `kit` finds `does-not-join`, or K6 fails.

## 24. People are asked and stay themselves
Statement: the person agreed to this use, the face is theirs, and a picture made with AI says so where it is seen.
Keep it (API): keep the ground of the photo and put letters behind the person; write `allowed_by` and `label` into `pictures`.
Rejected when: `kit` finds `person-not-asked`, `ai-not-said` or `label-not-shown`, or K4 fails.

## 25. Clothes start from the life of the wearer
Statement: somebody would wear it or use it without knowing the brand.
Keep it (API): follow [concepts.md](concepts.md), part 7; ask the maker for the process and its smallest line before drawing. Write each thing into `goods` with what somebody uses it for.
Rejected when: `goods` finds `line`, `gap`, `letter`, `other-ink`, `larger-than-the-print-area`, `cannot-stand-there`, `prints-overlap`, `cannot-be-seen`, `never-printed`, `stretched-page`, `cut-off` or `empty`, or K5 fails.

## 26. A page pulls the reader on
Statement: one sentence and one button open it, and each part answers a doubt that the last one left.
Keep it (API): write "but" or "therefore" between each two parts before you build them; read the page aloud in order.
Rejected when: K2 or K3 fails.

## 27. A picture speaks for itself on a phone
Statement: the words can be read, nothing of the app covers them, and every sign says its own value.
Keep it (API): write each picture as one row of the `launch` table and make it with `python studio/launch.py`; look at it 390 pixels wide with the caption covered.
Rejected when: `launch` finds `contrast`, `outside-the-safe-area`, `wrong-size` or `number-without-source`, or K1 or K7 fails.

## 28. One way to move
Statement: the brand has a single move, taken from the mark, and the page says as much without it.
Keep it (API): write the move, its two times and what never moves into `motion`, draw the mark in motion from the table in `motion.mark`, and run `motion`; switch motion off and read the page again.
Rejected when: `motion` finds `flashes`, `no-still-version` or `ends-on-another-mark`, or K8 fails.
