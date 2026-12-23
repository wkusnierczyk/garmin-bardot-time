using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The face: the time in BarDot digits, in the design, the layout and the colours of the wearer's
// settings (Settings). In always-on, on an AMOLED screen, the same digits in the same places, on
// black and through the mesh (Mesh), which lights only some of their pixels.
//
// Named after its role rather than View: a class extending an app's own View overflows the
// stack in its initialiser (wkusnierczyk/garmin-heartrate-time#33).
class Face extends WatchUi.WatchFace {

    // Set between onEnterSleep and onExitSleep. It is one of two signals: Scene.choose reads
    // it together with the display mode, since on the epix Pro (Gen 2) the callbacks lag
    // behind the display.
    private var _asleep as Boolean = false;

    // What the face draws by, and the font it asks for with its metrics (Layout): the one font
    // loaded.
    private var _settings as Settings;
    private var _font as Graphics.FontType;
    private var _metrics as Array<Number>;
    // Where Layout.place writes the digits' places: one array for every update.
    private var _at as Array<Number> = new [8] as Array<Number>;

    // Always-on's: the mesh's picture, loaded when always-on is first drawn, and the period it is
    // for; and the four digits' colours on black, one array for every update.
    (:amoled) private var _mesh as Graphics.BitmapType?;
    (:amoled) private var _meshPeriod as Number = 0;
    (:amoled) private var _onBlack as Array<Number> = new [4] as Array<Number>;

    // The digits as drawText takes them, made once rather than at every update.
    private static const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];

    function initialize(settings as Settings) {
        WatchFace.initialize();
        _settings = settings;
        _font = Fonts.load(settings.design);
        _metrics = Fonts.metrics(settings.design);
    }

    // Draws by other settings from the next update on. The font is loaded again only when the
    // design is another, since both layouts draw the same digits, and the old one is let go first,
    // so that the two are never held at once.
    function use(settings as Settings) as Void {
        var same = settings.design == _settings.design;
        _settings = settings;
        if (!same) {
            _font = Graphics.FONT_XTINY;
            _font = Fonts.load(settings.design);
            _metrics = Fonts.metrics(settings.design);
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
        var digits = TimeText.digits(clock.hour, clock.min, System.getDeviceSettings().is24Hour);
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

    // The digits where Layout puts them, on the background: both scenes' one way of drawing them, so
    // that they stay in place when the watch goes to always-on and back.
    private function drawDigits(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>,
                                colours as Array<Number>, background as Number) as Void {
        dc.setColor(background, background);
        dc.clear();
        var at = Layout.place(_settings.layout, width, height, _metrics, digits, _at);
        for (var i = 0; i < 4; i++) {
            dc.setColor(colours[i], Graphics.COLOR_TRANSPARENT);
            dc.drawText(at[2 * i], at[2 * i + 1], _font, DIGITS[digits[i]], Graphics.TEXT_JUSTIFY_LEFT);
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
