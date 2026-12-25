# Working in this repository

Read `.project-agent.md` first. It holds the runtime, the port and the rules for evidence.

## Where things are

| Place | Holds |
| --- | --- |
| `src/design_os_brand/` | The package. One module for each step, about 200 lines |
| `src/design_os_brand/data/limits.json` | Every number a check uses. Made from the pack, never edited |
| `knowledge/` | The knowledge pack: limits, claims, quotes, sources |
| `fonts/ngay-ngan/` | Our own typeface, under its own licence. The font files are made elsewhere and never edited here |
| `examples/` | Finished brands, invented. Each `brand.json` is found by looking, so no test or script names one |
| `docs/workflow.json` | The way from A to Z with its prompts. `workflow.md`, `docs/quy-trinh-a-z.md` and both maps are made from it |
| `site/` | The website: every word in `words.json`, in both languages, and the page in `page.html`. `docs/index.html` and `docs/vi/` are made from them |
| `studio/` | Product pictures in Blender, from the same dieline and artwork. Its README has the scene format |
| `skills/es-brand-identity/` | The skill. The only source for the bundles |
| `bundles/` and the three marketplace files | Copies for each host. Never edited |

## Generated files

Run these after a change in the package, the pack, an example or the skill, in this order:

```bash
python3 scripts/limits_from_pack.py
```

```bash
python3 scripts/skill_files.py
```

```bash
python3 scripts/sync_host_bundles.py
```

```bash
python3 scripts/site_pages.py
```

Each one takes `--check`, which writes nothing and exits with 1 when a file is old.

`scripts/site_assets.py` makes the pictures and the folding box on the website from the tea example. Run it after that example changes. It needs
librsvg. The film, the share pictures in `docs/assets/og-*.png` and `docs/assets/mark.json` are made outside this repository.
`"film"` in `site/words.json` turns the film section on or off. When it is off, no film file may stay in `docs/assets`.

## Before you hand over

```bash
python3 -m pytest
```

Then run `validate` and `look` on each example. Open the look sheet; a passing exit code is not a look.

## Rules

- Never open a gate for an owner, and never write their words. Only `approve` writes `approvals`.
- A number in a check needs a claim in the pack. A limit nobody can source is an owner's decision and says so.
- A check that cannot run never passes. What a check could not judge it tells as `not verified`, and `validate` lists those lines.
- Each check has a test with one broken input that it must catch.
- `motion` fails when a film was not measured, or when the last picture of the moving mark was not compared.
- `motion.py`, `film.py`, `site.py`, `calendar_page.py`, `book.py` and `lines.py` ask `own_files` before they write into a brand folder, and a new tool does the same. They
  keep a file that they did not make, or that somebody changed since. They know their own files by the hashes in `checks/made.json`, and `launch.py` by the `made.json` of the
  launch, so keep both lists with the brand. `board.py` and the commands that make artwork and tokens write their own output anew each time. `stage.py`, `export.py` and
  `pack.py` write where you tell them: give them a new name.
- Research form and pattern before drawing a pack, and show a new mark to strangers first. See the skill's `concepts.md`.
- Keep captured pages, press profiles and evidence pictures out of git.
- Write plain English in short sentences. No praise words.
