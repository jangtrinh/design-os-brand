# Changes

## Not released yet

- Ngay Ngan 1.1 has an italic in nine weights and a variable file. It leans 10 degrees and keeps the widths of the upright. The upright looks the same as in
  1.0; six of its characters lost points that lay on top of each other.
- Ngay Ngan, a typeface for Vietnamese in nine weights and one variable file, in `fonts/ngay-ngan/`. It is open under the SIL Open Font License 1.1.
- A website in English and Vietnamese at <https://jangtrinh.github.io/design-os-brand/>: a tea box that folds from its own print sheet, how its mark was made,
  the fifteen steps with words to copy, both brands, and a film of about one minute in each language.
- The overview page and the brand book take a colour that is never printed, such as the orange of a thread or a plastic. Mark it `screen_only` in the brand
  record; its swatch then says "Never printed" where the ink mix would stand.
- A brand with one typeface shows it once in the book, for everything.
- A web font (WOFF), a damaged font and a font of symbols are refused. Before, they could print every letter as an empty box and still pass.
- The type check finds letters that share one drawing, so a lost Vietnamese mark is seen. It also finds marks that are cut at the lower edge.
- The artwork check compares the letters themselves, not only the size of each line. "Hạn" that became "Han" is now a finding.
- A printer's limit must use one of fifteen known names, once each. Before, an unknown name was ignored. A record with another name must be changed.
- `validate` finds an old proof sheet or print file of artwork that was drawn by hand.
- A missing or damaged file gives one line and exit code 2, not a Python error.

## 0.1.0, 2026-12-24

- One brand record with six gates. An approval is tied to the exact files and values, and a change reopens it.
- Checks for the mark, colour, type, artwork and design tokens. Each limit comes from the knowledge pack, for each material and process.
- Dielines for two folding boxes and a flat label, and for a form drawn by hand with named panels, openings and tear lines.
- A drawn pack is folded from its own dieline, in every position it opens through. Panels that cut through each other and flaps that miss
  their wall are findings, and the proof sheet shows the same positions.
- The free space around the mark, a share of its height in the brand record, is measured on every pack: other elements and changes of ground colour both count.
- Artwork from a layout file: floods, scenes that run over several panels, drawings, and text as outlines, at any angle.
- Other forms of the mark, such as a coarser drawing for small sizes, chosen for each surface and covered by the mark approval.
- A check of Vietnamese food and drink labels: required fields, language, letter height, dates and net quantity, with the amount of each unit and
  the total when one pack holds several.
- A proof sheet for the owner, and a PDF in exact inks with cut, fold and tear lines on their own spot inks.
- `validate` and `look` for the hand-over.
- The skill `es-brand-identity` for Claude Code, Codex, Gemini CLI and Grok Build, and a local MCP server.
- A picture studio in `studio/`: it folds a pack from its own dieline, prints the real artwork on it and renders it in daylight with Blender.
- The front page shows a studio picture of each pack, and drops it as soon as the pack changes.
- The tea example is a range of seven: four boxes, a single tea bag with its card, coasters whose road joins at every edge, and a refill bag. Small
  marks are printed in one ready-mixed green ink, because two greens that shift against each other close the gaps of the drawing.
- The tea example has a screen set drawn by the same code as its packs: avatar, cover, and three posts that join into one road.
- `studio/board.py` puts a brand on one page, read from its record: the range, the mark in its free space, inks, letters, pattern and rules.
- One layout makes the same artwork file on every machine. Cut shapes came back in another order on Linux.
- `print` checks only the pack it prints. `validate` on ten packs takes a third of the time.
- The bleed check no longer stops on a panel that has a fold on every side.
- The tests can be split: `pytest --part 2/4` runs the second of four shares.
- `studio/book.py` makes the brand book as one PDF from the same record: why, mark, inks, letters, rules, every object, the screen set, the flat
  print files with their cut and fold lines, measured drawings for the maker, and what nobody has tested yet.
- The chilli salt example has a range too: a glass jar whose lid is the dipping dish, a refill pouch and a pocket sachet printed like a broken plate,
  bamboo picks on a card, and a set of five plates. Its screen set is drawn by the same code. A pack of eight pieces that snap apart failed the
  stranger's test twice, so it is shown as an idea only and has no print file.
- `studio/pack.py` puts everything a printer, a maker and an owner need in one folder, with a first page that says what is still a draft.
- The look checklist asks a stranger about the goods too (L15): every word in a product picture is blurred, and the viewer says what is inside.
- A kept picture now follows every helper its maker imports, however the import is written. Twelve pictures had missed one.
- The tea example shows the tea: dry leaf from the bag beside a poured cup, and a real mesh bag in the glass.
- The stranger's test of the goods has a pass rule: the right kind of goods is the first guess of three in four, and nobody names bait, medicine,
  pet food or hardware for something to eat.
- Six sheets show how the three moving tea boxes are glued: the flat blank with its parts named, each step, the free play, and a list to tick on
  the first white sample. The numbers come from the dielines. A drawing with its own title gets the whole page of the book.
- The tea tag is 44 × 43 mm, near the size of a usual tag, and still lets the bag down 14 mm.
- The way from a brief to a hand-over in fifteen steps, in English and Vietnamese: the words to say, what the agent runs, what you get, when a step
  is done, what only the owner decides, and which DESIGN:OS repository helps. A map shows it on one page.
- Each colour in the token file carries its own type, so the `design-os` CLI can turn it into CSS.
- A colour can be marked `screen_only`. It has no ink, it is left off the proof sheet, and artwork that uses it cannot leave as a print file.
- `studio/pack.py` passes over surfaces that live only on screens. Before, it stopped and asked for their print file.
- An agent that had never seen this repository worked through the steps for an invented honey brand, up to draft print files. It skipped the
  research and the strangers. What it had to guess, or what passed and should not have, is repaired:
  - A crash-lock box from design-os-origami has no lid that covers it. Such a box is refused now, and that form is no longer offered.
  - A picture that stops exactly on the cut line, over another colour that runs on, is a bleed fault. It found one of 35 mm on the tea box that opens
    in two halves, which is corrected.
  - Text that crosses two colours is judged on the worse one.
  - A blank such as `[SHELF LIFE]` is counted on the proof sheet and keeps the packaging gate shut. `unknown` in the record holds what nobody knows yet.
  - `look` shows the mark and the colours before any pack exists. `outline` turns words into a drawing to start a mark from.
  - `rebuild` carries a change through in the right order. `box` lists each panel with its size, and `status` names the fields that are still empty.
  - The contract holds every field of the record, and says where positions are measured from.
- A second agent, new to the repository too, did the same for an invented candy brand and changed its weight and size at the end. It had no
  strangers, no studio pictures and no owner to approve anything. Repaired after it:
  - An old amount on a face that is not the label, `200 g` on a pack of 250 g, passed. Every amount is compared now.
  - A blank in the record counted as an answer. It is listed, and its gate stays shut.
  - A surface that is planned and not drawn yet stopped `check` with an error of the program. It is named as not verified.
  - `look --idea` compares ideas for a mark before one is chosen, and `packs-look.png` puts folded packs side by side.
  - The page, the book and the folder work without studio pictures, tell everything that is missing at once, and leave nothing half made.
  - The folder has a page for the printer: size, material, inks, glue, bleed, blanks, and what the printer must confirm.
  - A wrong size gives both numbers, each limit in the contract has its unit, and the proof sheet shows the height of the net quantity.

Known gaps:

- No check knows which way is up. A face that stands upside down on the folded pack must be found by eye.
- An ingredient that is praised on the pack must state its share by law. The label guide says so, and no check looks for it.
- A draft print file says that it is a draft in its name and its title, not on the page.
- No printer has made any of these packs yet. The installs for Codex, Gemini CLI and Grok Build have not been tried on those hosts.
- The knowledge pack passed an outside review on a second runtime, but its stopping gate still says DEEPEN: saturation is not reached, and the
  builder's live re-check cannot read PDF sources, so all 26 PDF captures count as not found again. Two
  Vietnamese office pages did not answer either. The quotes do match the captured files.
