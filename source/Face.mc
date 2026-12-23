using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The face: the time in BarDot digits, in the design, the layout and the colours of the wearer's
// settings (Settings). The always-on scene comes with #9.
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

    // The digits as drawText takes them, made once rather than at every update.
    private static const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];

    function initialize(settings as Settings) {
        WatchFace.initialize();
        _settings = settings;
        _font = Fonts.load(settings.design, settings.layout);
        _metrics = Fonts.metrics(settings.design, settings.layout);
    }

    // Draws by other settings from the next update on. The font is loaded again only when the
    // design or the layout is another, and the old one is let go first, so that the two are never
    // held at once.
    function use(settings as Settings) as Void {
        var same = settings.design == _settings.design && settings.layout == _settings.layout;
        _settings = settings;
        if (!same) {
            _font = Graphics.FONT_XTINY;
            _font = Fonts.load(settings.design, settings.layout);
            _metrics = Fonts.metrics(settings.design, settings.layout);
        }
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        // getDisplayMode is on the AMOLED products only: guarded, whatever minApiLevel says.
        var mode = (System has :getDisplayMode) ? System.getDisplayMode() : null;
        // Until #9 draws an always-on scene, always-on is as black as a display that is off,
        // whatever the theme's background: nothing lit, so nothing to burn in.
        if (Scene.choose(mode, _asleep) != Scene.WOKEN) {
            dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
            dc.clear();
            return;
        }

        var clock = System.getClockTime();
        drawTime(dc, dc.getWidth(), dc.getHeight(),
            TimeText.digits(clock.hour, clock.min, System.getDeviceSettings().is24Hour));
    }

    // The woken scene, for TimeText's digits on a width x height screen. Apart from onUpdate so
    // that a test can draw it into a recorder.
    function drawTime(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>) as Void {
        var background = _settings.background;
        dc.setColor(background, background);
        dc.clear();
        var colours = _settings.colours;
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
