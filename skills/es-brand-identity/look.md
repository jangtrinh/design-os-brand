# Look: what is measured and what an eye must judge

Run `python3 look.py BRAND --out FOLDER`. For each surface it writes two pictures.

- `SURFACE-look.png`: the proof sheet, the print file drawn by another program, the mark at pack size and at its smallest screen
  size, and the mark in one ink turned five ways.
- `SURFACE-strangers.png`: only the bare mark in one ink, with no words. This is the one to send to fresh viewers.

A surface that uses another form of the mark gets two rows in one ink: that form first, then the master. Each one needs L6.

Before a pack is drawn, the same command shows the mark and the colours alone: `mark-look.png`, `mark-strangers.png` and `colours-look.png`.
Use them for L6, L7 and L12, and to let the owner see each colour after printing. L1 to L5 need a print file, so they are not measured yet.
To compare ideas before one of them is the mark, add `--idea FILE` for each: `ideas-look.png` shows them all, and each one gets its own picture for
strangers. With two packs or more, `packs-look.png` shows them folded, side by side, at one scale.

## Measured by look.py

One failed item gives exit code 1.

| Item | Passes when |
| --- | --- |
| L1 | The proof sheet and the print file both have something drawn on them |
| L2 | The print file, drawn by Poppler, and the artwork, drawn by librsvg, differ on 0.1 square mm or less, in the same inks |
| L3 | The cut size in the print file is the size of the dieline |
| L4 | The print file has no live fonts; all text is outlines |
| L5 | The print file has no spot ink that the record does not name, apart from the cut, fold and tear lines |

## Judged by an eye

Open the pictures at full size. Write one sentence for each item, and say who looked. The maker does not judge L6, L7 and L15.

| Item | Fails when |
| --- | --- |
| L6 A stranger sees the mark | At least two fresh viewers see the mark in one ink, upright, mirrored, upside down, turned and small, with no name and no story. They list everything it could be, rude and unlucky readings included. One crude reading from one viewer drops the idea |
| L7 A stranger hears the name | A fresh viewer reads the name aloud. It is slang, an innuendo, an insult or bad luck, or it becomes one when a single mark is misread or left out (`Đèo` read as `Đéo`) |
| L8 The pack is an idea | No research with real references came first, or the options were not shown side by side on the folded object, or the result is a plain box with a flat colour band |
| L9 One colour family | A colour from outside the picture's own family needs a reason a stranger can see. Without one, it goes |
| L10 The front at arm's length | Who made it, what it is and how much is inside cannot be read in one look |
| L11 Every corner | The pattern stops, jumps or repeats badly at a fold, at the seam or at the top, or a panel looks forgotten or stands upside down. No check knows which way is up |
| L12 The mark when small | A gap closes, a mark on a letter is lost, or the shape becomes something else at its smallest screen size |
| L13 The letters | A Vietnamese mark touches a letter or the line above, a word breaks badly, or the text is crowded |
| L14 The movement | For a drawn pack: a stranger who sees the positions cannot say what a hand does first, or no sample was cut from the real board and the hand-over does not say so |
| L15 A stranger sees the goods | Every word in a product picture is blurred, and at least two fresh viewers see one picture each. Each gives three guesses of what is inside. The right kind of goods is not the first guess of three in four, or one of them lists bait, medicine, pet food or hardware for something to eat |

When L15 fails, ask what caused the reading before you change the pack. Often it is the goods in the picture: their colour, grain and moisture.
Then list what stayed the same in every try that failed. That part is the next one to test.
Also ask what the picture reminds them of and whether they would buy it. Those answers show what to repair; they always find something, so they decide nothing.

Two people looking at the same sheet can disagree. Write both views down and let the owner decide, except for L6, where one is enough.

## Beyond the pack: judged by an eye

The `kit` command measures what it can: a place for each part, patterns that join, words beside AI pictures, and words the brand refuses.
Judge the rest on the real thing: the page in a browser, the film to its end, the picture at the size of a phone.

| Item | Fails when |
| --- | --- |
| K1 Every sign speaks | With the caption covered, a viewer cannot say what a dot, a square or a bar stands for. An empty shape reads as a fault |
| K2 One opening | The top of the page has more than one sentence and one button, or asks for two things |
| K3 It pulls | A part of the page or film follows the last one only by "and then". Name the "but" or the "therefore" between each two |
| K4 The person | The cut-out floats on white, letters cross the face, or somebody who knows the person finds the face changed |
| K5 The clothes | A fresh viewer says it is from an event or a company, or cannot say who would wear it and when |
| K6 The pattern | Nobody can say what work it does, or a seam shows when it covers the whole object |
| K7 The launch picture | On a phone the words cannot be read, a button of the app covers them, or the goods are smaller than the words about them |
| K8 The movement | Something moves without a reason, words move while they are read, or the page says less with motion off |

K4 and K5 need a viewer who did not make the picture.

## Without the two programs

Without librsvg or Poppler, look.py ends with exit code 2 and names what is missing. Write `LOOK: NOT RUN` with that reason in the hand-over.
Do not replace it with a guess, and do not install programs without asking.
