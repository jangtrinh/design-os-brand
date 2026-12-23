<!-- Made by scripts/skill_files.py from knowledge/brand-identity-and-print/colour-from-screen-to-press.md. Do not edit. -->
# Taking a brand colour from screen to press

An id in square brackets is a claim in `knowledge/brand-identity-and-print/claims/`, with its quote, address and hash.

## Purpose
A screen colour has no fixed ink mix. The mix depends on the press, the paper and the ink limit, and all three are described by a press profile. Name the profile first, then measure what it does to each colour.

## When to Use / When NOT
- Use it once a material and a printer are known, or with a standard profile while they are not.
- Do not treat the result as a contract proof. A measured prediction finds bad colours early; a certified proof settles an argument with the printer.

## Core Knowledge Content
### Choose the press profile
- FOGRA51 (PSO Coated v3) is the premium coated condition and FOGRA52 (PSO Uncoated v3) the condition for wood-free uncoated white paper with optical brighteners, both for ISO 12647-2:2013 offset. Metered quality control of proof and production printing for these conditions needs a device with measurement mode M1 (D50 with UV content). Process control of production printing does not require existing M0 devices to be replaced. [print-condition-fogra51-52-current]
- ECI lists ISO Coated v2 (the FOGRA39 profile) under old versions, to be used only for processing older files. [print-condition-fogra39-replaced]
- GRACoL 2013 is the CGATS21-2 CRPC6 data set for premium coated stock, built to the G7 method. [print-condition-gracol2013-crpc6]
- Some packaging printers still ask for FOGRA39L output, against the ECI advice to use current profiles. [print-condition-fogra39-still-requested]

Decision: ask the printer which one they use. Their answer wins over any default.

### Convert and measure
Perceptual and saturation rendering intents are meant for re-purposing colour content, and the two colorimetric intents are meant for proofing. [intent-colorimetric-for-proofing]
ICC-absolute colorimetric gives the most accurate reproduction when a proof must also show the colour of the original paper. [intent-absolute-for-proofing-the-original]
The reference for correct CIEDE2000 code is Sharma, Wu and Dalal, Color Research and Application 30(1), 2005, which documents discontinuities in the formula. [ciede2000-reference-paper]
Sharma publishes a plain-text file of CIELAB pairs with expected CIEDE2000 values for testing implementations. [ciede2000-test-pairs]

### How much ink
- PSO Coated v3 (FOGRA51) is built with a total area coverage of 300 percent. [tac-pso-coated-v3]
- PSO Uncoated v3 (FOGRA52) is built with a total area coverage of 300 percent. [tac-pso-uncoated-v3]
- The GRACoL 2013 (CRPC6) profile uses a total area coverage of 320 percent. [tac-gracol2013]
- The GWG 2015 packaging offset variant warns when CMYK coverage averaged over a 15 mm square exceeds 320 percent. [tac-gwg-packaging-offset]
- The GWG 2015 packaging gravure variant warns when CMYK coverage averaged over a 15 mm square exceeds 310 percent. [tac-gwg-packaging-gravure]
Decision: the 310 percent limit applies only when the record names gravure as the process. The same holds for every limit whose name ends in -offset, -flexo, -gravure or -digital.
Decision: the 320 percent figure and the carton board figures apply to offset only. A flexo or digital job on board stops until the printer gives an ink limit.
- Graphic Packaging International limits total ink on its cartons to 280 percent, to 200 percent for heatset offset and to 250 percent on Maravac board. [tac-gpi-cartons]
- Quad limits total ink to 300 percent on coated and 260 percent on uncoated packaging stock, below the 300 percent of the uncoated reference profile. [tac-quad-packaging-uncoated]
- Multi-Color limits ink coverage on labels to 300 percent. [tac-label-mcc]
- The GWG 2022 packaging variants calculate ink coverage over all CMYK and spot colours together, while the GWG 2015 packaging sheet sums the CMYK process colours only. [gwg-ink-coverage-colours-counted]
Observed: the GWG numbers in this section are from the 2015 sheet, and GWG has published a 2022 set. The tool sums each colour's own build and does not add a spot ink printed over another colour, so a person checks overprinted spots.

### Black
Under GWG rules, 100 percent black text smaller than 12 pt must be set to overprint. [black-small-text-overprint]
The GWG packaging variants warn when text with black of 85 percent or more has a CMYK sum above 280 percent. [black-rich-text-sum-limit]

### What a proof proves
- A digital proof may be on a display or a substrate, and it is a contract proof only when it meets the requirements to be referenced in a contract between the printer and the data supplier. [proof-contract-versus-soft]
- The current proofing standard, ISO 12647-7:2016, covers hard-copy digital proofs, so a screen proof is outside it. [proof-iso-12647-7-2016-hard-copy-only]
- A Fogra-certified contract proof carries a status line naming ISO 12647-7, file, proofing system, substrate, simulated printing condition, date and measurement mode. [proof-contract-status-line]
- Fogra contract proof certification allows substrate ΔE00 3.0, wedge average 2.5, wedge maximum 5.0 and CMYK primary maximum 3.0. [proof-tolerance-fogra-mediawedge]
- Fogra contract proof certification allows a maximum ΔE00 of 2.5 on spot colour solids. [proof-spot-tolerance-fogra]
- Graphic Packaging International expects other (non-process) ink solids on press to average within ΔE00 2.0 (1:1:1). [proof-spot-tolerance-gpi]

### What the tool does with this
Decision: no source sets how far a brand colour may move from screen to print. The tool borrows 5, the most a certified proof may miss on one patch, as a point where a person must look. It is not a proof tolerance and not a press tolerance. A colour past it needs a nearer choice, a spot ink, or the owner's word that the change is fine.

## Failure Modes (Mandatory)
- A formula-only RGB to CMYK conversion is only approximate because it knows nothing about the ink colours, dot gain or the RGB space. [conversion-formula-only-is-wrong]
- Four-colour rich black builds can print badly even when within tolerance, so two-colour builds are preferred. [black-four-colour-risk]
- ISO 12647-7:2013 stated proof tolerances in CIE 1976 ΔE*ab (average 3, maximum 6), so old ΔE76 figures must not be read as CIEDE2000. [proof-tolerance-2013-edition-replaced]
