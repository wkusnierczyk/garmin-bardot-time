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

    // The stored values, in Options' order. Premium's three are stored too where there is a property
    // for them, and Lite must not mind them. The last row is none of any setting's values, which
    // reads as the defaults.
    static const STORED = [
        [0, 1, 3, 1, 1, 1],
        [1, 0, 0, 1, 1, 1],
        [2, 1, 4, 0, 0, 1],
        [3, 1, 1, 1, 0, 0],
        [4, 1, 2, 0, 1, 1],
        [1000, 1000, 1000, 1000, 1000, 1000]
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
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 133, 116, 234, 116, 133, 222, 234, 222, 78,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 131, 114, 275, 114, 131, 258, 275, 258],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 136, 110, 230, 110, 134, 220, 230, 220, 86,
         2, 0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 131, 108, 275, 108, 131, 252, 275, 252],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 73, 165, 163, 165, 204, 165, 296, 165, 86,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 70, 163, 214, 163]
    ] as Array<Array<Number>>;
    static const PREMIUM_416 = [
        [0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 79, 50, 258, 50, 79, 226, 217, 226, 140,
         3, 0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 76, 48, 220, 48, 76, 192, 220, 192, 76, 336, 220, 336],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 67, 150, 159, 150, 212, 150, 304, 150, 116,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 65, 148, 209, 148],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 89, 58, 242, 58, 89, 222, 242, 222, 136,
         3, 0x000000, 0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF, 86, 56, 230, 56, 86, 200, 230, 200, 86, 344, 230, 344],
        [0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 133, 116, 234, 116, 133, 222, 234, 222, 78,
         2, 0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 131, 114, 275, 114, 131, 258, 275, 258],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 77, 58, 262, 58, 75, 226, 222, 226, 132,
         3, 0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 71, 56, 215, 56, 71, 200, 215, 200, 71, 344, 215, 344],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 73, 165, 163, 165, 204, 165, 296, 165, 86,
         2, 0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 70, 163, 214, 163]
    ] as Array<Array<Number>>;
    static const LITE_280 = [
        [0x000000, 0xFFAA00, 0xFFAA00, 0xFF0000, 0xFF0000, 90, 69, 156, 69, 90, 148, 156, 148, 63],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 45, 100, 107, 100, 144, 100, 206, 100, 80],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 89, 75, 154, 75, 89, 145, 154, 145, 60],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0x00AAFF, 0x00AAFF, 90, 79, 157, 79, 90, 149, 157, 149, 52],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 91, 73, 155, 73, 90, 148, 155, 148, 59],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 48, 110, 109, 110, 137, 110, 199, 110, 59]
    ] as Array<Array<Number>>;
    static const PREMIUM_280 = [
        [0x000000, 0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000, 53, 34, 173, 34, 53, 152, 146, 152, 94],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 45, 100, 107, 100, 144, 100, 206, 100, 80],
        [0xFFFFFF, 0x000000, 0x000000, 0x0055FF, 0x0055FF, 61, 39, 163, 39, 61, 149, 163, 149, 92],
        [0x000000, 0xFFFFFF, 0x00AAFF, 0xFFFFFF, 0x00AAFF, 90, 79, 157, 79, 90, 149, 157, 149, 52],
        [0x000000, 0xFFFF00, 0xFFFF00, 0x00AA00, 0x00AA00, 51, 37, 177, 37, 49, 153, 150, 153, 90],
        [0x000000, 0xFFFFFF, 0xFFFFFF, 0xFF5500, 0xFF5500, 48, 110, 109, 110, 137, 110, 199, 110, 59]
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
