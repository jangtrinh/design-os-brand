# Specification

One brand record drives the whole job: brief, taste, mark, colour, type, packaging, proof, print file, hand-over, later checks.
The record is a file. Every step reads it, and only the command `approve` writes approvals into it.

## Who it is for

A designer or founder working with a coding agent who needs a brand that survives a real printed box, not only a screen.

## First slice: logo to printable packaging

Foundation, Taste, Mark, System, Packaging, Release.

## Second slice: past the pack

Voice, patterns and drawings, pictures of people, clothes and goods, launch pictures, motion, a page and a film. All of it stays in the same
record. A brand that only needs a pack leaves these parts out, and nothing asks for them. Naming and trade mark search are not covered.

## Brand record

The file is `brand.json`. Its schema is `src/design_os_brand/data/brand-record.schema.json`.

| Part | Holds |
| --- | --- |
| today | the mark in use now, where it is seen, what the owner keeps and leaves; for a brand that already exists |
| identity | exact name spelling, languages, category, offer, owners |
| foundation | audience, promise, proof, character, what the brand refuses |
| taste | hero references, one chosen lane, vetoes |
| mark | master SVG path, other forms of it, the colour that carries the name, minimum size on screen, clear space |
| colours | role, name, sRGB components, optional ink mix or spot ink, or `screen_only` for a colour that is never printed |
| pairs | which colour stands on which, and for what use |
| type | family, font file, licence, languages proved |
| surfaces | each real object: material, process, board weight, mark width, mark form, press profile, dieline, layout, artwork, positions, label facts, the printer's own limits, and the `colours` it prints when it does not print all |
| voice | how the brand writes: manner, pairs of a refused and a better line, exact words it never uses |
| drawings | each pattern or drawing with its job and where it is used |
| pictures | each picture of a person, the goods or a place: how it was made, who allowed it, the words beside an AI picture |
| goods | each shirt, bag, cup or other thing: what somebody uses it for, its colour and size, and each print with its process, width and place |
| motion | the one move and where it comes from, a small and a large time, the curve, what never moves, what people see with motion off, the table of the moving mark, each film |
| launch | the file with the launch table: facts with their source, every picture, every post with its needs and who posts it |
| places | the pages and lists where people see the parts, and the parts left out with a reason |
| unknown | facts nobody has given yet, so nobody mistakes them for forgotten ones |
| rules | statement, basis (`decided`, `measured`, `source`, `proposed`), owner, evidence |
| approvals | gate, who, when, their words, SHA-256 of each approved file |

## Gates

A gate opens only from a recorded human approval. The approval stores the hash of each approved file and of the values it covers.
If one changes, that gate and every later gate reopen. A `proposed` rule is never printed as a rule.

A brand that goes past the pack has a seventh gate, `launch`. It covers voice, drawings, pictures, goods, the launch table, motion and places. It waits for foundation, taste, mark
and system, not for packaging or release, because a brand can launch a page before its pack is printed. A brand without those parts never sees it.

Mark, system, packaging, release and launch also wait for their checks to pass on the current files.

## Limits

Each number comes from a limit in `knowledge/`, and each limit names its claims. A limit applies to a material and, where the sources
differ, to a process. The stricter of the two wins. The printer's own number, in `printer_limits`, replaces both.
Corrugated board has numbers for flexo and for digital printing. For offset and gravure no source gives one, so the check stops and says to
ask the printer.
Total ink for gravure is a limit of the process, not of the material. The contrast limits for print apply to ink on a surface, and the
screen limits apply to pairs used on screens. Text in several inks on corrugated board has no safe size in any source, so the answer is one ink.

Contrast in print and the largest colour shift are borrowed from neighbouring standards. They stay marked as an owner's decision.

## Dieline, layout, artwork

A folding box comes from design-os-origami. A flat label is a rectangle; `around_mm` is the width of the jar it wraps, for the picture only.
A form drawn by hand is an SVG with the layers CUT, CREASE, PLEAT, PERF, GLUE and NAMES. NAMES holds one point inside each panel. A closed
cut whose name starts with `hole-` is an opening. PERF is a row of small cuts that is folded first and torn later. Glue flaps are called
`glue` or `glue-...`. Pieces cut from the same board lie in one file as separate blanks.

`poses` on a surface names a file with the positions the pack opens through. Each position says where one panel stands and how far each
other panel is folded. The rest follows from the lines of the dieline, so a wrong blank cannot look right. `artwork` folds every position
and reports panels that cut through each other and glue flaps that miss their wall. The proof sheet shows the same positions with the print on them.

A layout has three parts. `floods` fill panels with a colour. `scenes` are pictures that run over several panels, and round the pack with
`wraps`. `items` are the mark, drawings and text on one panel. Text becomes outlines, with its words, size and font kept as notes for the checks.
An item can stand at any angle: `turn` is in degrees, clockwise, from 0 up to 360, and the checks compare the item as if it stood upright.

A mark can have other forms in `mark.forms`, such as a coarser drawing for small sizes, and a surface that names one in `mark_form` is checked,
shown and printed with it, while the mark approval covers every form.

A picture that stops exactly on the cut line, while another colour runs on past it, is a bleed fault: a crooked cut shows a sliver of that
colour. Text is judged against every colour it stands on, and the worst one counts.

A fact that nobody has given stays in the artwork as a named blank in square brackets. The proof sheet counts the blanks, `validate` lists them,
and the packaging gate, and so the final print file, waits until they are filled. A blank in the record itself keeps the gate of that part shut.

A surface that is planned and not drawn yet is named by `check` as not verified. It stops nothing and passes nothing.
No check knows which way is up on a panel. An eye looks for that on the folded picture.

`rebuild` makes everything that follows from a change, in this order: dielines, artwork, checks, proof sheets, print files, and then the
checks `kit`, `goods`, `launch` and `motion`. It stops at the first fault, before any proof is made from a wrong file. A page or a post that is not ready holds back
no print file. It never writes an approval.

## Label

`label` on a surface turns on the check for food and drink made and sold in Vietnam: required fields, language, letter height, net quantity
and dates. It is screening, not legal advice. Imported goods need another label.
Every amount in the unit of the net quantity is compared, on every face. One that means something else, such as a serving, is named in `other_amounts`.
An ingredient that is praised on the pack must state its share. That rule is in the label guide and not in the check.

## Print file

The PDF has exact inks, spot inks by name, black text that overprints when small, a trim box, a bleed box, and the cut, fold and tear lines on
their own spot inks. It is not a PDF/X file. A final file needs the packaging gate. `--draft` writes one before that, and says so in its
name and title, not on the page.

## Hand-over

`validate` works in stages, because each stage is made from the one before it: record; files; approvals, mark, colour, type;
artwork and tokens are current; artwork; proof and print file are current. The first stage that fails is reported, and the later ones are
named as not judged.

`look` draws one sheet: the proof, the print file drawn by another program, the mark at its real sizes, and the mark in one ink, turned.
It draws the print file with Poppler and the artwork with librsvg, in the same inks, and measures the area where they differ.
A second picture holds the bare mark, and the form this surface uses, for people who do not know the brand.

Before there is any artwork, `look` shows what can be judged already: the mark at each planned size, the bare mark for strangers, and each
colour on a screen beside the same colour after printing. Nothing is measured there.

## Server

`design-os-brand-mcp --workspace FOLDER` offers status, check, compose, proof, draft print, validate and limits over standard input and output.
It works inside that folder only. It has no tool for an approval or a final print file.

## Acceptance

| ID | Done when |
| --- | --- |
| BR-01 | `init` writes a record that passes the schema; a broken record fails and names the field |
| BR-02 | Changing one byte of an approved file reopens its gate and all later gates |
| BR-03 | `approve` refuses without the approver's own words, and refuses files that do not exist |
| BR-04 | An empty part is named with its fields by `status`, and a blank in the artwork keeps the packaging gate shut |
| KT-01 | `kit` names each part that nobody sees, and accepts it only with a written reason |
| KT-02 | `kit` finds a pattern whose copies do not meet, a person who was not asked, an AI picture without its words, and a refused word |
| KT-03 | A brand with only a pack has no seventh gate and no `kit` check |
| KT-04 | `launch` finds an old, missing, hand-edited or wrongly sized picture, words on a busy ground or under an app's buttons, and a number without a source |
| KT-05 | A post with an open condition or a blank is told as waiting; no command posts, and no command writes that a condition is met |
| KT-06 | `goods` measures each print at its real width against the limits of its process, refuses one that stands on a seam, a handle, a curve or another print, and tells what no source could say |
| KT-07 | The approval of the launch covers the table, each finished picture and each photo behind it; a later `met` does not reopen it |
| KT-08 | `studio/launch.py` never writes over a file that it did not make, and never stretches a photo |
| KT-09 | On a launch picture each colour of the mark is judged by itself; when `mark.name_in` says which one carries the name, that one must be clear in the master and the others are told. In another form of the mark every colour must be clear |
| KT-10 | `motion` measures every film against the flash limits of WCAG 2.2, for light and for red, and says "not verified" on a machine without ffmpeg |
| KT-11 | The mark in motion ends on the approved mark: the SVG is the file that the table makes, and the last picture of the film matches the drawing |
| KT-12 | A page that moves and has no version for people who switched motion off does not pass |
| KT-13 | `goods` finds an ink that nobody can see on the thing below it, a colour that is never printed, a page that would be pulled out of shape, and ink outside the page |
| KT-14 | A rendered picture carries the hash of its scene, prints, colours, places and packs; `kit` calls it old when one of them changes, and tells which picture has no hash |
| KT-15 | The approval of the launch covers every file that a page or a list names, and it refuses a file that does not exist or is empty |
| KT-16 | `studio/film.py` makes a film from one table, writes what each shot shows, and sets the words of an AI picture on its shot from the first frame |
| KT-17 | `motion` calls a film old when its table, a picture in it, the mark or a colour changed after it was made; it says nothing about a film made elsewhere |
| KT-18 | `studio/pack.py` hands over goods, launch, motion and page when the brand has them, and stops with the name of the tool when a file is missing |
| MK-01 | Mark audit reports every gap and part below the surface's smallest printable size, with coordinates |
| MK-02 | Mark audit rejects text, raster, filters, scripts and external references in the SVG |
| MK-03 | The look sheet shows the mark in one ink, mirrored and turned, and a picture without words exists for strangers |
| CL-01 | Colour proof converts through a named ICC profile and reports the colour difference (CIEDE2000) |
| CL-02 | With no profile the result reads `not verified`, and it never passes |
| CL-03 | Exported tokens use the object form of the 2025.10 token format for colour and dimension |
| TY-01 | Type check proves every Vietnamese letter exists in the font file, both cases, all tone marks |
| PK-01 | The dieline is made or drawn as named panels; its size and file are in the record |
| PK-02 | Artwork outside the bleed, inside a glue area or across the safe margin fails, with the panel named |
| PK-03 | The proof sheet shows the flat artwork on the dieline and the folded pack from the same file |
| PK-06 | A box whose lid does not cover its opening is refused, and so is one where two panels would have the same name |
| PK-05 | A drawn pack is folded from its own dieline in every position; one panel of the wrong width is found |
| PK-04 | A print file that lost one shape, or shows it in another ink, fails L2 |
| QA-05 | `rebuild` after a change gives a brand that passes `validate`, and a planted fault stops it before the proof |
| QA-01 | Every number used by a check links to a claim in `knowledge/`; a test fails when one does not |
| QA-02 | `validate` and `look` run offline; each check has one deliberately broken input |
| QA-03 | Two examples run end to end; a different runtime reviews the result |
| QA-04 | The contract, references, examples and bundles are generated; a test fails when one is old |

## Limits stated to users

Name and mark checks are screening, never legal clearance. A screen proof is not a press proof.
