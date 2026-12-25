using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// Keeps the stored settings while a test writes its own, since the simulator keeps the property
// table from one run to the next.
(:test)
class StoredSettings {

    private var _values as Array<Properties.ValueType or Null> = [];

    function initialize() {
        for (var i = 0; i < count(); i++) {
            _values.add(Properties.getValue(Options.KEYS[i]));
        }
    }

    // How many settings the edition has, and so properties: Lite has none for those it locks.
    static function count() as Number {
        return Edition.isPremium() ? Options.KEYS.size() : Options.LITE;
    }

    function restore() as Void {
        for (var i = 0; i < count(); i++) {
            Properties.setValue(Options.KEYS[i], _values[i] as Properties.ValueType);
        }
    }

    // The first settings' values, in Options' order; the others, Premium's own, get their defaults.
    static function write(values as Array<Number>) as Void {
        for (var i = 0; i < count(); i++) {
            Properties.setValue(Options.KEYS[i], i < values.size() ? values[i] : Options.DEFAULTS[i]);
        }
    }

}


// Stands in for the screen's Dc: the background it is cleared to, each digit with its colour and its
// font, in order, and each picture laid over them, with how many digits were there before it.
(:test)
class FaceRecorder {

    var background as Graphics.ColorType = -1;
    var texts as Array<String> = [];
    var colours as Array<Graphics.ColorType> = [];
    var fonts as Array<Graphics.FontType> = [];
    var places as Array<Number> = [];
    var pictures as Array<Number> = [];
    var before as Array<Number> = [];
    var bitmaps as Array<Graphics.BitmapType> = [];
    private var _colour as Graphics.ColorType = -1;
    private var _back as Graphics.ColorType = -1;

    function setColor(foreground as Graphics.ColorType, back as Graphics.ColorType) as Void {
        _colour = foreground;
        _back = back;
    }

    function clear() as Void {
        background = _back;
    }

    function drawText(x as Numeric, y as Numeric, font as Graphics.FontType, text as String, justify as Number) as Void {
        texts.add(text);
        colours.add(_colour);
        fonts.add(font);
        places.add(x as Number);
        places.add(y as Number);
    }

    function drawBitmap(x as Numeric, y as Numeric, bitmap as Graphics.BitmapType) as Void {
        pictures.add(x as Number);
        pictures.add(y as Number);
        before.add(texts.size());
        bitmaps.add(bitmap);
    }

    function getWidth() as Number {
        return System.getDeviceSettings().screenWidth;
    }

    function getHeight() as Number {
        return System.getDeviceSettings().screenHeight;
    }

}


(:test)
class SettingsTest {

    // Every value of every setting as stored, read back as the face takes them.
    (:test)
    static function everyStoredValueIsRead(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var wrong = null;
        for (var i = 0; i < StoredSettings.count(); i++) {
            var key = Options.KEYS[i];
            for (var value = 0; value < Options.labels(key).size(); value++) {
                Properties.setValue(key, value);
                if (Options.value(key) != value) {
                    wrong = key + " " + value;
                }
            }
        }
        stored.restore();
        Test.assertMessage(wrong == null, "read back wrong: " + wrong);
        return true;
    }

    (:test)
    static function aValueOutsideItsListReadsAsTheDefault(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var wrong = null;
        for (var i = 0; i < StoredSettings.count(); i++) {
            var key = Options.KEYS[i];
            var outside = [-1, Options.labels(key).size(), 1000];
            for (var j = 0; j < outside.size(); j++) {
                Properties.setValue(key, outside[j]);
                if (Options.value(key) != Options.DEFAULTS[i]) {
                    wrong = key + " " + outside[j];
                }
            }
        }
        // And the face draws by the defaults, rather than failing on an index.
        StoredSettings.write([1000, 1000, 1000, 1000, 1000, 1000, 1000].slice(0, StoredSettings.count()) as Array<Number>);
        var settings = Settings.read();
        stored.restore();
        Test.assertMessage(wrong == null, "not the default: " + wrong);
        Test.assertEqual(settings.font, Options.DEFAULTS[0]);
        Test.assertEqual(settings.layout, Options.DEFAULTS[1]);
        Test.assertEqual(settings.background, Themes.background(Options.DEFAULTS[2]));
        Test.assertEqual(settings.marks, Marks.SIDE_BY_SIDE);
        return true;
    }

    // The numbers of Premium's own themes (#46, #52): in Lite each reads as the default, and is still stored after
    // the face and the menu have read it.
    (:test)
    static function premiumsThemesAreTheDefaultInLiteAndKept(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var got = [] as Array<Number>;
        for (var theme = 5; theme < 9; theme++) {
            StoredSettings.write([Designs.ABACUS, Layout.LINE, theme]);
            Settings.read();
            new SettingsMenu();
            got.addAll([Options.value(Options.THEME), Properties.getValue(Options.THEME) as Number]);
        }
        stored.restore();
        assertSame(got, Edition.isPremium() ? [5, 5, 6, 6, 7, 7, 8, 8] : [0, 5, 0, 6, 0, 7, 0, 8]);
        return true;
    }

    (:test)
    static function aStepGoesToTheNextValueAndRoundToTheFirst(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var wrong = null;
        for (var i = 0; i < StoredSettings.count(); i++) {
            var key = Options.KEYS[i];
            var count = Options.labels(key).size();
            Properties.setValue(key, 0);
            for (var value = 1; value <= count; value++) {
                Options.step(key);
                if ((Properties.getValue(key) as Number) != value % count) {
                    wrong = key + " " + value;
                }
            }
        }
        stored.restore();
        Test.assertMessage(wrong == null, "stepped wrong: " + wrong);
        return true;
    }

    // The hours in a theme's first colour, the minutes in its second, in both layouts.
    (:test)
    static function theHoursAndTheMinutesHaveAColourEach(logger as Test.Logger) as Boolean {
        for (var theme = 0; theme < Themes.COLOURS.size(); theme++) {
            var a = Themes.COLOURS[theme][0];
            var b = Themes.COLOURS[theme][1];
            assertSame(Themes.digits(theme), [a, a, b, b]);
            assertSame(new Settings(Designs.NOTATION, Layout.LINE, theme).colours, [a, a, b, b]);
            assertSame(new Settings(Designs.NOTATION, Layout.STACKED, theme).colours, [a, a, b, b]);
        }
        return true;
    }

    // The face draws what the settings say, and a change from any one to any other shows at its next
    // drawing: the digits, their colours, their places, the font and the background.
    (:test)
    static function theFaceDrawsByItsSettings(logger as Test.Logger) as Boolean {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var height = screen.screenHeight;
        var face = new Face(new Settings(Designs.ABACUS, Layout.LINE, Themes.ORANGE));
        var digits = [2, 3, 4, 7] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                var theme = (2 * design + layout) % Themes.COLOURS.size();
                face.use(new Settings(design, layout, theme));
                var drawn = draw(face, width, height, digits);
                var name = (Designs.NAMES[design] as String) + ", layout " + layout;
                var metrics = Fonts.metrics(design);
                Test.assertEqualMessage(drawn.background as Number, Themes.background(theme), name + ": the background");
                assertSame(drawn.colours as Array<Number>, Themes.digits(theme));
                assertSame(drawn.places, Layout.place(layout, width, height, metrics, digits, new [8] as Array<Number>));
                for (var i = 0; i < 4; i++) {
                    Test.assertEqualMessage(drawn.texts[i], digits[i].toString(), name + ": digit " + i);
                    Test.assertEqualMessage(Graphics.getFontHeight(drawn.fonts[i]), metrics[Layout.HEIGHT], name + ": its font");
                }
            }
        }
        return true;
    }

    // Another theme or layout keeps the font that is loaded: both layouts draw the same digits.
    // Another design loads its own.
    (:test)
    static function onlyAnotherDesignLoadsAFont(logger as Test.Logger) as Boolean {
        var face = new Face(new Settings(Designs.NOTATION, Layout.STACKED, Themes.ORANGE));
        var digits = [1, 0, 2, 8] as Array<Number>;
        var before = draw(face, 280, 280, digits);
        face.use(new Settings(Designs.NOTATION, Layout.STACKED, Themes.PAPER));
        var after = draw(face, 280, 280, digits);
        Test.assertMessage(before.fonts[0] == after.fonts[0], "the same font");
        face.use(new Settings(Designs.NOTATION, Layout.LINE, Themes.PAPER));
        Test.assertMessage(before.fonts[0] == draw(face, 280, 280, digits).fonts[0], "the same for the other layout");
        face.use(new Settings(Designs.ABACUS, Layout.LINE, Themes.PAPER));
        Test.assertMessage(before.fonts[0] != draw(face, 280, 280, digits).fonts[0], "another for another design");
        return true;
    }

    // As the system does it for a change on the phone: the property first, then onSettingsChanged.
    (:test)
    static function aChangeOnThePhoneReachesTheFace(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.ABACUS, Layout.STACKED, Themes.ORANGE]);
        var face = app.getInitialView()[0] as Face;
        var before = draw(face, 280, 280, [1, 2, 3, 4]);
        StoredSettings.write([Designs.ABACUS, Layout.STACKED, Themes.PAPER]);
        app.onSettingsChanged();
        var after = draw(face, 280, 280, [1, 2, 3, 4]);
        stored.restore();
        app.onSettingsChanged();
        assertSame(before.colours as Array<Number>, Themes.digits(Themes.ORANGE));
        assertSame(after.colours as Array<Number>, Themes.digits(Themes.PAPER));
        Test.assertEqual(after.background as Number, Themes.background(Themes.PAPER));
        return true;
    }

    static function draw(face as Face, width as Number, height as Number, digits as Array<Number>) as FaceRecorder {
        var recorder = new FaceRecorder();
        face.drawTime(recorder as Graphics.Dc, width, height, digits);
        return recorder;
    }

    static function assertSame(got as Array<Number>, want as Array<Number>) as Void {
        Test.assertEqualMessage(got.size(), want.size(), "the length of " + got);
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqualMessage(got[i], want[i], "item " + i + " of " + got + ", not " + want);
        }
    }

}
