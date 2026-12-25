# Picture studio

One table in morning sun, for every brand. A pack is folded from its own dieline and wears the artwork file that goes to the printer.
Nothing is painted on by hand, so a picture cannot promise what the print file does not hold. It is still a computer picture: say so when you
show it, and say that nothing was made in card.

It needs Blender 5.2 and `rsvg-convert`. The checks and the print files do not need it.

```bash
python studio/export.py BRAND SCENE.json OUT
```

```bash
blender -b --factory-startup --python-exit-code 1 --python studio/stage.py -- OUT/ready.json picture.png 192
```

The first command stops when a pack does not close or has no artwork. The last number is the sample count; 96 is enough to judge a layout.

Keep a picture beside its scene with the command below. It writes a hash of the scene, the artwork, the colours and the places into the picture. When one of them changes,
the front page drops the picture and the check `kit` calls it old, so take it again after a change.

```bash
python scripts/gallery.py BRAND SCENE.json picture.png [HEIGHT]
```

HEIGHT is in pixels, 1000 without it. A picture that `studio/launch.py` crops needs the full height of its scene.

```bash
python scripts/skill_files.py
```

## One page for a brand

A picture of the whole range on top, and under it the mark in its free space, the inks with their mix, the letters, the pattern and the rules.
All of it is read from the record. `python studio/board.py --help` lists the keys of `BRAND/board/board.json`.

```bash
python studio/board.py BRAND family.png
```

A brand without studio pictures leaves `scene` out of `board.json`. The page and the book then show every pack as a drawing, folded from its dieline.
What is still missing is told in one list.

The front page drops this one too when the range, a colour or a rule changes.

## The brand book

The same file, with a page for each object, one for the screen set, and a last page that says what nobody has tested yet:

```bash
python studio/book.py BRAND book.pdf
```

It takes the kept picture of each scene and stops when one no longer shows the print files. The flat print files are shown with their cut lines
in pink and their fold and tear lines in dashed blue. `--help` lists the extra keys, for example `white`: a dark colour of the brand on which the
mark is shown all in white. `drawings` adds pages for the maker with measured drawings of the pieces that are not flat print: a tray, a bowl, a card of bamboo, or a sheet that
shows how a box is glued. A drawing with its own title gets the whole page when its row says `"titled": true`.

The words of the book are text, so they can be searched and copied. The PDF therefore holds the letters of your fonts: check that their licence allows it.
A drawing with live text stops the book, because it would need a font that the reader may not have; turn its words into outlines.

`grid` in the same file, such as `{"columns": 12, "gutter": 32, "margin": 0.05}`, lines up the columns of the brand page and of most rows in the book. Without it, both keep
their own columns. Look at both: a brand with many inks needs the room that the plain page gives them.

## Clothes and things to use

A scene item can name a row of `goods` in place of a pack:

```json
{"goods": "road-shirt", "face": "back", "at": [0, 0, 0], "turn": 8}
```

The thing takes its colour, its size and its prints from the record, so the picture shows the file that goes to the maker. There is a maker for a shirt, a bag,
a mug, a cup, a bottle and a cap in `studio/goods`. A shirt is cut, sewn and dropped on the table by the cloth solver of Blender, which takes a few minutes
the first time; the settled cloth is kept in the system's folder for temporary files. `design-os-brand -C BRAND goods` measures the prints without Blender.

The shape and the seams of each thing are our own drawing, not the pattern of a factory. Ask the maker for the real print area and write it into `area_mm`.

## A line drawing of a model

```bash
python studio/lines.py MODEL.stl drawing.svg --view 32,24 --pen 0.35 --wide 120
```

One pen for every line, and everything that is hidden is left out. A model with holes in its surface or with faces turned inside out still draws. Use it for a print on cloth, a stamp or a drawing in the book. The lines are shapes, so the checks
measure their real width.

## The mark in motion

```bash
python studio/motion.py BRAND --sheet moments.png
```

`motion.mark` in the record names the table. A step makes a gap in the mark open along a line, or lets pieces arrive from somewhere. It writes `mark.svg`, which plays
once, and `mark.mp4`, both beside the table. Both end on the approved mark, and `design-os-brand -C BRAND motion` checks that. A person who switched motion off sees the mark
itself. It needs rsvg-convert and ffmpeg. `--help` lists the fields of the table.

## A film

```bash
python studio/film.py BRAND --stills shots.png
```

`film/film.json` in the brand folder is the whole film: which picture stays how long, which words stand on it, and which parts of the brand it shows. Look at the sheet of
stills first. Without `--stills` the tool writes `film.mp4` and, when the table has a `tall` size, `film-tall.mp4`. New shots and words come in the way that `motion.enter`
says. The table takes `music` only with `music_from`, a line that says where it comes from and what its licence allows. Words that AI made this picture stand on the shot
by themselves, taken from `pictures`.

It writes `seen.json` beside the film, a list of what each shot shows. For a table with another name, such as `film/short.json`, the list is `short-seen.json`. Name the
list in `places`, and the film in `motion.films`: `kit` then counts what people see, and `motion` measures flashes and tells when the film is older than its table, a
picture, the mark or a colour. It also measures the tall film, and the films and moving pictures that a page plays. A drawing that moves by itself (SVG) it only tells.
The two tools never write over a file that the record names for another purpose, that they did not make, or that somebody changed since. `checks/made.json` holds the hash
of each file as its tool left it; keep that list with the brand. The examples keep the wide film; the tall one comes from the same command.

## A web page

```bash
python studio/site.py BRAND
```

`page/page.json` in the brand folder is the whole page: one sentence and one button on top, then chapters, then one closing line with the same button. Each chapter after the first
says how it follows the one before, with `then`: "but" or "so". A chapter shows pictures, drawings, a film, a thing from `goods` or a surface, and the tool marks on the page
which part of the kit that is, so `kit` can count it. Fonts and colours come from the record, and so does the way things come in. `style` names a file of the brand's own css
for what makes this page look like this brand. `--help` lists the layouts. `--check` says whether the page still matches its table.

The page stands in the brand folder beside the files that it shows and loads nothing from a network. Open it in a browser at 375, 768 and 1440 pixels before you show it.

## The launch

```bash
python studio/launch.py BRAND
```

```bash
python studio/calendar_page.py BRAND calendar.html
```

The record names one file in `launch`. Each row of its `pictures` is one picture: which channel, which size, which words, which photo. Change a word in the
table and make them again; a finished picture is never edited. The sizes and the areas an app covers come from the knowledge pack, by name. `--help` lists the layouts.
`--templates OUT` writes the same pictures as SVG files with live text, for somebody who works in a design tool. The hidden layer `Safe-area` shows what an app leaves free.
A picture or a template that you changed by hand is kept and named, never written over. `--templates` takes an empty folder, or one with its own unchanged templates.

`posts` in the same file is the calendar. The second command makes a page to post from: words to copy, pictures, what must be true first, and who posts.
Nothing here posts by itself. `design-os-brand -C BRAND launch` then checks sizes, readable words, numbers without a source, and pictures that are out of date.

## The folder to hand over

```bash
python studio/pack.py BRAND OUT PICTURES
```

It puts the book, the brand page, the marks, the print files, the drawings, the pictures, the screen set, the inks and the letters with their
licences in one folder. A brand that goes past its packs also hands over the print files of its clothes and things with a page for the maker, the launch pictures
with the words of each post, the mark in motion and the film, and its web page with every file that the page loads. The first file says what is still a draft, which gates wait for the owner and what nobody has tested. A missing print file,
a font without its licence or an old brand page stops it. `PICTURES` is optional: a folder with the large renders.

## A scene

Sizes are millimetres, angles are degrees.

| Key | Holds |
| --- | --- |
| `size` | Width and height of the picture in pixels |
| `table`, `reach` | A colour role or `#rrggbb`, and how far the table goes |
| `camera` | `look` at a point, `turn` round it, `tilt` down on it, `away`, `lens`, and `sharp` as an f-stop |
| `sun`, `sun_high`, `sun_soft`, `light`, `sky` | Where the sun stands, how soft it is, how strong it and the sky are. Leave them out to match the other pictures |
| `items` | What stands on the table |

An item is one of four things:

- `pack`: a positions file, as the surface field `poses` names it, with `pose`, `at`, `turn` and `look` (`rough`, `coat`, `grain`). Plain `shapes` of the position, such as the bags
  inside, are drawn too; `filling` gives them all one colour, when their own colours were shaded for the proof sheet.
- `label`: a surface id, with `maker`: a Python file of the brand that builds the object. It defines `make(item, plan)` and finds `stage.py` as `studio`
  and the shapes of `objects.py` there: turned glass, a label round a jar, grains, a strip, wood, cord.
- `goods`: a thing from the record, as described under "Clothes and things to use".
- `maker` alone: the same Python file for something that carries no print, such as a piece of fruit.

`stage.py` runs the Python file that `maker` names. Read that file before you render the brand of somebody else.

Keep one light, one lens and one table for a whole range. Paper white should read near `#f3f1ec` and a brand colour in the sun near its own value;
measure a pixel before changing the light.
