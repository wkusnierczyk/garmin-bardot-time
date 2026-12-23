using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// The watch's menu. A watch face's tests may not push a view, so About's page is checked through
// SettingsMenu.pageFor (and in AboutTest).
(:test)
class SettingsMenuTest {

    (:test)
    static function theMenuHasEverySettingThenAbout(logger as Test.Logger) as Boolean {
        var menu = new SettingsMenu();
        var n = Options.KEYS.size();
        for (var i = 0; i < n; i++) {
            var key = Options.KEYS[i];
            var item = menu.getItem(i) as WatchUi.MenuItem;
            Test.assertEqual(item.getId() as String, key);
            Test.assertEqual(item.getLabel(), Application.loadResource(Options.name(key)) as String);
            Test.assertEqual(item.getSubLabel() as String, SettingsMenu.labelOf(key));
        }
        var last = menu.getItem(n) as WatchUi.MenuItem;
        Test.assertEqual(last.getId() as String, About.ID);
        Test.assertEqual(last.getLabel(), "About");
        Test.assertMessage(menu.getItem(n + 1) == null, "nothing follows About");
        return true;
    }

    // Select on every row, through the menu and the delegate the app gives the system: the next
    // value is stored, shown on the row, and drawn by the face.
    (:test)
    static function selectStepsASettingAndShowsIt(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.GEOMETRIC, Layout.LINE, Themes.ORANGE]);
        var face = app.getInitialView()[0] as Face;
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var menu = views[0] as SettingsMenu;
        var delegate = views[1] as SettingsMenuDelegate;
        var labels = [] as Array<String>;
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var item = menu.getItem(i) as WatchUi.MenuItem;
            delegate.onSelect(item);
            labels.add(item.getSubLabel() as String);
        }
        var settings = Settings.read();
        var drawn = SettingsTest.draw(face, 280, 280, [1, 2, 3, 4]);
        stored.restore();
        app.onSettingsChanged();
        for (var i = 0; i < Options.KEYS.size(); i++) {
            Test.assertEqualMessage(labels[i], nameOf(Options.KEYS[i], 1), Options.KEYS[i] + " shows its second value");
        }
        // Lite's three settings are at their second values; Premium's own are in StackedTest.
        Test.assertEqual(settings.font % Designs.COUNT, Designs.NOTATION);
        Test.assertMessage(settings.layout != Layout.LINE, "stacked");
        Test.assertEqual(drawn.colours[0] as Number, Themes.COLOURS[Themes.ICE][0]);
        SettingsTest.assertSame(drawn.colours as Array<Number>, settings.colours);
        return true;
    }

    // A change on the phone while the menu is open shows there, so that select steps from the value
    // the row names.
    (:test)
    static function aChangeOnThePhoneShowsInTheOpenMenu(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([0, 0, 0]);
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var item = (views[0] as SettingsMenu).getItem(0) as WatchUi.MenuItem;
        var before = item.getSubLabel() as String;
        Properties.setValue(Options.DESIGN, Designs.WAISTED_SLANTED);
        app.onSettingsChanged();
        var after = item.getSubLabel() as String;
        stored.restore();
        Test.assertEqual(before, nameOf(Options.DESIGN, Designs.GEOMETRIC));
        Test.assertEqual(after, nameOf(Options.DESIGN, Designs.WAISTED_SLANTED));
        return true;
    }

    (:test)
    static function aboutOpensItsPageAndASettingNone(logger as Test.Logger) as Boolean {
        var page = SettingsMenu.pageFor(About.ID);
        Test.assertMessage(page != null && page[0] instanceof AboutView && page[1] instanceof AboutDelegate, "About's page");
        for (var i = 0; i < Options.KEYS.size(); i++) {
            Test.assertMessage(SettingsMenu.pageFor(Options.KEYS[i]) == null, Options.KEYS[i] + " opens none");
        }
        return true;
    }

    // A value's name, from the strings, so that a design can be renamed there alone.
    static function nameOf(key as String, value as Number) as String {
        return Application.loadResource(Options.labels(key)[value]) as String;
    }

}
