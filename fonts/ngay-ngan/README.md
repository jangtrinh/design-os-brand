# Ngay Ngan

A sans for interfaces and reading, drawn for Vietnamese first. The name is "ngay ngắn", Vietnamese for neat and in order.

![Ngay Ngan: the name, nine weights upright and italic, two Vietnamese sentences and a sample of letters and signs](specimen.png)

## What is in it

- Nine weights from Thin to Black, each upright and italic. Two variable files, one upright and one italic, hold every weight between 100 and 900.
- 683 characters: Vietnamese, the Latin letters of Europe and Turkish and Azerbaijani, currency, mathematics, arrows and fractions.
- An italic that leans 10 degrees and keeps the letters, widths and kerning of the upright, so a line does not move when you slant a word.
  Arrows and the signs of arithmetic stand upright in it.
- Figures of one width by default.

| Folder | Use it for |
| --- | --- |
| `ttf/` | Installing on a computer |
| `variable/` | Two files with a weight axis, upright and italic |
| `web/` | Websites, as WOFF2 |
| `sources/` | Changing the letters. Unzip the archive and open `NgayNgan.designspace` or `NgayNgan-Italic.designspace`. Each has its own nine UFO files |

## On a website

```css
@font-face {
  font-family: "Ngay Ngan";
  src: url("NgayNgan%5Bwght%5D.woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
}
@font-face {
  font-family: "Ngay Ngan";
  src: url("NgayNgan-Italic%5Bwght%5D.woff2") format("woff2");
  font-weight: 100 900;
  font-style: italic;
}
```

| Feature | What it does |
| --- | --- |
| `pnum` | Figures at their own width, for running text. `tnum` goes back to one width |
| `zero` | A zero with a slash |
| `frac` | Writes 3/8 as a fraction |
| `sups`, `subs` | Small raised and lowered figures |
| `case` | Lifts brackets and dashes to stand level with capitals |

## Known limits

- At 13 px on an ordinary screen the marks of ẵ and ẫ run together. Use 14 px or more.
- At 16 px on an ordinary screen « » and the bars of ₩ fill in at the two heaviest weights, and the ring of å fills in
  at Regular and Medium.
- It has been looked at on a Mac only, not yet on Windows or in print.
- The mark on ģ is easy to take for the one on ǵ.
- Only its owner has read it in Vietnamese. No test with readers has been run, and nobody who reads the other languages has checked them.
- The UFO files open and pass a format check. Nobody has compiled fonts from them with fontmake yet.

Tell us what you find in an [issue](https://github.com/jangtrinh/design-os-brand/issues).

## How it was made

An AI agent, Claude, drew the letters as coordinates in code. Jang Trinh set the goal, chose the direction and approved the letters. No
outline was read or traced from another font.

## Licence

[SIL Open Font License 1.1](OFL.txt). Use it, change it, and put it in products you sell. Do not sell the font by itself. This licence covers
this folder only; the rest of the repository is under [PolyForm Shield 1.0.0](../../LICENSE).
