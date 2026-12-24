using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


(:test)
class LayoutTest {

    // A made-up font: digits 40 high, a digit gap of 10, hours and minutes 15 apart, stacked 8 to
    // the common line and 20 between the rows. leads and spans are in 1/4096 of a pixel; the others
    // of its digits are as wide as their ink.
    static function font(widths as Array<Number>, leads as Array<Number>, spans as Array<Number>) as Array<Number> {
        var m = [40, 10, 15, 8, 20] as Array<Number>;
        m.addAll(widths);
        m.addAll(leads);
        m.addAll(spans);
        return m;
    }

    static function upright() as Array<Number> {
        var widths = [20, 8, 30, 30, 30, 30, 30, 30, 20, 30] as Array<Number>;
        var spans = [] as Array<Number>;
        for (var i = 0; i < 10; i++) {
            spans.add(widths[i] * Layout.SUBPIXELS);
        }
        return font(widths, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] as Array<Number>, spans);
    }

    (:test)
    static function inOneLineTheHoursAndMinutesAreFurtherApartThanTheDigits(logger as Test.Logger) as Boolean {
        // 1 2 : 3 0 -> 8 + 30 + 30 + 20 = 88, and the gaps 10 + 15 + 10: 123 wide on 200, so from
        // 38.5, each digit rounded up from its half.
        var at = Layout.place(Layout.LINE, 200, 100, upright(), [1, 2, 3, 0], new [8] as Array<Number>);
        assertPlaces(at, [39, 30, 57, 30, 102, 30, 142, 30]);
        return true;
    }

    // A leaning design: the gaps are between the boxes' sides, which are not the ink's edges, and
    // each digit is rounded by itself.
    (:test)
    static function aLeaningDigitIsPlacedByItsBox(logger as Test.Logger) as Boolean {
        // 1 is 20 wide, its box 20.5 from its left edge; 2 is 30 wide, its box 30 from 1.25 left of
        // it. 1 2 : 1 2 -> 101 and the gaps 35: 136 wide on 200, so the boxes start at 32, 62.5,
        // 107.5 and 138, and the 2s 1.25 further on.
        var widths = [20, 20, 30, 30, 30, 30, 30, 30, 20, 30] as Array<Number>;
        var leads = [0, 0, -5120, 0, 0, 0, 0, 0, 0, 0] as Array<Number>;
        var spans = [0, 83968, 122880, 0, 0, 0, 0, 0, 0, 0] as Array<Number>;
        var at = Layout.place(Layout.LINE, 200, 100, font(widths, leads, spans), [1, 2, 1, 2], new [8] as Array<Number>);
        assertPlaces(at, [32, 30, 64, 30, 108, 30, 139, 30]);
        return true;
    }

    (:test)
    static function stackedBothRowsShareOneLineAndTheirBoxIsCentred(logger as Test.Logger) as Boolean {
        // 1 2 over 0 0: the tens at most 20 wide and the ones 30, so the box around them, 66 wide,
        // starts at 67; the tens end at 87 and the ones start at 103, 8 from the line at 95. Two
        // rows of 40, 20 apart: 100 high.
        var at = Layout.place(Layout.STACKED, 200, 200, upright(), [1, 2, 0, 0], new [8] as Array<Number>);
        assertPlaces(at, [79, 50, 103, 50, 67, 110, 103, 110]);
        return true;
    }

    // A rectangle's width and height are taken apart: the same digits, on the Venu Sq 2's screen.
    (:test)
    static function onARectangleTheTimeIsCentredInWidthAndHeight(logger as Test.Logger) as Boolean {
        var at = Layout.place(Layout.LINE, 320, 360, upright(), [1, 2, 3, 0], new [8] as Array<Number>);
        assertPlaces(at, [99, 160, 117, 160, 162, 160, 202, 160]);
        at = Layout.place(Layout.STACKED, 320, 360, upright(), [1, 2, 0, 0], new [8] as Array<Number>);
        assertPlaces(at, [139, 130, 163, 130, 127, 190, 163, 190]);
        return true;
    }

    // A corner of the rectangle is on it, and off a round screen of the same size.
    (:test)
    static function aBoxIsOnARectangleUpToItsEdges(logger as Test.Logger) as Boolean {
        Test.assert(Layout.onScreen(false, 0, 0, 320, 360, 320, 360));
        Test.assert(!Layout.onScreen(false, -1, 0, 320, 360, 320, 360));
        Test.assert(!Layout.onScreen(false, 0, -1, 320, 360, 320, 360));
        Test.assert(!Layout.onScreen(false, 0, 0, 321, 360, 320, 360));
        Test.assert(!Layout.onScreen(false, 0, 0, 320, 361, 320, 360));
        Test.assert(Layout.onScreen(false, 0, 0, 40, 40, 400, 400));
        Test.assert(!Layout.onScreen(true, 0, 0, 40, 40, 400, 400));
        return true;
    }

    (:test)
    static function aBoxIsInsideTheCircleOnlyWithAllItsCorners(logger as Test.Logger) as Boolean {
        Test.assert(Layout.insideCircle(100, 100, 300, 300, 400));
        Test.assert(Layout.insideCircle(1, 199, 399, 201, 400));
        // A corner 141 px from the centre in each axis is 199.4 px from it, inside; 142 px, 200.8.
        Test.assert(Layout.insideCircle(59, 59, 341, 341, 400));
        Test.assert(!Layout.insideCircle(58, 58, 342, 342, 400));
        Test.assert(!Layout.insideCircle(-1, 199, 200, 201, 400));
        return true;
    }

    // From here on the fonts are this product's own, and its screen: every design at each of the
    // 1,440 times.

    // Every digit's ink -- its advance is no wider -- with the pixel the simulator draws a glyph
    // lower, is on the screen: a round one's circle, or a rectangle's edges.
    (:test)
    static function theWholeTimeIsOnTheScreenAtEveryTime(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var width = settings.screenWidth;
        var height = settings.screenHeight;
        var round = settings.screenShape == System.SCREEN_SHAPE_ROUND;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            var name = Designs.NAMES[design] as String;
            var m = Fonts.metrics(design);
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                for (var time = 0; time < 1440; time++) {
                    var digits = TimeText.digits(time / 60, time % 60, true);
                    Layout.place(layout, width, height, m, digits, at);
                    for (var i = 0; i < 4; i++) {
                        var x0 = at[2 * i];
                        var y0 = at[2 * i + 1];
                        var x1 = x0 + Layout.width(m, digits[i]);
                        var y1 = y0 + m[Layout.HEIGHT] + 1;
                        if (!Layout.onScreen(round, x0, y0, x1, y1, width, height)) {
                            Test.assertMessage(false, name + ", layout " + layout + " at " + digits + ": digit " + i
                                + " off the screen, " + [x0, y0, x1, y1]);
                        }
                    }
                }
            }
            logger.debug(name + ": every time on the " + width + " x " + height + " screen");
        }
        return true;
    }

    // In one line every gap is the digit gap, and the one between the hours and the minutes 1.5 of
    // it, whatever the digits; the time is centred, and the widest takes at most 88 % of the width.
    // An upright design's gaps are whole pixels, ink to ink. A leaning one's are between its boxes,
    // each placed to the nearest pixel, so a gap can be a pixel off at most.
    (:test)
    static function inOneLineTheGapsAreEqualAndTheTimeIsCentred(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var width = settings.screenWidth;
        var one = Layout.SUBPIXELS;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            var name = Designs.NAMES[design] as String;
            var m = Fonts.metrics(design);
            var leaning = leans(m);
            var widest = 0;
            for (var time = 0; time < 1440; time++) {
                var digits = TimeText.digits(time / 60, time % 60, true);
                Layout.place(Layout.LINE, width, settings.screenHeight, m, digits, at);
                for (var i = 0; i < 3; i++) {
                    var gap = i == 1 ? m[Layout.HOURS_TO_MINUTES] : m[Layout.GAP];
                    var off = leaning
                        ? left(m, at, digits, i + 1) - right(m, at, digits, i) - gap * one
                        : (at[2 * i + 2] - at[2 * i] - Layout.width(m, digits[i]) - gap) * one;
                    if (off.abs() > (leaning ? one : 0)) {
                        Test.assertMessage(false, name + " at " + digits + ": the gap after digit " + i + " is "
                            + off + " / " + one + " px off " + gap);
                    }
                }
                var start = left(m, at, digits, 0);
                var end = right(m, at, digits, 3);
                // Half a pixel off the centre is a pixel between the two sides; and a hair of rounding.
                if ((start + end - width * one).abs() > one + 2) {
                    Test.assertMessage(false, name + " at " + digits + ": from " + start + " to " + end + ", not centred");
                }
                widest = end - start > widest ? end - start : widest;
            }
            // Each end is rounded to its pixel, so up to one pixel more than the tool's own sum.
            Test.assertMessage(widest <= width * one / 100 * 88 + 2 * one,
                name + ": the widest time takes " + widest / one + " of " + width + " px");
        }
        return true;
    }

    // Stacked, the tens of both rows end, and the ones start, at one line, the same way off it; the
    // box around the four digits is centred on the screen, to half a pixel.
    (:test)
    static function stackedTheRowsShareTheLineAndTheBoxIsCentred(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var width = settings.screenWidth;
        var height = settings.screenHeight;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            var name = Designs.NAMES[design] as String;
            var m = Fonts.metrics(design);
            for (var time = 0; time < 1440; time++) {
                var digits = TimeText.digits(time / 60, time % 60, true);
                Layout.place(Layout.STACKED, width, height, m, digits, at);
                var tens = at[0] + Layout.width(m, digits[0]);
                var ones = at[2];
                var start = at[0] < at[4] ? at[0] : at[4];
                var hours = at[2] + Layout.width(m, digits[1]);
                var minutes = at[6] + Layout.width(m, digits[3]);
                var end = hours > minutes ? hours : minutes;
                if (tens != at[4] + Layout.width(m, digits[2]) || ones != at[6] || ones - tens != 2 * m[Layout.TO_LINE]
                        || (start + end - width).abs() > 1) {
                    Test.assertMessage(false, name + " at " + digits + ": " + at);
                }
            }
            // The rows stand still.
            var bottom = at[5] + m[Layout.HEIGHT];
            Test.assertMessage(at[1] == at[3] && at[5] == at[7], name + ": two rows");
            Test.assertEqualMessage(at[5] - at[1] - m[Layout.HEIGHT], m[Layout.BETWEEN_ROWS], name + ": between the rows");
            Test.assertMessage((at[1] + bottom - height).abs() <= 1, name + ": centred from top to bottom");
        }
        return true;
    }

    // The gaps are 1.5, 0.75 and 2 digit gaps, to the nearest pixel, halves up (issue #21).
    (:test)
    static function theOtherGapsFollowTheDigitGap(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            var name = Designs.NAMES[design] as String;
            var m = Fonts.metrics(design);
            var gap = m[Layout.GAP];
            Test.assertMessage(gap > 0, name + ": a digit gap");
            Test.assertEqualMessage(m[Layout.HOURS_TO_MINUTES], (3 * gap + 1) / 2, name + ": hours to minutes");
            Test.assertEqualMessage(m[Layout.TO_LINE], (3 * gap + 2) / 4, name + ": to the common line");
            Test.assertEqualMessage(m[Layout.BETWEEN_ROWS], 2 * gap, name + ": between the rows");
        }
        return true;
    }

    // No two digits touch side by side, any of the ten after any other, in one line or stacked: at
    // least two clear pixels between their ink boxes, or in one line, where a leaning digit's head may be
    // above the next one's foot, between their leaning boxes. tools/make-fonts.py checks the same pairs
    // on the pixels it draws.
    (:test)
    static function noPairOfDigitsTouches(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            var m = Fonts.metrics(design);
            var leaning = leans(m);
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                for (var a = 0; a < 10; a++) {
                    for (var b = 0; b < 10; b++) {
                        var digits = [a, b, a, b] as Array<Number>;
                        Layout.place(layout, settings.screenWidth, settings.screenHeight, m, digits, at);
                        var hours = at[2] - at[0] - Layout.width(m, a);
                        var minutes = at[6] - at[4] - Layout.width(m, a);
                        if (leaning && layout == Layout.LINE) {
                            hours = (left(m, at, digits, 1) - right(m, at, digits, 0)) / Layout.SUBPIXELS;
                            minutes = (left(m, at, digits, 3) - right(m, at, digits, 2)) / Layout.SUBPIXELS;
                        }
                        if (hours < 2 || minutes < 2) {
                            Test.assertMessage(false, Designs.NAMES[design] + ", layout " + layout + ": " + a + " and " + b
                                + " are " + hours + " and " + minutes + " px apart");
                        }
                    }
                }
            }
        }
        return true;
    }

    // Whether the font is of a design that leans: an upright one's boxes start at their ink.
    static function leans(m as Array<Number>) as Boolean {
        for (var digit = 0; digit < 10; digit++) {
            if (m[Layout.LEADS + digit] != 0) {
                return true;
            }
        }
        return false;
    }

    // The sides of digit i's box, in SUBPIXELS, where `at` places it.
    static function left(m as Array<Number>, at as Array<Number>, digits as Array<Number>, i as Number) as Number {
        return at[2 * i] * Layout.SUBPIXELS + m[Layout.LEADS + digits[i]];
    }

    static function right(m as Array<Number>, at as Array<Number>, digits as Array<Number>, i as Number) as Number {
        return left(m, at, digits, i) + m[Layout.SPANS + digits[i]];
    }

    static function assertPlaces(got as Array<Number>, want as Array<Number>) as Void {
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqualMessage(got[i], want[i], "coordinate " + i + " of " + got);
        }
    }

}
