import Toybox.Lang;

using Toybox.Application.Properties;
using Toybox.System;
using Toybox.Test;


// A 12-hour watch's time (#51): without the leading 0, and with the am and pm bars beside it, as both editions
// have them. Premium's other places for the bars are in MoreMarksTest.
(:test)
class MarksTest {

    // The bars' numbers after a made-up font's own: a bar 4 wide and 18 high, then for one line and stacked how far
    // left the time goes and where the two bars start. Premium's come after the columns'.
    static function font(numbers as Array<Number>) as Array<Number> {
        var m = LayoutTest.upright();
        while (m.size() < Marks.START) {
            m.add(0);
        }
        m.addAll(numbers);
        return m;
    }

    // By hand, on 200 by 200, with LayoutTest's digits: 40 high, 1 is 8 wide, 0 is 20 and the others are 30.
    (:test)
    static function theBarsStandAfterTheTimeAtItsFoot(logger as Test.Logger) as Boolean {
        var m = font([4, 18, 16, 15, 24, 14, 12, 21]);
        Test.assertEqual(m.size(), Marks.START + Marks.FIELDS);
        var out = new [12] as Array<Number>;
        // 7:05 am: 30 + 20 + 30, and the gaps 15 + 10: 105 wide, from 47.5, and all of it 16 to the left. The 5
        // ends at 137, and the bars start 15 and 24 further on; the digits' foot is at 120, so they start at 102.
        assertRow(place(Layout.LINE, m, TimeText.digits(7, 5, false), out), [32, 80, 32, 80, 77, 80, 107, 80, 152, 102, 161, 102]);
        // 7 over 05: no tens in the first row, so 20, 8, 8 and 30: 66 wide from 67, and 14 to the left. The place of the
        // tens that are not there is where they would end.
        assertRow(place(Layout.STACKED, m, TimeText.digits(7, 5, false), out), [73, 50, 89, 50, 53, 110, 89, 110, 131, 72, 140, 72]);
        // 11 over 14: the 4 is the wider of the two ones, so the bars are counted from it.
        assertRow(place(Layout.STACKED, m, TimeText.digits(23, 14, false), out), [59, 50, 83, 50, 59, 110, 83, 110, 125, 72, 134, 72]);
        // With a 24-hour watch's four digits, what Layout has, and nothing of the bars.
        out = [0, 0, 0, 0, 0, 0, 0, 0, -1, -1, -1, -1] as Array<Number>;
        assertRow(place(Layout.LINE, m, TimeText.digits(23, 14, true), out).slice(8, null) as Array<Number>, [-1, -1, -1, -1]);
        assertRow(out.slice(0, 8) as Array<Number>, Layout.place(Layout.LINE, 200, 200, m, [2, 3, 1, 4], new [8] as Array<Number>));
        return true;
    }

    static function place(layout as Number, m as Array<Number>, digits as Array<Number>, out as Array<Number>) as Array<Number> {
        return Marks.place(layout, Marks.SIDE_BY_SIDE, 200, 200, m, digits, out);
    }

    // On this product's screen, in every design and both layouts, each digit and both bars at each of the 720
    // times, with the pixel the simulator draws a glyph lower.
    (:test)
    static function theWholeTimeIsOnTheScreenWithTheBars(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            var m = Fonts.metrics(design);
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                assertOnScreen(layout, Marks.SIDE_BY_SIDE, m, (Designs.NAMES[design] as String) + ", layout " + layout);
            }
        }
        return true;
    }

    static function assertOnScreen(layout as Number, marks as Number, m as Array<Number>, name as String) as Void {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var height = screen.screenHeight;
        var round = screen.screenShape == System.SCREEN_SHAPE_ROUND;
        var at = new [12] as Array<Number>;
        for (var time = 60; time < 780; time++) {
            var digits = TimeText.digits(time / 60, time % 60, false);
            Marks.place(layout, marks, width, height, m, digits, at);
            for (var i = digits[0] == TimeText.NONE ? 1 : 0; i < 6; i++) {
                var wide = i < 4 ? Layout.width(m, digits[i]) : m[Marks.START + Marks.WIDTH];
                var high = i < 4 ? m[Layout.HEIGHT] : m[Marks.START + Marks.HEIGHT];
                if (!Layout.onScreen(round, at[2 * i], at[2 * i + 1], at[2 * i] + wide, at[2 * i + 1] + high + 1, width, height)) {
                    Test.assertMessage(false, name + " at " + digits + ": part " + i + " off the screen, " + at);
                }
            }
        }
    }

    // What the face draws at midnight, at 9:59 and the minute after, at noon, and at 9:59 pm, written out for two
    // screens, the epix Pro (Gen 2) 47 mm's (416) and the fenix 7X's (280): the places of the digits, then of the
    // am and of the pm bar. In one line in Hourglass, and stacked in Cushion.
    static const TIMES = [[0, 0], [9, 59], [10, 0], [12, 0], [21, 59]] as Array<Array<Number>>;
    static const TEXTS = ["1200::", "959::", "1000::", "1200::", "959::"];
    static const ON_416 = [
        [79, 166, 119, 166, 217, 166, 256, 166, 302, 212, 325, 212],
        [73, 166, 144, 166, 238, 166, 310, 212, 333, 212],
        [106, 166, 144, 166, 190, 166, 228, 166, 274, 212, 297, 212],
        [118, 116, 163, 116, 114, 225, 163, 225, 270, 157, 293, 157],
        [204, 116, 102, 225, 204, 225, 282, 157, 305, 157]
    ] as Array<Array<Number>>;
    static const ON_280 = [
        [54, 112, 81, 112, 146, 112, 171, 112, 202, 143, 217, 143],
        [50, 112, 97, 112, 159, 112, 208, 143, 223, 143],
        [72, 112, 98, 112, 128, 112, 153, 112, 184, 143, 199, 143],
        [79, 78, 109, 78, 76, 152, 109, 152, 181, 105, 198, 105],
        [136, 78, 68, 152, 136, 152, 189, 105, 206, 105]
    ] as Array<Array<Number>>;

    // The bar that holds is in the hours' colour, and the other grey: dark on black and light on white.
    (:test)
    static function theFaceDrawsTheTimeAndTheBars(logger as Test.Logger) as Boolean {
        var width = System.getDeviceSettings().screenWidth;
        var face = new Face(new Settings(Designs.HOURGLASS, Layout.LINE, Themes.ORANGE));
        for (var i = 0; i < TIMES.size(); i++) {
            var paper = i > 2;
            if (paper) {
                face.use(new Settings(Designs.CUSHION, Layout.STACKED, Themes.PAPER));
            }
            var drawn = draw(face, TIMES[i][0], TIMES[i][1]);
            var text = "";
            for (var j = 0; j < drawn.texts.size(); j++) {
                text += drawn.texts[j];
            }
            Test.assertEqual(text, TEXTS[i]);
            var lit = paper ? 0x000000 : 0xFFFFFF;
            var minutes = paper ? 0x0055FF : 0xFF5500;
            var grey = paper ? 0xAAAAAA : 0x555555;
            var pm = TIMES[i][0] >= 12;
            var colours = [lit, lit, minutes, minutes, pm ? grey : lit, pm ? lit : grey] as Array<Number>;
            SettingsTest.assertSame(drawn.colours as Array<Number>, TEXTS[i].length() == 6 ? colours : colours.slice(1, null) as Array<Number>);
            if (width == 416 || width == 280) {
                SettingsTest.assertSame(drawn.places, width == 416 ? ON_416[i] : ON_280[i]);
            }
        }
        return true;
    }

    static function draw(face as Face, hour as Number, minute as Number) as FaceRecorder {
        var screen = System.getDeviceSettings();
        return SettingsTest.draw(face, screen.screenWidth, screen.screenHeight, TimeText.digits(hour, minute, false));
    }

    // The watch's own setting decides, at each update: changed while the face runs, the next one follows it.
    (:test)
    static function theFaceFollowsTheWatchsHours(logger as Test.Logger) as Boolean {
        var face = new ClockedFace(new Settings(Designs.ABACUS, Layout.LINE, Themes.ORANGE));
        face.hour = 19;
        face.minute = 5;
        var before = FaceTest.update(face);
        face.twentyFour = false;
        var twelve = FaceTest.update(face);
        face.twentyFour = true;
        var after = FaceTest.update(face);
        SettingsTest.assertSame(after.places, before.places);
        Test.assertEqual(before.texts.toString(), ["1", "9", "0", "5"].toString());
        Test.assertEqual(twelve.texts.toString(), ["7", "0", "5", ":", ":"].toString());
        Test.assertEqual(after.texts.toString(), before.texts.toString());
        Test.assertEqual(new Face(new Settings(Designs.ABACUS, Layout.LINE, Themes.ORANGE)).is24Hour(),
            System.getDeviceSettings().is24Hour);
        return true;
    }

    // Lite has the bars side by side whatever is stored, and nothing on the watch changes that. In Lite's own build
    // there is no such property; the development build has one, and runs this as Lite too (DevEditionTest).
    (:test)
    static function inLiteTheBarsAreAlwaysSideBySide(logger as Test.Logger) as Boolean {
        if (Edition.isPremium()) {
            return true;
        }
        var stored = null;
        try {
            stored = Properties.getValue(Options.AM_PM_BARS);
        } catch (_) {
            logger.debug("no property for it");
        }
        for (var value = 0; value < 4; value++) {
            if (stored != null) {
                Properties.setValue(Options.AM_PM_BARS, value);
            }
            var read = Settings.read().marks;
            var stepped = Options.step(Options.AM_PM_BARS);
            if (stored != null) {
                Properties.setValue(Options.AM_PM_BARS, stored);
            }
            Test.assertEqual(read, Marks.SIDE_BY_SIDE);
            Test.assert(!stepped);
        }
        return true;
    }

    static function assertRow(got as Array<Number>, want as Array<Number>) as Void {
        SettingsTest.assertSame(got, want);
    }

}


// The bars in always-on, on AMOLED products alone, as MeshTest.
(:test, :amoled)
class MarksMeshTest {

    // Both bars are where they are awake, the one that holds in the hours' colour on black and the other in the dark
    // grey, in Paper too; and the mesh covers them, at every time.
    (:test)
    static function theBarsStayInPlaceUnderTheMesh(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                check(new Settings(design, layout, Themes.PAPER), design, (Designs.NAMES[design] as String) + ", layout " + layout);
            }
        }
        return true;
    }

    // `font` is the one a 12-hour watch has for the settings, in Paper.
    static function check(settings as Settings, font as Number, name as String) as Void {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var height = screen.screenHeight;
        var m = Fonts.metrics(font);
        var face = new Face(settings);
        var times = [[1, 11], [10, 0], [12, 34], [16, 58], [23, 11]] as Array<Array<Number>>;
        for (var i = 0; i < times.size(); i++) {
            var digits = TimeText.digits(times[i][0], times[i][1], false);
            var awake = SettingsTest.draw(face, width, height, digits);
            var asleep = MeshTest.draw(face, width, height, digits, times[i][1]);
            var at = name + " at " + times[i];
            SettingsTest.assertSame(asleep.places, awake.places);
            var n = asleep.texts.size();
            Test.assertEqualMessage(asleep.colours[n - 2] as Number, i < 2 ? 0xFFFFFF : 0x555555, at + ": am");
            Test.assertEqualMessage(asleep.colours[n - 1] as Number, i < 2 ? 0x555555 : 0xFFFFFF, at + ": pm");
            var pictures = asleep.pictures;
            var right = 0;
            var bottom = 0;
            for (var j = 0; j < pictures.size(); j += 2) {
                Test.assertEqualMessage(asleep.before[j / 2], n, at + ": the mesh comes last");
                right = pictures[j] + Mesh.SIDE > right ? pictures[j] + Mesh.SIDE : right;
                bottom = pictures[j + 1] + Mesh.SIDE > bottom ? pictures[j + 1] + Mesh.SIDE : bottom;
            }
            for (var j = n - 2; j < n; j++) {
                var x = asleep.places[2 * j];
                var y = asleep.places[2 * j + 1];
                Test.assertMessage(x >= pictures[0] && y >= pictures[1] && x + m[Marks.START + Marks.WIDTH] <= right
                    && y + m[Marks.START + Marks.HEIGHT] + 1 <= bottom, at + ": a bar is not covered");
            }
        }
    }

}
