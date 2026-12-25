using Toybox.Application;
using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The figures (Dev) on pages of plain text, to be photographed. Up, down and select turn them, and back
// returns to the menu. They are read when a page is drawn.
class DevPages extends WatchUi.View {

    // Then the battery by the hour, READINGS to a page.
    enum { MEASURED, TIMES, RATES, MEMORY_AND_BATTERY, BATTERY_BY_THE_HOUR }

    static const READINGS = 18;

    private var _page as Number = MEASURED;

    function initialize() {
        View.initialize();
    }

    function turn(by as Number) as Void {
        _page = (_page + by + count()) % count();
        WatchUi.requestUpdate();
    }

    static function count() as Number {
        return BATTERY_BY_THE_HOUR + (Dev.figures[Dev.READINGS] > READINGS ? 2 : 1);
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
        Dev.read();
        draw(dc, dc.getWidth(), dc.getHeight(), groups(_page));
    }

    // The groups one under the other, centred on the screen: each one's first line in grey, since it says
    // what the others are, and those in white. Apart from the view so that a test can draw them into a
    // recorder.
    static function draw(dc as Graphics.Dc, width as Number, height as Number, groups as Array<Array<String>>) as Void {
        var count = 0;
        for (var i = 0; i < groups.size(); i++) {
            count += groups[i].size();
        }
        var line = dc.getFontHeight(Graphics.FONT_XTINY);
        var y = (height - count * line) / 2;
        for (var i = 0; i < groups.size(); i++) {
            for (var j = 0; j < groups[i].size(); j++) {
                dc.setColor(j == 0 ? Graphics.COLOR_LT_GRAY : Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
                dc.drawText(width / 2, y, Graphics.FONT_XTINY, groups[i][j], Graphics.TEXT_JUSTIFY_CENTER);
                y += line;
            }
        }
    }

    // A page's lines: DevTest holds them to the screen.
    static function groups(page as Number) as Array<Array<String>> {
        switch (page) {
            case MEASURED: return measured();
            case TIMES: return [["median / 95 % / worst, ms"], times(Dev.AWAKE), times(Dev.ALWAYS_ON)] as Array<Array<String>>;
            case RATES: return rates();
            case MEMORY_AND_BATTERY: return memoryAndBattery();
        }
        return [byTheHour((page - BATTERY_BY_THE_HOUR) * READINGS)] as Array<Array<String>>;
    }

    // What was measured, and since when: the build, the edition, the settings by their values' names, two to
    // a line, and why the measurement started. With them one set of photographs is a whole record.
    static function measured() as Array<Array<String>> {
        var f = Dev.figures;
        var premium = (f[Dev.SETUP] >> (4 * Options.KEYS.size())) == 1;
        var what = [About.commit(), (premium ? "Premium, " : "Lite, ") + valueOf(0)] as Array<String>;
        for (var i = 1; i < (premium ? Options.KEYS.size() : Options.LITE); i += 2) {
            var next = i + 1 < Options.KEYS.size() ? ", " + valueOf(i + 1) : "";
            what.add(valueOf(i) + next);
        }
        var why = ["", "another set-up", "another build"][f[Dev.REASON]] as String;
        return [
            what,
            ["Since " + Dev.date(f[Dev.SINCE]) + " " + Dev.clock(f[Dev.SINCE]), duration() + ", " + f[Dev.STARTS] + " starts"],
            Dev._other ? ["set-up changed: not counted"] : why.equals("") ? [] : [why]
        ] as Array<Array<String>>;
    }

    // By Premium's labels, whatever the edition is now: the figures may be of the one before the switch.
    static function valueOf(place as Number) as String {
        var key = Options.KEYS[place];
        var labels = key.equals(Options.DESIGN) ? Designs.labels()
            : key.equals(Options.THEME) ? MoreThemes.labels() : Options.labels(key);
        return Application.loadResource(labels[Dev.valueIn(Dev.figures[Dev.SETUP], place)]) as String;
    }

    static function times(scene as Number) as Array<String> {
        var f = Dev.figures;
        var name = scene == Dev.AWAKE ? "Awake" : "Always-on";
        if (scene == Dev.ALWAYS_ON && !(System has :getDisplayMode)) {
            return [name, "none on this watch"];
        }
        return [
            name + ", " + Dev.counted(scene),
            Dev.percentile(scene, 50) + " / " + Dev.percentile(scene, 95) + " / " + f[Dev.WORST + scene],
            "first: " + f[Dev.FIRST + scene] + ", worst " + f[Dev.FIRST_WORST + scene]
        ];
    }

    static function rates() as Array<Array<String>> {
        var seconds = Dev.seconds();
        return [
            ["Updates an hour", "awake " + hourly(Dev.updates(Dev.AWAKE), seconds),
                "always-on " + hourly(Dev.updates(Dev.ALWAYS_ON), seconds), "display off " + hourly(Dev.updates(Dev.OFF), seconds)],
            ["Measuring an update, ms", "mean " + Dev.ownMean() + ", worst " + Dev.figures[Dev.OWN_WORST]]
        ] as Array<Array<String>>;
    }

    static function hourly(updates as Number, seconds as Number) as String {
        return seconds > 0 ? (updates * 3600.0 / seconds).format("%.0f") : "-";
    }

    static function memoryAndBattery() as Array<Array<String>> {
        var f = Dev.figures;
        return [
            ["Memory, KB", "used " + Dev.kilobytes(f[Dev.USED]) + ", free " + Dev.kilobytes(f[Dev.FREE]),
                "most used " + Dev.kilobytes(f[Dev.PEAK])],
            ["Battery, %", Dev.percent(f[Dev.BATTERY_START]) + " at the start",
                Dev.percent(f[Dev.LOWEST]) + " at " + Dev.clock(f[Dev.LOWEST_AT]) + (f[Dev.CHARGED] == 1 ? ", charged" : ""),
                Dev.percent(f[Dev.BATTERY]) + " now"]
        ] as Array<Array<String>>;
    }

    // READINGS from the one at `from` on, three to a line, each "08h 97.1".
    static function byTheHour(from as Number) as Array<String> {
        var out = ["Battery by the hour"] as Array<String>;
        var f = Dev.figures;
        for (var i = from; i < f[Dev.READINGS] && i < from + READINGS; i++) {
            var reading = f[Dev.HISTORY + i];
            var text = (reading / 10000).format("%02d") + "h " + Dev.percent(reading % 10000);
            if ((i - from) % 3 == 0) {
                out.add(text);
            } else {
                out[out.size() - 1] = out[out.size() - 1] + "  " + text;
            }
        }
        return out;
    }

    // Since the start of the measurement: "26 h 5 min".
    static function duration() as String {
        var minutes = Dev.seconds() / 60;
        return minutes / 60 + " h " + minutes % 60 + " min";
    }

}


class DevPagesDelegate extends WatchUi.BehaviorDelegate {

    private var _pages as DevPages;

    function initialize(pages as DevPages) {
        BehaviorDelegate.initialize();
        _pages = pages;
    }

    function onNextPage() as Boolean {
        _pages.turn(1);
        return true;
    }

    function onPreviousPage() as Boolean {
        _pages.turn(-1);
        return true;
    }

    function onSelect() as Boolean {
        return onNextPage();
    }

    function onBack() as Boolean {
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
        return true;
    }

}
