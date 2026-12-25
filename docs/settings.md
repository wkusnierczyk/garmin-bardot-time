# Settings

What you can change about BarDot Time, where, and what each choice looks like. Premium has Lite's
settings, with eleven more designs and four more themes, and four of its own: three of the stacked time, and one for
a watch set to 12 hours.

## Contents

- [Where to change them](#where-to-change-them)
- [Design](#design)
- [Layout](#layout)
- [Theme](#theme)
- [Stacked colours](#stacked-colours), Premium
- [Stacked alignment](#stacked-alignment), Premium
- [Stacked size](#stacked-size), Premium
- [12 or 24 hours](#12-or-24-hours), and the AM/PM bars
- [Always-on](#always-on)
- [About](#about)

## Where to change them

- **On the phone:** in the Connect IQ app, on the watch face's page, *Settings*.
- **On the watch:** in the face's *Customize* menu, where you pick the watch face. Each row is a
  setting with its value under it; selecting it goes to the next value, and after the last, back to the
  first. *Design* opens [a list](#the-list-on-the-watch) instead.

Both change the same settings, so a change made on one shows on the other, and on the face at once. A
face installed over USB rather than from the store has its settings on the watch alone.

| Setting | Edition | Values | Default |
|:--|:--|:--|:--|
| Design | Lite, Premium | Abacus, Notation, Bricks, Cushion, Hourglass; in Premium also Bristle, Brush, Hook, Nib, Pebble, Pennant, Quill, Spanner, Sway, Tempo, Twig | Hourglass |
| Layout | Lite, Premium | One line, Stacked | One line |
| Theme | Lite, Premium | Orange, Ice, Meadow, Dusk, Paper; in Premium also Sun, Leaf, Ember, Lavender | Orange |
| Stacked colours | Premium | By row, By column | By row |
| Stacked alignment | Premium | Centre line, Columns | Centre line |
| Stacked size | Premium | As in one line, Largest | As in one line |
| AM/PM bars | Premium | Side by side, One above the other, Under the time | Side by side |

Premium is an app of its own, beside Lite: it starts at these defaults, whatever was chosen in Lite.

Lite always draws by the defaults of Premium's own settings. Its menu on the watch lists these four
too, in the same places, with the value Lite uses marked as Premium's, such as *By row · Premium*: selecting
one does nothing. Its list of the designs has Premium's too, marked in the same way. The phone lists only what can be changed there. The three of the stacked time matter only while the
layout is stacked; in one line they change nothing, but are kept, and show again when you go back to stacked. In the
same way the *AM/PM bars* matter only while the watch is set to 12 hours.

## Design

How the bars and dots are drawn. The digits themselves are the same in every design
([The ten digits](../design/README.md#the-ten-digits)), and a design has no colours of its own: they
come from the [theme](#theme).

| Design | Looks |
|:--|:--|
| Abacus | straight bars and round dots |
| Notation | thin bars and tilted, oval dots, like notes on their stems |
| Bricks | thick, straight bars and square dots |
| Cushion | bars narrow in the middle, and square dots with rounded corners |
| Hourglass | bars narrower in the middle and round dots, leaning slightly to the right |

| Abacus | Notation | Bricks | Cushion | Hourglass |
|:-:|:-:|:-:|:-:|:-:|
| ![12:34 in Abacus](img/screen-design-abacus.png) | ![12:34 in Notation](img/screen-design-notation.png) | ![12:34 in Bricks](img/screen-design-bricks.png) | ![12:34 in Cushion](img/screen-design-cushion.png) | ![12:34 in Hourglass](img/screen-design-hourglass.png) |

Premium has eleven more, after these five:

| Design | Looks |
|:--|:--|
| Bristle | broad strokes of a brush running dry, leaning to the right |
| Brush | strokes of a full brush, leaning to the left |
| Hook | bars with a crown at the head and a tail that sweeps to the right at the foot, and tilted, oval dots that touch them, leaning slightly to the right |
| Nib | bars drawn with a flat pen and tilted, oval dots, leaning slightly to the right |
| Pebble | straight bars and tilted, oval dots, leaning to the right |
| Pennant | curved bars and diamond dots, drawn with a flat pen, leaning to the right |
| Quill | as Pennant, with the pen held at another angle |
| Spanner | bars with round ends, narrower in the middle, and rings in place of dots |
| Sway | bars narrow in the middle, and square dots with rounded corners, leaning to the right |
| Tempo | thin bars and brushed dots that touch them, leaning to the right |
| Twig | thin bars with leaves in place of dots, leaning to the right |

### The list on the watch

Select on *Design* opens a list of the designs, each with its name and a picture of its 9. The one in use says
*In use*, and the list opens on it. Select on another uses it at once and goes back to the settings; back leaves
the design as it was.

Lite's list has its own five first, then Premium's eleven, with *Premium* under their names: selecting one of
those does nothing.

## Layout

- **One line:** the hours and the minutes side by side, across the middle of the screen, with a wider gap
  between them than between two digits.
- **Stacked:** the hours above the minutes, with the same digits. In both rows the left digits end, and the
  right digits start, at one vertical line, and the whole time is centred on the screen. Premium can
  [align](#stacked-alignment) and [size](#stacked-size) them otherwise.

| One line | Stacked |
|:-:|:-:|
| ![12:34 in one line](img/screen-design-hourglass.png) | ![12 above 34](img/screen-layout-stacked.png) |

In both, the gaps between digits side by side do not depend on the digits, and the time is centred again each
minute, so it moves when a digit changes to a wider or a narrower one.

## Theme

Two digit colours and a background. Any theme goes with any design, and changing the one leaves the
other as it is. In one line, the hours take the first colour and the minutes the second.

| Theme | First colour | Second colour | Background | Notes |
|:--|:--|:--|:--|:--|
| Orange | white `#FFFFFF` | orange `#FF5500` | black `#000000` | |
| Ice | white `#FFFFFF` | sky blue `#00AAFF` | black `#000000` | |
| Meadow | yellow `#FFFF00` | green `#00AA00` | black `#000000` | |
| Dusk | amber `#FFAA00` | red `#FF0000` | black `#000000` | warm and dim, for the dark |
| Paper | black `#000000` | blue `#0055FF` | white `#FFFFFF` | like print: best on a watch whose screen reflects daylight; on an AMOLED screen it lights every pixel, which uses more battery |

| Orange | Ice | Meadow | Dusk | Paper |
|:-:|:-:|:-:|:-:|:-:|
| ![12:34, white and orange on black](img/screen-design-hourglass.png) | ![12:34, white and sky blue on black](img/screen-theme-ice.png) | ![12:34, yellow and green on black](img/screen-theme-meadow.png) | ![12:34, amber and red on black](img/screen-theme-dusk.png) | ![12:34, black and blue on white](img/screen-theme-paper.png) |

Premium has four more, after these five:

| Theme | First colour | Second colour | Background | Notes |
|:--|:--|:--|:--|:--|
| Sun | white `#FFFFFF` | amber `#FFAA00` | black `#000000` | the brightest of all in always-on |
| Leaf | white `#FFFFFF` | green `#00AA00` | black `#000000` | |
| Ember | red `#FF0000` | light grey `#AAAAAA` | black `#000000` | dim, for the dark |
| Lavender | lavender `#AAAAFF` | violet `#AA55FF` | black `#000000` | |

| Sun | Leaf | Ember | Lavender |
|:-:|:-:|:-:|:-:|
| ![12:34, white and amber on black](img/screen-theme-sun.png) | ![12:34, white and green on black](img/screen-theme-leaf.png) | ![12:34, red and light grey on black](img/screen-theme-ember.png) | ![12:34, lavender and violet on black](img/screen-theme-lavender.png) |

Lite does not list these four, neither on the phone nor on the watch.

The colours are the same on every watch: they are chosen from the 64 that a memory-in-pixel (MIP) screen,
such as the fēnix 7X's, can show, so nothing shifts there. In each theme but three one colour is at least twice as
bright as the other, so the two can be told apart by brightness alone. The three are Sun, whose white is
1.9 times as bright as its amber, Ember, whose grey is 1.7 times as bright as its red, and Lavender, whose lavender is
1.8 times as bright as its violet: there the hue tells them apart too.

## Stacked colours

Premium only. Which digits take which of the theme's two colours in the stacked layout:

- **By row:** the hours in the first colour, the minutes in the second, as in one line.
- **By column:** the tens of both rows in the first colour, the ones in the second.

## Stacked alignment

Premium only. How the two rows stand above each other:

- **Centre line:** in both rows the left digits end, and the right digits start, at one vertical line. The
  gap between them is always the same, and the whole time moves a little when a digit changes to a wider or
  a narrower one.
- **Columns:** the bars stand above each other, those of the left digits and those of the right ones, and
  never move. A 0 and an 8, which have no bar, have their dots there. The gap between two digits then
  depends on which they are: a 1 leaves more room beside it than a 4.

## Stacked size

Premium only. How large the stacked digits are:

- **As in one line:** the digits of the one-line time.
- **Largest:** as large as every time of day fits the screen, 1.2 to 1.7 times as high as in one
  line on a round screen, and up to 2.2 times on a rectangular one, depending on the design. On a rectangular
  screen the time keeps the margins of the one-line time, 6 % on each side, and the same above and below. In some
  designs the digits in columns are a little larger than those on the centre line.

A watch set to 12 hours needs room for the bars that say am or pm, so there the largest digits are smaller:
by 5 to 11 % on a round screen, and by 17 to 27 % on a rectangular one, depending on the design. That is 1.05 to 1.5
times as high as in one line on a round screen, and 1.1 to 1.7 times on a rectangular one. Their two rows are a little
closer too.

## 12 or 24 hours

Not a setting of the face, but of the watch, and the face follows it at once.

- **24 hours:** the hours always have two digits, 07:05 and 19:05.
- **12 hours:** the hours have no leading 0, 7:05 for both, and two small bars say which half of the day it is. **The first
  bar is am, the second pm.** The one that holds has the colour of the hours, and the other is grey. Midnight is 12:00 am, and
  noon 12:00 pm.

The bars are the design's own, a little under half as high as its digits. The grey is `#555555` on black and
`#AAAAAA` on white. With the digits coloured [by column](#stacked-colours), the bar that holds has the first of the
two colours.

### AM/PM bars

Premium only: where the bars are. Lite has them side by side.

| Value | In one line | Stacked |
|:--|:--|:--|
| Side by side | after the minutes, at the foot of the digits | after the hours, at their foot |
| One above the other | after the minutes, am at the top | after the hours, am at the top |
| Under the time | side by side in the middle, under the time | side by side in the middle, under the minutes |

| Side by side | One above the other | Under the time |
|:-:|:-:|:-:|
| ![7:05 pm: after the digits two small bars, the first grey and the second white](img/screen-bars-side-by-side.png) | ![7:05 pm: the two small bars above each other, the lower one white](img/screen-bars-one-above-the-other.png) | ![7:05 pm: the two small bars under the time, the second white](img/screen-bars-under-the-time.png) |

The time and the bars are centred together, but in one line with the bars under it: there the time stays in the middle. On a round
screen the largest digits are off that, by which they can be larger: by up to 10 px to the side and 17 px down. So is Twig, stacked in the
size of one line with the bars under it, by up to 8 px. In columns the bars stand still, as the digits' own do.

The bars never come nearer to the edge of the screen than 2 % of its width, 8 px on a 416 px screen.

## Always-on

Not a setting of the face, but of the watch: whether an AMOLED screen stays on while your wrist is down. If it
does, the face shows the time all along, in your design, layout and colours. When it is off, or in sleep mode if
the watch turns the screen off there, the face shows nothing.

| Awake | Always-on |
|:-:|:-:|
| ![12:34 awake](img/screen-design-hourglass.png) | ![12:34 in always-on: the same, dimmer](img/screen-always-on.png) |

- **The digits stay exactly where they are awake**, so nothing moves when you raise your wrist: they only get
  brighter. So do the bars that say am or pm on a watch set to 12 hours.
- **Every second pixel is black**, in a pattern as fine as the screen itself, so the digits look dimmer rather than
  dotted. The black and the lit pixels swap each minute, so that no pixel is lit two minutes in a row. This is
  what protects the screen from burn-in.
- **In Premium's Largest size only every third pixel is lit**, since so large a time lights more of the screen, and
  in Bricks on a rectangular watch every fourth. They take turns each minute too. So the largest digits are
  dimmer in always-on than those of one line.
- **The background is always black.** The themes on black keep their colours. In **Paper**, whose own background is
  white, the black digits turn white and the blue ones a lighter blue, `#55AAFF`.
- **A setting changed meanwhile**, on the phone, shows there too.

A memory-in-pixel (MIP) screen, such as the fēnix 7X's, is always on and cannot burn in: it shows the whole face,
wrist up or down.

## About

The last row of the watch's menu is not a setting: it opens a page with the version installed on the watch
and its build, the first seven digits of the commit it was made from. The phone shows the store's latest
version, which may be newer than the watch's.
