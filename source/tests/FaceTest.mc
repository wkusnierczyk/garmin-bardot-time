using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// The face with a clock of the test's own, on a 24-hour watch until the test says otherwise.
(:test)
class ClockedFace extends Face {

    var hour as Number = 23;
    var minute as Number = 0;
    var twentyFour as Boolean = true;

    function initialize(settings as Settings) {
        Face.initialize(settings);
    }

    function clock() as System.ClockTime {
        var clock = System.getClockTime();
        clock.hour = hour;
        clock.min = minute;
        return clock;
    }

    function is24Hour() as Boolean {
        return twentyFour;
    }

}


// What onUpdate draws, driven as the system drives it: which scene, and at which minute. The
// simulator runs the tests with the display in high power, so the sleep callbacks alone decide.
(:test)
class FaceTest {

    // In Paper, whose background tells the scenes apart: awake on white with no picture, asleep on
    // black under the mesh, awake again on white. A MIP product draws the whole face throughout. At
    // an odd and an even minute, since one of them alone could agree with a mesh that never moves.
    (:test)
    static function sleepAndWakingChangeTheScene(logger as Test.Logger) as Boolean {
        var face = new ClockedFace(new Settings(Designs.ABACUS, Layout.LINE, Themes.PAPER));
        for (var minute = 47; minute <= 48; minute++) {
            face.minute = minute;
            assertAwake(update(face), minute, "awake, at " + minute);
            face.onEnterSleep();
            if (System has :getDisplayMode) {
                assertAlwaysOn(update(face), minute, "asleep, at " + minute);
            } else {
                assertAwake(update(face), minute, "asleep on MIP, at " + minute);
            }
            face.onExitSleep();
            assertAwake(update(face), minute, "awake again, at " + minute);
        }
        return true;
    }

    // The face's own clock is the system's. Read before and after, in case the minute turns between.
    (:test)
    static function theFaceGoesByTheSystemsClock(logger as Test.Logger) as Boolean {
        var face = new Face(new Settings(Designs.ABACUS, Layout.LINE, Themes.PAPER));
        var before = System.getClockTime();
        var read = face.clock();
        var after = System.getClockTime();
        Test.assert((read.hour == before.hour && read.min == before.min) || (read.hour == after.hour && read.min == after.min));
        return true;
    }

    static function update(face as Face) as FaceRecorder {
        var recorder = new FaceRecorder();
        face.onUpdate(recorder as Graphics.Dc);
        return recorder;
    }

    static function assertAwake(drawn as FaceRecorder, minute as Number, name as String) as Void {
        assertTime(drawn, minute, name);
        Test.assertEqualMessage(drawn.background as Number, 0xFFFFFF, name + ": the background");
        SettingsTest.assertSame(drawn.colours as Array<Number>, [0x000000, 0x000000, 0x0055FF, 0x0055FF]);
        Test.assertEqualMessage(drawn.pictures.size(), 0, name + ": no picture");
    }

    static function assertAlwaysOn(drawn as FaceRecorder, minute as Number, name as String) as Void {
        assertTime(drawn, minute, name);
        Test.assertEqualMessage(drawn.background as Number, 0x000000, name + ": the background");
        SettingsTest.assertSame(drawn.colours as Array<Number>, [0xFFFFFF, 0xFFFFFF, 0x55AAFF, 0x55AAFF]);
        Test.assertMessage(drawn.pictures.size() > 0, name + ": the mesh");
        // A picture is clear where its own x + y is even, so the screen is lit where x + y + minute is.
        for (var i = 0; i < drawn.pictures.size(); i += 2) {
            Test.assertEqualMessage((drawn.pictures[i] + drawn.pictures[i + 1] + minute) % 2, 0, name + ": the minute's pattern");
        }
    }

    static function assertTime(drawn as FaceRecorder, minute as Number, name as String) as Void {
        var digits = TimeText.digits(23, minute, true);
        Test.assertEqualMessage(drawn.texts.size(), 4, name + ": four digits");
        for (var i = 0; i < 4; i++) {
            Test.assertEqualMessage(drawn.texts[i], digits[i].toString(), name + ": digit " + i);
        }
    }

}
