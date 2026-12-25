using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.Application.Storage;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;
using Toybox.Time;
using Toybox.WatchUi;

import Toybox.Lang;


// The measurement's state while a test has its own: what it was, put back at the end, stored copies too.
(:test)
class DevKept {

    private var _figures as Array<Number> = Dev.figures;
    private var _times as Array<Array<Number>> = Dev.times;
    private var _first as Array<Boolean> = Dev._first;
    private var _other as Boolean = Dev._other;
    private var _minute as Number = Dev._minute;

    // An empty measurement of the set-up the face has.
    function initialize(since as Number, battery as Number) {
        Dev._first = [true, true] as Array<Boolean>;
        Dev._other = false;
        empty(since, battery);
    }

    static function empty(since as Number, battery as Number) as Void {
        Dev.figures = Dev.fresh(since, battery);
        Dev.figures[Dev.SETUP] = Dev.setup();
        Dev.figures[Dev.BUILD] = Dev.build();
        Dev.times = [Dev.zeros(Dev.BUCKETS), Dev.zeros(Dev.BUCKETS)] as Array<Array<Number>>;
    }

    function restore() as Void {
        Dev.figures = _figures;
        Dev.times = _times;
        Dev._first = _first;
        Dev._other = _other;
        Dev._minute = _minute;
        Dev.save();
    }

}


// The figures: what is counted, kept, shown and logged.
(:test)
class DevTest {

    // 12:00:00 UTC on a day of 2026.
    static const NOON = 1798113600;

    // An update counts as what it drew, once, through the face the app gives the system; the first of each scene
    // since the face started apart.
    (:test)
    static function anUpdateCountsAsWhatItDrew(logger as Test.Logger) as Boolean {
        var kept = new DevKept(Time.now().value(), 900);
        var face = (Application.getApp() as App).getInitialView()[0] as Face;
        FaceTest.update(face);
        FaceTest.update(face);
        FaceTest.update(face);
        var awake = counts();
        face.onEnterSleep();
        FaceTest.update(face);
        FaceTest.update(face);
        var asleep = counts();
        kept.restore();
        // Awake but for the first, the first, always-on alike, and the measuring's.
        SettingsTest.assertSame(awake, [2, 1, 0, 0, 3]);
        SettingsTest.assertSame(asleep, (System has :getDisplayMode) ? [2, 1, 1, 1, 5] : [4, 1, 0, 0, 5]);
        return true;
    }

    static function counts() as Array<Number> {
        var f = Dev.figures;
        return [Dev.counted(Dev.AWAKE), f[Dev.FIRST], Dev.counted(Dev.ALWAYS_ON), f[Dev.FIRST + 1], f[Dev.OWN]];
    }

    // Every time has its bucket, in order, and a bucket stands for the longest time in it.
    (:test)
    static function theBucketsCoverEveryTime(logger as Test.Logger) as Boolean {
        var kept = new DevKept(0, 900);
        var wrong = null;
        Dev.figures[Dev.WORST] = 100000;
        for (var ms = 0; ms <= 300; ms++) {
            var bucket = Dev.bucket(ms);
            var step = ms == 0 ? 0 : bucket - Dev.bucket(ms - 1);
            Dev.times[Dev.AWAKE] = Dev.zeros(Dev.BUCKETS);
            Dev.times[Dev.AWAKE][bucket] = 1;
            var shown = Dev.percentile(Dev.AWAKE, 50);
            var over = ms < 56 ? 0 : (ms < 120 ? 7 : (ms < 248 ? 31 : 100000));
            if (step < 0 || step > 1 || shown < ms || shown > ms + over) {
                wrong = ms + ": bucket " + bucket + ", shown as " + shown;
            }
        }
        var last = Dev.bucket(1000000);
        kept.restore();
        Test.assertMessage(wrong == null, "" + wrong);
        Test.assertEqual(last, Dev.BUCKETS - 1);
        return true;
    }

    // The median, the 95th percentile and the longest of made-up times; the first of a start in none of them.
    (:test)
    static function theTimesOfAScene(logger as Test.Logger) as Boolean {
        var kept = new DevKept(0, 900);
        var none = Dev.scene(Dev.AWAKE);
        Dev.count(Dev.AWAKE, 400);
        // 100 updates: 60 of 12 ms, 34 of 15, 5 of 31 and one of 90.
        for (var i = 0; i < 100; i++) {
            Dev.count(Dev.AWAKE, i < 60 ? 12 : (i < 94 ? 15 : (i < 99 ? 31 : 90)));
        }
        Dev.count(Dev.ALWAYS_ON, 80);
        Dev.count(Dev.ALWAYS_ON, 9);
        Dev.count(Dev.OFF, 0);
        // The face starts again.
        Dev._first = [true, true] as Array<Boolean>;
        Dev.count(Dev.AWAKE, 450);
        var got = [none, Dev.scene(Dev.AWAKE), Dev.scene(Dev.ALWAYS_ON), Dev.updates(Dev.AWAKE).toString(),
            Dev.updates(Dev.OFF).toString()];
        kept.restore();
        var want = ["0/0/0/0+0/0", "100/12/31/90+2/450", "1/9/9/9+1/80", "102", "1"];
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(got[i], want[i]);
        }
        return true;
    }

    // The most memory at any reading; and the battery's lowest before the first charge, with its time, which
    // nothing after the charge changes.
    (:test)
    static function theMemorysMostAndACharge(logger as Test.Logger) as Boolean {
        var kept = new DevKept(0, 900);
        Dev.memory(20000, 100000);
        Dev.memory(30000, 90000);
        Dev.memory(25000, 95000);
        var memory = Dev.figures.slice(Dev.USED, Dev.PEAK + 1) as Array<Number>;
        Dev.battery(880, false, 100);
        // A reading's wavering is no charge; a rise of 3 % is, and so is the charger, and it stays so.
        Dev.battery(909, false, 200);
        var wavered = Dev.figures[Dev.CHARGED];
        Dev.battery(880, false, 300);
        Dev.battery(910, false, 400);
        var risen = Dev.figures[Dev.CHARGED];
        Dev.battery(700, false, 500);
        var battery = Dev.figures.slice(Dev.BATTERY_START, Dev.CHARGED + 1) as Array<Number>;
        DevKept.empty(0, 900);
        Dev.battery(890, true, 100);
        var charging = Dev.figures.slice(Dev.BATTERY_START, Dev.CHARGED + 1) as Array<Number>;
        kept.restore();
        SettingsTest.assertSame(memory, [25000, 95000, 30000]);
        SettingsTest.assertSame([wavered, risen], [0, 1]);
        SettingsTest.assertSame(battery, [900, 700, 880, 300, 1]);
        SettingsTest.assertSame(charging, [900, 890, 900, 0, 1]);
        return true;
    }

    // What is stored when the app stops is there when it starts again, and the starts are counted.
    (:test)
    static function theFiguresOutlastARestart(logger as Test.Logger) as Boolean {
        var kept = new DevKept(1000, 900);
        Dev.count(Dev.AWAKE, 40);
        Dev.count(Dev.AWAKE, 7);
        Dev.stop();
        DevKept.empty(0, 0);
        Dev.start();
        var restarted = Dev.scene(Dev.AWAKE) + " " + Dev.figures[Dev.SINCE] + " " + Dev.figures[Dev.STARTS];
        Dev.count(Dev.AWAKE, 50);
        var first = Dev.scene(Dev.AWAKE);
        kept.restore();
        Test.assertEqual(restarted, "1/7/7/7+1/40 1000 1");
        Test.assertEqual(first, "1/7/7/7+2/50");
        return true;
    }

    // Anything stored that is not this version's figures is a new start: not an array, too few, not numbers,
    // or one number out of its range: a count, the reason, the start, the battery, the charge, the readings.
    (:test)
    static function whatIsNoFigureIsNotTaken(logger as Test.Logger) as Boolean {
        var wrong = [[Dev.WORST, -1], [Dev.REASON, 3], [Dev.SINCE, -1], [Dev.BATTERY_START, 1001], [Dev.BATTERY, -1],
            [Dev.LOWEST, 1001], [Dev.CHARGED, 2], [Dev.READINGS, Dev.HOURS + 1]] as Array<Array<Number>>;
        var taken = 0;
        for (var i = 0; i < wrong.size(); i++) {
            var figures = Dev.fresh(1000, 900);
            figures[wrong[i][0]] = wrong[i][1];
            taken += Dev.areFigures(figures as Array<Storage.ValueType>) ? 1 : 0;
        }
        Test.assertEqual(taken, 0);
        Test.assert(Dev.areFigures(Dev.fresh(0, 1000) as Array<Storage.ValueType>));
        Test.assert(!Dev.areNumbers(null, 2) && !Dev.areNumbers(5, 2) && !Dev.areNumbers([1], 2) && !Dev.areNumbers([1, "x"], 2));
        Test.assert(Dev.areNumbers([1, 0], 2));
        return true;
    }

    // Another setting: nothing is counted for a minute; put back, the measurement goes on, and kept, another starts
    // and says so. While the face does not run, another build, or another setting, does the same at a start.
    (:test)
    static function noFigureIsOfTwoSetUps(logger as Test.Logger) as Boolean {
        var stored = new StoredSettings();
        StoredSettings.write([0, Layout.LINE, Themes.ORANGE]);
        var kept = new DevKept(1000, 900);
        var got = [] as Array<Number>;
        Dev.count(Dev.AWAKE, 40);
        Properties.setValue(Options.THEME, Themes.ICE);
        Dev.changed();
        Dev.updated(Dev.AWAKE, 5, Dev._minute + 1000);
        got.addAll([Dev.updates(Dev.AWAKE), Dev.figures[Dev.SINCE]]);
        var said = DevPages.groups(DevPages.MEASURED)[2][0];
        Properties.setValue(Options.THEME, Themes.ORANGE);
        Dev.changed();
        Dev.updated(Dev.AWAKE, 5, Dev._minute + 1000);
        got.addAll([Dev.updates(Dev.AWAKE), Dev.figures[Dev.SINCE]]);
        Properties.setValue(Options.THEME, Themes.ICE);
        Dev.changed();
        Dev._minute -= Dev.MINUTE;
        Dev.updated(Dev.AWAKE, 5, System.getTimer());
        var after = Dev.figures[Dev.SINCE] > 1000;
        got.addAll([Dev.updates(Dev.AWAKE), Dev.figures[Dev.REASON], Dev.valueIn(Dev.figures[Dev.SETUP], 2)]);
        Dev.figures[Dev.BUILD] ^= 1;
        Dev.save();
        Dev.start();
        got.addAll([Dev.figures[Dev.REASON], Dev.figures[Dev.STARTS]]);
        Dev.figures[Dev.SETUP] ^= 1;
        Dev.save();
        Dev.start();
        got.add(Dev.figures[Dev.REASON]);
        stored.restore();
        Dev.remember();
        kept.restore();
        SettingsTest.assertSame(got, [1, 1000, 2, 1000, 0, Dev.SET_UP, Themes.ICE, Dev.BUILT, 1, Dev.SET_UP]);
        Test.assertMessage(after, "it starts now");
        Test.assertEqual(said, "set-up changed: not counted");
        return true;
    }

    // An app that ends without a stop loses the properties set since its start; they come back from storage.
    (:test)
    static function theSwitchAndTheSettingsOutlastAnEnd(logger as Test.Logger) as Boolean {
        var before = DevEditionTest.turn(true);
        var stored = new StoredSettings();
        var kept = new DevKept(1000, 900);
        StoredSettings.write([2, Layout.STACKED, Themes.DUSK, 1, 0, 1, 2]);
        Dev.changed();
        var set = Dev.setup();
        StoredSettings.write([0, 0, 0, 0, 0, 0, 0]);
        Properties.setValue(Edition.SWITCH, false);
        Dev.start();
        var back = Dev.setup();
        stored.restore();
        DevEditionTest.turn(before);
        kept.restore();
        Test.assertEqual(set.format("%08x"), "12131012");
        Test.assertEqual(back.format("%08x"), "12131012");
        return true;
    }

    // After an update that brings a setting, the copy that the build before it kept has one number fewer: the edition and
    // the settings it has come back, and the new one is as installed. One of any other length is left alone.
    (:test)
    static function aCopyFromBeforeTheLastSettingCounts(logger as Test.Logger) as Boolean {
        var before = DevEditionTest.turn(true);
        var stored = new StoredSettings();
        var kept = new DevKept(1000, 900);
        var got = [] as Array<String>;
        var copies = [[1, 2, Layout.STACKED, Themes.DUSK, 1, 0, 1], [1, 2, Layout.STACKED, Themes.DUSK, 1, 0]] as Array<Array<Number>>;
        for (var i = 0; i < copies.size(); i++) {
            StoredSettings.write([0, 0, 0, 0, 0, 0, 2]);
            Properties.setValue(Edition.SWITCH, false);
            Storage.setValue(Dev.CHOICES, copies[i] as Array<Storage.ValueType>);
            Dev.start();
            var switched = Edition.isPremium();
            Properties.setValue(Edition.SWITCH, true);
            got.add((switched ? "1 " : "0 ") + Dev.setup().format("%08x"));
        }
        stored.restore();
        DevEditionTest.turn(before);
        Dev.remember();
        kept.restore();
        Test.assertEqual(got[0], "1 12131010");
        Test.assertEqual(got[1], "0 10000002");
        return true;
    }

    // A set-up has a hexadecimal digit for each setting (Dev.setup), so a setting has room for 16 values:
    // Premium's designs are as many (#31), its themes 9 (#46, #52), and one design more would be read as another edition's.
    (:test)
    static function everyValueHasRoomInTheSetUp(logger as Test.Logger) as Boolean {
        var before = DevEditionTest.turn(true);
        var stored = new StoredSettings();
        var most = 0;
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var count = Options.labels(Options.KEYS[i]).size();
            most = count > most ? count : most;
        }
        StoredSettings.write([MoreDesigns.TWIG, Layout.STACKED, MoreThemes.LAVENDER, 0, 1, 1, 2]);
        var set = Dev.setup();
        stored.restore();
        DevEditionTest.turn(before);
        Test.assertMessage(most <= 16, "a setting has " + most + " values");
        Test.assertEqual(set.format("%08x"), "1f180112");
        Test.assertEqual(Dev.valueIn(set, 0), MoreDesigns.TWIG);
        Test.assertEqual(Dev.valueIn(set, 2), MoreThemes.LAVENDER);
        return true;
    }

    // The question before a new start: only yes makes one.
    (:test)
    static function onlyYesMeasuresAgain(logger as Test.Logger) as Boolean {
        var kept = new DevKept(1000, 900);
        Dev.count(Dev.AWAKE, 7);
        new DevAgainDelegate().onResponse(WatchUi.CONFIRM_NO);
        var no = Dev.updates(Dev.AWAKE);
        new DevAgainDelegate().onResponse(WatchUi.CONFIRM_YES);
        var yes = Dev.updates(Dev.AWAKE);
        kept.restore();
        SettingsTest.assertSame([no, yes], [1, 0]);
        return true;
    }

    // The minute's work comes once a minute, whatever the updates.
    (:test)
    static function theMemoryIsReadOnceAMinute(logger as Test.Logger) as Boolean {
        var kept = new DevKept(Time.now().value(), 900);
        Dev._minute = 1000;
        Dev.updated(Dev.AWAKE, 5, 55999);
        var early = Dev.figures[Dev.USED];
        // An update a minute after the last, or somewhat less, is due.
        Dev.updated(Dev.AWAKE, 5, 60900);
        var due = Dev.figures[Dev.USED];
        Dev.updated(Dev.AWAKE, 5, 60901);
        var minute = Dev._minute;
        kept.restore();
        Test.assertEqual(early, 0);
        Test.assert(due > 0);
        Test.assertEqual(minute, 60900);
        return true;
    }

    (:test)
    static function theRateIsByTheSecond(logger as Test.Logger) as Boolean {
        Test.assertEqual(DevPages.hourly(119, 119), "3600");
        Test.assertEqual(DevPages.hourly(10, 30), "1200");
        Test.assertEqual(DevPages.hourly(5, 0), "-");
        return true;
    }

    // A day in which the face starts and stops a hundred times, 13 minutes on and 1.4 off: a line and a reading
    // of the battery in every hour, and all of it within what the watch keeps of a log, two files of 5 KB, with
    // figures wider than a day's.
    (:test)
    static function aDayOfAHundredStartsHasALineAnHour(logger as Test.Logger) as Boolean {
        var kept = new DevKept(NOON, 900);
        widest();
        var length = Dev.prefix().length() + Dev.line().length() + 1;
        logger.debug(Dev.prefix() + Dev.line());
        var lines = 0;
        var hours = 0;
        var last = NOON / 3600;
        Dev.figures[Dev.LINE] = NOON;
        Dev.figures[Dev.READINGS] = 0;
        for (var start = 0; start < 100; start++) {
            var now = NOON + start * 864;
            for (var minute = 0; minute <= 13; minute++) {
                lines += Dev.hourly(now + minute * 60, minute == 13) ? 1 : 0;
                hours += (now + minute * 60) / 3600 == last ? 0 : 1;
                last = (now + minute * 60) / 3600;
            }
        }
        var readings = Dev.figures[Dev.READINGS];
        kept.restore();
        logger.debug(lines + " lines of " + length);
        Test.assertEqual(hours, 23);
        Test.assertEqual(readings, 23);
        Test.assertMessage(lines >= 23 && lines * length < 10000, lines + " lines of " + length);
        return true;
    }

    // The latest HOURS readings, the oldest going first, and the hour of the day of each.
    (:test)
    static function theBatteryByTheHour(logger as Test.Logger) as Boolean {
        var kept = new DevKept(NOON, 1000);
        for (var i = 0; i < Dev.HOURS + 2; i++) {
            Dev.figures[Dev.BATTERY] = 1000 - i;
            Dev.reading(NOON + i * 3600);
        }
        var f = Dev.figures;
        var got = [f[Dev.READINGS], f[Dev.HISTORY] % 10000, f[Dev.FIELDS - 1] % 10000,
            (f[Dev.FIELDS - 1] / 10000 - f[Dev.HISTORY] / 10000 + 24) % 24];
        var pages = DevPages.count();
        var first = DevPages.groups(DevPages.BATTERY_BY_THE_HOUR)[0];
        var second = DevPages.groups(DevPages.BATTERY_BY_THE_HOUR + 1)[0];
        kept.restore();
        SettingsTest.assertSame(got, [36, 998, 963, 11]);
        Test.assertEqual(pages, 6);
        Test.assertEqual(first.size(), 7);
        Test.assertEqual(second.size(), 7);
        Test.assertMessage(first[1].find("h 99.8  ") != null && second[6].find("h 96.3") != null, first[1] + ", " + second[6]);
        return true;
    }

    // The line, as the documentation explains it.
    (:test)
    static function theLine(logger as Test.Logger) as Boolean {
        var kept = new DevKept(Time.now().value() - 7500, 971);
        Dev.memory(25600, 101376);
        Dev.battery(710, false, NOON);
        Dev.battery(955, false, NOON + 60);
        Dev.figures[Dev.STARTS] = 88;
        var line = Dev.line();
        var at = Dev.clock(NOON);
        kept.restore();
        Test.assertEqual(line, "m125 n88 aw 0/0/0/0+0/0 ao 0/0/0/0+0/0 of 0 own -/0 kb 25/99/25 b 97.1>71.0@" + at + ">95.5c");
        return true;
    }

    // Every line of every page, and of About, inside the screen, with figures wider than a day's.
    (:test)
    static function everyPageFitsTheScreen(logger as Test.Logger) as Boolean {
        var kept = new DevKept(0, 900);
        var screen = System.getDeviceSettings();
        widest();
        var pages = [] as Array<PageRecorder>;
        var count = DevPages.count();
        for (var page = 0; page <= count; page++) {
            var recorder = new PageRecorder();
            if (page < count) {
                DevPages.draw(recorder as Graphics.Dc, screen.screenWidth, screen.screenHeight, DevPages.groups(page));
            } else {
                DevAbout.draw(recorder as Graphics.Dc, screen.screenWidth, screen.screenHeight);
            }
            pages.add(recorder);
        }
        // The first page in every set-up's longest words.
        var setups = [0x00000000, 0x10000000, 0x14100000, 0x12101000, 0x12141110, 0x1c141112, 0x1c141001, 0x1c181111] as Array<Number>;
        for (var i = 0; i < setups.size() * 2; i++) {
            Dev.figures[Dev.SETUP] = setups[i / 2];
            Dev._other = i % 2 == 1;
            var recorder = new PageRecorder();
            DevPages.draw(recorder as Graphics.Dc, screen.screenWidth, screen.screenHeight, DevPages.groups(DevPages.MEASURED));
            pages.add(recorder);
        }
        var theme = DevPages.valueOf(2);
        kept.restore();
        Test.assertEqual(count, 6);
        // Of the last set-up, whichever edition the switch is on now.
        Test.assertEqual(theme, "Lavender");
        for (var page = 0; page < pages.size(); page++) {
            assertFits(pages[page], screen);
        }
        var about = pages[count];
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

    // Six-digit counts, four-digit times, a hundred hours and as many starts, a battery that stayed full.
    static function widest() as Void {
        var now = Time.now().value();
        DevKept.empty(now - 360000, 1000);
        var f = Dev.figures;
        for (var scene = Dev.AWAKE; scene <= Dev.ALWAYS_ON; scene++) {
            Dev.times[scene][Dev.BUCKETS - 1] = 100000;
            f[Dev.WORST + scene] = 1000;
            f[Dev.FIRST + scene] = 1000;
            f[Dev.FIRST_WORST + scene] = 1000;
        }
        f[Dev.REASON] = Dev.SET_UP;
        f[Dev.STARTS] = 1000;
        f[Dev.OFF_COUNT] = 100000;
        f[Dev.OWN] = 100000;
        f[Dev.OWN_SUM] = 99990000;
        f[Dev.OWN_WORST] = 1000;
        f[Dev.LOWEST_AT] = now;
        f[Dev.CHARGED] = 1;
        f[Dev.USED] = 113000;
        f[Dev.FREE] = 113000;
        f[Dev.PEAK] = 113000;
        f[Dev.READINGS] = Dev.HOURS;
        for (var i = Dev.HISTORY; i < Dev.FIELDS; i++) {
            f[i] = 231000;
        }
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
