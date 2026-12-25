using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// What each edition draws from the same stored settings, written out in numbers: Lite's suite holds
// Lite to its rows, Premium's holds Premium to its own, and the development build's holds its switch,
// either way, to both (DevEditionTest). So the edition the switch chooses is compared with what the
// store builds draw, not with the code all three share.
//
// The rows are for two screens, the epix Pro (Gen 2) 47 mm's (416, AMOLED) and the fenix 7X's (280,
// MIP); on another there is nothing to compare. When a font or the layout changes on purpose, copy the
// new rows from the log of Lite's and Premium's suites, which prints each.
(:test)
class EditionDrawingTest {

    // The stored values, in Options' order. Premium's four are stored too where there is a property
    // for them, and Lite must not mind them. The five after Lite's designs are of Premium's own (#31):
    // Spanner, Brush, Twig and Hook twice, which Lite draws as the default one. The first Hook is in Paper, a
    // theme of both, which Lite must keep; the others are in Premium's own themes (#46, #52), Ember, Sun, Leaf
    // and Lavender, for which Lite takes the default one. The last row is none of any setting's values, which
    // reads as the defaults. The rows are of a 24-hour watch, on which the last setting, the place of the am and pm
    // bars (#51), must change nothing.
    static const STORED = [
        [0, 1, 3, 1, 1, 1, 0],
        [1, 0, 0, 1, 1, 1, 1],
        [2, 1, 4, 0, 0, 1, 2],
        [3, 1, 1, 1, 0, 0, 1],
        [4, 1, 2, 0, 1, 1, 2],
        [12, 0, 7, 1, 1, 1, 0],
        [6, 1, 5, 0, 1, 1, 1],
        [15, 1, 6, 1, 0, 1, 2],
        [7, 1, 4, 0, 1, 0, 1],
        [7, 1, 8, 0, 1, 0, 2],
        [1000, 1000, 1000, 1000, 1000, 1000, 1000]
    ] as Array<Array<Number>>;

    (:test)
    static function theEditionDrawsWhatIsWrittenOut(logger as Test.Logger) as Boolean {
        return check(logger, Edition.isPremium(), StoredSettings.count());
    }

    // Every row, with the first `keys` of the settings stored.
    static function check(logger as Test.Logger, premium as Boolean, keys as Number) as Boolean {
        var want = expected(premium);
        var app = Application.getApp() as App;
        var kept = [] as Array<Properties.ValueType>;
        for (var i = 0; i < keys; i++) {
            kept.add(Properties.getValue(Options.KEYS[i]) as Properties.ValueType);
        }
        var face = app.getInitialView()[0] as Face;
        var got = [] as Array<Array<Number>>;
        for (var row = 0; row < STORED.size(); row++) {
            for (var i = 0; i < keys; i++) {
                Properties.setValue(Options.KEYS[i], STORED[row][i]);
            }
            app.onSettingsChanged();
            got.add(new DrawingRow().of(face));
        }
        for (var i = 0; i < keys; i++) {
            Properties.setValue(Options.KEYS[i], kept[i]);
        }
        app.onSettingsChanged();
        for (var row = 0; row < got.size(); row++) {
            logger.debug((premium ? "Premium " : "Lite ") + got[row]);
        }
        if (want == null) {
            logger.debug("no rows for this screen");
            return true;
        }
        for (var row = 0; row < got.size(); row++) {
            SettingsTest.assertSame(got[row], want[row]);
        }
        return true;
    }

    static function expected(premium as Boolean) as Array<Array<Number>> or Null {
        var width = System.getDeviceSettings().screenWidth;
        if (width == 416) {
            return premium ? PREMIUM_416 : LITE_416;
        }
        if (width == 280) {
            return premium ? PREMIUM_280 : LITE_280;
        }
        return null;
    }

    // A row as DrawingRow.of has it, for each of STORED's.
    static const LITE_416 = [
        [0x000000, 0xFFAA00, 0xFFAA00, 0xFF0000, 0xFF0000, 134, 102, 233, 102, 134, 220, 233, 220, 94,
         2, 0x000000, 0xFFAA00, 0xFFAA00, 0xFF0000, 0xFF0000, 131, 100, 275, 100, 131, 244, 275, 244],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 67, 150, 159, 150, 212, 150, 304, 150, 116,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 65, 148, 209, 148],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 133, 113, 229, 113, 133, 216, 229, 216, 87,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF, 130, 111, 274, 111, 130, 255, 274, 255],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 133, 116, 235, 116, 133, 225, 235, 225, 75,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 131, 114, 275, 114, 131, 258, 275, 258],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 136, 109, 232, 109, 134, 223, 232, 223, 84,
         2, 0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 132, 107, 276, 107, 132, 251, 276, 251],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 71, 166, 161, 166, 207, 166, 300, 166, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 69, 164, 213, 164],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 136, 109, 232, 109, 134, 223, 232, 223, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 132, 107, 276, 107, 132, 251, 276, 251],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 136, 109, 232, 109, 134, 223, 232, 223, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 132, 107, 276, 107, 132, 251, 276, 251],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 136, 109, 232, 109, 134, 223, 232, 223, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF, 132, 107, 276, 107, 132, 251, 276, 251],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 136, 109, 232, 109, 134, 223, 232, 223, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 132, 107, 276, 107, 132, 251, 276, 251],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 71, 166, 161, 166, 207, 166, 300, 166, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 69, 164, 213, 164]
    ] as Array<Array<Number>>;
    static const PREMIUM_416 = [
        [0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 79, 50, 258, 50, 79, 226, 217, 226, 140,
         3, 0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 76, 48, 220, 48, 76, 192, 220, 192, 76, 336, 220, 336],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 67, 150, 159, 150, 212, 150, 304, 150, 116,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 65, 148, 209, 148],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 89, 58, 242, 58, 89, 222, 242, 222, 136,
         3, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF, 86, 56, 230, 56, 86, 200, 230, 200, 86, 344, 230, 344],
        [0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 133, 116, 235, 116, 133, 225, 235, 225, 75,
         2, 0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 131, 114, 275, 114, 131, 258, 275, 258],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 79, 57, 264, 57, 76, 232, 225, 232, 127,
         3, 0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 72, 55, 216, 55, 72, 199, 216, 199, 72, 343, 216, 343],
        [0x000000, 0xFF0000, 0xFF0000, 0xAAAAAA, 0xAAAAAA, 66, 173, 160, 173, 212, 173, 306, 173, 70,
         2, 0x000000, 0xFF0000, 0xFF0000, 0xAAAAAA, 0xAAAAAA, 64, 171, 208, 171],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFFAA00, 0xFFAA00, 67, 60, 264, 60, 66, 228, 218, 228, 128,
         3, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFFAA00, 0xFFAA00, 63, 58, 207, 58, 63, 202, 207, 202, 63, 346, 207, 346],
        [0x000000, 0xFFFFFF, 0x00AA00, 0xFFFFFF, 0x00AA00, 139, 42, 235, 42, 121, 221, 235, 221, 153,
         3, 0x000000, 0xFFFFFF, 0x00AA00, 0xFFFFFF, 0x00AA00, 117, 40, 261, 40, 117, 184, 261, 184, 117, 328, 261, 328],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 127, 92, 237, 92, 127, 217, 212, 217, 107,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF, 125, 90, 125, 234],
        [0x000000, 0xAAAAFF, 0xAAAAFF, 0xAA55FF, 0xAA55FF, 127, 92, 237, 92, 127, 217, 212, 217, 107,
         2, 0x000000, 0xAAAAFF, 0xAAAAFF, 0xAA55FF, 0xAA55FF, 125, 90, 125, 234],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 71, 166, 161, 166, 207, 166, 300, 166, 84,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 69, 164, 213, 164]
    ] as Array<Array<Number>>;
    static const LITE_280 = [
        [0x000000, 0xFFAA00, 0xFFAA00, 0xFF0000, 0xFF0000, 90, 69, 156, 69, 90, 148, 156, 148, 63],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 45, 100, 107, 100, 144, 100, 206, 100, 80],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 89, 75, 154, 75, 89, 145, 154, 145, 60],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 90, 78, 158, 78, 90, 152, 158, 152, 50],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 92, 74, 157, 74, 90, 150, 157, 150, 56],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 49, 112, 109, 112, 139, 112, 201, 112, 56],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 92, 74, 157, 74, 90, 150, 157, 150, 56],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 92, 74, 157, 74, 90, 150, 157, 150, 56],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 92, 74, 157, 74, 90, 150, 157, 150, 56],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 92, 74, 157, 74, 90, 150, 157, 150, 56],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 49, 112, 109, 112, 139, 112, 201, 112, 56]
    ] as Array<Array<Number>>;
    static const PREMIUM_280 = [
        [0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 53, 34, 173, 34, 53, 152, 146, 152, 94],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 45, 100, 107, 100, 144, 100, 206, 100, 80],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 61, 39, 163, 39, 61, 149, 163, 149, 92],
        [0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 90, 78, 158, 78, 90, 152, 158, 152, 50],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 53, 38, 177, 38, 51, 156, 151, 156, 86],
        [0x000000, 0xFF0000, 0xFF0000, 0xAAAAAA, 0xAAAAAA, 45, 116, 108, 116, 142, 116, 205, 116, 48],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFFAA00, 0xFFAA00, 45, 42, 178, 42, 45, 153, 147, 153, 85],
        [0x000000, 0xFFFFFF, 0x00AA00, 0xFFFFFF, 0x00AA00, 93, 29, 158, 29, 81, 149, 158, 149, 102],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 85, 62, 159, 62, 85, 146, 142, 146, 72],
        [0x000000, 0xAAAAFF, 0xAAAAFF, 0xAA55FF, 0xAA55FF, 85, 62, 159, 62, 85, 146, 142, 146, 72],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 49, 112, 109, 112, 139, 112, 201, 112, 56]
    ] as Array<Array<Number>>;

}


// What the face draws by the settings it has, in numbers. An object rather than static functions, so
// that a MIP product's build, which has no always-on, can ask whether it has that part.
(:test)
class DrawingRow {

    // 20:47.
    static const DIGITS = [2, 0, 4, 7] as Array<Number>;
    static const MINUTE = 47;

    function initialize() {
    }

    // Awake: the background, the four digits' colours, their places and the font's height. Then, on an
    // AMOLED screen, always-on: the mesh's period, the background, the colours, and where the mesh's
    // pictures are; the places and the font must be the same as awake.
    function of(face as Face) as Array<Number> {
        var screen = System.getDeviceSettings();
        var awake = SettingsTest.draw(face, screen.screenWidth, screen.screenHeight, DIGITS);
        var row = [awake.background as Number] as Array<Number>;
        row.addAll(awake.colours as Array<Number>);
        row.addAll(awake.places);
        row.add(Graphics.getFontHeight(awake.fonts[0]));
        if (self has :addAlwaysOn) {
            addAlwaysOn(row, face, awake);
        }
        return row;
    }

    (:amoled)
    function addAlwaysOn(row as Array<Number>, face as Face, awake as FaceRecorder) as Void {
        var screen = System.getDeviceSettings();
        var asleep = MeshTest.draw(face, screen.screenWidth, screen.screenHeight, DIGITS, MINUTE);
        SettingsTest.assertSame(asleep.places, awake.places);
        Test.assertMessage(asleep.fonts[0] == awake.fonts[0], "the same font in always-on");
        row.addAll([Mesh.period(Settings.read()), asleep.background as Number] as Array<Number>);
        row.addAll(asleep.colours as Array<Number>);
        row.addAll(asleep.pictures);
    }

}
