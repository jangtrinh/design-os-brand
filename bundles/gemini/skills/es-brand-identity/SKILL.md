---
name: es-brand-identity
description: "Use when making or checking a brand that must be printed: name, logo, colours, Vietnamese type, packaging, labels, print files, voice, patterns, clothes, launch pictures and a brand page."
metadata:
  author: DESIGN:OS
---

# Brand identity, from brief to printed box

One record, `brand.json`, holds the brand. The tool measures what can be measured. An owner approves the rest, in their own words.
The work goes round: Concept → Build → Check → Hand over → Adjust.
For a whole brand, follow [workflow.md](workflow.md): what the owner says at each step, and where you must stop. Steps 1 to 15 end at a
printed pack. Steps 16 to 24 take the brand past it: how it writes, patterns, people, clothes, launch pictures, motion, a page and a film.

The commands need the design-os-brand package: a checkout (`--repo-root PATH`) or an installed copy. This folder alone holds only guidance,
the three commands and [tool.py](tool.py), which finds the package.

Do not use it for a legal opinion on a name, a mark or a label, or in place of a printer's contract proof.

## 1. Concept

1. Ask the owner what is not known: audience, promise, proof, what the brand refuses, what it is printed on, and by whom.
2. Read [concepts.md](concepts.md). Before you draw a pack or any other touchpoint, send separate workers out to research. One takes form:
   how it opens, what it shows, what it becomes afterwards. One takes pattern and surface. Each gets a different direction and
   brings back real references with links.
3. Show the options side by side on the folded object, then let the owner choose. Show at least two forms before you settle on a plain
   tuck box. A plain box with a flat colour band is not a proposal.
4. Test the idea of the mark and the name on strangers before you refine it: items L6 and L7 in [look.md](look.md).

Read [contract.md](contract.md) for every command, field and limit, and [rules.md](rules.md) before you draw. Write a fact that nobody knows yet
into `unknown`, and show it in the artwork as a named blank such as `[SHELF LIFE]`. Never fill in a likely value.

## 2. Build

For a new brand, work in steps: `init`, then `status` after each one. It names the next step.

```sh
design-os-brand -C BRAND init --name NAME --language vi --category CATEGORY --offer OFFER --owner OWNER
design-os-brand -C BRAND box && design-os-brand -C BRAND compose && design-os-brand -C BRAND check && design-os-brand -C BRAND proof
```

To build a whole folder from one spec file, use [build.py](build.py). It refuses a folder that exists.

```sh
python3 build.py --spec examples/EXAMPLE.json --output-dir NEW_FOLDER
```

<!-- examples:start -->
- [Chấm Phá](examples/cham-pha.json): flat-label, 150 x 50 mm, flexo on adhesive-label, 2 spot inks; drawn, 43.06 x 22.95 mm, digital on adhesive-label, 2 spot inks; drawn, 262.86 x 138.43 mm, gravure on adhesive-label, 3 spot inks; drawn, 173.11 x 89.26 mm, gravure on adhesive-label, 3 spot inks; drawn, 147.46 x 162.93 mm, digital on adhesive-label, 2 spot inks; drawn, 58 x 26.06 mm, digital on adhesive-label, 2 spot inks
- [Lưng Đèo](examples/lung-deo.json): tuck-box, 78 x 48 x 120 mm, offset on coated-board; drawn, 295.5 x 475.7 mm, offset on coated-board; drawn, 675.33 x 206.96 mm, offset on coated-board; drawn, 501.6 x 316.36 mm, offset on coated-board; drawn, 795.9 x 182.7 mm, offset on coated-board; drawn, 795.9 x 182.7 mm, offset on coated-board; drawn, 164 x 108 mm, offset on coated-board; drawn, 44 x 43 mm, offset on coated-board, 1 spot ink; drawn, 390 x 190 mm, offset on coated-board; drawn, 236 x 217 mm, offset on coated-board, 1 spot ink
<!-- examples:end -->

The examples take their fonts and drawings from the checkout. For your own spec, name that folder with `--drawings`.

## 3. Check

```sh
python3 validate.py BRAND
python3 look.py BRAND --out FOLDER
```

[validate.py](validate.py) prints `<check>: <what to fix>` for each problem, or `ok`. [look.py](look.py) measures L1 to L5.
Open the sheet and judge L6 to L15 yourself, with fresh viewers for L6, L7 and L15. An exit code of 0 is not a finished look.
For a page, a film, clothes or launch pictures, judge K1 to K8 in the same file.

## 4. Hand over

Use these words, and fill in every line:

```text
OUTPUT: <brand folder, proof sheet, print file>
VALIDATE: <exit code, and `ok` or the lines>
LOOK: <exit code, sheet path, one sentence for each of L6 to L15 and who looked> or NOT RUN: <reason>
GATES: <opened by whom> / <still waiting>
NOT VERIFIED: the printer's own proof; the file is not PDF/X; name, mark and label checks are screening, not legal advice
OPEN: <values nobody has decided, limits the printer must confirm>
```

Never open a gate for an owner. Never write their words. If nobody has answered, the gate is waiting.

## 5. Adjust

Change the source, never the result: the record, the layout or the drawing. Then run `design-os-brand -C BRAND rebuild`. It makes everything that
follows, in order, and stops at the first fault.

| What goes wrong | Do this |
| --- | --- |
| `mark` finds a narrow gap | Open the gap in the drawing, or make the mark larger on that surface |
| `colour` says the profile is not on this machine | Install the printer's profile, or name its folder in `DESIGN_OS_BRAND_PROFILES`. It is not a pass until then |
| `artwork-current` or `proof-current`; `motion` finds `old-file` or `old-film` | Run `rebuild`; for the moving mark run `studio/motion.py BRAND`, for the film `studio/film.py BRAND`. Do not edit the file |
| `artwork` finds `glue-misses` or `fold-crossing` | The blank is wrong, not the picture. Correct the panel width or the angle in the dieline |
| `artwork` finds `text-inks` | Give that text a colour made of one ink |
| `approvals` says changed | Show the owner what changed and ask again |
| A viewer sees something crude in the mark | Drop the idea and start from another one |
| `launch` finds `contrast` or `outside-the-safe-area` | Move the words with `stand`, `share` or `crop` in the table, and make the picture again. Never edit the picture |
| `goods` finds `line`, `gap`, `letter`, `cannot-stand-there` or `cannot-be-seen` | Draw it wider, print it larger, move it with `at`, or take another ink. A maker who prints finer gives a number: write it into `printer_limits` with where it comes from |
| `kit` finds `no-place`, `old-picture`, `no-such-file` or `only-on-this-computer` | Show the part, or say in `places.left_out` why nobody sees it. Render an old picture again. Write each path from the brand folder |

## References

Read one when its line applies. They are short copies of the knowledge pack, with the id of each claim.

<!-- references:start -->
- [One brand record and the token file made from it](references/brand-record-and-tokens.md): A brand record is being filled in, or its values must reach a website, an app or Figma.
- [Taking a brand colour from screen to press](references/colour-from-screen-to-press.md): A brand colour will be printed, or a printer sends a profile, a limit or a proof.
- [Readable colour pairs and colour blindness](references/contrast-and-colour-vision.md): Two brand colours will be used together for text, buttons or graphics.
- [Artwork on a folding box](references/folding-carton-artwork.md): Artwork is being placed on a dieline, or a box file is about to go to a printer.
- [How small a mark can be printed](references/mark-at-small-size.md): A mark is being drawn, or placed on a box, a label or a carton at a known width in millimetres.
- [Screening a name and a mark before you love them](references/name-and-mark-screening.md): A shortlist of names exists, or a mark is about to be approved.
- [What a food label in Vietnam must show](references/vietnam-food-label.md): A packed food or drink will be sold in Vietnam.
- [Can this font write Vietnamese](references/vietnamese-letters-in-fonts.md): A typeface is being chosen, or a font file is handed over for a Vietnamese brand.
- [Print limits for goods and clothes](references/goods-and-clothes-print-limits.md): A mark or text is about to be made on clothes or goods.
- [Motion for a brand](references/motion-for-a-brand.md): A motion rule, transition or animated mark is about to be made.
- [People and AI pictures](references/people-and-ai-pictures.md): A picture or film uses AI or shows a real person and is about to be published.
- [Picture sizes for channels](references/picture-sizes-for-channels.md): A banner, thumbnail, cover or post file is about to be made.
- [Pictures and rules for shops](references/pictures-and-rules-for-shops.md): Pictures for a shop listing are about to be shot, rendered or uploaded.
- [What a full brand kit holds](references/what-a-full-brand-kit-holds.md): A brand book is being planned, or a kit is being checked for missing parts.
<!-- references:end -->

Sources and licences: [ATTRIBUTION.md](ATTRIBUTION.md).
