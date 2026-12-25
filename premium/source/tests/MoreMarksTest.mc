import Toybox.Lang;

using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;


// Premium's places for a 12-hour watch's am and pm bars (#51), and its largest digits there.
(:test)
class MoreMarksTest {

    // One above the other and under the time, by hand, with LayoutTest's digits and a bar 4 wide and 18 high, on 200
    // by 200; and in columns, whose lines of stems are 60 px apart, 30 on either side of the middle.
    (:test)
    static function eachPlaceHasItsOwnNumbers(logger as Test.Logger) as Boolean {
        var m = LayoutTest.upright();
        m.add(60);
        m.addAll([-40, -34, -55, -34, -56, -57, -45, -34, -40, -46] as Array<Number>);
        m.addAll([4, 18, 1, 101, 102, 2, 103, 104, 11, 70, 79, 9, 16, 15, 4, 12, 11, 5, 61, 60, -8, 4, 60, 118, 14] as Array<Number>);
        Test.assertEqual(m.size(), Marks.START + MoreMarks.FIELDS);
        var digits = TimeText.digits(7, 5, false);      // LayoutTest's 7 and 5 are 30 wide, its 0 is 20
        var above = Marks.ONE_ABOVE_THE_OTHER;
        var under = Marks.UNDER_THE_TIME;
        // In one line 105 wide from 47.5, 9 to the left: it ends at 144.
        assertPlaces(m, Layout.LINE, above, digits, [39, 80, 39, 80, 84, 80, 114, 80, 160, 80, 159, 102]);
        assertPlaces(m, Layout.STACKED, above, digits, [83, 50, 99, 50, 63, 110, 99, 110, 141, 50, 140, 72]);
        // The columns' digits by their numbers from the middle, less 5 and less 11.
        assertPlaces(m, Columns.LAYOUT, above, digits, [121, 50, 121, 50, 55, 110, 98, 110, 156, 50, 155, 72]);
        assertPlaces(m, Columns.LAYOUT, Marks.SIDE_BY_SIDE, digits, [115, 50, 115, 50, 49, 110, 92, 110, 159, 72, 168, 72]);
        // Under it the time stays in the middle in one line, and goes 14 up stacked.
        assertPlaces(m, Layout.LINE, under, digits, [48, 80, 48, 80, 93, 80, 123, 80, 92, 140, 104, 140]);
        assertPlaces(m, Layout.STACKED, under, digits, [87, 36, 103, 36, 67, 96, 103, 96, 92, 154, 104, 154]);
        assertPlaces(m, Columns.LAYOUT, under, digits, [126, 36, 126, 36, 60, 96, 103, 96, 92, 154, 104, 154]);
        return true;
    }

    static function assertPlaces(m as Array<Number>, layout as Number, marks as Number, digits as Array<Number>,
                                 want as Array<Number>) as Void {
        SettingsTest.assertSame(Marks.place(layout, marks, 200, 200, m, digits, new [12] as Array<Number>), want);
    }

    // On this product's screen: each digit and both bars, at each of the 720 times, in every design, in one line,
    // and in both alignments and both sizes. A test for each place, so that none runs too long.
    (:test)
    static function sideBySideEverythingIsOnTheScreen(logger as Test.Logger) as Boolean {
        return onScreen(Marks.SIDE_BY_SIDE);
    }

    (:test)
    static function oneAboveTheOtherEverythingIsOnTheScreen(logger as Test.Logger) as Boolean {
        return onScreen(Marks.ONE_ABOVE_THE_OTHER);
    }

    (:test)
    static function underTheTimeEverythingIsOnTheScreen(logger as Test.Logger) as Boolean {
        return onScreen(Marks.UNDER_THE_TIME);
    }

    static function onScreen(marks as Number) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            var m = Fonts.metrics(design);
            Test.assertEqual(m.size(), Marks.START + MoreMarks.FIELDS);
            for (var layout = Layout.LINE; layout <= Columns.LAYOUT; layout++) {
                MarksTest.assertOnScreen(layout, marks, m, Designs.NAMES[design] + ", place " + marks + ", layout " + layout);
            }
            m = Fonts.metrics(Largest.font12(design));
            for (var layout = Layout.STACKED; layout <= Columns.LAYOUT; layout++) {
                MarksTest.assertOnScreen(layout, marks, m, Designs.NAMES[design] + ", largest, place " + marks + ", layout " + layout);
            }
        }
        return true;
    }

    // A 12-hour watch's largest digits: the same font whatever the alignment, larger than one line's and smaller
    // than a 24-hour watch's, and as high and wide as its metrics say, the small bar too.
    (:test)
    static function aTwelveHourWatchHasLargestDigitsOfItsOwn(logger as Test.Logger) as Boolean {
        var bitmap = Graphics.createBufferedBitmap({:width => 1, :height => 1}).get() as Graphics.BufferedBitmap;
        var dc = bitmap.getDc();
        for (var design = 0; design < Designs.COUNT; design++) {
            var settings = StackedTest.stacked(design, StackedOptions.COLUMNS, StackedOptions.LARGEST);
            var number = settings.font12;
            Test.assertEqual(number, StackedTest.stacked(design, StackedOptions.CENTRE_LINE, StackedOptions.LARGEST).font12);
            Test.assertEqual(StackedTest.stacked(design, StackedOptions.COLUMNS, StackedOptions.AS_IN_ONE_LINE).font12, design);
            var name = Largest.name(number);
            Test.assertEqual(name, Designs.NAMES[design] + "Largest12");
            Test.assertEqual(number % Designs.COUNT, design);
            var font = Fonts.load(number);
            var m = Fonts.metrics(number);
            logger.debug(name + ": " + m[Layout.HEIGHT] + " px");
            Test.assertEqualMessage(m.size(), Marks.START + MoreMarks.FIELDS, name + ": its numbers");
            Test.assertEqualMessage(Graphics.getFontHeight(font), m[Layout.HEIGHT], name + ": the height");
            Test.assertMessage(m[Layout.HEIGHT] > Fonts.metrics(design)[Layout.HEIGHT], name + ": larger");
            Test.assertMessage(m[Layout.HEIGHT] < Fonts.metrics(settings.font)[Layout.HEIGHT], name + ": smaller");
            for (var digit = 0; digit < 10; digit++) {
                Test.assertEqualMessage(dc.getTextWidthInPixels(digit.toString(), font), Layout.width(m, digit), name + ": " + digit);
            }
            Test.assertEqualMessage(dc.getTextWidthInPixels(":", font), m[Marks.START + Marks.WIDTH], name + ": the small bar");
        }
        return true;
    }

    // What the face draws, written out for two screens as in MarksTest: the hour and the minute, the design, the
    // layout, the alignment, the size and the bars' place, as they are stored.
    static const CASES = [
        [9, 59, 4, 0, 0, 0, 1], [22, 0, 4, 0, 0, 0, 2], [0, 0, 2, 1, 0, 0, 1], [9, 59, 15, 1, 1, 0, 2],
        [21, 59, 6, 1, 1, 0, 0], [10, 0, 10, 1, 0, 1, 0], [12, 0, 4, 1, 1, 1, 1], [9, 59, 1, 1, 0, 1, 2]
    ] as Array<Array<Number>>;
    static const ON_416 = [
        [83, 166, 154, 166, 248, 166, 322, 166, 320, 212],
        [134, 166, 172, 166, 218, 166, 256, 166, 191, 280, 214, 280],
        [137, 113, 173, 113, 135, 216, 173, 216, 271, 113, 271, 161],
        [219, 37, 104, 190, 219, 190, 194, 333, 208, 333],
        [187, 112, 92, 221, 187, 221, 295, 158, 318, 158],
        [129, 77, 194, 77, 132, 221, 194, 221, 247, 142, 272, 142],
        [103, 73, 203, 73, 104, 224, 239, 224, 337, 73, 334, 138],
        [239, 31, 122, 190, 239, 190, 197, 343, 215, 343]
    ] as Array<Array<Number>>;
    static const ON_280 = [
        [57, 112, 104, 112, 166, 112, 216, 112, 215, 143],
        [91, 112, 117, 112, 147, 112, 172, 112, 129, 188, 144, 188],
        [92, 75, 116, 75, 90, 145, 116, 145, 182, 75, 182, 108],
        [147, 26, 70, 130, 147, 130, 130, 227, 140, 227],
        [127, 76, 64, 148, 127, 148, 198, 107, 213, 107],
        [87, 52, 129, 52, 89, 148, 129, 148, 164, 95, 181, 95],
        [68, 49, 136, 49, 69, 151, 161, 151, 227, 49, 225, 92],
        [161, 20, 83, 127, 161, 127, 132, 230, 145, 230]
    ] as Array<Array<Number>>;

    // From the stored settings to the places; in Dusk by column, whose first colour the bar that holds takes. The
    // same settings on a 24-hour watch draw what they do with any other place of the bars.
    (:test)
    static function theStoredPlaceIsTheOneDrawn(logger as Test.Logger) as Boolean {
        if (StackedTest.switchedToLite(logger)) {
            return true;
        }
        var width = System.getDeviceSettings().screenWidth;
        var stored = new StoredSettings();
        var got = [] as Array<FaceRecorder>;
        var full = [] as Array<String>;
        for (var i = 0; i < CASES.size(); i++) {
            var c = CASES[i];
            for (var j = 0; j < 2; j++) {
                StoredSettings.write([c[2], c[3], Themes.DUSK, StackedOptions.BY_COLUMN, c[4], c[5], j == 0 ? c[6] : (c[6] + 1) % 3]);
                var face = new Face(Settings.read());
                if (j == 0) {
                    got.add(MarksTest.draw(face, c[0], c[1]));
                }
                full.add(new DrawingRow().of(face).toString());
            }
        }
        stored.restore();
        for (var i = 0; i < CASES.size(); i++) {
            var pm = CASES[i][0] >= 12;
            var n = got[i].colours.size();
            Test.assertEqual(got[i].colours[n - 2] as Number, pm ? 0x555555 : 0xFFAA00);
            Test.assertEqual(got[i].colours[n - 1] as Number, pm ? 0xFFAA00 : 0x555555);
            Test.assertEqualMessage(full[2 * i], full[2 * i + 1], "24 hours, row " + i);
            if (width == 416 || width == 280) {
                SettingsTest.assertSame(got[i].places, width == 416 ? ON_416[i] : ON_280[i]);
            }
        }
        return true;
    }

    // With the largest digits a change of the watch's hours loads the other font, and keeps no other.
    (:test)
    static function aChangeOfTheWatchsHoursChangesTheLargestFont(logger as Test.Logger) as Boolean {
        var settings = StackedTest.stacked(Designs.ABACUS, StackedOptions.CENTRE_LINE, StackedOptions.LARGEST);
        var face = new ClockedFace(settings);
        var full = Graphics.getFontHeight(FaceTest.update(face).fonts[0]);
        var old = (FaceTest.update(face).fonts[0] as Object).weak();
        face.twentyFour = false;
        var twelve = Graphics.getFontHeight(FaceTest.update(face).fonts[0]);
        var held = old.stillAlive();
        face.twentyFour = true;
        var again = Graphics.getFontHeight(FaceTest.update(face).fonts[0]);
        SettingsTest.assertSame([full, twelve, again], [Fonts.metrics(settings.font)[Layout.HEIGHT],
            Fonts.metrics(settings.font12)[Layout.HEIGHT], full]);
        Test.assertMessage(!held, "the font before is still held");
        return true;
    }

    // The names of the setting and its values, as the wearer reads them; the numbers are what is stored.
    (:test)
    static function theThreePlacesByName(logger as Test.Logger) as Boolean {
        if (StackedTest.switchedToLite(logger)) {
            return true;
        }
        var want = ["Side by side", "One above the other", "Under the time"];
        var labels = Options.labels("amPmBars");
        Test.assertEqual(labels.size(), want.size());
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(Application.loadResource(labels[i]) as String, want[i]);
        }
        SettingsTest.assertSame([Marks.SIDE_BY_SIDE, Marks.ONE_ABOVE_THE_OTHER, Marks.UNDER_THE_TIME], [0, 1, 2]);
        return true;
    }

}


// The same in always-on, on AMOLED products alone.
(:test, :amoled)
class MoreMarksMeshTest {

    (:test)
    static function theBarsStayInPlaceUnderTheMeshInEveryPlace(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var marks = 0; marks < 3; marks++) {
                for (var i = 0; i < 4; i++) {
                    var settings = StackedOptions.settings(design, i == 0 ? Layout.LINE : Layout.STACKED, Themes.PAPER, StackedOptions.BY_ROW,
                        i == 2 ? StackedOptions.COLUMNS : StackedOptions.CENTRE_LINE, i == 3 ? StackedOptions.LARGEST : StackedOptions.AS_IN_ONE_LINE);
                    settings.marks = marks;
                    MarksMeshTest.check(settings, settings.font12, Largest.name(settings.font12) + ", place " + marks + ", layout " + settings.layout);
                }
            }
        }
        return true;
    }

}
