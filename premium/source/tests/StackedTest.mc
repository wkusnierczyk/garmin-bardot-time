using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// Premium's three settings of the stacked time (#22): what each makes the face draw, the columns'
// places, and the largest digits, with this product's own fonts on its own screen.
(:test)
class StackedTest {

    // What the wearer's settings come to, for every design, alignment and size. The columns' largest
    // digits are in a font of their own on the screens that have one, as the design's table lists it.
    (:test)
    static function theSettingsSayWhichFontAndWhichPlaces(logger as Test.Logger) as Boolean {
        for (var design = 0; design < Designs.COUNT; design++) {
            var table = Largest.table(design);
            for (var alignment = 0; alignment < 2; alignment++) {
                for (var size = 0; size < 2; size++) {
                    var settings = stacked(design, alignment, size);
                    Test.assertEqual(settings.layout, alignment == StackedOptions.COLUMNS ? Columns.LAYOUT : Layout.STACKED);
                    var name = Largest.name(settings.font);
                    if (size == StackedOptions.AS_IN_ONE_LINE) {
                        Test.assertEqual(settings.font, design);
                        Test.assertEqual(name, Designs.NAMES[design] as String);
                    } else {
                        var largest = Designs.NAMES[design] + "Largest";
                        var own = alignment == StackedOptions.COLUMNS && table.hasKey(largest + "Columns");
                        Test.assertEqual(settings.font % Designs.COUNT, design);
                        Test.assertEqual(name, own ? largest + "Columns" : largest);
                    }
                    // In one line none of it matters.
                    settings = StackedOptions.settings(design, Layout.LINE, Themes.DUSK, StackedOptions.BY_COLUMN, alignment, size);
                    Test.assertEqual(settings.font, design);
                    Test.assertEqual(settings.layout, Layout.LINE);
                    SettingsTest.assertSame(settings.colours, Themes.digits(Themes.DUSK));
                }
            }
        }
        return true;
    }

    // By row the hours in one colour and the minutes in the other; by column the tens in one and the
    // ones in the other.
    (:test)
    static function theColoursGoByRowOrByColumn(logger as Test.Logger) as Boolean {
        for (var theme = 0; theme < Themes.COLOURS.size(); theme++) {
            var a = Themes.COLOURS[theme][0];
            var b = Themes.COLOURS[theme][1];
            for (var alignment = 0; alignment < 2; alignment++) {
                SettingsTest.assertSame(StackedOptions.settings(0, Layout.STACKED, theme, StackedOptions.BY_ROW,
                    alignment, StackedOptions.LARGEST).colours, [a, a, b, b]);
                SettingsTest.assertSame(StackedOptions.settings(0, Layout.STACKED, theme, StackedOptions.BY_COLUMN,
                    alignment, StackedOptions.LARGEST).colours, [a, b, a, b]);
            }
        }
        return true;
    }

    // Each stored setting does its own work and no other's: all eight combinations, stored by the names
    // the phone uses, against what each must come to, written out. Were two of the three taken for each
    // other anywhere between the store and the face, some combination would differ.
    (:test)
    static function eachStoredSettingDoesItsOwn(logger as Test.Logger) as Boolean {
        if (switchedToLite(logger)) {
            return true;
        }
        // Stacked colours, alignment and size as stored; then whether the font is a largest one, the
        // layout, and the four digits' colours in Dusk: amber and red.
        var a = 0xFFAA00;
        var b = 0xFF0000;
        var cases = [
            [0, 0, 0, false, Layout.STACKED, [a, a, b, b]],
            [0, 0, 1, true, Layout.STACKED, [a, a, b, b]],
            [0, 1, 0, false, Columns.LAYOUT, [a, a, b, b]],
            [0, 1, 1, true, Columns.LAYOUT, [a, a, b, b]],
            [1, 0, 0, false, Layout.STACKED, [a, b, a, b]],
            [1, 0, 1, true, Layout.STACKED, [a, b, a, b]],
            [1, 1, 0, false, Columns.LAYOUT, [a, b, a, b]],
            [1, 1, 1, true, Columns.LAYOUT, [a, b, a, b]]
        ];
        var stored = new StoredSettings();
        StoredSettings.write([Designs.NOTATION, Layout.STACKED, Themes.DUSK]);
        var got = [] as Array<Settings>;
        for (var i = 0; i < cases.size(); i++) {
            Properties.setValue("stackedColours", cases[i][0] as Number);
            Properties.setValue("stackedAlignment", cases[i][1] as Number);
            Properties.setValue("stackedSize", cases[i][2] as Number);
            got.add(Settings.read());
        }
        stored.restore();
        // The columns' largest digits are in a font of their own on some screens, as the design's table lists it.
        var table = Largest.table(Designs.NOTATION);
        var ofColumns = table.hasKey("NotationLargestColumns") ? "NotationLargestColumns" : "NotationLargest";
        for (var i = 0; i < cases.size(); i++) {
            var name = "stored " + cases[i].slice(0, 3);
            var font = cases[i][3] as Boolean ? (cases[i][1] == 1 ? ofColumns : "NotationLargest") : "Notation";
            Test.assertEqualMessage(Largest.name(got[i].font), font, name + ": the font");
            Test.assertEqualMessage(got[i].layout, cases[i][4] as Number, name + ": the layout");
            SettingsTest.assertSame(got[i].colours, cases[i][5] as Array<Number>);
        }
        return true;
    }

    // The choices are kept while the layout is one line, and show again once it is stacked.
    (:test)
    static function theChoicesAreKeptWhileInOneLine(logger as Test.Logger) as Boolean {
        if (switchedToLite(logger)) {
            return true;
        }
        var stored = new StoredSettings();
        StoredSettings.write([Designs.ABACUS, Layout.STACKED, Themes.DUSK, StackedOptions.BY_COLUMN,
            StackedOptions.COLUMNS, StackedOptions.LARGEST]);
        var before = Settings.read();
        Options.step(Options.LAYOUT);
        var line = Settings.read();
        Options.step(Options.LAYOUT);
        var after = Settings.read();
        stored.restore();
        SettingsTest.assertSame(before.colours, [0xFFAA00, 0xFF0000, 0xFFAA00, 0xFF0000]);
        SettingsTest.assertSame(line.colours, [0xFFAA00, 0xFFAA00, 0xFF0000, 0xFF0000]);
        Test.assertEqual(line.font, Designs.ABACUS);
        SettingsTest.assertSame(after.colours, before.colours);
        Test.assertEqual(after.font, before.font);
        Test.assertEqual(after.layout, Columns.LAYOUT);
        return true;
    }

    // A made-up font: the tens' and the ones' lines of stems 60 px apart.
    (:test)
    static function theColumnsArePlacedByTheirStems(logger as Test.Logger) as Boolean {
        var m = LayoutTest.upright();
        m.add(60);
        m.addAll([-40, -34, -55, -34, -56, -57, -45, -34, -40, -46] as Array<Number>);
        Test.assertEqual(m.size(), Columns.FIELDS);
        // 1 2 over 0 9, on 200 by 220: two rows of 40, 20 apart, so 100 high from 60.
        var at = Layout.place(Columns.LAYOUT, 200, 220, m, [1, 2, 0, 9], new [8] as Array<Number>);
        LayoutTest.assertPlaces(at, [66, 60, 105, 60, 60, 120, 114, 120]);
        return true;
    }

    // Every digit's ink is on the screen, at each of the 1,440 times, in both alignments and both
    // sizes; and none of a digit's columns moves while it stays the same digit.
    (:test)
    static function theWholeTimeIsOnTheScreenInEveryAlignmentAndSize(logger as Test.Logger) as Boolean {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var height = screen.screenHeight;
        var round = screen.screenShape == System.SCREEN_SHAPE_ROUND;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var alignment = 0; alignment < 2; alignment++) {
                for (var size = 0; size < 2; size++) {
                    var settings = stacked(design, alignment, size);
                    var m = Fonts.metrics(settings.font);
                    Test.assertEqual(m.size(), size == StackedOptions.LARGEST ? Columns.FIELDS : Marks.START + MoreMarks.FIELDS);
                    for (var time = 0; time < 1440; time++) {
                        var digits = TimeText.digits(time / 60, time % 60, true);
                        Layout.place(settings.layout, width, height, m, digits, at);
                        for (var i = 0; i < 4; i++) {
                            var x0 = at[2 * i];
                            var y0 = at[2 * i + 1];
                            var x1 = x0 + Layout.width(m, digits[i]);
                            var y1 = y0 + m[Layout.HEIGHT] + 1;
                            if (!Layout.onScreen(round, x0, y0, x1, y1, width, height)) {
                                Test.assertMessage(false, Largest.name(settings.font) + ", layout " + settings.layout + " at "
                                    + digits + ": digit " + i + " off the screen, " + [x0, y0, x1, y1]);
                            }
                        }
                    }
                }
            }
        }
        return true;
    }

    // In columns the two lines of stems are as far to the left of the middle as to the right, and the
    // widest digits a digit gap apart, up to a pixel more on either side.
    (:test)
    static function theColumnsAreSymmetricAndADigitGapApart(logger as Test.Logger) as Boolean {
        var screen = System.getDeviceSettings();
        var width = screen.screenWidth;
        var at = new [8] as Array<Number>;
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var size = 0; size < 2; size++) {
                var font = stacked(design, StackedOptions.COLUMNS, size).font;
                var m = Fonts.metrics(font);
                var name = Largest.name(font);
                var right = 0;
                var left = width;
                for (var digit = 0; digit < 10; digit++) {
                    Layout.place(Columns.LAYOUT, width, screen.screenHeight, m, [digit, digit, digit, digit], at);
                    Test.assertMessage(at[0] == at[4] && at[2] == at[6], name + ": both rows alike");
                    Test.assertEqualMessage(at[2] - at[0], m[Columns.APART], name + ": the lines of stems");
                    var end = at[0] + Layout.width(m, digit);
                    right = end > right ? end : right;
                    left = at[2] < left ? at[2] : left;
                }
                // The 1 is a stem alone: its two edges are the same way off the middle on either side,
                // but for a leaning one, whose glyph is its ink's box all the same.
                Layout.place(Columns.LAYOUT, width, screen.screenHeight, m, [1, 1, 1, 1], at);
                Test.assertEqualMessage(at[0] + at[2] + Layout.width(m, 1), width, name + ": symmetric about the middle");
                var apart = left - right - m[Layout.GAP];
                Test.assertMessage(apart >= 0 && apart <= 2, name + ": the slots are " + apart + " px over a digit gap apart");
            }
        }
        return true;
    }

    // Each of Premium's fonts is as high and as wide as its metrics say, measured by a real Dc; and
    // larger than the one-line time's.
    (:test)
    static function everyLargestFontIsAsHighAndWideAsItsMetricsSay(logger as Test.Logger) as Boolean {
        var bitmap = Graphics.createBufferedBitmap({:width => 1, :height => 1}).get() as Graphics.BufferedBitmap;
        var dc = bitmap.getDc();
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var alignment = 0; alignment < 2; alignment++) {
                var number = stacked(design, alignment, StackedOptions.LARGEST).font;
                var name = Largest.name(number);
                var font = Fonts.load(number);
                var m = Fonts.metrics(number);
                logger.debug(name + ", alignment " + alignment + ": " + m[Layout.HEIGHT] + " px");
                Test.assertEqualMessage(Graphics.getFontHeight(font), m[Layout.HEIGHT], name + ": the height");
                Test.assertMessage(m[Layout.HEIGHT] > Fonts.metrics(design)[Layout.HEIGHT], name + ": larger");
                for (var digit = 0; digit < 10; digit++) {
                    Test.assertEqualMessage(dc.getTextWidthInPixels(digit.toString(), font),
                        Layout.width(m, digit), name + ": the width of " + digit);
                }
            }
        }
        return true;
    }

    // A change of any setting, from any combination, shows at the face's next drawing: the font, the
    // places and the colours are those a face started with the same settings draws. And the font it had
    // before is freed: the one in use is the only one.
    (:test)
    static function aChangeOfAnySettingShowsAtOnce(logger as Test.Logger) as Boolean {
        if (switchedToLite(logger)) {
            return true;
        }
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        var width = System.getDeviceSettings().screenWidth;
        var height = System.getDeviceSettings().screenHeight;
        var digits = [1, 2, 3, 0] as Array<Number>;
        StoredSettings.write([Designs.ABACUS, Layout.STACKED, Themes.ORANGE]);
        var face = app.getInitialView()[0] as Face;
        var menu = new SettingsMenuDelegate();
        var wrong = null;
        for (var row = 0; row < 8 && wrong == null; row++) {
            // The three settings step through their eight combinations; the design and the layout once in each.
            var keys = [Options.STACKED_SIZE, row % 2 == 1 ? Options.STACKED_ALIGNMENT : Options.THEME,
                row % 4 == 3 ? Options.STACKED_COLOURS : Options.DESIGN, Options.LAYOUT, Options.LAYOUT];
            for (var i = 0; i < keys.size() && wrong == null; i++) {
                var before = Settings.read().font;
                var old = (SettingsTest.draw(face, width, height, digits).fonts[0] as Object).weak();
                if (keys[i].equals(Options.DESIGN)) {     // chosen from its list, the next one
                    new StackingDelegate([]).onSelect(DesignListTest.row(Options.value(Options.DESIGN) + 1));
                } else {
                    menu.onSelect(new WatchUi.MenuItem("", null, keys[i], null));
                }
                var now = Settings.read();
                var got = SettingsTest.draw(face, width, height, digits);
                var want = Layout.place(now.layout, width, height, Fonts.metrics(now.font), digits, new [8] as Array<Number>);
                if (!same(got.places, want) || !same(got.colours as Array<Number>, now.colours)
                        || Graphics.getFontHeight(got.fonts[0]) != Fonts.metrics(now.font)[Layout.HEIGHT]) {
                    wrong = keys[i] + " did not show: " + got.places + ", not " + want;
                }
                if (old.stillAlive() != (before == now.font)) {
                    wrong = keys[i] + ": the font before is " + (old.stillAlive() ? "still held" : "gone, though it is still in use");
                }
            }
        }
        stored.restore();
        app.onSettingsChanged();
        Test.assertMessage(wrong == null, "" + wrong);
        return true;
    }

    // Premium's own designs have the numbers after Lite's (#31), each with its own font at the size of one
    // line, and nothing but its own fonts' metrics in its table. The numbers are what is stored, so they are
    // written out.
    (:test)
    static function premiumsOwnDesignsFollowLites(logger as Test.Logger) as Boolean {
        var names = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass", "Bristle", "Brush", "Hook", "Nib", "Pebble",
            "Pennant", "Quill", "Spanner", "Sway", "Tempo", "Twig"];
        Test.assertEqual(Designs.COUNT, names.size());
        for (var design = 0; design < names.size(); design++) {
            var name = names[design];
            Test.assertEqual(Largest.name(design), name);
            if (Edition.isPremium()) {     // the development build runs this as Lite, and as Premium again
                Test.assertEqual(Application.loadResource(Options.labels(Options.DESIGN)[design]) as String, name);
            }
            var table = Largest.table(design);
            Test.assertMessage(table.hasKey(name) && table.hasKey(name + "Largest") && table.hasKey(name + "Largest12"), name + ": its table has its fonts");
            Test.assertEqualMessage(table.size(), Largest.ofColumns(design) == null ? 3 : 4, name + ": and no other");
        }
        return true;
    }

    // Premium's own themes have the numbers after Lite's (#46, #52), each with its name and its colours. The numbers
    // are what is stored, so they are written out.
    (:test)
    static function premiumsOwnThemesFollowLites(logger as Test.Logger) as Boolean {
        if (switchedToLite(logger)) {
            return true;
        }
        var names = ["Orange", "Ice", "Meadow", "Dusk", "Paper", "Sun", "Leaf", "Ember", "Lavender"];
        var own = [[0xFFFFFF, 0xFFAA00], [0xFFFFFF, 0x00AA00], [0xFF0000, 0xAAAAAA], [0xAAAAFF, 0xAA55FF]];
        var labels = Options.labels(Options.THEME);
        Test.assertEqual(labels.size(), names.size());
        Test.assertEqual(Themes.COLOURS.size(), names.size());
        var stored = new StoredSettings();
        var got = [] as Array<Settings>;
        for (var theme = 5; theme < names.size(); theme++) {
            StoredSettings.write([Designs.HOURGLASS, Layout.LINE, theme]);
            got.add(Settings.read());
            StoredSettings.write([Designs.HOURGLASS, Layout.STACKED, theme, StackedOptions.BY_COLUMN]);
            got.add(Settings.read());
        }
        stored.restore();
        for (var theme = 0; theme < names.size(); theme++) {
            Test.assertEqual(Application.loadResource(labels[theme]) as String, names[theme]);
        }
        for (var i = 0; i < own.size(); i++) {
            var a = own[i][0];
            var b = own[i][1];
            SettingsTest.assertSame(got[2 * i].colours, [a, a, b, b]);
            SettingsTest.assertSame(got[2 * i + 1].colours, [a, b, a, b]);
            Test.assertEqual(got[2 * i].background, 0x000000);
        }
        return true;
    }

    // Premium's own rows in the watch's menu, after Lite's: a select on each shows its second value.
    (:test)
    static function theMenuStepsPremiumsOwnSettings(logger as Test.Logger) as Boolean {
        if (switchedToLite(logger)) {
            return true;
        }
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.HOURGLASS, Layout.STACKED, Themes.ORANGE]);
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var labels = [] as Array<String>;
        for (var i = 3; i < 7; i++) {
            var item = SettingsMenuTest.rowOf(views[0] as SettingsMenu, Options.KEYS[i]);
            labels.addAll([item.getLabel(), item.getSubLabel() as String]);
            (views[1] as SettingsMenuDelegate).onSelect(item);
            labels.add(item.getSubLabel() as String);
        }
        var settings = Settings.read();
        stored.restore();
        app.onSettingsChanged();
        var want = ["Stacked colours", "By row", "By column", "Stacked alignment", "Centre line", "Columns",
            "Stacked size", "As in one line", "Largest", "AM/PM bars", "Side by side", "One above the other"];
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(labels[i], want[i]);
        }
        Test.assertEqual(settings.layout, Columns.LAYOUT);
        Test.assertEqual(settings.font, Largest.font(Designs.HOURGLASS, true));
        Test.assertEqual(settings.font12, Largest.font12(Designs.HOURGLASS));
        Test.assertEqual(settings.marks, Marks.ONE_ABOVE_THE_OTHER);
        Test.assertEqual(settings.colours[1], settings.colours[3]);
        return true;
    }

    static function stacked(design as Number, alignment as Number, size as Number) as Settings {
        return StackedOptions.settings(design, Layout.STACKED, Themes.ORANGE, StackedOptions.BY_ROW, alignment, size);
    }

    // The tests that go by what is stored need Premium. The development build runs its suite as Lite, and
    // then these again as Premium (DevEditionTest). Never so in Premium's own build, whose EditionTest
    // says that it is Premium.
    static function switchedToLite(logger as Test.Logger) as Boolean {
        if (!Edition.isPremium()) {
            logger.debug("Premium's: DevEditionTest runs it with the switch on");
        }
        return !Edition.isPremium();
    }

    static function same(got as Array<Number>, want as Array<Number>) as Boolean {
        for (var i = 0; i < want.size(); i++) {
            if (got[i] != want[i]) {
                return false;
            }
        }
        return got.size() == want.size();
    }

}
