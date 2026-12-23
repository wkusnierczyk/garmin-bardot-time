using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// The About page, from Matrix Time's tests of its own.
(:test)
class AboutTest {

    // make writes the stamp before every build, this suite's included, so the build under test has
    // a real version and commit, not the Unknown fallbacks. A failure here means that the stamp no
    // longer reaches the build: the edition's jungle lost its resources-stamp, or make test stopped
    // writing it. That make export writes it is CI's to check.
    (:test)
    static function theBuildIsStampedWithItsVersionAndCommit(logger as Test.Logger) as Boolean {
        Test.assertMessage(isVersion(About.version()), "\"" + About.version() + "\" is MAJOR.MINOR.PATCH");
        Test.assertMessage(isCommit(About.commit()), "\"" + About.commit() + "\" is seven hex digits, -dirty or not");
        return true;
    }

    // Each label over its value, from the top down, and every line on the glass: on a round screen,
    // within the circle at its top and its bottom, for the widest commit too.
    (:test)
    static function thePageShowsTheVersionAndTheBuildOnTheGlass(logger as Test.Logger) as Boolean {
        var settings = System.getDeviceSettings();
        var width = settings.screenWidth;
        var height = settings.screenHeight;
        var page = new PageRecorder();
        About.draw(page as Graphics.Dc, width, height);
        var want = ["Version", About.version(), "Build", About.commit()];
        Test.assertEqual(page.texts.size(), want.size());
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqual(page.texts[i], want[i]);
            var top = page.ys[i];
            var bottom = top + page.getFontHeight(page.fonts[i]);
            Test.assertMessage(i == 0 || top > page.ys[i - 1], want[i] + " is below the line before it");
            var wide = page.getTextWidthInPixels(i % 2 == 0 ? want[i] : "0000000-dirty", page.fonts[i]);
            var left = (width - wide) / 2;
            Test.assertMessage(settings.screenShape == System.SCREEN_SHAPE_ROUND
                ? Layout.insideCircle(left, top, left + wide, bottom, width)
                : (left >= 0 && top >= 0 && bottom <= height), want[i] + " is on the screen");
        }
        return true;
    }

    (:test)
    static function selectOnThePageDoesNothing(logger as Test.Logger) as Boolean {
        Test.assertMessage(new AboutDelegate().onSelect(), "select is handled, and so goes nowhere");
        return true;
    }

    // Three runs of digits separated by dots.
    static function isVersion(text as String) as Boolean {
        var parts = 1;
        var run = 0;
        var chars = text.toCharArray();
        for (var i = 0; i < chars.size(); i++) {
            if (chars[i] == '.' && run > 0) {
                parts++;
                run = 0;
            } else if ("0123456789".find(chars[i].toString()) != null) {
                run++;
            } else {
                return false;
            }
        }
        return parts == 3 && run > 0;
    }

    // Seven lower-case hex digits, then nothing or -dirty.
    static function isCommit(text as String) as Boolean {
        if (text.length() != 7 && !(text.length() == 13 && "-dirty".equals(text.substring(7, 13)))) {
            return false;
        }
        var chars = text.toCharArray();
        for (var i = 0; i < 7; i++) {
            if ("0123456789abcdef".find(chars[i].toString()) == null) {
                return false;
            }
        }
        return true;
    }

}


// Stands in for the screen's Dc and records every text. The fonts' measures come from a real Dc.
(:test)
class PageRecorder {

    private var _dc as Graphics.Dc;
    var texts as Array<String> = [];
    var ys as Array<Number> = [];
    var fonts as Array<Graphics.FontType> = [];

    function initialize() {
        var bitmap = Graphics.createBufferedBitmap({:width => 8, :height => 8}).get() as Graphics.BufferedBitmap;
        _dc = bitmap.getDc();
    }

    function setColor(foreground as Graphics.ColorType, background as Graphics.ColorType) as Void {
    }

    function drawText(x as Numeric, y as Numeric, font as Graphics.FontType, text as String, justify as Number) as Void {
        texts.add(text);
        ys.add(y as Number);
        fonts.add(font);
    }

    function getFontHeight(font as Graphics.FontType) as Number {
        return _dc.getFontHeight(font);
    }

    function getTextWidthInPixels(text as String, font as Graphics.FontType) as Number {
        return _dc.getTextWidthInPixels(text, font);
    }

}
