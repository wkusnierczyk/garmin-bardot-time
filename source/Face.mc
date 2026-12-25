using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The face: the time in BarDot digits, in the design, the layout and the colours of the wearer's
// settings (Settings), and on a 12-hour watch the two small bars that say am or pm (Marks). In always-on,
// on an AMOLED screen, the same digits in the same places, on black and through the mesh (Mesh), which lights
// only some of their pixels.
//
// Named after its role rather than View: a class extending an app's own View overflows the
// stack in its initialiser (wkusnierczyk/garmin-heartrate-time#33).
class Face extends WatchUi.WatchFace {

    // Set between onEnterSleep and onExitSleep. It is one of two signals: Scene.choose reads
    // it together with the display mode, since on the epix Pro (Gen 2) the callbacks lag
    // behind the display.
    private var _asleep as Boolean = false;

    // What the face draws by, and the one font loaded, its number (Settings.font or font12) and its metrics
    // (Layout, Marks).
    private var _settings as Settings;
    private var _loaded as Number;
    private var _font as Graphics.FontType;
    private var _metrics as Array<Number>;
    // Whether the last time drawn was a 12-hour watch's, which may have another font.
    private var _twelve as Boolean;
    // Where Marks.place writes the places of the digits and of the bars: one array for every update.
    private var _at as Array<Number> = new [12] as Array<Number>;

    // Always-on's: the mesh's picture, loaded when always-on is first drawn, and the period it is
    // for; and the four digits' colours on black, one array for every update.
    (:amoled) private var _mesh as Graphics.BitmapType?;
    (:amoled) private var _meshPeriod as Number = 0;
    (:amoled) private var _onBlack as Array<Number> = new [4] as Array<Number>;

    // The digits as drawText takes them, made once rather than at every update, and what the fonts have the am
    // and pm bars' glyph as.
    private static const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];
    private static const MARK = ":";

    function initialize(settings as Settings) {
        WatchFace.initialize();
        _settings = settings;
        _twelve = !System.getDeviceSettings().is24Hour;
        _loaded = _twelve ? settings.font12 : settings.font;
        _font = Fonts.load(_loaded);
        _metrics = Fonts.metrics(_loaded);
    }

    // Draws by other settings from the next update on. A font is loaded only when the settings ask
    // for another, and the old one is let go first, so that the two are never held at once.
    function use(settings as Settings) as Void {
        _settings = settings;
        load();
    }

    // The font the settings ask for, if it is not the one loaded.
    private function load() as Void {
        var font = _twelve ? _settings.font12 : _settings.font;
        if (font != _loaded) {
            _loaded = font;
            _font = Graphics.FONT_XTINY;
            _font = Fonts.load(font);
            _metrics = Fonts.metrics(font);
        }
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        // getDisplayMode is on the AMOLED products only: guarded, whatever minApiLevel says.
        var mode = (System has :getDisplayMode) ? System.getDisplayMode() : null;
        var scene = Scene.choose(mode, _asleep);
        if (scene == Scene.OFF) {
            // As black as a display that is off, whatever the theme's background.
            dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
            dc.clear();
            return;
        }

        var clock = clock();
        var digits = TimeText.digits(clock.hour, clock.min, is24Hour());
        if (scene == Scene.WOKEN) {
            drawTime(dc, dc.getWidth(), dc.getHeight(), digits);
        } else if (self has :drawAlwaysOn) {
            drawAlwaysOn(dc, dc.getWidth(), dc.getHeight(), digits, clock.min);
        }
    }

    // The time onUpdate draws. Apart from it so that a test can set the clock.
    function clock() as System.ClockTime {
        return System.getClockTime();
    }

    // Whether the watch is set to 24 hours, which may change while the face runs. Apart from onUpdate as clock is.
    function is24Hour() as Boolean {
        return System.getDeviceSettings().is24Hour;
    }

    // The woken scene, for TimeText's digits on a width x height screen. Apart from onUpdate, as
    // drawAlwaysOn is, so that a test can draw it into a recorder.
    function drawTime(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>) as Void {
        drawDigits(dc, width, height, digits, _settings.colours, _settings.background);
    }

    // The always-on scene, at `minute` of the hour: the woken scene's digits on black, then the mesh
    // over them. Everything is drawn again at each update, so nothing of the woken scene stays. Not
    // in a MIP product's build, whose screen has no burn-in (monkey.jungle).
    (:amoled)
    function drawAlwaysOn(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>,
                          minute as Number) as Void {
        for (var i = 0; i < 4; i++) {
            _onBlack[i] = Themes.onBlack(_settings.colours[i]);
        }
        drawDigits(dc, width, height, digits, _onBlack, Graphics.COLOR_BLACK);
        var period = Mesh.period(_settings);
        var mesh = _mesh;
        if (mesh == null || period != _meshPeriod) {
            mesh = Mesh.load(period);
            _mesh = mesh;
            _meshPeriod = period;
        }
        Mesh.lay(dc, mesh, period, minute, _at, _metrics, digits);
    }

    // The digits and the am and pm bars where Marks puts them, on the background: both scenes' one way of drawing
    // them, so that they stay in place when the watch goes to always-on and back.
    private function drawDigits(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>,
                                colours as Array<Number>, background as Number) as Void {
        var twelve = Marks.with(digits);
        if (twelve != _twelve) {
            _twelve = twelve;
            load();
        }
        dc.setColor(background, background);
        dc.clear();
        var at = Marks.place(_settings.layout, _settings.marks, width, height, _metrics, digits, _at);
        for (var i = digits[0] == TimeText.NONE ? 1 : 0; i < 4; i++) {
            dc.setColor(colours[i], Graphics.COLOR_TRANSPARENT);
            dc.drawText(at[2 * i], at[2 * i + 1], _font, DIGITS[digits[i]], Graphics.TEXT_JUSTIFY_LEFT);
        }
        if (twelve) {
            for (var half = 0; half < 2; half++) {
                dc.setColor(half == digits[4] ? colours[0] : Themes.unlit(background), Graphics.COLOR_TRANSPARENT);
                dc.drawText(at[8 + 2 * half], at[9 + 2 * half], _font, MARK, Graphics.TEXT_JUSTIFY_LEFT);
            }
        }
    }

    // The callbacks only keep the flag and ask for a redraw: onUpdate decides the scene.
    function onEnterSleep() as Void {
        _asleep = true;
        WatchUi.requestUpdate();
    }

    function onExitSleep() as Void {
        _asleep = false;
        WatchUi.requestUpdate();
    }

}
