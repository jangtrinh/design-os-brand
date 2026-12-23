# design-os-brand

Take a brand from a brief to a box a printer can make, with one record that every step reads.

You draw the mark and choose the colours, or your coding agent does. The tool measures what can be measured: whether the thinnest line
survives the press, how far a colour moves in print, whether the font has every Vietnamese letter, whether the ink runs past the cut and
the label shows what the law asks. An owner approves the rest, in their own words, and a changed file reopens the approval.

## Examples

These brands are invented. Each sheet comes from the tool: the flat artwork on its dieline, the folded pack from the same file, and the
numbers that came closest to their limit.

<!-- examples:start -->
**Chấm Phá** (flat-label, 150 x 50 mm, flexo on adhesive-label, 2 spot inks). [Record](examples/cham-pha/brand.json)

![Chấm Phá: flat artwork on its dieline, the folded pack and the measured numbers](examples/cham-pha/proof/jar-label.svg)

**Lưng Đèo** (tuck-box, 78 x 48 x 120 mm, offset on coated-board; drawn, 295.5 x 475.7 mm, offset on coated-board; drawn, 675.33 x 206.96 mm, offset on coated-board; drawn, 501.6 x 316.36 mm, offset on coated-board; drawn, 795.9 x 182.7 mm, offset on coated-board; drawn, 795.9 x 182.7 mm, offset on coated-board). [Record](examples/lung-deo/brand.json)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/tea-box.svg)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/climb-box.svg)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/halfway-box.svg)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/levels-box.svg)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/levels-strip.svg)

![Lưng Đèo: flat artwork on its dieline, the folded pack and the measured numbers](examples/lung-deo/proof/levels-strip-back.svg)

<!-- examples:end -->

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
