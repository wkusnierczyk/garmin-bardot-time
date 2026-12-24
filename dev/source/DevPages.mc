using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The figures (Dev) on pages of plain text, to be photographed. Up, down and select turn them, and back
// returns to the menu. They are read when a page is drawn.
class DevPages extends WatchUi.View {

    enum { TIMES, UPDATES, MEMORY_AND_BATTERY, COUNT }

    private var _page as Number = TIMES;

    function initialize() {
        View.initialize();
    }

    function turn(by as Number) as Void {
        _page = (_page + by + COUNT) % COUNT;
        WatchUi.requestUpdate();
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

    // A page's lines, seven at most: DevPagesTest holds them to the screen.
    static function groups(page as Number) as Array<Array<String>> {
        var f = Dev.figures;
        if (page == TIMES) {
            return [
                ["Awake", times(Dev.AWAKE), counted(f[Dev.AWAKE + Dev.COUNT])],
                (System has :getDisplayMode)
                    ? ["Always-on", times(Dev.ALWAYS_ON), counted(f[Dev.ALWAYS_ON + Dev.COUNT])]
                    : ["Always-on", "none on this watch"],
                ["clock: whole ms"]
            ] as Array<Array<String>>;
        }
        if (page == UPDATES) {
            var all = Dev.updates();
            return [
                ["Since the start", duration(), counted(all),
                    hourly(all, Dev.seconds()) + " an hour",
                    f[Dev.OFF + Dev.COUNT] + " display off"],
                ["Measuring an update", times(Dev.OWN)]
            ] as Array<Array<String>>;
        }
        return [
            ["Memory, KB", "used " + Dev.kilobytes(f[Dev.USED]) + ", free " + Dev.kilobytes(f[Dev.FREE]),
                "most used " + Dev.kilobytes(f[Dev.PEAK])],
            ["Battery, %", Dev.percent(f[Dev.BATTERY_START]) + " at the start", Dev.percent(f[Dev.BATTERY]) + " now",
                (f[Dev.CHARGED] == 1 ? "charged, " : "after ") + duration()]
        ] as Array<Array<String>>;
    }

    static function times(at as Number) as String {
        return "mean " + Dev.mean(at) + ", worst " + Dev.figures[at + Dev.WORST] + " ms";
    }

    static function hourly(updates as Number, seconds as Number) as String {
        return seconds > 0 ? (updates * 3600.0 / seconds).format("%.0f") : "-";
    }

    static function counted(updates as Number) as String {
        return updates + " updates";
    }

    // Since the start of the measurement: "26 h 5 min".
    static function duration() as String {
        var minutes = Dev.minutes();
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
