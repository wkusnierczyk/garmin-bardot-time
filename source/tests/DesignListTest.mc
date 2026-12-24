using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// The list's delegate, with a stand-in for the watch's stack of views, which holds the views it is given until
// they are popped, the last one first. A watch face's tests cannot push or pop a view of the watch's own.
(:test)
class StackingDelegate extends DesignListDelegate {

    var views as Array<WatchUi.Views>;
    var closed as Number = 0;

    function initialize(stack as Array<WatchUi.Views>) {
        DesignListDelegate.initialize();
        views = stack;
    }

    function pop() as Void {
        closed++;
        if (views.size() > 0) {
            views = views.slice(0, views.size() - 1);
        }
    }

}


// The settings menu's delegate, which keeps what it would push.
(:test)
class PushingDelegate extends SettingsMenuDelegate {

    var pushed as Array<WatchUi.Views> = [];

    function initialize() {
        SettingsMenuDelegate.initialize();
    }

    function push(page as [WatchUi.Views, WatchUi.InputDelegates]) as Void {
        pushed.add(page[0]);
    }

}


// The list of the designs (DesignList), as the settings menu opens it. The development build runs these as
// Lite and as Premium (DevEditionTest).
(:test)
class DesignListTest {

    // Written out, since the numbers are what is stored.
    static const NAMES = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass", "Bristle", "Brush", "Hook", "Nib",
        "Pebble", "Pennant", "Quill", "Spanner", "Sway", "Tempo", "Twig"] as Array<String>;
    static const LITES = 5;

    // Every design in both editions, in the same order, each with a picture, and all pictures of one size. The
    // one in use is marked, and has the focus; in Lite, Premium's are marked as such.
    (:test)
    static function everyDesignHasARowWithItsPicture(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var texts = [] as Array<Array<String>>;
        var focuses = [] as Array<Number>;
        var used = [Designs.BRICKS, own() - 1] as Array<Number>;
        var pictures = [] as Array<String>;
        for (var i = 0; i < used.size(); i++) {
            Properties.setValue(Options.DESIGN, used[i]);
            var list = open();
            texts.add(linesOf(list));
            focuses.add(list.focus);
            Test.assertMessage(list.getItem(NAMES.size()) == null, "and no more rows");
            for (var design = 0; design < NAMES.size(); design++) {
                var row = list.getItem(design) as WatchUi.IconMenuItem;
                texts[i].add(row.getLabel());
                pictures.add((row.getIcon() as WatchUi.Bitmap).getDimensions().toString());
            }
        }
        stored.restore();
        for (var i = 0; i < used.size(); i++) {
            Test.assertEqual(focuses[i], used[i]);
            assertLines(texts[i], used[i]);
            for (var design = 0; design < NAMES.size(); design++) {
                Test.assertEqual(texts[i][NAMES.size() + design], NAMES[design]);
                Test.assertEqual(pictures[i * NAMES.size() + design], pictures[0]);
            }
        }
        return true;
    }

    // Select on each of the edition's designs: it is stored, the face draws in it, the mark moves to it, the
    // settings menu below has its name, and the list goes back, once.
    (:test)
    static function selectUsesADesignAndGoesBack(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        StoredSettings.write([Designs.HOURGLASS, Layout.LINE, Themes.ORANGE]);
        var face = app.getInitialView()[0] as Face;
        var menu = (app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates])[0] as SettingsMenu;
        var lines = [] as Array<Array<String>>;
        var wrong = null;
        for (var design = 0; design < own() && wrong == null; design++) {
            var list = open();
            var delegate = new StackingDelegate([menu, list]);
            delegate.onSelect(list.getItem(design) as WatchUi.MenuItem);
            lines.add(linesOf(list));
            var got = [Properties.getValue(Options.DESIGN), SettingsMenuTest.rowOf(menu, Options.DESIGN).getSubLabel(),
                delegate.closed].toString();
            var want = [design, NAMES[design], 1].toString();
            var places = SettingsTest.draw(face, 280, 280, [1, 2, 3, 4]).places.toString();
            var right = Layout.place(Layout.LINE, 280, 280, Fonts.metrics(design), [1, 2, 3, 4], new [8] as Array<Number>).toString();
            if (!got.equals(want) || !places.equals(right)) {
                wrong = NAMES[design] + ": " + got + ", not " + want + ", or drawn at " + places + ", not " + right;
            }
        }
        stored.restore();
        app.onSettingsChanged();
        Test.assertMessage(wrong == null, "" + wrong);
        for (var design = 0; design < own(); design++) {
            assertLines(lines[design], design);
        }
        return true;
    }

    // In Lite, select on Premium's designs does nothing at all: the list stays, and nothing is written, not
    // even the default over a number that Lite does not have.
    (:test)
    static function selectOnALockedDesignDoesNothing(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        Properties.setValue(Options.DESIGN, 1000);
        var list = open();
        var delegate = new StackingDelegate([list]);
        for (var design = own(); design < NAMES.size(); design++) {
            delegate.onSelect(list.getItem(design) as WatchUi.MenuItem);
        }
        var kept = Properties.getValue(Options.DESIGN) as Number;
        var lines = linesOf(list);
        var chosen = Options.choose(Options.DESIGN, own()) || Options.choose(Options.DESIGN, -1);
        var after = Properties.getValue(Options.DESIGN) as Number;
        stored.restore();
        Test.assertEqual(delegate.closed, 0);
        Test.assertEqual(kept, 1000);
        Test.assertMessage(!chosen && after == 1000, "nor is one that the edition does not have");
        assertLines(lines, Designs.HOURGLASS);
        return true;
    }

    // A number the edition does not have reads as the default, which is then the one in use.
    (:test)
    static function anUnknownDesignOpensOnTheDefault(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var values = [own(), 1000, -1] as Array<Number>;
        var focuses = [] as Array<Number>;
        var lines = [] as Array<Array<String>>;
        for (var i = 0; i < values.size(); i++) {
            Properties.setValue(Options.DESIGN, values[i]);
            var list = open();
            focuses.add(list.focus);
            lines.add(linesOf(list));
        }
        stored.restore();
        for (var i = 0; i < values.size(); i++) {
            Test.assertEqual(focuses[i], Designs.HOURGLASS);
            assertLines(lines[i], Designs.HOURGLASS);
        }
        return true;
    }

    // As the system does it for a change on the phone: the property first, then onSettingsChanged.
    (:test)
    static function aChangeOnThePhoneMovesTheMark(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        Properties.setValue(Options.DESIGN, Designs.ABACUS);
        var list = open();
        var before = linesOf(list);
        Properties.setValue(Options.DESIGN, Designs.CUSHION);
        app.onSettingsChanged();
        var after = linesOf(list);
        stored.restore();
        app.onSettingsChanged();
        assertLines(before, Designs.ABACUS);
        assertLines(after, Designs.CUSHION);
        return true;
    }

    // However many presses follow the one that closes the list, it is closed once: the design is that of the
    // first, and the settings menu stays. And the stack held the last reference to the list: closed, it is freed.
    //
    // What this cannot show, since a watch face's tests have no view to pop: that pop takes the list off the
    // watch's own stack (tools/check-settings.py holds it to WatchUi.popView), and that the watch lets go of a
    // view it has popped.
    (:test)
    static function aListIsClosedOnceAndFreed(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        var menu = (app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates])[0] as SettingsMenu;
        var got = [] as Array<String>;
        for (var first = 0; first < 2; first++) {
            Properties.setValue(Options.DESIGN, Designs.BRICKS);
            var delegate = new StackingDelegate([menu, open()]);
            var list = (delegate.views[1] as DesignList).weak();
            var before = list.stillAlive();
            if (first == 0) {
                delegate.onBack();
            } else {
                delegate.onSelect(row(Designs.NOTATION));
            }
            var after = list.stillAlive();
            delegate.onSelect(row(Designs.CUSHION));
            delegate.onBack();
            delegate.onBack();
            got.add([before, after, delegate.closed, delegate.views.size(), delegate.views.indexOf(menu),
                Properties.getValue(Options.DESIGN)].toString());
        }
        stored.restore();
        app.onSettingsChanged();
        Test.assertEqualMessage(got[0], [true, false, 1, 1, 0, Designs.BRICKS].toString(), "back");
        Test.assertEqualMessage(got[1], [true, false, 1, 1, 0, Designs.NOTATION].toString(), "select");
        return true;
    }

    // However many presses follow the select that opens the list, or About, it is opened once, and nothing else
    // changes; and it can be opened again when it has gone back.
    (:test)
    static function aPageIsOpenedOnce(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        var app = Application.getApp() as App;
        Properties.setValue(Options.LAYOUT, Layout.LINE);
        var menu = (app.getSettingsView() as [WatchUi.Views, WatchUi.InputDelegates])[0] as SettingsMenu;
        var delegate = new PushingDelegate();
        var opened = [] as Array<Number>;
        for (var i = 0; i < 2; i++) {
            for (var press = 0; press < 3; press++) {
                delegate.onSelect(SettingsMenuTest.rowOf(menu, Options.DESIGN));
                delegate.onSelect(SettingsMenuTest.rowOf(menu, Options.LAYOUT));
                delegate.onBack();
            }
            opened.add(delegate.pushed.size());
            new StackingDelegate([]).onBack();      // the list's, which goes back
        }
        var covered = SettingsMenu.covered;
        for (var press = 0; press < 3; press++) {
            delegate.onSelect(SettingsMenuTest.rowOf(menu, About.ID));
        }
        var layout = Options.value(Options.LAYOUT);
        menu = new SettingsMenu();                  // a new menu has nothing over it
        var fresh = SettingsMenu.covered;
        stored.restore();
        app.onSettingsChanged();
        Test.assertEqual(opened.toString(), [1, 2].toString());
        Test.assertMessage(!covered && !fresh, "the menu answers again");
        Test.assertEqual(delegate.pushed.size(), 3);
        Test.assertMessage(delegate.pushed[0] instanceof DesignList && delegate.pushed[2] instanceof AboutView, "the list, and About");
        Test.assertEqual(layout, Layout.LINE);
        return true;
    }

    static function row(design as Number) as WatchUi.MenuItem {
        return new WatchUi.MenuItem("", null, design, null);
    }

    // The list, as select on the settings menu's row opens it.
    static function open() as DesignList {
        return (SettingsMenu.pageFor(Options.DESIGN) as [WatchUi.Views, WatchUi.InputDelegates])[0] as DesignList;
    }

    // How many designs the edition has.
    static function own() as Number {
        return Edition.isPremium() ? NAMES.size() : LITES;
    }

    // Each row's second line, "null" for none.
    static function linesOf(list as DesignList) as Array<String> {
        var lines = [] as Array<String>;
        for (var design = 0; design < NAMES.size(); design++) {
            lines.add("" + (list.getItem(design) as WatchUi.MenuItem).getSubLabel());
        }
        return lines;
    }

    static function assertLines(lines as Array<String>, used as Number) as Void {
        for (var design = 0; design < NAMES.size(); design++) {
            var want = design == used ? "In use" : (design < own() ? "null" : "Premium");
            Test.assertEqualMessage(lines[design], want, NAMES[design] + "'s second line");
        }
    }

}
