using Toybox.Graphics;
using Toybox.System;
using Toybox.WatchUi;

import Toybox.Lang;


// The development build's face: the face itself, with every update timed (Dev). It draws nothing of
// its own, awake or in always-on: the name in the watch's list and the menu tell the build and its
// edition, and a mark on the face would be in the way of judging it.
class DevFace extends Face {

    // Which scene the update under way drew, as Dev counts them.
    private var _scene as Number = Dev.OFF;

    function initialize(settings as Settings) {
        Face.initialize(settings);
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        _scene = Dev.OFF;
        var started = System.getTimer();
        Face.onUpdate(dc);
        var ended = System.getTimer();
        Dev.updated(_scene, ended - started, ended);
    }

    // Face.onUpdate draws one of these two, or neither with the display off, so the count goes by what
    // was drawn and not by a guess at it. This one more call, with an assignment, is all that is in the
    // update's time and not the face's.
    function drawTime(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>) as Void {
        _scene = Dev.AWAKE;
        Face.drawTime(dc, width, height, digits);
    }

    (:amoled)
    function drawAlwaysOn(dc as Graphics.Dc, width as Number, height as Number, digits as Array<Number>,
                          minute as Number) as Void {
        _scene = Dev.ALWAYS_ON;
        Face.drawAlwaysOn(dc, width, height, digits, minute);
    }

}
