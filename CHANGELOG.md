# Changes

## 0.2.0, 2026-12-26

- The way goes past the pack: nine more steps, 16 to 24, for how the brand writes, patterns with a job, letters of its own, pictures of people,
  clothes and goods, launch pictures, the calendar of posts, motion, and a page and a film. Five more things to say when something looks wrong.
- New parts of the record: `voice`, `drawings`, `pictures`, `places`, and `today` for a brand that already has a mark. A seventh gate, `launch`,
  exists only for a brand that uses them.
- The check `kit`: each part that was made must be seen somewhere or have a reason; patterns must join; an AI picture needs its words beside it; a
  person must have agreed; words the brand refuses are found on pages, in lists and on packs.
- A surface can name the `colours` it prints. A shirt in one ink is no longer checked for inks it does not have.
- The check `launch` and the tools `studio/launch.py` and `studio/calendar_page.py`: one table makes every launch picture in the size its channel asks for,
  editable templates, and a calendar page to post from. The check measures the words and the mark on the picture, finds numbers without a source and lists what each post waits for. A post counts as ready only without
  a fault, with each need confirmed by a person, and after the owner has approved the launch. That approval covers every picture, and a swapped picture reopens it.
- The part `goods` and the check `goods`: a shirt, a bag or a mug with what somebody uses it for, and each print measured at its real width against the
  limits of its process. The number of the maker replaces them. What no source could say is told as not verified.
- The picture studio makes clothes and things from the same record: a shirt that is cut, sewn and dropped on the table, a cloth bag, a mug, a cup, a
  bottle and a cap. Both examples have a shirt and one more thing.
- A print must stay clear of seams, handles, curves and other prints: `goods` refuses a print under the handle of a mug or the strap of a bag. It also finds
  shapes that look like what lies below them, the thing itself or another ink, such as white with a process that only dyes. It tells when a contrast is weak, and it
  finds a file whose page would be pulled out of shape.
- `launch` judges each colour of the mark by itself. `mark.name_in` says which one carries the name in the master.
- A brand that is built from its spec file now carries the pictures and films that its pages and lists name.
- `kit` stops when a list or a page leads to a file that does not exist, and when a rendered picture on any page or list is older than its print files. A file counts
  however the page loads it: as a picture, in a style, in a drawing or from a script. The approval of the launch covers all of these files, so a swapped one reopens it.
- `validate` lists in `open` each thing that a check could not verify. It never counts as a pass without a word.
- The part `motion`, the check `motion` and the tool `studio/motion.py`: one table sets the mark in motion, as an SVG and as a film that both end on the approved mark.
  The check measures every film against the flash limits of WCAG 2.2, also the tall one and the films that a page plays, and stops a page that has no still version. A
  film that could not be measured fails. A drawing that moves by itself, and a page in a frame, are told as not verified. Both examples have a moving mark.
- `studio/film.py` makes a short film from one table, wide and tall: pictures, words, and the brand's own move. It writes the list of what people see in it, so that `kit`
  can count it. `motion` tells when a film is older than its table, a picture, the mark or a colour.
- `studio/site.py` makes a web page from one table: one sentence and one button on top, then chapters that each follow by but or so, with the brand's own letters, colours and
  move. Both examples have one.
- The words of the brand book are text, so a reader can search and copy them, and `grid` in `board.json` lines up the columns. A drawing with live text stops the book.
- The folder to hand over holds the clothes and things, the launch, the motion and the page too, each with a page for the person who makes or posts them.
- `studio/lines.py` turns a model file into a drawing in lines of one width, with the hidden parts left out. Lines shorter than the pen can show are dropped.
- `only_mark` on a surface: a stamp or a sign that carries nothing but the mark. No check waits for its artwork, and a brand without a pack can finish.
- A drawing with the kind `pattern` fills its room with tiles in launch pictures, films and web pages; `tile` sets how large one is. A film also takes an SVG drawing, and
  tells when it cuts the words off a launch picture.
- `studio/site.py` stops on a record with problems, on a style tag inside a comment of the css, and on css that loads from a network. A file name with `#` or `%` loads.
- A drawing inside another drawing is refused: its size was read wrong, so a line of 0.1 mm could pass as 1 mm. `rotate()` with no angle, a broken receipt and a
  record that is not UTF-8 each give one sentence.
- `kit` reads which pictures a page loads, and `launch` which ones a post carries. One that the record does not describe is a finding. So is a link that works only on
  this computer or only on a disk that ignores capitals. A web address and a picture that a script loads are told as not verified.
- A label for an AI picture counts only where people read it: not in the text for a picture that does not load, in the title of the page, or in an element that says
  `display:none` itself. What a style sheet hides stays unknown to `kit`.
- The film, the mark in motion, the web page, the launch pictures and the templates stay when somebody changed them after the tool made them. In a brand folder,
  `calendar_page.py`, `book.py` and `lines.py` write over a file only when they made it themselves and nobody changed it since. `checks/made.json` holds that list.
- `launch` matches a number with its sign and unit, so `$50` is no source for `50 €`, and tells of common ways to write a number as words, such as `twice` or `hàng trăm`.
- The folder to hand over keeps the folders of the launch pictures, so two files with one name both arrive, and it carries every picture of every post.
- A second knowledge pack, `brand-launch-and-goods`: six guides on what a full kit holds, print limits for clothes and goods, picture sizes for
  channels, rules of shops, motion, and people and AI pictures. 179 claims with their quotes.
- Ngay Ngan 1.1 has an italic in nine weights and a variable file. It leans 10 degrees and keeps the widths of the upright. The upright looks the same as in
  1.0; six of its characters lost points that lay on top of each other.
- Ngay Ngan, a typeface for Vietnamese in nine weights and one variable file, in `fonts/ngay-ngan/`. It is open under the SIL Open Font License 1.1.
- A website in English and Vietnamese at <https://jangtrinh.github.io/design-os-brand/>: a tea box that folds from its own print sheet, how its mark was made,
  every step with words to copy, both brands, and a film of about one minute in each language.
- The overview page and the brand book take a colour that is never printed, such as the orange of a thread or a plastic. Mark it `screen_only` in the brand
  record; its swatch then says "Never printed" where the ink mix would stand.
- A brand with one typeface shows it once in the book, for everything.
- A web font (WOFF), a damaged font and a font of symbols are refused. Before, they could print every letter as an empty box and still pass.
- The type check finds letters that share one drawing, so a lost Vietnamese mark is seen. It also finds marks that are cut at the lower edge.
- The artwork check compares the letters themselves, not only the size of each line. "Hạn" that became "Han" is now a finding.
- A printer's limit must use one of fifteen known names, once each. Before, an unknown name was ignored. A record with another name must be changed.
- `validate` finds an old proof sheet or print file of artwork that was drawn by hand.
- A missing or damaged file gives a finding or one line that names it, not a Python error.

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
