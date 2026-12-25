# BarDot digits

Design document for the digits of a watch face. Each digit is built from two elements, a **bar** (the stem) and a **dot**. The name is the construction: bar + dot.

![The ten digits in the Geometric style](images/digits.svg)

Status: the digit structure is settled, and so is what the watch face shows ([What was decided](#what-was-decided)): 16 of the [saved designs](#saved-designs) in Premium, five of them in Lite, which the wearer chooses among in its [settings](../docs/settings.md). The [interactive mock](mock/index.html) is where other styles, leans and spacings are explored.

How the digits are drawn on the watch is weighed in [Rendering](rendering.md): bitmap fonts, or shapes drawn in code.

Which watches the face supports, AMOLED or MIP, round or rectangular, and down to which screen size, was decided in [Devices](devices.md).

The scope is the time display of the BarDot Time watch face. A general-purpose font based on the same idea may follow later, as a separate project.

## Contents

- [Principle](#principle)
- [The ten digits](#the-ten-digits)
- [Reading and ambiguity](#reading-and-ambiguity)
- [Geometry](#geometry)
- [Space between stem and dots](#space-between-stem-and-dots)
- [Lean and balance](#lean-and-balance)
- [Styles](#styles)
- [Saved designs](#saved-designs)
- [Legibility](#legibility)
- [Settings format](#settings-format)
- [What was decided](#what-was-decided)
- [Open questions](#open-questions)

## Principle

The bar is the spine of a digit. The dots mark where the strokes of the familiar digit stick out from that spine, at the top, middle or bottom, to its left or right. A 7 has one stroke at the top left, a 3 has three on the left, a 6 has three on the right.

The digits can therefore be worked out, not only memorised. Two digits have no spine:

- **0** is a single dot, the most natural and logical form in this system.
- **8** is three dots, one for each of its horizontal strokes.

And **1** is a lone bar: all spine, no strokes.

The structure is fixed. A style may change how bars and dots are drawn, spaced and leaned, but never which ones a digit has.

## The ten digits

| Digit | Bar | Dots left | Dots right |
|---|---|---|---|
| 0 | no | one dot, middle, no side | |
| 1 | yes | | |
| 2 | yes | top | bottom |
| 3 | yes | top, middle, bottom | |
| 4 | yes | top, middle | middle |
| 5 | yes | bottom | top |
| 6 | yes | | top, middle, bottom |
| 7 | yes | top | |
| 8 | no | three dots, top, middle, bottom, no side | |
| 9 | yes | top, middle | |

2 and 5 are mirror images, and so are 3 and 6.

An early version gave 1 a dot at the middle left. It was dropped because it differed from 7 only by the height of one dot.

7, 9 and 3 have one, two and three dots on the left. What tells them apart is mostly the empty space left below the dots, so large dots help. The limit is 8: its dots must stay visibly separate, or it starts to look like the bar of 1.

## Reading and ambiguity

With variable-width digits, some numbers contain the same bars and dots in the same order. Only the space between digits tells them apart.

| Number | Same sequence as |
|---|---|
| 18 | 6 |
| 81 | 3 |
| 90 | 4 |
| 13 | 61 |
| 38 | 86 |

For a clock the rule is that **hours always have two digits**, as minutes do. Then no hour shares its sequence with another hour, nor a minute with another minute, and colour or the row tells hours from minutes. Without the rule there would be one clash, 18 with an unpadded 6. **On a 12-hour watch the rule is not needed**, since 18 does not occur there: its hours are 1 to 12, without a leading 0, and no two of them share a sequence (#51). At a glance, though, an 18 can still look like a 6 ([Legibility](#legibility)). For numbers of varying length, such as steps or heart rate, clashes are common, so the gap between digits must be clearly larger than the gap inside a digit.

Two widths are supported:

- **Monotype.** Every digit gets the same slot, with the bar, or the dots of 0 and 8, in the centre column. The time does not shift as minutes change.
- **Variable width.** Each digit takes the width it needs, with a constant gap between digits.

**On the watch** every design is spaced by the digits themselves, whatever width it was saved with (#21). In slots of equal width the empty sides of the narrow digits make the gaps look uneven, as around the 3 in 23:59. So every gap is measured ink to ink:

- The gap between two digits is set per design, clearly wider than the space inside a digit: 2 times it (#36), and a size of its own for Notation, whose dots touch the stem.
- In one line, hours and minutes are 1.5 of those gaps apart, so that they read as two groups.
- Stacked, the digits are the ones of one line. The tens end and the ones start at one vertical line, 1.5 gaps between them, and the rows are 2 gaps apart.
- The time is centred each minute, so it moves when a digit changes to one of another width.

The price is the clash in the table above: at these gaps 18 is told from 6 in one line by the width of a gap alone. The figures are in [The digits' fonts](../docs/fonts.md#spacing). The mock still spaces a design as it was saved, by `space` and `s`.

## Geometry

All values are in design units. A digit is 92 units high, and a style scales as a whole.

- Dots sit on three rows: top, middle and bottom. The top and bottom dots are flush with the ends of the bar.
- With dot size `d`, the row centres are at `d/2`, `46` and `92 - d/2` from the top.
- With bar width `w` and gap `g`, the dot columns are centred `w/2 + g + d/2` to the left and right of the bar's centre.
- A monotype slot is `w + 2g + 2d` wide. Digits are separated by `s`.
- With a headline (Devanagari style), a stroke runs above the digits and the dot rows move down to make room.

The stem has the same height in every digit of a style.

## Space between stem and dots

There are two modes, set for all digits or for single ones:

- **Equal distance.** The gap `g` stays the same, whatever the shapes. A leaning dot moves with its row.
- **Equal space.** The amount of white between dot and stem stays the same. This matters for asymmetric stems, where a barb or a curve intrudes on one side.

Equal space is measured row by row, over the height of the dot, as the average horizontal distance between the edges of dot and stem. The target is the average over the four dots of an upright 2 and 5 in the same style. A dot never comes closer than 1.5 units or 35% of `g`, whichever is larger. If `g` is 0, the dots touch the stem.

On top of either mode, **each dot can be corrected by hand**, up to 15 units closer or further, in steps of 0.5.

## Lean and balance

![Four ways to lean the digits](images/lean.svg)

There are three modes:

- **Upright.** No lean, apart from an optional general slant.
- **Equal lean.** Every digit leans by the same angle. 0 is unaffected, since a single dot cannot lean.
- **Balanced.** Each digit leans until its weight rests on its foot.

In the last two modes the digit is not rotated. The stem is sheared and the dots slide sideways, so the foot stays flat on the baseline, heights do not change, and dots keep their shape.

### Balance rule

A digit is balanced when its centre of weight stands directly above the middle of its foot. Weight is inked area, so it depends on the bar width, the dot size and the actual shapes of a style.

| Digit | Foot |
|---|---|
| 2, 5, 6 | bottom of the stem and bottom dot together |
| 3, 4, 7, 9 | bottom of the stem |
| 1, 8 | in balance when upright, so their lean is a free choice, 10° by default |
| 0 | none |

In the Geometric style this gives:

| Digit | 2 | 3 | 4 | 5 | 6 | 7 | 9 |
|---|---|---|---|---|---|---|---|
| Lean | 22° right | 17° right | 5° right | 22° left | 4° right | 7° right | 12° right |

Spacing and lean are solved together, because moving a dot also moves the weight.

### The case of 5

Balance makes every digit lean right except 5, which leans left as the mirror image of 2. In some calligraphic styles 4, 6 or 7 also tip slightly left. There are three options:

- **Lean left.** Pure balance, which keeps 2 and 5 as mirror images.
- **Lean right, dots resized.** 5 stands on its stem alone. Its upper right dot shrinks, to no less than 40% of its area, and if needed the lower left dot grows, to at most 135%, until the digit balances with a lean of up to 6°. Other digits that tip left are treated the same way, up to 3°.
- **Lean right, off balance.** Same angle as 1 and 8.

## Styles

A style is a starting point: a bar shape, a dot shape and matching values. Each can then be adjusted freely.

![All styles in their original setting](images/styles.svg)

| Style | Bar | Dot | Idea |
|---|---|---|---|
| Geometric | Straight | Disc | Straight bars and plain discs. The earliest Korean vowels were built from the same two parts. |
| Rounded square | Rounded corners | Rounded square | Bars and squares with the same rounded corners. |
| Waisted | Straight | Disc | Bars that narrow in the middle and flare at the ends. |
| Broad nib | Pen | Pen | A flat pen held at one fixed angle. |
| Brush | Brush | Brush | A loaded brush, pressing and lifting. |
| Pen and brush | Pen | Brush | Crisp pen bars beside soft brushed dots. |
| Pen and pebble | Pen | Pebble | Pen bars with softened, tilted dots in place of perfect discs. |
| Notation | Straight | Pebble | Note heads on stems, as in printed music. |
| Twig | Straight | Teardrop | A thin stem with leaves that start from their pointed end and open upward on both sides. |
| Arabic | Alif | Arabic dot | The bar follows the letter alif: a small barb at the head and a foot bending to the lower left. The dots are the rhombic dots of the reed pen. |
| Hebrew | Vav | Yod | The bar follows the letter vav, heavy at the head and narrowing down the leg. The dots follow yod, the smallest letter. |
| Hangul | Hangul | Short stroke | Dots become short strokes joined to the stem, as in the modern Korean vowels. |
| Chinese | Needle | Teardrop | The bar is the vertical stroke that ends like a hanging needle. The dots are the teardrop dot stroke. |
| Devanagari | Pen | Pen | The pen angle is reversed, and each pair of digits hangs from a shared headline like a word. |
| Mongolian | Mongolian | Pebble | The bar is the vertical backbone, with a crown at the top and a sweeping tail. |
| Rounded | Round ends | Disc | Bars with fully rounded ends, so bar and dot belong to one family. |
| Soft waist | Round ends | Disc | Rounded ends and a narrower middle. |
| Outline | Outline | Ring | Drawn as contours only. |
| Dry brush | Brush | Brush | The same brush running out of ink. |

Dots can also be flipped sideways, upside down or both, and the dots right of the stem can mirror those on the left. The Twig style relies on this.

### Notes on the script styles

The Arabic, Hebrew, Hangul, Chinese, Devanagari and Mongolian styles borrow stroke shapes. They are interpretations, not authentic calligraphy, and are not meant to be: the digits only have to read as digits, so a design with such a stroke needs no review by people who write the script (#16). Two designs of the watch face have a shape drawn after a script's own stroke, both in Premium: Hook, whose bar is the Mongolian style's, and Twig, whose leaves are the Chinese style's teardrop. The pen's strokes and the pebble, which script styles use too, are general shapes.

Some shapes already carry meaning elsewhere:

- The Hebrew letters vav and yod, used here as bar and dot, also stand for 6 and 10.
- Early Hangul vowels were built from a vertical line and a dot, so the Geometric style resembles them.
- Maya numerals use a dot for one and a bar for five. Read that way, 7 looks like 6 and 8 looks like 3.

## Saved designs

20 named designs, exported from the mock on 2026-12-22 and renamed since ([Former names](#former-names)). Both editions of the watch face offer five: Abacus, Bricks, Cushion, Hourglass and Notation. Premium offers eleven more (#31): Bristle, Brush, Hook, Nib, Pebble, Pennant, Quill, Spanner, Sway, Tempo and Twig. Ink and Pin may follow later (#38). Hangul and Stickies are in neither.

![The saved designs](images/saved-designs.svg)

| Design | Bar | Dot | Lean | Stem to dot | Width |
|---|---|---|---|---|---|
| [Abacus](settings/abacus.json) | Straight | Disc | upright | equal space | monotype |
| [Bricks](settings/bricks.json) | Straight | Square | upright | equal space | monotype |
| [Bristle](settings/bristle.json) | Brush | Brush | equal, 10° right | equal space | monotype |
| [Brush](settings/brush.json) | Brush | Brush | equal, 10° left | equal space | monotype |
| [Cushion](settings/cushion.json) | Rounded corners | Rounded square | upright | equal distance | variable |
| [Hangul](settings/hangul.json) | Hangul | Short stroke | upright | equal space | monotype |
| [Hook](settings/hook.json) | Mongolian | Pebble | equal, 5° right | equal distance, digits 2, 3, 4, 5, 6, 7, 9 corrected | monotype |
| [Hourglass](settings/hourglass.json) | Straight | Disc | equal, 3° right | equal distance, digit 4 corrected | monotype |
| [Ink](settings/ink.json) | Pen | Brush | equal, 5° right | equal space, digit 5 corrected | monotype |
| [Nib](settings/nib.json) | Pen | Pebble | equal, 5° right | equal space, digit 5 corrected | monotype |
| [Notation](settings/notation.json) | Straight | Pebble | upright | equal space | monotype |
| [Pebble](settings/pebble.json) | Straight | Pebble | equal, 11° right | equal space, digit 5 corrected | monotype |
| [Pennant](settings/pennant.json) | Pen | Pen | equal, 10° right | equal distance, digit 5 corrected | variable |
| [Pin](settings/pin.json) | Round ends | Disc | upright | equal distance | variable |
| [Quill](settings/quill.json) | Pen | Pen | equal, 10° right | equal distance, digit 5 corrected | variable |
| [Spanner](settings/spanner.json) | Round ends | Ring | upright | equal distance | variable |
| [Stickies](settings/stickies.json) | Rounded corners | Rounded square | equal, 10° right | equal space | monotype |
| [Sway](settings/sway.json) | Rounded corners | Rounded square | equal, 10° right | equal distance | monotype |
| [Tempo](settings/tempo.json) | Straight | Brush | equal, 10° right | equal space | monotype |
| [Twig](settings/twig.json) | Straight | Teardrop | equal, 10° right | equal space | monotype |

19 of them place hours and minutes in one line; Cushion stacks them. 13 use equal lean, 7 are upright, and none use balance.

A design is not a [style](#styles), though some share a name: Brush, Hangul, Notation and Twig are both, and Pebble is also a dot. Twig, for one, was made from the Notation style.

### Former names

Older issues and pull requests use these. Hangul, Notation and Stickies kept their names.

| Design | Until 2026-12-23 |
|---|---|
| Abacus | Geometric |
| Bricks | Rounded Robotic |
| Bristle | Dry brush Smear |
| Brush | Brush invert-slanted |
| Cushion | Roundish upright |
| Hook | Mongolian SemiCondensed |
| Hourglass | Waisted slanted |
| Ink | Pen and brush |
| Nib | Pen and pebble |
| Pebble | Geometric pebble slanted |
| Pennant | Broad nib slanted inverted |
| Pin | Rounded BigDot |
| Quill | Broad nib slanted |
| Spanner | Soft waist Toolbox |
| Sway | Roundish |
| Tempo | Notation slanted |
| Twig | Notation twigs |

## Legibility

Of the designs in the watch face, only the five that both editions have were checked. **Premium's eleven own designs were not looked at in this way**, neither on a mock-up at real size nor on a watch; what is known of them is measured alone: no two digits touch, every time fits, and between the dots of 8 at least one clean pixel stays. The narrowest white is between a dot and its stem: 1 px in Quill on every screen and in Sway on all but the 466 x 466 and the 448 x 486, 1 px on the smaller screens in Bristle, Brush, Nib, Pebble and Pennant, and in Bristle's 4 at 260 x 260 not one wholly clean pixel ([The fonts as drawn](../docs/fonts.md#the-fonts-as-drawn)).

All five are readable on both reference screens, in one line and stacked (#4, checked on 2026-12-23):

| Design | epix Pro (Gen 2) 47 mm: 416 x 416, AMOLED | fēnix 7X: 280 x 280, MIP, 64 colours |
|---|---|---|
| Abacus | readable; digits 94 px high, 8 px between the dots of 8 | readable; 63 px, 6 px |
| Bricks | readable; 87 px, 3 px | readable; 60 px, 2 px |
| Cushion | readable; 75 px, 2 px | readable; 50 px, 2 px |
| Hourglass | readable; 84 px, 7 px | readable; 56 px, 5 px |
| Notation | readable; 116 px, 7 px | readable; 80 px, 5 px |

**How it was looked at.** On a mock-up, by eye: each dial drawn at its screen's own resolution and shown at the watch's real size, the fēnix's in its 64 colours. The digits to look hardest at were 7, 9 and 3, which have one, two and three dots on the left, and 8, whose dots must stay apart or it reads as 1. The mock-up still had the mock's sizes and spacing. The pixels in the table are those of the [fonts](../docs/fonts.md#the-fonts-as-drawn) the watch draws now, whose gaps were picked afterwards on a second mock-up, drawn pixel by pixel as the watch does (#21), and then widened in Cushion and Hourglass (#36), whose digits became 2 or 3 px lower; the check was not repeated at that size. How they look on a real watch is still open ([Open questions](#open-questions)).

**Colour by column** (the tens in one colour, the ones in the other) helps where the digits of the two rows line up, and confuses where they do not.

**A known limit: 18 resembles a 6.** Both are a bar and three dots, so at a glance 18:16 can be read as 6 and 16, though by rule it cannot be, since hours and minutes always have two digits on a 24-hour watch, and a 12-hour one shows no 18 ([Reading and ambiguity](#reading-and-ambiguity)). With gaps measured ink to ink, only the width of one gap tells them apart: in Bricks at 416 px, 8 px between the 1 and the 8, against 4 px between the bar and the dots of a 6; in Notation, whose dots touch the bar in a 6, 10 px against none.

## Settings format

Each file in [settings](settings) holds one design: its `name`, the `style` it started from, the time it was `saved`, and the complete `settings`. The mock cannot import these files yet, and a design saved in the mock stays in that browser.

| Key | Meaning | Values |
|---|---|---|
| `dot` | dot shape | `disc` Disc, `ring` Ring, `square` Square, `rsq` Rounded square, `pen` Pen, `brush` Brush, `pebble` Pebble, `nuqta` Arabic dot, `yod` Yod, `dian` Teardrop, `tick` Short stroke |
| `bar` | bar shape | `round` Straight, `rrect` Rounded corners, `pill` Round ends, `outline` Outline, `pen` Pen, `brush` Brush, `alif` Alif, `vav` Vav, `needle` Needle, `hangul` Hangul, `mongol` Mongolian |
| `d` | dot size | 14 to 30 |
| `w` | bar width | 4 to 28 |
| `g` | gap between stem and dot | 0 to 14 |
| `s` | gap between digits, in the mock; the watch has [its own](../docs/fonts.md#spacing) | 4 to 40 |
| `slant` | general slant, upright mode only | -15 to 15° |
| `angle` | pen angle | -50 to 60° |
| `bend` | stroke curve | 0 to 100 |
| `taper` | brush pressure | 0 to 100 |
| `rough` | rough edges | 0 to 100 |
| `dry` | dry bristles | 0 to 100 |
| `line` | line weight of outlines | 2 to 9 |
| `waist` | narrowing in the middle of the bar | 0 to 100 |
| `corner` | corner rounding, shared by bar and dot | 0 to 100% |
| `head` | headline thickness, 0 for none | 0 to 14 |
| `turn` | flip all dots | `no`, `h` sideways, `v` upside down, `hv` both |
| `mirror` | mirror the dots right of the stem | `no`, `yes` |
| `seed` | variation of hand-drawn irregularities | integer |
| `space` | digit width, in the mock alone | `mono`, `var` |
| `stand` | lean mode | `up`, `even` equal lean, `bal` balanced |
| `even` | angle for equal lean, positive is right | -20 to 20° |
| `lean` | strength of the balanced lean | 0 to 100% |
| `free` | lean of 1 and 8 when balanced | 0 to 20° |
| `five` | how balance treats 5 | `bal` left, `vary` right with resized dots, `right` right and off balance |
| `kd` | spacing mode, one letter per digit from 0 to 9 | `a` equal space, `d` equal distance |
| `fix` | corrections by digit, one number per dot, left dots first, top to bottom | -15 to 15, positive is away from the stem |
| `ch`, `cm`, `cb` | colours of hours, minutes and face | hex |
| `lay` | layout of hours and minutes | `stack`, `line` |

Designs saved before a setting existed do not have its key. The defaults are `turn` `no`, `mirror` `no` and `corner` 50.

## What was decided

For the first release, 0.1.0:

- **Designs** (#2, #17, #31). Five in both editions: Abacus, Notation, Bricks, Cushion and Hourglass, in the order the settings list them. Premium has eleven more, after those in the alphabet's order: Bristle, Brush, Hook, Nib, Pebble, Pennant, Quill, Spanner, Sway, Tempo and Twig. A number stored for a design is the same design in both.
- **The default design** is Hourglass (#2).
- **Lean** (#2, #17). Lite has no lean setting: each design keeps the lean it was saved with, Hourglass 3° to the right and the other four upright. So does Premium for now: of its own, Spanner is upright, Brush leans 10° to the left, and the others 5 to 11° to the right. It is to get lean as a setting, of any angle, by default equal lean of about 10° to the right.
- **Settings** (#17, #22, #51). Lite and Premium: the design, the layout (one line or stacked) and the theme, with more designs and themes in Premium. Premium alone: the stacked time's colours (by row or by column), alignment (centre line or columns) and size (as in one line, or the largest that fits), and where the bars of am and pm are. [Settings](../docs/settings.md) describes them.
- **12 hours** (#51). On a watch set to 12 hours the hours have no leading 0, and two small bars, the design's own, say am (the first) or pm (the second): the one that holds has the hours' colour, the other is grey. Lite has them side by side after the time; Premium also one above the other, or under the time.
- **Colours** (#2, #46, #52). A theme goes with any design, so the colours saved with a design are the mock's alone. Five themes are in both editions: Orange, Ice, Meadow, Dusk and Paper. Premium has four more, all on black: Sun, white and amber; Leaf, white and green; Ember, red and light grey; and Lavender, lavender and violet. A number stored for a theme is the same theme in both, but Lite does not name Premium's four. In Sun, Ember and Lavender the two colours are closer in brightness than the 2 to 1 that the other themes keep, and differ by their hue. Colour by column is for the stacked layout only, and Premium's.
- **Spacing and alignment** (#21). Gaps are measured ink to ink, with a digit gap per design; the stacked rows share a centre line, and Premium can line them up in columns instead ([Reading and ambiguity](#reading-and-ambiguity), [Spacing](../docs/fonts.md#spacing)).
- **Screens** (#5, #18). 68 watches, AMOLED and 64-colour MIP, round and rectangular, from 260 px up ([Devices](devices.md#what-was-decided)). Where a design leaves white between two parts of a digit, at least one clean pixel of it stays on every screen, with one exception among Premium's own designs, the 4 of Bristle at 260 x 260 ([Whole pixels](../docs/fonts.md#whole-pixels)).
- **Legibility** (#4). The five designs of both editions are readable on both reference screens, on a mock-up at real size ([Legibility](#legibility)).
- **Script styles** (#2, #31). Hook and Twig, two of Premium's, have a shape drawn after a script's stroke ([script styles](#notes-on-the-script-styles)). They need not resemble the scripts, so they are released without a review by people who write them (#16).
- **Rendering** (#3). Bitmap fonts made from the mock's geometry, one per design and resolution ([Rendering](rendering.md)).

## Open questions

- **How the face looks and wears on real watches.** The mock and the simulator only approximate the screens. To look at:
  - the coarse edges in the fēnix's 64 colours, on a screen that reflects light ([Rendering](rendering.md#edges));
  - 18:16 in one line, the known limit above;
  - the thin bars of am and pm in Notation and Twig, the grey one above all, on the smaller screens;
  - whether the designs stay readable at a glance, in daylight and in the dark, and in always-on.
