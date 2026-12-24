using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Test;
using Toybox.WatchUi;

import Toybox.Lang;


// The list's delegate, which counts how often it goes back instead: a watch face's tests have no view to go
// back to.
(:test)
class StayingDelegate extends DesignListDelegate {

    var left as Number = 0;

    function initialize() {
        DesignListDelegate.initialize();
    }

    function leave() as Void {
        left++;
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
        var list = open();
        var delegate = new StayingDelegate();
        var wrong = null;
        for (var design = 0; design < own() && wrong == null; design++) {
            delegate.onSelect(list.getItem(design) as WatchUi.MenuItem);
            var got = [Properties.getValue(Options.DESIGN), SettingsMenuTest.rowOf(menu, Options.DESIGN).getSubLabel(),
                delegate.left, (list.getItem(design) as WatchUi.MenuItem).getSubLabel()].toString();
            var want = [design, NAMES[design], design + 1, "In use"].toString();
            var places = SettingsTest.draw(face, 280, 280, [1, 2, 3, 4]).places.toString();
            var right = Layout.place(Layout.LINE, 280, 280, Fonts.metrics(design), [1, 2, 3, 4], new [8] as Array<Number>).toString();
            if (!got.equals(want) || !places.equals(right)) {
                wrong = NAMES[design] + ": " + got + ", not " + want + ", or drawn at " + places + ", not " + right;
            }
        }
        var lines = linesOf(list);
        stored.restore();
        app.onSettingsChanged();
        Test.assertMessage(wrong == null, "" + wrong);
        assertLines(lines, own() - 1);
        return true;
    }

    // In Lite, select on Premium's designs does nothing at all: the list stays, and nothing is written, not
    // even the default over a number that Lite does not have.
    (:test)
    static function selectOnALockedDesignDoesNothing(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        Properties.setValue(Options.DESIGN, 1000);
        var list = open();
        var delegate = new StayingDelegate();
        for (var design = own(); design < NAMES.size(); design++) {
            delegate.onSelect(list.getItem(design) as WatchUi.MenuItem);
        }
        var kept = Properties.getValue(Options.DESIGN) as Number;
        var lines = linesOf(list);
        var chosen = Options.choose(Options.DESIGN, own()) || Options.choose(Options.DESIGN, -1);
        var after = Properties.getValue(Options.DESIGN) as Number;
        stored.restore();
        Test.assertEqual(delegate.left, 0);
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

    // Back leaves everything as it was. And a list that is closed is freed, and no longer told of changes.
    (:test)
    static function backChangesNothingAndTheListIsFreed(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        Properties.setValue(Options.DESIGN, Designs.BRICKS);
        var held = open().weak();
        var delegate = new StayingDelegate();
        delegate.onBack();
        var kept = Properties.getValue(Options.DESIGN) as Number;
        DesignList.refreshOpen();
        stored.restore();
        Test.assertEqual(delegate.left, 1);
        Test.assertEqual(kept, Designs.BRICKS);
        Test.assertMessage(!held.stillAlive(), "nothing holds a closed list");
        return true;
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
