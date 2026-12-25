# Ngay Ngan

A sans for interfaces and reading, drawn for Vietnamese first. The name is "ngay ngắn", Vietnamese for neat and in order.

![Ngay Ngan: the name, nine weights, two Vietnamese sentences and a sample of letters and signs](specimen.png)

## What is in it

- Nine weights from Thin to Black, and one variable file with every weight between 100 and 900.
- 683 characters: Vietnamese, the Latin letters of Europe and Turkish and Azerbaijani, currency, mathematics, arrows and fractions.
- Figures of one width by default. No italic yet.

| Folder | Use it for |
| --- | --- |
| `ttf/` | Installing on a computer |
| `variable/` | One file with a weight axis |
| `web/` | Websites, as WOFF2 |
| `sources/` | Changing the letters. Unzip the archive and open `NgayNgan.designspace`, with nine UFO files beside it |

## On a website

```css
@font-face {
  font-family: "Ngay Ngan";
  src: url("NgayNgan%5Bwght%5D.woff2") format("woff2");
  font-weight: 100 900;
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
