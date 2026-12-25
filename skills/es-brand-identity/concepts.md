# Concepts: what to decide before drawing

A brand that passes every print check can still be dull. The checks protect the work. They do not make it.
Decide these things first, with pictures, and let the owner choose.

## 1. Send people out before you draw

Do this before any pack, label or other touchpoint. Use separate workers, so that one idea does not colour the next.
Each worker gets one direction and brings back real references, each with a link and one sentence on why it works.

| Worker | Question | Brings back |
| --- | --- | --- |
| Form | How does it open? What does it show first? What does it become when it is empty? | Three structures that already exist, with a picture of the opening |
| Pattern and surface | What covers the object, and what does it do at the folds, the top and the back? | Three directions that differ in kind, not in colour |
| Shelf | What stands next to it in the shop, and what do they all do? | Ten neighbours and the habit they share |

Two workers must never get the same direction. A worker who finds nothing says so. A made-up reference is worse than none.
References are for learning how something works. Do not copy a living brand's drawing, name or pack.

## 2. Offer choices on the folded object

Write each option into the record as its own surface. Run `compose`, then `look`: `packs-look.png` puts the folded options side by side.
A flat swatch hides the folds, the top and the back, where most ideas fail.
Show at least two forms before you settle on a plain tuck box.

A plain box with a flat colour band is not a proposal. Each option answers these questions in one line each:

- What does a hand do first, and what does it find?
- What does the pattern do when it turns a corner?
- What is it good for when the product is gone?
- What would be lost if the logo were taken off?

Words, drawings and the mark can stand at any angle: `turn` takes degrees, clockwise, from 0 up to 360.

The tool makes two folding boxes and a flat label by itself: `tuck-box`, `tuck-123-bottom` with a bottom that locks, and `flat-label`.
Any other form can be drawn by hand: save its cut lines, creases, pleats and glue areas as layers, put one named point in each panel,
and use the style `drawn`. All artwork checks work on it. Then list the positions it opens through in the file named by `poses`: shut,
half open, open, and seen from behind. The tool folds each one on the lines you drew, so the picture is the blank and not a wish.

Before you draw a form with a moving part, write down how it is glued, filled, opened and shut again, and what holds each part at each
moment. A picture of an idea often hides these four faults: a part that cannot pass the hole it must go through, a wall that shows its
unprinted side, a strip that would hang straight under its own weight, and two sheets in one place. Compute the movement in small steps,
then cut a sample from the real board. The folding check does not know friction, stiffness or damp.

## 3. The mark

Start from what the thing does or where it comes from, then look for a shape that says it without a caption.
Then forget the story, because a stranger never hears it.

- Test the idea in one ink before you refine it. Run `look` and send only `SURFACE-strangers.png` to at least two fresh viewers.
- Ask them: "List everything this could be, rude and unlucky readings included." Give no name, no brief and no hint.
- One crude reading ends the idea. New colours or proportions do not repair it.
- Shapes that often go wrong: an upright capsule, a dome on a shaft, two equal round humps, a round shape with a slit, a coil
  that gets thinner towards the top.
- A name set in type with one drawn idea often beats a separate symbol. A symbol is a choice, not a duty.
- If fine parts are lost on a small pack, draw a coarser form for it. List it in `mark.forms` and name it in the surface's `mark_form`.

## 4. The name, read aloud

Say it fast, say it in each region's accent, and write it without its marks. In Vietnamese one mark can change a word into an insult:
`Đèo` is a mountain pass, and `Đéo` is a swear word. Ask fresh viewers to read it aloud, then ask what else it sounds like.
Then screen the name for owners of the same or a similar one. That is screening, not legal clearance.

## 5. Colour

Take the colours from one picture: the place, the product or the material. Each colour belongs to that family.
A colour from outside needs a reason a stranger can see on the pack. A reason that must be explained is not one.
Check the family on the folded object, where the top and the sides meet.

Choose inks at the same time. Two spot inks on a label can say more than four process inks.

## 6. Type

Look at `ẫ`, `ữ`, `ợ` and `Ằ` before you look at the alphabet. A font that has the letters may still draw their marks badly.
Two families are enough: one with a voice for a few words, one that stays clear at the smallest text on the pack.

## 7. Beyond the box

Each of these starts with a question, not with a drawing. Send workers out for the answers, as in section 1.

- **Voice.** What would this brand never post? Write the refused line and the better one beside it. A true number says more than a praise word.
- **Pattern.** What work does it do? A ruler measures, a map leads, a dense print hides fingerprints. A pattern with no work is left out.
  One tile to start from: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><circle cx="20" cy="20" r="5"/><circle r="5"/><circle cx="40" r="5"/><circle cy="40" r="5"/><circle cx="40" cy="40" r="5"/></svg>`.
  The dot on the corner is drawn four times, once for each corner, so it is whole where four tiles meet.
- **Own letters.** Where does a ready font fail? Without a place to point at, use the ready font. With one, write the goal before the first letter.
- **People.** What is already good in the photo? Keep its ground and its light. Put the letters behind the person, or give the photo a frame of its own.
- **Clothes.** Who wears it, and what are they doing? Three workers: the life, the cut, the maker's limits. The name of the brand can be small,
  hidden or absent. A large mark on the chest is an event shirt.
- **Goods.** What happens while it is used? An idea that needs the use, such as a line that shows as the cup empties, beats a mark on the side.
- **Launch.** What must a stranger understand in one second on a phone? That is the picture. Everything else is another picture.
- **Motion.** What does the mark already seem to do? Give the brand that one move and use it everywhere. Two moves are none.
- **Page and film.** What does the reader not believe yet? The next part answers it. Show a wrong turn that you dropped: it proves that somebody chose.

Two things sort the list of ideas. Taste belongs to the owner and goes into the record. Craft holds for any brand. Ask of each rule: could another
good brand do the opposite? If so, it is taste, so do not carry it to the next brand.

## 8. What the material allows

Ask the printer for the process and the board before you draw thin things. The strictest limit of the two applies.
`design-os-brand limits WORD` shows each number and the claims behind it. The printer's own number replaces it, in `printer_limits`,
under the name without the material and the process: `bleed`, not `bleed-coated-board`. Any other name is refused.
