using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// The settings menu's delegate, counting the views that it would open and close.
(:test)
class PoppingDelegate extends SettingsMenuDelegate {

    var popped as Number = 0;
    var pushed as Number = 0;

    function initialize() {
        SettingsMenuDelegate.initialize();
    }

    function pop() as Void {
        popped++;
    }

    function push(page as [WatchUi.Views, WatchUi.InputDelegates]) as Void {
        pushed++;
    }

}


// The watch's menu. A watch face's tests may not push a view, so the pages are checked through
// SettingsMenu.pageFor (and in AboutTest and DesignListTest).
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

    // Select on every row but the design's, which opens a list (DesignListTest), through the menu and the
    // delegate the app gives the system: the next value is stored, shown on the row, and drawn by the face.
    (:test)
    static function selectStepsASettingAndShowsIt(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.ABACUS, Layout.LINE, Themes.ORANGE]);
        var face = app.getInitialView()[0] as Face;
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var menu = views[0] as SettingsMenu;
        var delegate = views[1] as SettingsMenuDelegate;
        var labels = [] as Array<String>;
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var item = rowOf(menu, Options.KEYS[i]);
            if (!Options.KEYS[i].equals(Options.DESIGN)) {
                delegate.onSelect(item);
            }
            labels.add(item.getSubLabel() as String);
        }
        var settings = Settings.read();
        var drawn = SettingsTest.draw(face, 280, 280, [1, 2, 3, 4]);
        stored.restore();
        app.onSettingsChanged();
        for (var i = 0; i < StoredSettings.count(); i++) {
            Test.assertEqualMessage(labels[i], nameOf(Options.KEYS[i], i == 0 ? 0 : 1),
                Options.KEYS[i] + " shows its second value, the design its first");
        }
        // Lite's layout and theme are at their second values; Premium's own are in StackedTest, and in
        // Lite below.
        Test.assertEqual(settings.font % Designs.COUNT, Designs.ABACUS);
        Test.assertMessage(settings.layout != Layout.LINE, "stacked");
        Test.assertEqual(drawn.colours[0] as Number, Themes.COLOURS[Themes.ICE][0]);
        SettingsTest.assertSame(drawn.colours as Array<Number>, settings.colours);
        return true;
    }

    // Both editions list the same rows, in the same order. In Lite, Premium's four show the value Lite
    // uses, marked; select on one changes nothing, stores nothing, and does not tell the face.
    (:test)
    static function premiumsRowsAreLockedInLiteAlone(logger as Test.Logger) as Boolean {
        var want = ["Design", "Layout", "Theme", "Stacked colours", "Stacked alignment", "Stacked size", "AM/PM bars",
            "About"];
        var first = ["By row", "Centre line", "As in one line", "Side by side"];
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.ABACUS, Layout.STACKED, Themes.DUSK]);
        var views = app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates];
        var menu = views[0] as SettingsMenu;
        var before = Settings.read();
        var after = before;
        var texts = [] as Array<String>;
        var stepped = false;
        for (var i = 0; i < want.size(); i++) {
            var item = rowOf(menu, i < Options.KEYS.size() ? Options.KEYS[i] : About.ID);
            texts.add(item.getLabel());
            if (i >= Options.LITE && i < Options.KEYS.size()) {
                texts.add(item.getSubLabel() as String);
                if (!Edition.isPremium()) {
                    (views[1] as SettingsMenuDelegate).onSelect(item);
                    stepped = stepped || Options.step(Options.KEYS[i]);
                    texts.add(item.getSubLabel() as String);
                }
            }
        }
        after = Settings.read();
        stored.restore();
        app.onSettingsChanged();
        var at = 0;
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(texts[at], want[i]);
            at++;
            if (i >= Options.LITE && i < Options.KEYS.size()) {
                var value = first[i - Options.LITE];
                Test.assertEqual(Options.locked(Options.KEYS[i]), !Edition.isPremium());
                Test.assertEqual(texts[at], Edition.isPremium() ? value : value + " · Premium");
                at++;
                if (!Edition.isPremium()) {
                    Test.assertEqualMessage(texts[at], value + " · Premium", want[i] + ": select changes nothing");
                    at++;
                }
            } else if (i < Options.LITE) {
                Test.assertMessage(!Options.locked(Options.KEYS[i]), want[i] + " is both editions'");
            }
        }
        Test.assertMessage(!stepped, "a locked setting is never written");
        Test.assertEqual(after.font, before.font);
        Test.assertEqual(after.layout, before.layout);
        SettingsTest.assertSame(after.colours, before.colours);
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
        var item = rowOf(views[0] as SettingsMenu, Options.DESIGN);
        var before = item.getSubLabel() as String;
        Properties.setValue(Options.DESIGN, Designs.HOURGLASS);
        app.onSettingsChanged();
        var after = item.getSubLabel() as String;
        stored.restore();
        Test.assertEqual(before, nameOf(Options.DESIGN, Designs.ABACUS));
        Test.assertEqual(after, nameOf(Options.DESIGN, Designs.HOURGLASS));
        return true;
    }

    (:test)
    static function theDesignAndAboutOpenAPageAndTheOthersNone(logger as Test.Logger) as Boolean {
        var page = SettingsMenu.pageFor(About.ID);
        Test.assertMessage(page != null && page[0] instanceof AboutView && page[1] instanceof AboutDelegate, "About's page");
        page = SettingsMenu.pageFor(Options.DESIGN);
        Test.assertMessage(page != null && page[0] instanceof DesignList && page[1] instanceof DesignListDelegate, "the design's list");
        for (var i = 1; i < Options.KEYS.size(); i++) {
            Test.assertMessage(SettingsMenu.pageFor(Options.KEYS[i]) == null, Options.KEYS[i] + " opens none");
        }
        return true;
    }

    // However many presses follow the back that closes the menu, it is closed once, and nothing else happens. A
    // press on a page over it comes first: that closes nothing here.
    (:test)
    static function theMenuIsClosedOnce(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        Properties.setValue(Options.LAYOUT, Layout.LINE);
        var menu = (app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates])[0] as SettingsMenu;
        var delegate = new PoppingDelegate();
        SettingsMenu.covered = true;
        delegate.onBack();
        var under = delegate.popped;
        SettingsMenu.covered = false;
        for (var press = 0; press < 3; press++) {
            delegate.onBack();
            delegate.onSelect(rowOf(menu, Options.LAYOUT));
            delegate.onSelect(rowOf(menu, About.ID));
        }
        var layout = Options.value(Options.LAYOUT);
        stored.restore();
        app.onSettingsChanged();
        Test.assertEqualMessage(under, 0, "not from under a page");
        Test.assertEqual(delegate.popped, 1);
        Test.assertEqualMessage(delegate.pushed, 0, "nothing opens over a closed menu");
        Test.assertEqual(layout, Layout.LINE);
        return true;
    }

    // A row of the menu the app gives the system, by its setting: the development build's has more rows
    // than SettingsMenu (dev/source/DevMenu.mc).
    static function rowOf(menu as SettingsMenu, id as String) as WatchUi.MenuItem {
        return menu.getItem(menu.findItemById(id)) as WatchUi.MenuItem;
    }

    // A value's name, from the strings, so that a design can be renamed there alone.
    static function nameOf(key as String, value as Number) as String {
        return Application.loadResource(Options.labels(key)[value]) as String;
    }

}
