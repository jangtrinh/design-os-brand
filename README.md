# design-os-brand

From a brief to a box a printer can make, with one record that every step reads.

A command line tool your AI agent uses to make a logo, a box, clothes, a web page and a film, and to check them.

**[See it on the website](https://jangtrinh.github.io/design-os-brand/)** · [Tiếng Việt](https://jangtrinh.github.io/design-os-brand/vi/)

[![Unikorn: 1st Product of the Week, 27 Dec 2026](https://img.shields.io/badge/Unikorn-1st%20Product%20of%20the%20Week-235142?style=flat-square)](https://unikorn.vn/p/designos-brand-hq3v96) [![DESIGN:OS Brand on Product Hunt](https://img.shields.io/badge/Product%20Hunt-view%20the%20product-235142?style=flat-square&logo=producthunt&logoColor=white)](https://www.producthunt.com/products/design-os-brand)

You draw the mark and choose the colours, or your coding agent does. The tool measures what can be measured: whether the thinnest line
survives the press, how far a colour moves in print, whether the font has every Vietnamese letter, whether the ink runs past the cut and
the label shows what the law asks. An owner approves the rest, in their own words, and a changed file reopens the approval.

## What is in the kit

| Part | What you get |
| --- | --- |
| The tool | `design-os-brand`: one record, checks in millimetres, dielines, proof sheets and print files |
| The way from A to Z | [Twenty-four steps](skills/es-brand-identity/workflow.md), each with the words you say to your agent. [Bản tiếng Việt](docs/quy-trinh-a-z.md) |
| The skill | `es-brand-identity` for Claude Code, Codex, Gemini CLI and Grok Build |
| The knowledge | [Fourteen guides](skills/es-brand-identity/references) on marks, colour, cartons, Vietnamese letters, food labels, names, clothes, picture sizes, shops, motion and pictures of people, with the source beside each claim |
| The studio | Pictures of packs, clothes and things, launch pictures, the mark in motion, a film, a web page, the brand book and the folder you hand over. All of it is made from the print files and the record |
| A typeface | [Ngay Ngan](fonts/ngay-ngan), our own sans for Vietnamese in nine weights, upright and italic, open under the SIL Open Font License |
| Two finished brands | Every file in [examples](examples), and the hand-over folders on the [release page](https://github.com/jangtrinh/design-os-brand/releases) |

## From A to Z

Copy the words of a step, fill in the square brackets, and send them to your agent. To run all of it with one message:

```text
Use es-brand-identity and follow workflow.md from step 1. After each step, show me the result and say what comes next. Stop at each approval.
```

![Twenty-four steps from a brief to a launch, and which DESIGN:OS repository helps at each step](docs/workflow-map.svg)

## Examples

These brands are invented and nothing here was made in card. The pictures are computer pictures of the print files: the pack is folded from
its own dieline and wears the artwork that goes to the printer. Each proof sheet shows that artwork flat, the folded pack, and the numbers
that came closest to their limit.

<!-- examples:start -->
### Lưng Đèo

<img src="examples/lung-deo/board/board.jpg" width="100%" alt="Lưng Đèo on one page: the range, the mark, inks, letters, pattern and rules">

<p>
<img src="examples/lung-deo/stage/family.jpg" height="190" alt="Lưng Đèo, picture from the studio: Cả nhà">
<img src="examples/lung-deo/stage/climb.jpg" height="190" alt="Lưng Đèo, picture from the studio: Lái lên đèo">
<img src="examples/lung-deo/stage/coasters.jpg" height="190" alt="Lưng Đèo, picture from the studio: Nối đường">
<img src="examples/lung-deo/stage/halfway.jpg" height="190" alt="Lưng Đèo, picture from the studio: Nửa đường">
<img src="examples/lung-deo/stage/levels.jpg" height="190" alt="Lưng Đèo, picture from the studio: Mười lăm tầng">
<img src="examples/lung-deo/stage/refill.jpg" height="190" alt="Lưng Đèo, picture from the studio: Đi tiếp">
<img src="examples/lung-deo/stage/sachet.jpg" height="190" alt="Lưng Đèo, picture from the studio: Thả dây">
<img src="examples/lung-deo/stage/tea.jpg" height="190" alt="Lưng Đèo, picture from the studio: Hộp mỗi ngày">
<img src="examples/lung-deo/stage/tra.jpg" height="190" alt="Lưng Đèo, picture from the studio: Trong túi">
</p>

<details>
<summary>Lưng Đèo: the record, 10 proof sheets and the posts</summary>

Printed by offset on coated-board. [Record](examples/lung-deo/brand.json). Proof sheets: [Hộp giấy cho 50 g trà](examples/lung-deo/proof/tea-box.svg), [Hộp Lái lên đèo cho 50 g trà](examples/lung-deo/proof/climb-box.svg), [Hộp Nửa đường cho 50 g trà](examples/lung-deo/proof/halfway-box.svg), [Hộp mười lăm tầng cho 45 g trà: nắp và thân](examples/lung-deo/proof/levels-box.svg), [Dải mười lăm bậc và hai dây giữ của hộp mười lăm tầng](examples/lung-deo/proof/levels-strip.svg), [Mặt sau của dải mười lăm bậc](examples/lung-deo/proof/levels-strip-back.svg), [Túi ngoài của gói trà Thả dây 3 g](examples/lung-deo/proof/sachet-bag.svg), [Thẻ treo miệng ly của gói trà Thả dây](examples/lung-deo/proof/sachet-tag.svg), [Bốn tấm lót ly Nối đường](examples/lung-deo/proof/coasters.svg), [Túi trà Đi tiếp 50 g](examples/lung-deo/proof/refill-bag.svg).

<p>
<img src="examples/lung-deo/screen/post-1.png" width="32%" alt="Lưng Đèo, post 1 of 3">
<img src="examples/lung-deo/screen/post-2.png" width="32%" alt="Lưng Đèo, post 2 of 3">
<img src="examples/lung-deo/screen/post-3.png" width="32%" alt="Lưng Đèo, post 3 of 3">
</p>

</details>

### Chấm Phá

<img src="examples/cham-pha/board/board.jpg" width="100%" alt="Chấm Phá on one page: the range, the mark, inks, letters, pattern and rules">

<p>
<img src="examples/cham-pha/stage/family.jpg" height="190" alt="Chấm Phá, picture from the studio: Cả bếp">
<img src="examples/cham-pha/stage/bags.jpg" height="190" alt="Chấm Phá, picture from the studio: Túi và Gói">
<img src="examples/cham-pha/stage/cham.jpg" height="190" alt="Chấm Phá, picture from the studio: Chấm">
<img src="examples/cham-pha/stage/coi.jpg" height="190" alt="Chấm Phá, picture from the studio: Cối Chấm">
<img src="examples/cham-pha/stage/mam.jpg" height="190" alt="Chấm Phá, picture from the studio: Mâm Ghép">
<img src="examples/cham-pha/stage/picks.jpg" height="190" alt="Chấm Phá, picture from the studio: Que Mảnh">
<img src="examples/cham-pha/stage/y-tuong.jpg" height="190" alt="Chấm Phá, picture from the studio: Bẻ Mảnh (ý tưởng)">
</p>

<details>
<summary>Chấm Phá: the record, 6 proof sheets and the posts</summary>

Printed by flexo on adhesive-label; digital on adhesive-label; gravure on adhesive-label. [Record](examples/cham-pha/brand.json). Proof sheets: [Nhãn hũ muối ớt 120 g](examples/cham-pha/proof/jar-label.svg), [Đề can nung cối thủy tinh: tên trên mảng men trắng](examples/cham-pha/proof/bowl-enamel.svg), [Túi 120 g: tấm trước và tấm sau](examples/cham-pha/proof/pouch.svg), [Gói 8 g: tấm trước và tấm sau](examples/cham-pha/proof/sachet.svg), [Tấm que tre: mực trắng lót và hai mực pha](examples/cham-pha/proof/picks.svg), [Đề can nung mâm ghép: tên trên một mảnh](examples/cham-pha/proof/tray-transfer.svg).

<p>
<img src="examples/cham-pha/screen/post-1.png" width="32%" alt="Chấm Phá, post 1 of 3">
<img src="examples/cham-pha/screen/post-2.png" width="32%" alt="Chấm Phá, post 2 of 3">
<img src="examples/cham-pha/screen/post-3.png" width="32%" alt="Chấm Phá, post 3 of 3">
</p>

</details>

<!-- examples:end -->

## A real brand made with it

Both brands above are invented. JANG is not: it belongs to the person who makes this tool. It went through the same steps, from the mark to
a typeface, boxes, clothes, a web page and a film. [See it on jang.work/brand](https://www.jang.work/brand). Its source files are not in this repository.

## What it does

| Step | Command | Result |
| --- | --- | --- |
| Start a record | `init`, `status` | `brand.json`, and the next step at any time |
| Check the mark | `mark` | Every thin part and narrow gap in millimetres, for the material, the process and the number of inks |
| Check colour | `colour` | Ink mix, colour shift (CIEDE2000), total ink and contrast, through a named press profile |
| Check type | `type` | Every letter of each language, read from the font file |
| Make the pack | `box`, `compose`, `artwork` | A real dieline, artwork built from a layout, a form of your own folded on its own lines, and checks for bleed, folds, glue, small text, the free space around the mark and the food label |
| Show the owner | `proof`, `approve` | One sheet to judge, and an approval tied to the exact files |
| Send to print | `print` | A PDF in exact inks, with cut and fold lines on their own spot inks |
| Use on screens | `tokens` | Design tokens in the 2025.10 format |
| Go past the pack | `kit` | Each thing you made and where people see it, a picture on a page that the record does not describe, a link that works only on your computer, patterns that do not join, AI pictures without a label, words the brand refuses |
| Make clothes and things to use | `goods` | Lines, gaps and letters too small for the way each shirt, bag or mug is printed, inks the file should not have, a print larger than its area or one under a handle or on a seam |
| Move | `motion` | Films that flash, a page that moves for people who switched motion off, a moving mark that ends on another mark |
| Show all of it | `studio/site.py`, `studio/film.py` | A web page and a short film, each made from one table |
| Launch | `launch` | Launch pictures with a wrong size, words that cannot be read, numbers without a source, a picture in a post that the record does not describe, posts that still wait for something |
| Before you hand over | `validate`, `look` | One line for each problem, and one picture of everything an eye must judge |

Each number in a check comes from a source. `design-os-brand limits bleed` shows the number and the claims behind it. The printer's own
number always wins: write it in the record.

## Install

You need Python 3.10 or newer.

```bash
git clone https://github.com/jangtrinh/design-os-brand
```

```bash
python3 -m pip install -e ./design-os-brand
```

Folding boxes come from [design-os-origami](https://github.com/jangtrinh/design-os-origami). Labels work without it.

```bash
python3 -m pip install "git+https://github.com/jangtrinh/design-os-origami"
```

`look` draws with two more programs: librsvg (`rsvg-convert`) and Poppler (`pdftoppm`).

The tool does not come with a press profile. `design-os-brand profiles` lists the ones on your machine. Ask your printer for theirs, and
name its folder in `DESIGN_OS_BRAND_PROFILES`.

## First brand

```bash
design-os-brand -C my-brand init --name "Tên thương hiệu" --language vi --category "Trà" --offer "Trà gói 50 g" --owner "An"
```

```bash
design-os-brand -C my-brand status
```

`status` names the next step until the brand is released. To see a finished one, open `examples/`.

## The book and the folder you hand over

```bash
python studio/book.py BRAND book.pdf
```

```bash
python studio/pack.py BRAND OUT PICTURES
```

```bash
python studio/launch.py BRAND
```

The book holds the why, the mark, inks, letters, rules, every pack, the screen set, the flat print files and the drawings for the maker. Its last
page says what nobody has tested yet. The folder holds the book and every file behind it, and its first page says what is still a draft.
The [studio guide](studio/README.md) shows how the pictures are made. Only the pictures need Blender. Without them, the page and the book show each
pack as a drawing, folded from its dieline. The print files come with a page for the printer: inks, board, size, glue and what to confirm.
The third command makes every launch picture from one table, in the size each channel asks for.

## Use with your AI agent

The skill `es-brand-identity` tells an agent how to work: research first, options on the folded object, strangers for the mark and the name,
then the checks. Run these from the folder of the checkout.

| Host | Install |
| --- | --- |
| Claude Code | `claude plugin marketplace add ./` then `claude plugin install design-os-brand@design-os-brand-local` |
| Codex | `codex plugin marketplace add .` then `codex plugin add design-os-brand@design-os-brand-local` |
| Gemini CLI | `gemini extensions install ./bundles/gemini` |
| Grok Build | `grok plugin install ./bundles/grok-build --trust` |

There is also a local MCP server. It works inside one folder and cannot record an approval.

```json
{ "mcpServers": { "design-os-brand": { "command": "design-os-brand-mcp", "args": ["--workspace", "/path/to/your/brands"] } } }
```

## What it does not do

- It does not design for you. A brand that passes every check can still be dull.
- The PDF is not a PDF/X file. You still need the printer's own contract proof.
- A colour with no press profile on your machine reads `not verified`. It is never a pass.
- Name, mark and label checks are screening, not legal advice. The label check covers food and drink made and sold in Vietnam.
- The folding check treats board as a flat sheet with a small allowance for its thickness. It finds a blank that cannot close. It does not
  know friction, stiff folds or damp board, so cut a sample before you order a tool.
- Two kinds of limit have no exact source yet: contrast in print and the largest colour shift. They are borrowed from other standards.
- Many limits come from a printer's own guide in another country. Yours may be stricter. Ask.

## Licence

[PolyForm Shield 1.0.0](LICENSE). The source is available to read, use and change, but not to build a competing product. Sources, fonts and
their licences are in [ATTRIBUTION.md](ATTRIBUTION.md).

The typeface in [fonts/ngay-ngan](fonts/ngay-ngan) is the one exception. It is open under the [SIL Open Font License 1.1](fonts/ngay-ngan/OFL.txt).
