# design-os-brand: specification, first slice

One brand record drives the whole job: brief, taste, mark, colour, type, packaging, print proof, hand-over, later checks.
The record is a file. Every stage reads it, and only the CLI writes approvals into it.

## Who it is for

A designer or founder working with a coding agent who needs a brand that survives a real printed box, not only a screen.

## First slice: logo to printable packaging

Foundation, Taste, Mark, System, Packaging, Release. Naming, voice, motion, brand book and compliance follow as later
slices on the same record. They are ordered later, not removed.

## Brand record

The file is `brand.json`. Its schema is `src/design_os_brand/data/brand-record.schema.json`.

| Part | Holds |
| --- | --- |
| identity | exact name spelling, languages, category, offer |
| foundation | audience, promise, proof, character, what the brand refuses |
| taste | hero references, one chosen lane, vetoes |
| mark | master SVG path and hash, minimum size, clear space |
| colours | role, sRGB components, print profile used, measured CMYK and colour difference, optional spot ink |
| type | family, weights, font file, licence, languages proved |
| surfaces | each real object: size, material, smallest printable gap, dieline source and hash |
| rules | statement, basis (`decided`, `measured`, `source`, `proposed`), owner, evidence |
| approvals | gate, who, when, their words, SHA-256 of each approved file |

## Gates

A gate opens only from a recorded human approval. The approval stores the hash of each approved file.
If a file changes, that gate and every later gate reopen. A `proposed` rule is never printed as a rule.

## Acceptance

| ID | Done when |
| --- | --- |
| BR-01 | `init` writes a record that passes the schema; a broken record fails and names the field |
| BR-02 | Changing one byte of an approved file reopens its gate and all later gates |
| BR-03 | `approve` refuses without the approver's own words, and refuses files that do not exist |
| MK-01 | Mark audit reports every gap and part below the surface's smallest printable size, with coordinates |
| MK-02 | Mark audit rejects text, raster, filters, scripts and external references in the SVG |
| CL-01 | Colour proof converts through a named ICC profile and reports the colour difference (CIEDE2000) |
| CL-02 | With no profile the result reads `not verified`. The words `print-safe` never appear |
| CL-03 | Exported tokens use the object form of the 2025.10 token format for colour and dimension |
| TY-01 | Type check proves every Vietnamese letter exists in the font file, both cases, all tone marks |
| PK-01 | The box comes from design-os-origami; its parameters and file hash are in the record |
| PK-02 | Artwork outside the bleed, inside a glue area or across the safe margin fails, with the panel named |
| PK-03 | The proof sheet shows the flat artwork on the dieline and the folded box from the same file |
| QA-01 | Every number used by a check links to a claim in `knowledge/`; a test fails when one does not |
| QA-02 | `validate` and `look` run offline; each check has one deliberately broken example |
| QA-03 | Two examples run end to end; a different runtime reviews the result |

## Limits stated to users

Name and mark checks are screening, never legal clearance. A screen proof is not a press proof.
