using Toybox.Application.Storage;
using Toybox.System;
using Toybox.Time;
using Toybox.Time.Gregorian;

import Toybox.Lang;


// What the development build measures while it is worn (#12): the time each update takes, awake and in
// always-on, how many there are, the memory, the battery, and the time the measuring itself takes; all
// since a start that the menu can make again (DevMenu). Shown on pages of the menu (DevPages), and
// written to the device log a line an hour.
//
// The clock is System.getTimer, in whole milliseconds, so one time is right to a millisecond; the mean
// of many is finer, since they start anywhere within one. A time is of Face.onUpdate alone: what the
// watch does afterwards to show the picture is not in it.
//
// The cost: at each update three readings of the clock, a few sums and nothing allocated; once a minute
// the memory and the battery; every quarter of an hour one small value stored; every hour a line. All of
// it comes after the update's time is taken, and is timed too (OWN).
module Dev {

    // The scenes, by what an update drew: the first of the three fields each has in `figures`.
    enum {
        AWAKE = 0,
        ALWAYS_ON = 3,
        OFF = 6         // the display is off, and nothing is drawn
    }

    // A scene's fields, from its own number on: the updates, their times' sum and the longest, in ms.
    enum { COUNT, SUM, WORST }

    // The figures after the scenes' nine.
    enum {
        OWN = 9,                // the measuring's own time, as a scene's COUNT, SUM and WORST
        SINCE = 12,             // the start of the measurement, in seconds since 1970
        BATTERY_START = 13,     // the battery then, in tenths of a percent
        BATTERY_LOWEST = 14,    // the lowest since
        BATTERY = 15,           // at the last reading
        CHARGED = 16,           // 1 once it was charged since the start, when its drop says nothing
        USED = 17,              // the memory in use at the last reading, in bytes
        FREE = 18,              // the memory free then
        PEAK = 19,              // the most in use at any reading
        FIELDS = 20
    }

    // In ms. A face at rest is updated once a minute, a little early or late: each is somewhat short of what
    // it is named for, so that an early update does not put the work off to the next.
    enum {
        MINUTE = 55000,             // between readings of the memory and the battery
        QUARTER = 870000,           // between saves
        HOUR = 3570000              // between lines in the log
    }

    // How far above its lowest the battery must be to have been charged, in tenths of a percent: more
    // than a reading's own wavering.
    const CHARGE = 30;

    // The most a sum may be, in ms, some 12 days of drawing: a measurement that gets there starts again,
    // well before a Number is full.
    const FULL = 0x3FFFFFFF;

    // Where the figures are stored, so that they outlast a restart, and what each log line starts with.
    const KEY = "devFigures";
    const LOG = "BTD ";

    var figures as Array<Number> = new [FIELDS] as Array<Number>;

    // System.getTimer's at the last reading, the last save and the last line.
    var _minute as Number = 0;
    var _saved as Number = 0;
    var _logged as Number = 0;

    // The app starts: the stored figures go on, or a measurement starts.
    function start() as Void {
        var now = System.getTimer();
        // A minute ago, so that the first update reads the memory with the face in it.
        _minute = now - MINUTE;
        _saved = now;
        _logged = now;
        var stored = Storage.getValue(KEY);
        if (isWhole(stored)) {
            figures = stored as Array<Number>;
            read();
        } else {
            again();
        }
        log("start");
    }

    // The app stops: a line with the figures so far, and they are stored.
    function stop() as Void {
        read();
        log("stop " + line());
        save();
    }

    // The measurement starts again, from nothing.
    function again() as Void {
        figures = fresh(Time.now().value(), tenths(System.getSystemStats()));
        read();
        _logged = System.getTimer();
        save();
    }

    function fresh(since as Number, battery as Number) as Array<Number> {
        var out = new [FIELDS] as Array<Number>;
        for (var i = 0; i < FIELDS; i++) {
            out[i] = 0;
        }
        out[SINCE] = since;
        out[BATTERY_START] = battery;
        out[BATTERY_LOWEST] = battery;
        out[BATTERY] = battery;
        return out;
    }

    // Whether a stored value is all the figures of this version, each one it can be. A start later than now
    // is let pass: the watch's clock may be behind for a while after it starts.
    function isWhole(stored as Storage.ValueType or Null) as Boolean {
        if (!(stored instanceof Lang.Array) || stored.size() != FIELDS) {
            return false;
        }
        for (var i = 0; i < FIELDS; i++) {
            var value = stored[i];
            if (!(value instanceof Lang.Number) || value < 0 || value > most(i)) {
                return false;
            }
        }
        return true;
    }

    // The most a field can be.
    function most(field as Number) as Number {
        if (field >= BATTERY_START && field <= BATTERY) {
            return 1000;
        }
        if (field == CHARGED) {
            return 1;
        }
        return field < SINCE && field % 3 == SUM ? FULL : 0x7FFFFFFF;
    }

    // An update that drew `scene`, took `ms` and ended at `now`, by System.getTimer. What OWN gets is the
    // time from there on: the adding up, and the minute's work when it is due. Not in it are the last line
    // here, which adds it, and what DevFace does before the update's time starts.
    function updated(scene as Number, ms as Number, now as Number) as Void {
        add(scene, ms);
        if (now - _minute >= MINUTE) {
            minute(now);
        }
        add(OWN, System.getTimer() - now);
    }

    function add(at as Number, ms as Number) as Void {
        figures[at + COUNT] += 1;
        figures[at + SUM] += ms;
        if (ms > figures[at + WORST]) {
            figures[at + WORST] = ms;
        }
    }

    // What is done once a minute, less often or not at all when there are no updates.
    function minute(now as Number) as Void {
        _minute = now;
        read();
        if (figures[AWAKE + SUM] > FULL || figures[ALWAYS_ON + SUM] > FULL || figures[OFF + SUM] > FULL
                || figures[OWN + SUM] > FULL) {
            log("full " + line());
            again();
        }
        if (now - _logged >= HOUR) {
            _logged = now;
            log(line());
        }
        if (now - _saved >= QUARTER) {
            save();
        }
    }

    // Reads the memory and the battery.
    function read() as Void {
        var stats = System.getSystemStats();
        memory(stats.usedMemory, stats.freeMemory);
        battery(tenths(stats), stats.charging);
    }

    function memory(used as Number, free as Number) as Void {
        figures[USED] = used;
        figures[FREE] = free;
        if (used > figures[PEAK]) {
            figures[PEAK] = used;
        }
    }

    function battery(tenths as Number, charging as Boolean) as Void {
        figures[BATTERY] = tenths;
        if (tenths < figures[BATTERY_LOWEST]) {
            figures[BATTERY_LOWEST] = tenths;
        }
        if (charging || tenths >= figures[BATTERY_LOWEST] + CHARGE) {
            figures[CHARGED] = 1;
        }
    }

    function tenths(stats as System.Stats) as Number {
        return (stats.battery * 10).toNumber();
    }

    function save() as Void {
        _saved = System.getTimer();
        Storage.setValue(KEY, figures as Array<Storage.ValueType>);
    }

    // The updates since the start, whatever they drew.
    function updates() as Number {
        return figures[AWAKE + COUNT] + figures[ALWAYS_ON + COUNT] + figures[OFF + COUNT];
    }

    // Since the start of the measurement.
    function seconds() as Number {
        var seconds = Time.now().value() - figures[SINCE];
        return seconds > 0 ? seconds : 0;
    }

    function minutes() as Number {
        return seconds() / 60;
    }

    // A scene's mean, "12.3", or "-" for none.
    function mean(at as Number) as String {
        var n = figures[at + COUNT];
        return n > 0 ? (figures[at + SUM].toFloat() / n).format("%.1f") : "-";
    }

    function percent(tenths as Number) as String {
        return (tenths / 10) + "." + (tenths % 10);
    }

    function kilobytes(bytes as Number) as String {
        return (bytes / 1024.0).format("%.1f");
    }

    function edition() as String {
        return Edition.isPremium() ? "Premium" : "Lite";
    }

    // The figures on one line, as docs/development.md explains them.
    function line() as String {
        return "min=" + minutes()
            + " awake=" + scene(AWAKE) + " aod=" + scene(ALWAYS_ON) + " off=" + figures[OFF + COUNT]
            + " own=" + scene(OWN)
            + " mem=" + kilobytes(figures[USED]) + "/" + kilobytes(figures[FREE]) + "/" + kilobytes(figures[PEAK])
            + " bat=" + percent(figures[BATTERY_START]) + ">" + percent(figures[BATTERY])
            + (figures[CHARGED] == 1 ? "c" : "");
    }

    // count/mean/worst.
    function scene(at as Number) as String {
        return figures[at + COUNT] + "/" + mean(at) + "/" + figures[at + WORST];
    }

    function log(text as String) as Void {
        var now = Gregorian.info(Time.now(), Time.FORMAT_SHORT);
        System.println(LOG + (now.month as Number).format("%02d") + "-" + now.day.format("%02d") + " "
            + now.hour.format("%02d") + ":" + now.min.format("%02d") + " " + edition() + " " + text);
    }

}
