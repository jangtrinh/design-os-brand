<!-- Made by scripts/skill_files.py from knowledge/brand-identity-and-print/mark-at-small-size.md. Do not edit. -->
# How small a mark can be printed

An id in square brackets is a claim in `knowledge/brand-identity-and-print/claims/`, with its quote, address and hash.

## Purpose
A mark fails in print at its thinnest line or its narrowest gap, not at its overall size. Measure both in millimetres at the width it will really have, then compare them with the limits for that material.

## When to Use / When NOT
- Use it before a mark is approved, and again when its colours and background are known.
- Do not use these numbers for screens. No standard gives a smallest line for a screen, so the tool only reports pixels there.

## Core Knowledge Content
### The number of inks matters more than the colour
Plates never line up exactly. A line made from one ink stays sharp, while a line made from two or more inks gets a coloured edge. A white line cut out of a solid has the same problem from the other side.
The Ghent Workgroup text and line rules apply to elements that are white, or built from more than one ink. [gwg-white-or-several-inks]
The GWG 2015 packaging offset variant has two minimum line width warning thresholds, A=0.15 and B=0.3 (points). The captured text does not say when A or B applies. Decision: the tool uses the larger one. [min-line-gwg-offset]
The GWG 2015 packaging offset variant has two minimum text size warning thresholds, A=5.0 and B=8.0 (points). Decision: the larger one is used here too. [min-text-gwg-offset]

### Folding cartons
- For folding cartons on any board, the flexo guideline asks for rules of at least 0.15 mm positive and 0.20 mm reversed. [fta-rule-folding-carton]
- For folding cartons on any board, the flexo guideline asks for type of at least 6 pt serif or 4 pt sans serif, and 8 pt or 6 pt when reversed. [fta-type-folding-carton]
- Immij accepts positive lines from 0.05 mm on its cartons. [min-line-positive-immij]
- Immij asks for reversed lines of at least 0.1 mm and reversed type of at least 5 pt. [min-line-reversed-immij]
- Quad accepts positive lines of 0.125 pt in one ink, but asks for 1 pt when two or more inks build the line. [quad-line-positive]
- Graphic Packaging International accepts one-colour lines from .006 inch (0.15 mm) on offset cartons. [carton-line-positive-gpi]
- Graphic Packaging International asks for one-colour reversed lines of at least .007 inch (0.18 mm) on sheetfed offset cartons and .009 inch (0.23 mm) on web offset cartons. [carton-line-reversed-gpi]
- Quad asks for single-colour reversed lines of at least 0.5 pt (0.18 mm), against 0.1 mm at Immij for the same case. [min-line-reversed-quad]
- Quad asks for reversed lines of at least 1.5 pt when two or more colours are involved. [min-line-reversed-multicolour-quad]
- Quad accepts type of 4 pt in one ink and 6 pt when two or more inks build it. [quad-type-by-inks]

### Adhesive labels
- For narrow web paper products, the flexo guideline asks for rules of at least 0.13 mm positive and 0.245 mm reversed. [fta-rule-narrow-web]
- For narrow web paper products such as labels, the flexo guideline asks for type of at least 6 pt serif or 4 pt sans serif, and 8 pt or 6 pt when reversed. [fta-type-narrow-web]
- Amherst Label asks for positive lines of at least 0.5 pt on flexo or screen labels and 0.25 pt on digital labels. [label-line-positive-amherst]
- Amherst Label asks for 0.75 pt reversed lines on flexo or screen labels and 0.5 pt on digital labels. [min-line-reversed-label-amherst]
- Multi-Color asks for 0.1 mm positive, 0.25 mm reversed and 0.4 mm multi-ink lines on labels, on a sheet that lists offset, flexo and silkscreen printing. [min-line-reversed-label-mcc]
- Multi-Color asks for label text of at least 3 pt positive, 4 pt reversed and 6 pt when built from several inks. [min-text-label-mcc]

Decision: on a label the tool uses Multi-Color's 0.1 mm positive and 0.25 mm reversed lines whatever the process, from a sheet that covers offset, flexo and silkscreen. Amherst's 0.5 pt and 0.75 pt figures for flexo or screen apply only when the record names flexo, where the stricter flexo gap of 0.5291 mm is kept.

### Corrugated board
- EcoEnclose asks for positive strokes of at least 1 pt on flexo shipping boxes. [corrugated-line-positive-ecoenclose]
- EcoEnclose asks for spaces of at least 1/16 inch (1.59 mm) on flexo shipping boxes, or ink fills them in. [corrugated-gap-ecoenclose]
- EcoEnclose asks for 1 pt positive and 2 pt reversed strokes on flexo shipping boxes. [min-line-reversed-corrugated-ecoenclose]
- EcoEnclose asks for at least 12 pt Helvetica, and 14 pt when reversed, on one-colour flexo shipping boxes. [min-text-reversed-corrugated-ecoenclose]
- Box Genie asks for at least 6 pt positive and 8 pt reversed text on its digitally printed boxes. [min-text-reversed-boxgenie]
- Box Genie asks for 0.5 pt positive and 0.75 pt reversed lines on its digitally printed boxes. [min-line-reversed-boxgenie]

Decision: corrugated board has no general number for parts, gaps, one-ink text or white text. Box Genie's figures apply only when the record says the press is digital, and EcoEnclose's only when it says flexo. No source was found for offset on corrugated board, so the tool stops and says to ask the printer. Parts and gaps built from several inks have a number on corrugated board only for flexo, from EcoEnclose's warning on how far two colours move.

Decision: text built from several inks has no safe size on corrugated board, because two inks can move a quarter inch apart. The tool asks for one ink instead.

### Flexo on cartons, labels and boxes
The GWG 2015 packaging flexo variant has two minimum line width warning thresholds, A=0.3 and B=1.5 (points). [min-line-gwg-flexo]
The GWG 2015 packaging flexo variant has two minimum text size warning thresholds, A=5.0 and B=14.0 (points). [min-text-gwg-flexo]
Decision: when the record says the press is flexo, the tool also applies the flexo association's type sizes above (6 pt in one ink on cartons and labels), its 0.15 mm thinnest rule on folding cartons and EcoEnclose's box figures (1 pt parts, 1/16 inch gaps, 12 pt text, 14 pt white text). Offset, gravure and digital jobs do not get them.

Decision: a limit whose name ends in -offset, -flexo, -gravure or -digital applies only when the brand record names that process. With no process named, the tool stops and asks for it.

### Foil and raised finishes
- Flyeralarm asks for a gap of at least 1 pt (0.35 mm) between hot-foil elements, with lines of at least 1 pt. [foil-gap-flyeralarm]
- Scodix advises 0.5 to 1 mm spacing around small details in digital embellishment. [foil-gap-scodix]
- Flyeralarm asks for negative (knocked-out) lines in hot foil of at least 1 pt (0.35 mm). [foil-negative-flyeralarm]
- Topac asks for recessed (knocked-out) foil elements of at least 0.7 mm, twice the Flyeralarm figure, and lines of at least 0.3 mm. [foil-negative-topac]

Decision: the tool does not check foil. A person checks it against these numbers: gaps and lines of at least 1 pt (0.35 mm) from Flyeralarm, knocked-out elements of at least 0.7 mm and lines of at least 0.3 mm from Topac, and 0.5 to 1 mm spacing around small details from Scodix.

### Keeping two inks together
When trapping two colours, spread the lighter colour under the dominant one. [registration-trap-spread-lighter]
Quad sets traps of 0.003 inch (0.076 mm) on its cartons. [registration-trap-width-quad]
Multi-Color traps labels at 0.1 mm minimum and 0.12 mm maximum. [registration-trap-width-mcc]
A contract proof must register any two colours within 0.05 mm. [registration-proof-fogra]

### What the tool does with this
Decision: for each material and printing process it takes the strictest of the numbers that apply to that process, and says where the number came from. A number whose sources all speak about one process is kept for that process. So a digital or gravure carton stops for part, gap and text sizes until the printer gives a number. A printer's own number in the brand record replaces it. Inches convert exactly. A point value is cut down to four decimals of a millimetre (1 pt is taken as 0.3527 mm), so art drawn to the exact size passes.

## Failure Modes (Mandatory)
- The flexo association's tables are guidelines, not standards: smallest type and rule widths depend on the press, so the printer's own press test replaces them. [fta-print-tables-are-starting-points]
- Reversed type can fill in and lose detail because of ink volume and impression, so it needs a larger size than positive type. [min-text-reversed-fills-in]
- Type or lines reversed out of more than one colour need a holding line or choke, because plates shift against each other. [registration-multicolour-reverse]
- EcoEnclose warns of up to 1/8 inch (3.2 mm) movement per colour and 1/4 inch between two colours on flexo boxes. [registration-corrugated-flexo-ecoenclose]
- Nothing, a logo included, may be printed in the clear area before the first bar and after the last bar of a barcode. [barcode-quiet-zone-no-logo]
