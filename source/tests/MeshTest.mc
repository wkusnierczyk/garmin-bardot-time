using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// Stands in for the screen's Dc in always-on: what FaceRecorder keeps, and each picture laid over
// the digits, with how many digits were there before it.
(:test, :amoled)
class MeshRecorder extends FaceRecorder {

    var pictures as Array<Number> = [];
    var before as Array<Number> = [];

    function initialize() {
        FaceRecorder.initialize();
    }

    function drawBitmap(x as Numeric, y as Numeric, bitmap as Graphics.BitmapType) as Void {
        pictures.add(x as Number);
        pictures.add(y as Number);
        before.add(texts.size());
    }

}


// Always-on's scene and its mesh, on AMOLED products alone: a MIP product's build leaves both out,
// and this with them (monkey.jungle).
(:test, :amoled)
class MeshTest {

    // The mesh's rule: the picture is clear where its own x + y is a multiple of the period, so on
    // the screen a pixel is lit where x + y + minute is.
    static function litAt(x as Number, y as Number, left as Number, top as Number, period as Number) as Boolean {
        return (x - left + y - top) % period == 0;
    }

    // tools/always-on.py repeats this function.
    (:test)
    static function thePictureStartsAtMostAPeriodToTheLeft(logger as Test.Logger) as Boolean {
        Test.assertEqual(Mesh.left(10, 20, 0, 2), 10);
        Test.assertEqual(Mesh.left(10, 20, 1, 2), 9);
        Test.assertEqual(Mesh.left(10, 21, 0, 2), 9);
        Test.assertEqual(Mesh.left(10, 21, 59, 2), 10);
        Test.assertEqual(Mesh.left(10, 20, 0, 3), 10);
        Test.assertEqual(Mesh.left(10, 20, 1, 3), 9);
        Test.assertEqual(Mesh.left(10, 20, 2, 3), 8);
        Test.assertEqual(Mesh.left(10, 20, 3, 3), 10);
        return true;
    }

    // Wherever the digits are, the same pixels of the screen are lit in a given minute; and over a
    // period's minutes each is lit in one, from one hour to the next too. For 1 in 2 and 1 in 3.
    (:test)
    static function noPixelIsLitTwoMinutesRunning(logger as Test.Logger) as Boolean {
        for (var period = 2; period <= 3; period++) {
            for (var minute = 0; minute < 60; minute++) {
                for (var x = 30; x < 33; x++) {
                    for (var y = 150; y < 153; y++) {
                        var lit = litAt(200, 201, Mesh.left(x, y, minute, period), y, period);
                        Test.assertEqualMessage(lit, (200 + 201 + minute) % period == 0,
                            "1 in " + period + ", minute " + minute + ", from " + x + ", " + y);
                        var next = litAt(200, 201, Mesh.left(x, y, (minute + 1) % 60, period), y, period);
                        Test.assertMessage(!(lit && next), "1 in " + period + ": lit at " + minute + " and the minute after");
                    }
                }
            }
        }
        return true;
    }

    // The picture's size keeps the pattern going from one copy to the next, for both periods, and
    // the picture loaded is the one the arithmetic counts on.
    (:test)
    static function thePictureIsAsLargeAsItsSide(logger as Test.Logger) as Boolean {
        Test.assertEqual(Mesh.SIDE % 2, 0);
        Test.assertEqual(Mesh.SIDE % 3, 0);
        Test.assertEqual(60 % Mesh.PERIOD, 0);
        var picture = Mesh.load(Mesh.PERIOD);
        Test.assertEqual(picture.getWidth(), Mesh.SIDE);
        Test.assertEqual(picture.getHeight(), Mesh.SIDE);
        return true;
    }

    // Both scenes put the digits in the same places, in the same font, in every design and layout,
    // whatever the minute. In always-on they are on black, in their colours there, and the mesh
    // comes after the last of them and covers them all, with the pixel the simulator draws a glyph
    // lower.
    (:test)
    static function theAwakeDigitsStayInPlaceUnderTheMesh(logger as Test.Logger) as Boolean {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var height = screen.screenHeight;
        var times = [[0, 0, 0, 0], [1, 1, 1, 1], [2, 0, 5, 0], [2, 3, 3, 3], [1, 8, 1, 7]] as Array<Array<Number>>;
        var face = new Face(new Settings(Designs.GEOMETRIC, Layout.LINE, Themes.ORANGE, Themes.BY_ROW));
        for (var design = 0; design < Designs.COUNT; design++) {
            var metrics = Fonts.metrics(design);
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                face.use(new Settings(design, layout, Themes.ORANGE, Themes.BY_ROW));
                for (var i = 0; i < times.size(); i++) {
                    var digits = times[i];
                    var minute = 10 * digits[2] + digits[3];
                    var name = (Designs.NAMES[design] as String) + ", layout " + layout + ", " + digits;
                    var awake = SettingsTest.draw(face, width, height, digits);
                    var drawn = draw(face, width, height, digits, minute);
                    Test.assertEqualMessage(drawn.background as Number, Graphics.COLOR_BLACK, name + ": the background");
                    SettingsTest.assertSame(drawn.places, awake.places);
                    Test.assertMessage(drawn.fonts[0] == awake.fonts[0], name + ": the font");
                    assertCovered(drawn, digits, metrics, minute, name);
                }
            }
        }
        return true;
    }

    // Every pixel of every digit under a picture, the pictures side by side, all of them on the
    // minute's pattern and drawn after the digits.
    static function assertCovered(drawn as MeshRecorder, digits as Array<Number>, metrics as Array<Number>,
                                  minute as Number, name as String) as Void {
        var at = drawn.pictures;
        Test.assertMessage(at.size() >= 2, name + ": no mesh");
        var right = 0;
        var bottom = 0;
        for (var i = 0; i < at.size(); i += 2) {
            Test.assertEqualMessage(drawn.before[i / 2], 4, name + ": the mesh comes after the digits");
            Test.assertEqualMessage((at[i] + at[i + 1] + minute) % Mesh.PERIOD, 0, name + ": the pattern of the minute");
            Test.assertEqualMessage((at[i] - at[0]) % Mesh.SIDE, 0, name + ": side by side");
            Test.assertEqualMessage((at[i + 1] - at[1]) % Mesh.SIDE, 0, name + ": one under the other");
            right = at[i] + Mesh.SIDE > right ? at[i] + Mesh.SIDE : right;
            bottom = at[i + 1] + Mesh.SIDE > bottom ? at[i + 1] + Mesh.SIDE : bottom;
        }
        // As many as fill the box from the first one's corner to the last one's.
        Test.assertEqualMessage((right - at[0]) / Mesh.SIDE * ((bottom - at[1]) / Mesh.SIDE), at.size() / 2, name + ": no gap");
        for (var i = 0; i < 4; i++) {
            var x = drawn.places[2 * i];
            var y = drawn.places[2 * i + 1];
            Test.assertMessage(x >= at[0] && y >= at[1] && x + Layout.width(metrics, digits[i]) <= right
                && y + metrics[Layout.HEIGHT] + 1 <= bottom, name + ": digit " + i + " is not covered");
        }
    }

    // A theme on black keeps its colours; Paper's black digits are white and its blue lighter. By
    // row and by column as awake.
    (:test)
    static function alwaysOnHasTheThemesColoursOnBlack(logger as Test.Logger) as Boolean {
        for (var theme = 0; theme < Themes.COLOURS.size(); theme++) {
            var a = theme == Themes.PAPER ? 0xFFFFFF : Themes.COLOURS[theme][0];
            var b = theme == Themes.PAPER ? 0x55AAFF : Themes.COLOURS[theme][1];
            assertColours(theme, Layout.LINE, Themes.BY_COLUMN, [a, a, b, b]);
            assertColours(theme, Layout.STACKED, Themes.BY_ROW, [a, a, b, b]);
            assertColours(theme, Layout.STACKED, Themes.BY_COLUMN, [a, b, a, b]);
        }
        return true;
    }

    static function assertColours(theme as Number, layout as Number, stackedColours as Number, want as Array<Number>) as Void {
        var face = new Face(new Settings(Designs.GEOMETRIC, layout, theme, stackedColours));
        var drawn = draw(face, 416, 416, [1, 2, 3, 4], 34);
        Test.assertEqual(drawn.background as Number, Graphics.COLOR_BLACK);
        SettingsTest.assertSame(drawn.colours as Array<Number>, want);
    }

    // A setting changed while in always-on shows at the next update, and awake afterwards the face
    // is on its own background again, in its own colours.
    (:test)
    static function aSettingChangedInAlwaysOnShowsThere(logger as Test.Logger) as Boolean {
        var digits = [2, 3, 4, 7] as Array<Number>;
        var face = new Face(new Settings(Designs.NOTATION, Layout.LINE, Themes.ORANGE, Themes.BY_ROW));
        var before = draw(face, 416, 416, digits, 47);
        face.use(new Settings(Designs.GEOMETRIC, Layout.STACKED, Themes.PAPER, Themes.BY_COLUMN));
        var after = draw(face, 416, 416, digits, 47);
        var metrics = Fonts.metrics(Designs.GEOMETRIC);
        Test.assertMessage(before.fonts[0] != after.fonts[0], "the new design's font");
        SettingsTest.assertSame(after.places, Layout.place(Layout.STACKED, 416, 416, metrics, digits, new [8] as Array<Number>));
        SettingsTest.assertSame(after.colours as Array<Number>, [0xFFFFFF, 0x55AAFF, 0xFFFFFF, 0x55AAFF]);
        assertCovered(after, digits, metrics, 47, "after the change");
        var awake = SettingsTest.draw(face, 416, 416, digits);
        Test.assertEqual(awake.background as Number, 0xFFFFFF);
        SettingsTest.assertSame(awake.colours as Array<Number>, [0x000000, 0x0055FF, 0x000000, 0x0055FF]);
        return true;
    }

    static function draw(face as Face, width as Number, height as Number, digits as Array<Number>,
                         minute as Number) as MeshRecorder {
        var recorder = new MeshRecorder();
        face.drawAlwaysOn(recorder as Graphics.Dc, width, height, digits, minute);
        return recorder;
    }

}
