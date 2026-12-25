using Toybox.Application.Properties;
using Toybox.Application.Storage;
using Toybox.Math;
using Toybox.System;
using Toybox.Time;
using Toybox.Time.Gregorian;

import Toybox.Lang;


// What the development build measures while it is worn (#12): the time each update takes, awake and in
// always-on, how many there are, the memory, the battery, and the time the measuring itself takes. Shown on
// pages of the menu (DevPages), which are enough by themselves, and written to the device log.
//
// A measurement is of one set-up: the edition, the settings and the build. Another set-up starts another
// measurement (changed, start), so that no figure is of two.
//
// The clock is System.getTimer, in whole milliseconds, so one time is right to a millisecond. A time is of
// Face.onUpdate alone: what the watch does afterwards to show the picture is not in it.
//
// The cost: at each update three readings of the clock, a few numbers added to and nothing allocated; once a
// minute the memory, the battery and the time of day; once an hour a line; with that, when the face stops and
// after half an hour without, three small values stored. All of it comes after the update's time is taken, and is timed too
// (OWN), but for what is done when the face starts and stops, which is in no figure.
module Dev {

    // What an update drew. The first two are the places of a scene's times in `times`, and what is added
    // to WORST, FIRST and FIRST_WORST for its own.
    enum {
        AWAKE,
        ALWAYS_ON,
        OFF         // the display is off, and nothing is drawn
    }

    // The figures, all but the times.
    enum {
        SINCE,                  // the start of the measurement, in seconds since 1970
        REASON,                 // why it started: ASKED, SET_UP or BUILT
        BUILD,                  // the build it is of (build)
        SETUP,                  // the edition and the settings it is of (setup)
        STARTS,                 // how often the face has started
        LINE,                   // the last line in the log, in seconds since 1970
        WORST,                  // the longest time awake, and in always-on
        FIRST = 8,              // the first updates after a start of the face, awake, and in always-on
        FIRST_WORST = 10,       // the longest of those, awake, and in always-on
        OFF_COUNT = 12,         // the updates with the display off
        OWN,                    // the measuring's own times: how many, their sum and the longest
        OWN_SUM,
        OWN_WORST,
        BATTERY_START,          // the battery at the start, in tenths of a percent
        BATTERY,                // at the last reading
        LOWEST,                 // the lowest before it was first charged
        LOWEST_AT,              // the last reading of that, in seconds since 1970
        CHARGED,                // 1 once it was charged
        USED,                   // the memory in use at the last reading, in bytes
        FREE,                   // the memory free then
        PEAK,                   // the most in use at any reading
        READINGS,               // how many hours HISTORY has
        HISTORY                 // the battery by the hour (hourly), HOURS places
    }

    const HOURS = 36;
    const FIELDS = HISTORY + HOURS;

    // Why a measurement started: the first ever and one asked for, another edition or setting, another build.
    enum { ASKED, SET_UP, BUILT }

    // The times of a scene, but for the first after a start: how many took each whole millisecond up to LINEAR,
    // then how many were in each 8 ms, then in each 32, and the last has all longer ones.
    const LINEAR = 56;
    const BUCKETS = 69;

    // In ms. A face at rest is updated once a minute, a little early or late, so this is somewhat short of one: an
    // early update must not put the work off to the next.
    const MINUTE = 55000;
    const HALF_AN_HOUR = 1800000;

    // How far above its lowest the battery must be to have been charged, in tenths of a percent: more
    // than a reading's own wavering.
    const CHARGE = 30;

    // The memory that must be free to store a value, in bytes: running out of it there ends the app, and
    // nothing can catch that.
    const ROOM = 8192;

    // Where the figures, each scene's times and the set-up are stored, none more than some 350 bytes, and what
    // each log line starts with.
    const KEY = "devFigures";
    const TIMES = ["devAwake", "devAlwaysOn"] as Array<String>;
    const CHOICES = "devChoices";
    const LOG = "BTD ";

    var figures as Array<Number> = new [FIELDS] as Array<Number>;
    // Made by start: a module's own function cannot be called while the module is made.
    var times as Array<Array<Number>> = [[], []] as Array<Array<Number>>;

    // Whether the next update of a scene is its first since the face started: it loads always-on's picture.
    var _first as Array<Boolean> = [true, true] as Array<Boolean>;
    // Whether the face now has another set-up than the one measured: its updates are not counted.
    var _other as Boolean = false;
    // System.getTimer's at the last reading and the last save.
    var _minute as Number = 0;
    var _saved as Number = 0;

    // The app starts, before the face reads its settings. The measurement goes on, unless it is of another
    // set-up or build.
    function start() as Void {
        recall();
        var now = System.getTimer();
        // A minute ago, so that the first update reads the memory with the face in it.
        _minute = now - MINUTE;
        _saved = now;
        _first = [true, true] as Array<Boolean>;
        _other = false;
        if (!load()) {
            again(ASKED);
        } else if (figures[BUILD] != build() || figures[SETUP] != setup()) {
            end();
            again(figures[BUILD] != build() ? BUILT : SET_UP);
        } else {
            read();
        }
        figures[STARTS] += 1;
    }

    // The app stops.
    function stop() as Void {
        read();
        if (!_other) {
            hourly(Time.now().value(), true);
        }
        save();
    }

    // Another measurement, of the set-up the face has now.
    function again(reason as Number) as Void {
        var now = Time.now().value();
        figures = fresh(now, tenths(System.getSystemStats()));
        figures[REASON] = reason;
        figures[BUILD] = build();
        figures[SETUP] = setup();
        times = [zeros(BUCKETS), zeros(BUCKETS)] as Array<Array<Number>>;
        _other = false;
        read();
        reading(now);
        log("new");
        save();
    }

    // The measurement's last line, before another.
    function end() as Void {
        log(line() + " end");
    }

    function fresh(since as Number, battery as Number) as Array<Number> {
        var out = zeros(FIELDS);
        out[SINCE] = since;
        out[LINE] = since;
        out[BATTERY_START] = battery;
        out[BATTERY] = battery;
        out[LOWEST] = battery;
        out[LOWEST_AT] = since;
        return out;
    }

    function zeros(count as Number) as Array<Number> {
        var out = new [count] as Array<Number>;
        for (var i = 0; i < count; i++) {
            out[i] = 0;
        }
        return out;
    }

    // The edition and the settings the face draws by, a hexadecimal digit each: 0 for Lite or 1 for Premium,
    // then each setting's value, in Options' order.
    function setup() as Number {
        var out = Edition.isPremium() ? 1 : 0;
        for (var i = 0; i < Options.KEYS.size(); i++) {
            out = out * 16 + Options.value(Options.KEYS[i]);
        }
        return out;
    }

    // The value of the setting at `place` in Options' order, in a set-up.
    function valueIn(setup as Number, place as Number) as Number {
        return (setup >> (4 * (Options.KEYS.size() - 1 - place))) & 15;
    }

    // About.commit as a number, and one bit more for uncommitted work.
    function build() as Number {
        var commit = About.commit();
        var number = (commit.substring(0, 7) as String).toNumberWithBase(16);
        return (number == null ? 0 : number) | (commit.length() > 7 ? 0x10000000 : 0);
    }

    // A setting or the edition was changed, on the watch. Trying others must not end the measurement, so
    // it waits a minute: with the old set-up back it goes on, else another starts (minute).
    function changed() as Void {
        remember();
        _other = setup() != figures[SETUP];
        _minute = System.getTimer();
        read();
    }

    // The settings and the edition are properties, which the watch saves when the app stops, so an app that is
    // ended loses them. Storage is saved at once: they are kept there too, as they are stored, and put back
    // at a start. Only the menu on the watch changes them, since a sideloaded face has no settings on the
    // phone.
    function remember() as Void {
        var out = [Edition.isPremium() ? 1 : 0] as Array<Number>;
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var value = Properties.getValue(Options.KEYS[i]);
            out.add(value instanceof Lang.Number ? value : Options.DEFAULTS[i]);
        }
        Storage.setValue(CHOICES, out as Array<Storage.ValueType>);
    }

    // A copy with one number fewer is of a build before the last setting came, which then gets its default.
    function recall() as Void {
        var kept = Storage.getValue(CHOICES);
        if (!areNumbers(kept, Options.KEYS.size() + 1) && !areNumbers(kept, Options.KEYS.size())) {
            return;
        }
        var values = kept as Array<Number>;
        Properties.setValue(Edition.SWITCH, values[0] == 1);
        for (var i = 0; i < Options.KEYS.size(); i++) {
            Properties.setValue(Options.KEYS[i], i + 1 < values.size() ? values[i + 1] : Options.DEFAULTS[i]);
        }
    }

    // The stored measurement, or false for none that can be one.
    function load() as Boolean {
        var stored = Storage.getValue(KEY);
        var awake = Storage.getValue(TIMES[AWAKE]);
        var alwaysOn = Storage.getValue(TIMES[ALWAYS_ON]);
        if (!areFigures(stored) || !areNumbers(awake, BUCKETS) || !areNumbers(alwaysOn, BUCKETS)) {
            return false;
        }
        figures = stored as Array<Number>;
        times = [awake, alwaysOn] as Array<Array<Number>>;
        return true;
    }

    // Whether a stored value is as many numbers, none below 0.
    function areNumbers(stored as Storage.ValueType or Null, count as Number) as Boolean {
        if (!(stored instanceof Lang.Array) || stored.size() != count) {
            return false;
        }
        for (var i = 0; i < count; i++) {
            var value = stored[i];
            if (!(value instanceof Lang.Number) || value < 0) {
                return false;
            }
        }
        return true;
    }

    // Whether it is the figures, each one it can be. A start later than now is let pass: the watch's clock
    // may be behind for a while after it starts.
    function areFigures(stored as Storage.ValueType or Null) as Boolean {
        if (!areNumbers(stored, FIELDS)) {
            return false;
        }
        var f = stored as Array<Number>;
        return f[REASON] <= BUILT && f[BATTERY_START] <= 1000 && f[BATTERY] <= 1000 && f[LOWEST] <= 1000
            && f[CHARGED] <= 1 && f[READINGS] <= HOURS;
    }

    function save() as Void {
        _saved = System.getTimer();
        if (System.getSystemStats().freeMemory < ROOM) {
            return;
        }
        Storage.setValue(KEY, figures as Array<Storage.ValueType>);
        Storage.setValue(TIMES[AWAKE], times[AWAKE] as Array<Storage.ValueType>);
        Storage.setValue(TIMES[ALWAYS_ON], times[ALWAYS_ON] as Array<Storage.ValueType>);
    }

    // An update that drew `scene`, took `ms` and ended at `now`, by System.getTimer. What OWN gets is the
    // time from there on: the counting, and the minute's work when it is due. Not in it are the last lines
    // here, which add it, and what DevFace does before the update's time starts.
    function updated(scene as Number, ms as Number, now as Number) as Void {
        if (!_other) {
            count(scene, ms);
        }
        if (now - _minute >= MINUTE) {
            _minute = now;
            minute(Time.now().value());
        }
        var own = System.getTimer() - now;
        figures[OWN] += 1;
        figures[OWN_SUM] += own;
        if (own > figures[OWN_WORST]) {
            figures[OWN_WORST] = own;
        }
    }

    function count(scene as Number, ms as Number) as Void {
        if (scene == OFF) {
            figures[OFF_COUNT] += 1;
            return;
        }
        var worst = WORST + scene;
        if (_first[scene]) {
            _first[scene] = false;
            figures[FIRST + scene] += 1;
            worst = FIRST_WORST + scene;
        } else {
            times[scene][bucket(ms)] += 1;
        }
        if (ms > figures[worst]) {
            figures[worst] = ms;
        }
    }

    function bucket(ms as Number) as Number {
        if (ms < LINEAR) {
            return ms;
        }
        if (ms < 120) {
            return LINEAR + (ms - LINEAR) / 8;
        }
        return ms < 248 ? 64 + (ms - 120) / 32 : BUCKETS - 1;
    }

    // Once a minute, less often or not at all when there are no updates; `now` in seconds since 1970.
    function minute(now as Number) as Void {
        read();
        if (_other) {
            // A minute after the last change.
            _other = setup() != figures[SETUP];
            if (_other) {
                end();
                again(SET_UP);
            }
            return;
        }
        if (hourly(now, false) || _minute - _saved >= HALF_AN_HOUR) {
            save();
        }
    }

    // A line and a reading of the battery for the page, in every hour by the watch's clock, whenever the face
    // started; and a line at a stop, when the last is half an hour old. Says whether there was any.
    function hourly(now as Number, stopping as Boolean) as Boolean {
        var hour = now / 3600 != figures[LINE] / 3600;
        if (!hour && !(stopping && now - figures[LINE] >= HALF_AN_HOUR / 1000)) {
            return false;
        }
        if (hour) {
            reading(now);
        }
        figures[LINE] = now;
        log(line());
        return true;
    }

    // The battery now into HISTORY, with the hour of the day: hour * 10000 + tenths of a percent. The oldest
    // goes when it is full.
    function reading(now as Number) as Void {
        if (figures[READINGS] == HOURS) {
            for (var i = HISTORY; i < FIELDS - 1; i++) {
                figures[i] = figures[i + 1];
            }
            figures[READINGS] -= 1;
        }
        var hour = Gregorian.info(new Time.Moment(now), Time.FORMAT_SHORT).hour;
        figures[HISTORY + figures[READINGS]] = hour * 10000 + figures[BATTERY];
        figures[READINGS] += 1;
    }

    // Reads the memory and the battery.
    function read() as Void {
        var stats = System.getSystemStats();
        memory(stats.usedMemory, stats.freeMemory);
        battery(tenths(stats), stats.charging, Time.now().value());
    }

    function memory(used as Number, free as Number) as Void {
        figures[USED] = used;
        figures[FREE] = free;
        if (used > figures[PEAK]) {
            figures[PEAK] = used;
        }
    }

    function battery(tenths as Number, charging as Boolean, now as Number) as Void {
        figures[BATTERY] = tenths;
        if (figures[CHARGED] == 1) {
            return;
        }
        if (charging || tenths >= figures[LOWEST] + CHARGE) {
            figures[CHARGED] = 1;
        } else if (tenths <= figures[LOWEST]) {
            figures[LOWEST] = tenths;
            figures[LOWEST_AT] = now;
        }
    }

    function tenths(stats as System.Stats) as Number {
        return (stats.battery * 10).toNumber();
    }

    // The updates of a scene, but for the first after each start.
    function counted(scene as Number) as Number {
        var out = 0;
        for (var i = 0; i < BUCKETS; i++) {
            out += times[scene][i];
        }
        return out;
    }

    // All a scene's updates, or those with the display off.
    function updates(scene as Number) as Number {
        return scene == OFF ? figures[OFF_COUNT] : counted(scene) + figures[FIRST + scene];
    }

    // The time that `percent` of a scene's updates took at most: to the millisecond up to LINEAR, then the
    // longest its count can stand for, and never more than the longest there was. 0 for none.
    function percentile(scene as Number, percent as Number) as Number {
        var rank = Math.ceil(counted(scene) * percent / 100.0);
        var seen = 0;
        for (var i = 0; i < BUCKETS; i++) {
            seen += times[scene][i];
            if (seen >= rank && seen > 0) {
                var most = i < LINEAR ? i : (i < 64 ? 63 + 8 * (i - LINEAR) : (i < BUCKETS - 1 ? 151 + 32 * (i - 64) : 0x7FFFFFFF));
                return most < figures[WORST + scene] ? most : figures[WORST + scene];
            }
        }
        return 0;
    }

    // Since the start of the measurement, the time with the face not shown included.
    function seconds() as Number {
        var seconds = Time.now().value() - figures[SINCE];
        return seconds > 0 ? seconds : 0;
    }

    function ownMean() as String {
        return figures[OWN] > 0 ? (figures[OWN_SUM].toFloat() / figures[OWN]).format("%.1f") : "-";
    }

    function percent(tenths as Number) as String {
        return (tenths / 10) + "." + (tenths % 10);
    }

    function kilobytes(bytes as Number) as String {
        return (bytes / 1024.0).format("%.1f");
    }

    function clock(seconds as Number) as String {
        var info = Gregorian.info(new Time.Moment(seconds), Time.FORMAT_SHORT);
        return info.hour.format("%02d") + ":" + info.min.format("%02d");
    }

    function date(seconds as Number) as String {
        var info = Gregorian.info(new Time.Moment(seconds), Time.FORMAT_SHORT);
        return (info.month as Number).format("%02d") + "-" + info.day.format("%02d");
    }

    function edition() as String {
        return Edition.isPremium() ? "Premium" : "Lite";
    }

    // The figures on one line, as docs/development.md explains them.
    function line() as String {
        var f = figures;
        return "m" + seconds() / 60 + " n" + f[STARTS] + " aw " + scene(AWAKE) + " ao " + scene(ALWAYS_ON)
            + " of " + f[OFF_COUNT] + " own " + ownMean() + "/" + f[OWN_WORST]
            + " kb " + f[USED] / 1024 + "/" + f[FREE] / 1024 + "/" + f[PEAK] / 1024
            + " b " + percent(f[BATTERY_START]) + ">" + percent(f[LOWEST]) + "@" + clock(f[LOWEST_AT])
            + (f[CHARGED] == 1 ? ">" + percent(f[BATTERY]) + "c" : "");
    }

    function scene(scene as Number) as String {
        return counted(scene) + "/" + percentile(scene, 50) + "/" + percentile(scene, 95) + "/" + figures[WORST + scene]
            + "+" + figures[FIRST + scene] + "/" + figures[FIRST_WORST + scene];
    }

    // The time, the set-up and the build before the text: those measured, not those of the moment.
    function log(text as String) as Void {
        System.println(prefix() + text);
    }

    function prefix() as String {
        var now = Time.now().value();
        return LOG + date(now) + " " + clock(now) + " " + figures[SETUP].format("%08x") + " "
            + (figures[BUILD] & 0xFFFFFFF).format("%07x") + (figures[BUILD] > 0xFFFFFFF ? "d " : " ");
    }

}
