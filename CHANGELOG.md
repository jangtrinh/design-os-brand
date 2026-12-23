# Changes

## 0.1.0, not released yet

- One brand record with six gates. An approval is tied to the exact files and values, and a change reopens it.
- Checks for the mark, colour, type, artwork and design tokens. Each limit comes from the knowledge pack, for each material and process.
- Dielines for three folding boxes and a flat label, and for a form drawn by hand with named panels, openings and tear lines.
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

Known gaps:

- The knowledge pack passed an outside review on a second runtime, but its stopping gate still says DEEPEN: saturation is not reached, and the
  builder's live re-check cannot read PDF sources, so all 26 PDF captures count as not found again. Two
  Vietnamese office pages did not answer either. The quotes do match the captured files.
