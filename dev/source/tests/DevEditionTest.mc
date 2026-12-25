using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Graphics;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// The switch, both ways: with it either way the development build is that edition. The proof is the
// store editions' own tests, run here with the switch set, and what each edition draws, written out in
// numbers that the store builds' suites hold themselves to (EditionDrawingTest).
(:test)
class DevEditionTest {

    (:test)
    static function asLiteItDrawsWhatLiteDraws(logger as Test.Logger) as Boolean {
        var before = turn(false);
        // Premium's settings are stored too, and must not matter.
        var passed = EditionDrawingTest.check(logger, false, Options.KEYS.size());
        turn(before);
        return passed;
    }

    (:test)
    static function asPremiumItDrawsWhatPremiumDraws(logger as Test.Logger) as Boolean {
        var before = turn(true);
        var passed = EditionDrawingTest.check(logger, true, Options.KEYS.size());
        turn(before);
        return passed;
    }

    // Those of the shared tests that go by the edition, as each: what is stored and read, the defaults,
    // the menu's rows and what select does on them, the list of the designs, and the face, awake and in always-on.
    (:test)
    static function asLiteItPassesLitesTests(logger as Test.Logger) as Boolean {
        var before = turn(false);
        Test.assertEqual(StoredSettings.count(), Options.LITE);
        var passed = shared(logger) && MarksTest.inLiteTheBarsAreAlwaysSideBySide(logger);
        turn(before);
        return passed;
    }

    (:test)
    static function asPremiumItPassesPremiumsTests(logger as Test.Logger) as Boolean {
        var before = turn(true);
        Test.assertEqual(StoredSettings.count(), Options.KEYS.size());
        var passed = shared(logger)
            && StackedTest.eachStoredSettingDoesItsOwn(logger)
            && StackedTest.theChoicesAreKeptWhileInOneLine(logger)
            && StackedTest.aChangeOfAnySettingShowsAtOnce(logger)
            && StackedTest.theMenuStepsPremiumsOwnSettings(logger)
            && StackedTest.premiumsOwnDesignsFollowLites(logger)
            && StackedTest.premiumsOwnThemesFollowLites(logger)
            && MoreMarksTest.theStoredPlaceIsTheOneDrawn(logger)
            && MoreMarksTest.theThreePlacesByName(logger);
        turn(before);
        return passed;
    }

    static function shared(logger as Test.Logger) as Boolean {
        return SettingsTest.everyStoredValueIsRead(logger)
            && SettingsTest.aValueOutsideItsListReadsAsTheDefault(logger)
            && SettingsTest.premiumsThemesAreTheDefaultInLiteAndKept(logger)
            && SettingsTest.aStepGoesToTheNextValueAndRoundToTheFirst(logger)
            && SettingsTest.aChangeOnThePhoneReachesTheFace(logger)
            && SettingsMenuTest.theMenuHasEverySettingThenAbout(logger)
            && SettingsMenuTest.selectStepsASettingAndShowsIt(logger)
            && SettingsMenuTest.premiumsRowsAreLockedInLiteAlone(logger)
            && SettingsMenuTest.aChangeOnThePhoneShowsInTheOpenMenu(logger)
            && DesignListTest.everyDesignHasARowWithItsPicture(logger)
            && DesignListTest.selectUsesADesignAndGoesBack(logger)
            && DesignListTest.selectOnALockedDesignDoesNothing(logger)
            && DesignListTest.anUnknownDesignOpensOnTheDefault(logger)
            && DesignListTest.aChangeOnThePhoneMovesTheMark(logger)
            && DesignListTest.aListIsClosedOnceAndFreed(logger)
            && DesignListTest.aPageIsOpenedOnce(logger)
            && FaceTest.sleepAndWakingChangeTheScene(logger);
    }

    // Select on the switch, through the menu and the delegate the app gives the system: the face, the open
    // menu and About change at once, and what Premium's settings were is there again afterwards.
    (:test)
    static function theSwitchShowsAtOnceAndKeepsPremiumsSettings(logger as Test.Logger) as Boolean {
        var before = turn(true);
        var stored = new StoredSettings();
        StoredSettings.write([0, Layout.STACKED, Themes.DUSK, StackedOptions.BY_COLUMN, StackedOptions.COLUMNS,
            StackedOptions.LARGEST]);
        var app = Application.getApp() as App;
        var face = app.getInitialView()[0] as Face;
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var menu = views[0] as SettingsMenu;
        var item = menu.getItem(0) as WatchUi.MenuItem;
        var shown = [] as Array<String>;
        var drawn = [] as Array<Array<Number>>;
        for (var i = 0; i < 3; i++) {
            shown.addAll([item.getLabel(), item.getSubLabel() as String,
                SettingsMenuTest.rowOf(menu, Options.STACKED_SIZE).getSubLabel() as String, DevAbout.page()[1]]);
            drawn.add(new DrawingRow().of(face));
            (views[1] as SettingsMenuDelegate).onSelect(item);
        }
        turn(true);
        stored.restore();
        turn(before);
        var want = ["Edition", "Premium", "Largest", "Premium",
            "Edition", "Lite", "As in one line · Premium", "Lite",
            "Edition", "Premium", "Largest", "Premium"];
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqualMessage(shown[i], want[i], "item " + i);
        }
        SettingsTest.assertSame(drawn[2], drawn[0]);
        // The first two digits: a colour each by column, one colour by row, as Lite has them.
        SettingsTest.assertSame(drawn[0].slice(1, 3) as Array<Number>, [0xFFAA00, 0xFF0000]);
        SettingsTest.assertSame(drawn[1].slice(1, 3) as Array<Number>, [0xFFAA00, 0xFFAA00]);
        return true;
    }

    // Premium's own designs in Lite (#31): each of their numbers draws as the default design and shows its
    // name on the menu's row, and is there again once the switch is back on Premium.
    (:test)
    static function aPremiumDesignIsTheDefaultInLiteAndKept(logger as Test.Logger) as Boolean {
        var before = turn(true);
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        var face = app.getInitialView()[0] as Face;
        var wrong = null;
        for (var design = 5; design < 16; design++) {
            StoredSettings.write([design, Layout.LINE, Themes.ORANGE]);
            app.onSettingsChanged();
            var premium = new DrawingRow().of(face).toString();
            turn(false);
            var lite = new DrawingRow().of(face).toString();
            var row = SettingsMenuTest.rowOf(new SettingsMenu(), Options.DESIGN).getSubLabel() as String;
            var read = Options.value(Options.DESIGN);
            turn(true);
            var again = new DrawingRow().of(face).toString();
            StoredSettings.write([Designs.HOURGLASS, Layout.LINE, Themes.ORANGE]);
            app.onSettingsChanged();
            var hourglass = new DrawingRow().of(face).toString();
            if (read != Designs.HOURGLASS || !row.equals("Hourglass") || !lite.equals(hourglass)
                    || premium.equals(hourglass) || !again.equals(premium)) {
                wrong = design + ": " + [read, row, premium, lite, again, hourglass];
            }
        }
        stored.restore();
        turn(before);
        Test.assertMessage(wrong == null, "" + wrong);
        return true;
    }

    // Premium's own themes in Lite (#46, #52): each of their numbers draws in the default theme and shows its name on
    // the menu's row, and is still stored, and drawn again, once the switch is back on Premium.
    (:test)
    static function aPremiumThemeIsTheDefaultInLiteAndKept(logger as Test.Logger) as Boolean {
        var before = turn(true);
        var stored = new StoredSettings();
        var face = (Application.getApp() as App).getInitialView()[0] as Face;
        var got = [] as Array<String>;
        for (var theme = 5; theme < 9; theme++) {
            StoredSettings.write([Designs.HOURGLASS, Layout.LINE, theme]);
            for (var i = 0; i < 3; i++) {
                turn(i != 1);
                got.add(SettingsMenuTest.rowOf(new SettingsMenu(), Options.THEME).getSubLabel() + " "
                    + new DrawingRow().of(face).slice(2, 4) + " " + Properties.getValue(Options.THEME));
            }
        }
        turn(true);
        stored.restore();
        turn(before);
        var names = ["Sun", "Leaf", "Ember", "Lavender"];
        var colours = [[0xFFFFFF, 0xFFAA00], [0xFFFFFF, 0x00AA00], [0xFF0000, 0xAAAAAA], [0xAAAAFF, 0xAA55FF]];
        for (var i = 0; i < got.size(); i++) {
            var want = i % 3 == 1 ? "Orange " + [0xFFFFFF, 0xFF5500] : names[i / 3] + " " + colours[i / 3];
            Test.assertEqual(got[i], want + " " + (5 + i / 3));
        }
        return true;
    }

    // A new install, and a stored value of another type, are Lite.
    (:test)
    static function itIsLiteUnlessTheSwitchIsOn(logger as Test.Logger) as Boolean {
        var before = Properties.getValue(Edition.SWITCH) as Properties.ValueType;
        var got = [] as Array<Boolean>;
        var values = [false, true, 1, "true"] as Array<Properties.ValueType>;
        for (var i = 0; i < values.size(); i++) {
            Properties.setValue(Edition.SWITCH, values[i]);
            got.add(Edition.isPremium());
        }
        Properties.setValue(Edition.SWITCH, before);
        Test.assertEqual(got.toString(), [false, true, false, false].toString());
        return true;
    }

    // dev/source is on dev.jungle's sourcePath alone. On a store build's this fails, on the name.
    (:test)
    static function theDevelopmentBuildHasItsOwnName(logger as Test.Logger) as Boolean {
        Test.assertEqual(Application.loadResource(Rez.Strings.AppName) as String, "BarDot Dev");
        Test.assertEqual(Application.loadResource(Rez.Strings.SettingsTitle) as String, "BarDot Dev");
        Test.assertMessage(Application.getApp() instanceof DevApp, "its own application");
        return true;
    }

    // Sets the switch, tells the app, and returns what it was.
    static function turn(premium as Boolean) as Boolean {
        var before = Edition.isPremium();
        Properties.setValue(Edition.SWITCH, premium);
        (Application.getApp() as App).onSettingsChanged();
        return before;
    }

}
