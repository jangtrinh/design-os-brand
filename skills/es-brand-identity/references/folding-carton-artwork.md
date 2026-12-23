<!-- Made by scripts/skill_files.py from knowledge/brand-identity-and-print/folding-carton-artwork.md. Do not edit. -->
# Artwork on a folding box

An id in square brackets is a claim in `knowledge/brand-identity-and-print/claims/`, with its quote, address and hash.

## Purpose
A box is printed flat, cut, folded and glued. Each step moves by a millimetre or so. Bleed, safe distance and clean glue areas are what absorb that movement.

## When to Use / When NOT
- Use it with the dieline that will really be cut. The printer's own dieline wins over a drawn one.
- Do not use the carton numbers for corrugated shipping boxes, which move much more.
Observed: this pack does not yet cover artwork for film pouches: white ink under colour, seal and zipper areas, and small text in gravure.

## Core Knowledge Content
### Ink past the edge
- Carton printers ask for at least 3 mm of bleed outside the dieline. [carton-bleed-3mm]
- Quad asks for 0.125 inch (3.2 mm) of bleed on outside edges and 0.25 inch on dust flaps. [carton-bleed-external-quad]
- Box Genie recommends 0.25 inch (6.35 mm) minimum bleed, twice the 3 mm others ask. [carton-bleed-boxgenie]
- Multi-Color asks for at least 2 mm of bleed on everything that prints over the edge of a label. [label-bleed-mcc]
Decision: on corrugated board the tool has bleed, safe-distance and glue-flap numbers for a digital press only, all from Box Genie. For any other process it stops and asks the printer.

### Distance from cuts and folds
- Keep text at least 3 mm from cuts and creases. [carton-safe-margin-3mm]
- Graphic Packaging International keeps vital copy 1/8 inch (3.18 mm) from knives, scores and creases on offset cartons, and 1/4 inch (6.35 mm) on fluted board. [carton-copy-distance-gpi]
- Quad asks for copy at least 1/16 inch (1.6 mm) from trim and folds. [carton-safe-margin-quad]
- On designs that flow across flaps or complex folds, hold type and detail 1/4 inch (6.35 mm) from knives and scores. [carton-safe-margin-complex-gpi]
- Box Genie asks for copy and rules to stay 0.125 inch (3.2 mm) from every cut and score line. [corrugated-margin-boxgenie]
Decision: on corrugated board the tool takes Box Genie's 0.125 inch. Graphic Packaging's 1/4 inch for fluted board stands on a folding-carton sheet and is not used as a limit, so ask the box printer before relying on the smaller distance.
- Amherst Label asks for type and images to stay 1/16 inch (1.6 mm) from any die edge. [label-margin-amherst]
- Multi-Color asks for text and graphics to stay 1.8 mm away from the cut edge of a label. [label-margin-mcc]
Observed: the Multi-Color capture is a two-column page. The line that holds 1.8 mm also holds words of the other column, so the quote on file is the opening of the same left-column sentence, and a person can read the number on capture line 64.
- Flyeralarm asks for a safety distance of 4 mm on its foil stickers, more than twice what label printers ask. Decision: the tool uses the label printers' number, and a sticker shop's own number goes in the brand record. [sticker-margin-flyeralarm]

### Glue
Glue areas defined on the dieline are kept free of ink and coating, and graphics stay outside them. [glue-area-free-of-print]
Ink is still bled onto glue flap edges: printers ask for bleed on glue flaps, from 0.125 inch (3.2 mm) to 0.25 inch. Decision: a background runs onto the glue flap by that distance, enough to hide a small shift, and stops there. The rest of the flap stays bare for the glue. Ask the printer where the glue starts; if it starts closer to the fold, their number wins. Decision: the tool uses this number both ways: ink must run that far onto the flap, and any ink beyond it is a finding. [glue-area-bleed-onto-flap]
Observed: the 0.125 inch is Quad's figure for offset cartons and the 0.25 inch is Box Genie's for digital corrugated boxes. Each limit applies to its own process.

### The file
- Die lines and other technical contours that overlap the design go in a unique spot colour set to overprint. [dieline-spot-overprint]
- GWG processing-step metadata names structural contours by type, including Cutting, Creasing, Embossing, Bleed and InkFree, in a Structural group. [dieline-step-names]
- Supply packaging artwork as PDF/X-4 (ISO 15930-7:2010, PDF 1.6); GWG packaging offset requires it and GPI accepts it. [pdf-x-4-for-packaging]
- ISO 19593-1:2018 was withdrawn on 2 October 2026 and replaced by ISO 19593-1:2026. [iso-19593-1-2026-replaces-2018]
- Images need about 300 ppi at final size; GWG packaging offset errors at or below 239 ppi and warns up to 299 ppi. [image-resolution-final-size]
- Graphic Packaging requires barcode bars to run along the direction the board travels through web offset and flexo presses. That direction is drawn on the dieline and may not be upright on the finished box. [barcode-bars-follow-web-direction]
Observed: this pack does not yet cover the size or the colours of an EAN-13 barcode. It only has the direction of the bars.
- Corrugated box styles are identified by FEFCO code numbers. [fefco-code-for-corrugated]

## Failure Modes (Mandatory)
- Varnish or ink on the surfaces to be side glued is the most common cause of gluing difficulty in cartons. [glue-area-coating-fails]
- Without processing-step metadata, a cut line named differently from what the converter ignores can be output on a plate and printed. [dieline-name-varies-gets-printed]
- Art that must match across flaps magnifies normal print-to-cut variation and can give doubled or missing letters. [carton-safe-margin-print-to-cut]
