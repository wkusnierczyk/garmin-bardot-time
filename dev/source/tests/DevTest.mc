using Toybox.Application;
using Toybox.Application.Storage;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;
using Toybox.Time;
using Toybox.WatchUi;

import Toybox.Lang;


// The figures: what is counted, kept, shown and logged. Each test puts back the figures it found.
(:test)
class DevTest {

    // An update counts as what it drew, once, through the face the app gives the system.
    (:test)
    static function anUpdateCountsAsWhatItDrew(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        Dev.figures = Dev.fresh(Time.now().value(), 900);
        var face = (Application.getApp() as App).getInitialView()[0] as Face;
        FaceTest.update(face);
        FaceTest.update(face);
        var awake = counts();
        face.onEnterSleep();
        FaceTest.update(face);
        var asleep = counts();
        face.onExitSleep();
        FaceTest.update(face);
        var again = counts();
        Dev.figures = kept;
        var alwaysOn = (System has :getDisplayMode) ? 1 : 0;
        SettingsTest.assertSame(awake, [2, 0, 0, 2]);
        SettingsTest.assertSame(asleep, [3 - alwaysOn, alwaysOn, 0, 3]);
        SettingsTest.assertSame(again, [4 - alwaysOn, alwaysOn, 0, 4]);
        return true;
    }

    static function counts() as Array<Number> {
        var f = Dev.figures;
        return [f[Dev.AWAKE + Dev.COUNT], f[Dev.ALWAYS_ON + Dev.COUNT], f[Dev.OFF + Dev.COUNT], f[Dev.OWN + Dev.COUNT]];
    }

    // The mean, the worst and the count of made-up times, and no scene's in another's.
    (:test)
    static function theTimesAddUp(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        Dev.figures = Dev.fresh(0, 900);
        var none = Dev.scene(Dev.AWAKE);
        var times = [12, 15, 11, 13];
        for (var i = 0; i < times.size(); i++) {
            Dev.add(Dev.AWAKE, times[i]);
        }
        Dev.add(Dev.ALWAYS_ON, 9);
        Dev.add(Dev.OFF, 0);
        var got = [Dev.scene(Dev.AWAKE), Dev.scene(Dev.ALWAYS_ON), Dev.scene(Dev.OFF), Dev.scene(Dev.OWN),
            Dev.updates().toString()];
        Dev.figures = kept;
        Test.assertEqual(none, "0/-/0");
        var want = ["4/12.8/15", "1/9.0/9", "1/0.0/0", "0/-/0", "6"];
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(got[i], want[i]);
        }
        return true;
    }

    (:test)
    static function theMemorysMostAndACharge(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        Dev.figures = Dev.fresh(0, 900);
        Dev.memory(20000, 100000);
        Dev.memory(30000, 90000);
        Dev.memory(25000, 95000);
        var memory = Dev.figures.slice(Dev.USED, Dev.PEAK + 1) as Array<Number>;
        Dev.battery(880, false);
        // A reading's wavering is no charge; a rise of 3 % is, and so is the charger, and it stays so.
        Dev.battery(909, false);
        var wavered = Dev.figures[Dev.CHARGED];
        Dev.battery(910, false);
        var risen = Dev.figures[Dev.CHARGED];
        Dev.battery(870, false);
        var after = Dev.figures[Dev.CHARGED];
        var battery = Dev.figures.slice(Dev.BATTERY_START, Dev.BATTERY + 1) as Array<Number>;
        Dev.figures = Dev.fresh(0, 900);
        Dev.battery(900, true);
        var charging = Dev.figures[Dev.CHARGED];
        Dev.figures = kept;
        SettingsTest.assertSame(memory, [25000, 95000, 30000]);
        SettingsTest.assertSame([wavered, risen, after, charging], [0, 1, 1, 1]);
        SettingsTest.assertSame(battery, [900, 870, 870]);
        return true;
    }

    // What is stored when the app stops is there when it starts again, and "Measure again" is a new start.
    // Anything stored that is not this version's figures is a new start too.
    (:test)
    static function theFiguresOutlastARestart(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        Dev.figures = Dev.fresh(1000, 900);
        Dev.add(Dev.AWAKE, 7);
        Dev.stop();
        Dev.figures = Dev.fresh(0, 0);
        Dev.start();
        var restarted = Dev.scene(Dev.AWAKE) + " " + Dev.figures[Dev.SINCE] + " " + Dev.figures[Dev.BATTERY_START];
        Dev.again();
        var again = Dev.updates();
        var since = Dev.figures[Dev.SINCE];
        var others = [null, 5, [1, 2], (Dev.fresh(0, 0) as Array<Storage.ValueType>).slice(0, 19).add("x")]
            as Array<Storage.ValueType or Null>;
        var whole = 0;
        for (var i = 0; i < others.size(); i++) {
            whole += Dev.isWhole(others[i]) ? 1 : 0;
        }
        // One number out of its range at a time: a count, a sum, a longest, the start, the battery, the
        // charge, the memory.
        var wrong = [[Dev.AWAKE + Dev.COUNT, -1], [Dev.OWN + Dev.SUM, Dev.FULL + 1], [Dev.ALWAYS_ON + Dev.WORST, -5],
            [Dev.SINCE, -1], [Dev.BATTERY_START, 1001], [Dev.BATTERY, -1], [Dev.CHARGED, 2], [Dev.PEAK, -1]] as Array<Array<Number>>;
        for (var i = 0; i < wrong.size(); i++) {
            var figures = Dev.fresh(1000, 900);
            figures[wrong[i][0]] = wrong[i][1];
            whole += Dev.isWhole(figures as Array<Storage.ValueType>) ? 1 : 0;
        }
        var fresh = Dev.isWhole(Dev.fresh(0, 1000) as Array<Storage.ValueType>);
        Dev.figures = kept;
        Dev.save();
        Test.assertEqual(restarted, "1/7.0/7 1000 900");
        Test.assertEqual(again, 0);
        Test.assertMessage(since > 1000000000, "it starts now");
        Test.assertEqual(whole, 0);
        Test.assert(fresh);
        return true;
    }

    // The question before a new start: only yes makes one.
    (:test)
    static function onlyYesMeasuresAgain(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        Dev.figures = Dev.fresh(0, 900);
        Dev.add(Dev.AWAKE, 7);
        new DevAgainDelegate().onResponse(WatchUi.CONFIRM_NO);
        var no = Dev.updates();
        new DevAgainDelegate().onResponse(WatchUi.CONFIRM_YES);
        var yes = Dev.updates();
        Dev.figures = kept;
        Dev.save();
        SettingsTest.assertSame([no, yes], [1, 0]);
        return true;
    }

    // A minute's work comes once a minute, whatever the updates; a save and a line when they are due.
    (:test)
    static function theMemoryIsReadOnceAMinute(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        var minute = Dev._minute;
        var logged = Dev._logged;
        Dev.figures = Dev.fresh(0, 900);
        Dev._minute = 1000;
        Dev._logged = 1000;
        Dev._saved = 1000;
        Dev.updated(Dev.AWAKE, 5, 55999);
        var early = Dev.figures[Dev.USED];
        // An update a minute after the last, or somewhat less, is due.
        Dev.updated(Dev.AWAKE, 5, 60900);
        var due = Dev.figures[Dev.USED];
        Dev.updated(Dev.AWAKE, 5, 60901);
        var after = [Dev._minute, Dev._logged, Dev._saved] as Array<Number>;
        Dev.updated(Dev.AWAKE, 5, 1000 + Dev.QUARTER);
        var saved = Dev._saved != 1000 && Dev._logged == 1000;
        Dev.updated(Dev.AWAKE, 5, 1000 + Dev.HOUR);
        var line = Dev._logged;
        Dev.figures = kept;
        Dev._minute = minute;
        Dev._logged = logged;
        Dev.save();
        Test.assertEqual(early, 0);
        Test.assert(due > 0);
        SettingsTest.assertSame(after, [60900, 1000, 1000]);
        Test.assertMessage(saved, "a save after a quarter of an hour, and no line");
        Test.assertEqual(line, 1000 + Dev.HOUR);
        return true;
    }

    // A sum near what a Number holds starts the measurement again, rather than turn negative.
    (:test)
    static function aFullSumStartsAgain(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        var counts = [] as Array<Number>;
        for (var at = 0; at <= Dev.OWN; at += 3) {
            Dev.figures = Dev.fresh(1000, 900);
            Dev.figures[at + Dev.COUNT] = 9;
            Dev.figures[at + Dev.SUM] = Dev.FULL;
            Dev.minute(Dev._minute);
            counts.add(Dev.figures[at + Dev.COUNT]);
            Dev.add(at, 1);
            Dev.minute(Dev._minute);
            counts.add(Dev.figures[at + Dev.COUNT]);
        }
        Dev.figures = kept;
        Dev.save();
        SettingsTest.assertSame(counts, [9, 0, 9, 0, 9, 0, 9, 0]);
        return true;
    }

    (:test)
    static function theRateIsByTheSecond(logger as Test.Logger) as Boolean {
        Test.assertEqual(DevPages.hourly(119, 119), "3600");
        Test.assertEqual(DevPages.hourly(10, 30), "1200");
        Test.assertEqual(DevPages.hourly(5, 0), "-");
        return true;
    }

    // The line's length bounds a day in the log, which the watch cuts at about 5 KB.
    (:test)
    static function aDaysLinesFitTheLog(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        widest();
        var line = Dev.line();
        Dev.figures = Dev.fresh(Time.now().value() - 7500, 971);
        Dev.memory(25600, 101376);
        Dev.battery(959, false);
        var early = Dev.line();
        Dev.figures = kept;
        logger.debug(line);
        // With the time, the edition and the line's end before and after it.
        Test.assertMessage(24 * (line.length() + 25) < 5000, line.length() + " characters");
        Test.assertEqual(early, "min=125 awake=0/-/0 aod=0/-/0 off=0 own=0/-/0 mem=25.0/99.0/25.0 bat=97.1>95.9");
        return true;
    }

    // Every line of every page, and of About, inside the screen, with figures wider than a day's.
    (:test)
    static function everyPageFitsTheScreen(logger as Test.Logger) as Boolean {
        var kept = Dev.figures;
        var screen = System.getDeviceSettings();
        widest();
        var pages = [] as Array<PageRecorder>;
        for (var page = 0; page <= DevPages.COUNT; page++) {
            var recorder = new PageRecorder();
            if (page < DevPages.COUNT) {
                DevPages.draw(recorder as Graphics.Dc, screen.screenWidth, screen.screenHeight, DevPages.groups(page));
            } else {
                DevAbout.draw(recorder as Graphics.Dc, screen.screenWidth, screen.screenHeight);
            }
            pages.add(recorder);
        }
        Dev.figures = kept;
        for (var page = 0; page < pages.size(); page++) {
            assertFits(pages[page], screen);
        }
        var about = pages[DevPages.COUNT];
        var want = ["Edition", Dev.edition(), "Version", About.version(), "Build", About.commit()];
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(about.texts[i], want[i]);
        }
        return true;
    }

    static function assertFits(page as PageRecorder, screen as System.DeviceSettings) as Void {
        var width = screen.screenWidth;
        for (var i = 0; i < page.texts.size(); i++) {
            var wide = page.getTextWidthInPixels(page.texts[i], page.fonts[i]);
            var left = (width - wide) / 2;
            var top = page.ys[i];
            if (!Layout.onScreen(screen.screenShape == System.SCREEN_SHAPE_ROUND, left, top, left + wide,
                    top + page.getFontHeight(page.fonts[i]), width, screen.screenHeight)) {
                Test.assertMessage(false, "\"" + page.texts[i] + "\" is not on the screen: " + wide + " px wide at " + top);
            }
        }
    }

    // Six-digit counts, four-digit times, a hundred hours.
    static function widest() as Void {
        var f = Dev.fresh(Time.now().value() - 360000, 1000);
        for (var at = 0; at <= Dev.OWN; at += 3) {
            f[at + Dev.COUNT] = 100000;
            f[at + Dev.SUM] = 99990000;
            f[at + Dev.WORST] = 1000;
        }
        f[Dev.CHARGED] = 1;
        f[Dev.USED] = 113000;
        f[Dev.FREE] = 113000;
        f[Dev.PEAK] = 113000;
        Dev.figures = f;
    }

    // The switch first, the edition's own rows, then the figures and the new start; each opens its page.
    (:test)
    static function theMenusRows(logger as Test.Logger) as Boolean {
        var menu = new DevMenu();
        var ids = [Edition.SWITCH];
        ids.addAll(Options.KEYS);
        ids.addAll([About.ID, DevMenu.FIGURES, DevMenu.AGAIN]);
        for (var i = 0; i < ids.size(); i++) {
            Test.assertEqual((menu.getItem(i) as WatchUi.MenuItem).getId() as String, ids[i]);
            Test.assertEqualMessage(DevMenu.pageFor(ids[i] as String) != null, i > Options.KEYS.size(), ids[i] + " opens a page");
        }
        Test.assertMessage(menu.getItem(ids.size()) == null, "nothing follows");
        // Again after a change: SettingsMenu's own refresh goes by places that are not this menu's.
        var before = labels(menu, ids.size());
        menu.refresh();
        Test.assertEqual(labels(menu, ids.size()), before);
        var page = DevMenu.pageFor(About.ID) as [WatchUi.Views, WatchUi.InputDelegates];
        Test.assertMessage(page[0] instanceof DevAboutView, "About has the edition");
        return true;
    }

    static function labels(menu as DevMenu, count as Number) as String {
        var out = "";
        for (var i = 0; i < count; i++) {
            var item = menu.getItem(i) as WatchUi.MenuItem;
            out += item.getLabel() + ": " + item.getSubLabel() + "; ";
        }
        return out;
    }

}
