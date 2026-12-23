using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


(:test)
class LayoutTest {

    // [height, gap, rows, inside, apart, advances of 0 to 9]: a made-up variable-width font.
    static const METRICS = [40, 10, 6, 3, 10, 20, 8, 30, 30, 30, 30, 30, 30, 20, 30];

    (:test)
    static function inOneLineTheDigitsAreSpacedByTheGapAndCentred(logger as Test.Logger) as Boolean {
        // 1 2 : 3 0 -> 8 + 30 + 30 + 20 = 88, three gaps 30: 118 wide on 200.
        var at = Layout.place(Layout.LINE, 200, 100, METRICS, [1, 2, 3, 0], new [8] as Array<Number>);
        assertPlaces(at, [41, 30, 59, 30, 99, 30, 139, 30]);
        return true;
    }

    (:test)
    static function stackedEachPairIsCentredOnItsRow(logger as Test.Logger) as Boolean {
        // Hours 1 2: 8 + 10 + 30 = 48; minutes 0 0: 20 + 10 + 20 = 50. Two rows of 40, 6
        // apart: 86 high, centred on 200.
        var at = Layout.place(Layout.STACKED, 200, 200, METRICS, [1, 2, 0, 0], new [8] as Array<Number>);
        assertPlaces(at, [76, 57, 94, 57, 75, 103, 105, 103]);
        return true;
    }

    // A rectangle's width and height are taken apart: the same digits, on the Venu Sq 2's screen.
    (:test)
    static function onARectangleTheTimeIsCentredInWidthAndHeight(logger as Test.Logger) as Boolean {
        var at = Layout.place(Layout.LINE, 320, 360, METRICS, [1, 2, 3, 0], new [8] as Array<Number>);
        assertPlaces(at, [101, 160, 119, 160, 159, 160, 199, 160]);
        at = Layout.place(Layout.STACKED, 320, 360, METRICS, [1, 2, 0, 0], new [8] as Array<Number>);
        assertPlaces(at, [136, 137, 154, 137, 135, 183, 165, 183]);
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

    // Every design and layout, on this product's screen: for each of the 1,440 times, every
    // digit's box -- its advance, which holds all its ink, and its height and the
    // pixel the simulator draws a glyph lower -- is on the screen: a round one's circle, or a
    // rectangle's edges.
    (:test)
    static function theWholeTimeIsOnTheScreenAtEveryTime(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var width = settings.screenWidth;
        var height = settings.screenHeight;
        var round = settings.screenShape == System.SCREEN_SHAPE_ROUND;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                var name = Designs.fontName(design, layout);
                var m = Fonts.metrics(design, layout);
                for (var hour = 0; hour < 24; hour++) {
                    for (var minute = 0; minute < 60; minute++) {
                        var digits = TimeText.digits(hour, minute, true);
                        Layout.place(layout, width, height, m, digits, at);
                        for (var i = 0; i < 4; i++) {
                            var x0 = at[2 * i];
                            var y0 = at[2 * i + 1];
                            var x1 = at[2 * i] + Layout.advance(m, digits[i]);
                            var y1 = y0 + m[Layout.HEIGHT] + 1;
                            if (!Layout.onScreen(round, x0, y0, x1, y1, width, height)) {
                                Test.assertMessage(false, name + ": digit " + i + " of "
                                    + hour + ":" + minute + " is off the screen at " + at);
                            }
                        }
                    }
                }
                logger.debug(name + ": every time on the " + width + " x " + height + " screen");
            }
        }
        return true;
    }

    // The gap between digits clearly larger than the white inside one (issue #4), as this
    // screen's FontMetrics records it: the ink of two digits side by side at least twice the
    // widest white between a dot and its stem. The measuring is tools/make-fonts.py's, on the
    // outlines, which also checks the rule unrounded; this holds the integers the face is given
    // to it, so a hand-edited or stale metrics.json fails here.
    (:test)
    static function digitsAreFurtherApartThanTheWhiteInsideOne(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                var m = Fonts.metrics(design, layout);
                Test.assertMessage(m[Layout.APART] >= 2 * m[Layout.INSIDE] && m[Layout.APART] > m[Layout.INSIDE],
                    Designs.fontName(design, layout) + ": digits " + m[Layout.APART] + " apart, "
                    + m[Layout.INSIDE] + " inside");
            }
        }
        return true;
    }

    static function assertPlaces(got as Array<Number>, want as Array<Number>) as Void {
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqualMessage(got[i], want[i], "coordinate " + i + " of " + got);
        }
    }

}
