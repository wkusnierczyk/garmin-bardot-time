using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The face: the time in BarDot digits on black, hours in one colour and minutes in another.
// The always-on scene comes with #9, the settings with #8.
//
// Named after its role rather than View: a class extending an app's own View overflows the
// stack in its initialiser (wkusnierczyk/garmin-heartrate-time#33).
class Face extends WatchUi.WatchFace {

    // Set between onEnterSleep and onExitSleep. It is one of two signals: Scene.choose reads
    // it together with the display mode, since on the epix Pro (Gen 2) the callbacks lag
    // behind the display.
    private var _asleep as Boolean = false;

    // The design's font for the layout, and its metrics (Layout), loaded once.
    private var _layout as Number = Designs.LAYOUT;
    private var _font as Graphics.FontType;
    private var _metrics as Array<Number>;
    // Where Layout.place writes the digits' places: one array for every update.
    private var _at as Array<Number> = new [8] as Array<Number>;

    // The digits as drawText takes them, made once rather than at every update.
    private static const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];

    function initialize() {
        WatchFace.initialize();
        _font = Fonts.load(Designs.DESIGN, _layout);
        _metrics = Fonts.metrics(Designs.DESIGN, _layout);
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        // getDisplayMode is on the AMOLED products only: guarded, whatever minApiLevel says.
        var mode = (System has :getDisplayMode) ? System.getDisplayMode() : null;
        // Until #9 draws an always-on scene, always-on is as black as a display that is off:
        // nothing lit, so nothing to burn in.
        if (Scene.choose(mode, _asleep) != Scene.WOKEN) {
            return;
        }

        var clock = System.getClockTime();
        var digits = TimeText.digits(clock.hour, clock.min, System.getDeviceSettings().is24Hour);
        var at = Layout.place(_layout, dc.getWidth(), dc.getHeight(), _metrics, digits, _at);
        for (var i = 0; i < 4; i++) {
            dc.setColor(i < 2 ? Designs.HOURS_COLOUR : Designs.MINUTES_COLOUR, Graphics.COLOR_TRANSPARENT);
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
