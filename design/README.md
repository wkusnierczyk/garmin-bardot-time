# BarDot digits

Design document for the digits of a watch face. Each digit is built from two elements, a **bar** (the stem) and a **dot**. The name is the construction: bar + dot.

![The ten digits in the Geometric style](images/digits.svg)

Status: design exploration. The digit structure is settled. Style, lean and spacing are explored in the [interactive mock](mock/index.html). The watch face draws five of the [saved designs](#saved-designs), which the wearer chooses among in its [settings](../docs/settings.md).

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
- [Settings format](#settings-format)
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

For a clock this is harmless as long as **hours always have two digits**. Checked over all hours and minutes, the only clash is 18 with an unpadded 6. For numbers of varying length, such as steps or heart rate, clashes are common, so the gap between digits must be clearly larger than the gap inside a digit.

Two widths are supported:

- **Monotype.** Every digit gets the same slot, with the bar, or the dots of 0 and 8, in the centre column. The time does not shift as minutes change.
- **Variable width.** Each digit takes the width it needs, with a constant gap between digits.

**On the watch** every design is spaced by the digits themselves, whatever width it was saved with (#21). In slots of equal width the empty sides of the narrow digits make the gaps look uneven, as around the 3 in 23:59. So every gap is measured ink to ink:

- The gap between two digits is set per design, clearly wider than the space inside a digit: 1.5 or 2 times it, and a size of its own for Notation, whose dots touch the stem.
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

The Arabic, Hebrew, Hangul, Chinese, Devanagari and Mongolian styles borrow stroke shapes. They are interpretations, not authentic calligraphy, and should be reviewed by people who write those scripts before release.

Some shapes already carry meaning elsewhere:

- The Hebrew letters vav and yod, used here as bar and dot, also stand for 6 and 10.
- Early Hangul vowels were built from a vertical line and a dot, so the Geometric style resembles them.
- Maya numerals use a dot for one and a bar for five. Read that way, 7 looks like 6 and 8 looks like 3.

## Saved designs

20 named designs, exported from the mock on 2026-12-22.

![The saved designs](images/saved-designs.svg)

| Design | Bar | Dot | Lean | Stem to dot | Width |
|---|---|---|---|---|---|
| [Broad nib slanted](settings/broad-nib-slanted.json) | Pen | Pen | equal, 10° right | equal distance, digit 5 corrected | variable |
| [Broad nib slanted inverted](settings/broad-nib-slanted-inverted.json) | Pen | Pen | equal, 10° right | equal distance, digit 5 corrected | variable |
| [Brush invert-slanted](settings/brush-invert-slanted.json) | Brush | Brush | equal, 10° left | equal space | monotype |
| [Dry brush Smear](settings/dry-brush-smear.json) | Brush | Brush | equal, 10° right | equal space | monotype |
| [Geometric](settings/geometric.json) | Straight | Disc | upright | equal space | monotype |
| [Geometric pebble slanted](settings/geometric-pebble-slanted.json) | Straight | Pebble | equal, 11° right | equal space, digit 5 corrected | monotype |
| [Hangul](settings/hangul.json) | Hangul | Short stroke | upright | equal space | monotype |
| [Mongolian SemiCondensed](settings/mongolian-semicondensed.json) | Mongolian | Pebble | equal, 5° right | equal distance, digits 2, 3, 4, 5, 6, 7, 9 corrected | monotype |
| [Notation](settings/notation.json) | Straight | Pebble | upright | equal space | monotype |
| [Notation slanted](settings/notation-slanted.json) | Straight | Brush | equal, 10° right | equal space | monotype |
| [Notation twigs](settings/notation-twigs.json) | Straight | Teardrop | equal, 10° right | equal space | monotype |
| [Pen and brush](settings/pen-and-brush.json) | Pen | Brush | equal, 5° right | equal space, digit 5 corrected | monotype |
| [Pen and pebble](settings/pen-and-pebble.json) | Pen | Pebble | equal, 5° right | equal space, digit 5 corrected | monotype |
| [Rounded BigDot](settings/rounded-bigdot.json) | Round ends | Disc | upright | equal distance | variable |
| [Rounded Robotic](settings/rounded-robotic.json) | Straight | Square | upright | equal space | monotype |
| [Roundish](settings/roundish.json) | Rounded corners | Rounded square | equal, 10° right | equal distance | monotype |
| [Roundish upright](settings/roundish-upright.json) | Rounded corners | Rounded square | upright | equal distance | variable |
| [Soft waist Toolbox](settings/soft-waist-toolbox.json) | Round ends | Ring | upright | equal distance | variable |
| [Stickies](settings/stickies.json) | Rounded corners | Rounded square | equal, 10° right | equal space | monotype |
| [Waisted slanted](settings/waisted-slanted.json) | Straight | Disc | equal, 3° right | equal distance, digit 4 corrected | monotype |

19 of them place hours and minutes in one line; Roundish upright stacks them. 13 use equal lean, 7 are upright, and none use balance.

## Settings format

Each file in [settings](settings) holds one design: its `name`, the `style` it started from, the time it was `saved`, and the complete `settings`.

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

## Open questions

- **Default lean.** Decided (#17): Lite has no lean setting, and its designs keep the lean they were saved with. In Premium, equal lean at a small angle, about 10° to the right.
- **Watch setting.** Decided (#2, #17): Lite offers Geometric, Notation, Rounded Robotic, Roundish upright and Waisted slanted, the default; Premium all 20, with lean as a setting of its own. The colours are a setting apart from the design: a theme goes with any design, so the colours saved with a design are the mock's alone. The settings as built are in [Settings](../docs/settings.md).
- **Small screens.** Settled, but for the look on the watches themselves. The face supports 68 products, AMOLED and 64-colour MIP, round and rectangular, from 260 px up ([Devices](devices.md#what-was-decided)). The font tool places every dot and stem on whole pixels, so where a design leaves white between the dots of 8, or between a dot and its stem, at least one clean pixel of it stays, on every screen ([Whole pixels](../docs/fonts.md#whole-pixels)). On the mock-up at real size (#4), all five Lite designs were readable on both reference screens, the epix Pro 47 mm (416 x 416) and the fenix 7X (280 x 280, 64 colours) (owner, 2026-12-23). Still open is how they look on the watches: the mock and the simulator only approximate the screens, the coarse edges in the fenix's few colours above all ([Rendering](rendering.md#edges)). Dry brush Smear, not one of the five, keeps its bristles at 280 px only as broken streaks in the simulator.
- **Rendering.** Bitmap fonts made from the designs, or drawing the shapes in code. Measured in [Rendering](rendering.md), which recommends fonts drawn from the mock's geometry, one per design and resolution, and weighs the alternatives if lean becomes a setting (Premium only, #17).
