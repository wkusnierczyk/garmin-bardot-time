using Toybox.Application;
using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The page behind the settings menu's last row, in both editions: the version installed on the
// watch and the commit it was built from. The phone shows the store's latest version, which need
// not be the watch's. From Matrix Time's (wkusnierczyk/garmin-matrix-time#181).
//
// An app cannot read its own version, so make writes both into string resources before every build
// (STAMP in the Makefile). A build made without make shows the stamp make last left, or Unknown.
module About {

    const ID = "about";

    const LABEL_FONT = Graphics.FONT_XTINY;
    const VALUE_FONT = Graphics.FONT_SMALL;

    // MAJOR.MINOR.PATCH, the edition's manifest's.
    function version() as String {
        return Application.loadResource(Rez.Strings.AppVersion) as String;
    }

    // Seven hex digits, with -dirty after them for a build of uncommitted work.
    function commit() as String {
        return Application.loadResource(Rez.Strings.AppCommit) as String;
    }

    // Label and value in turn.
    function page() as Array<String> {
        return [
            Application.loadResource(Rez.Strings.AboutVersion) as String, version(),
            Application.loadResource(Rez.Strings.AboutBuild) as String, commit()
        ];
    }

    // Draws page() as one block centred on the screen, each label in grey over its value in white,
    // half a label's height between one pair and the next. Apart from the view so that a test can
    // draw it into a recorder.
    function draw(dc as Graphics.Dc, width as Number, height as Number) as Void {
        var lines = page();
        var labelHeight = dc.getFontHeight(LABEL_FONT);
        var valueHeight = dc.getFontHeight(VALUE_FONT);
        var pairs = lines.size() / 2;
        var gap = labelHeight / 2;
        var y = (height - pairs * (labelHeight + valueHeight) - (pairs - 1) * gap) / 2;
        for (var i = 0; i < pairs; i++) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, y, LABEL_FONT, lines[2 * i], Graphics.TEXT_JUSTIFY_CENTER);
            y += labelHeight;
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, y, VALUE_FONT, lines[2 * i + 1], Graphics.TEXT_JUSTIFY_CENTER);
            y += valueHeight + gap;
        }
    }

}


// A page of text rather than a menu, so that nothing on it looks selectable: select does nothing,
// and back returns to the settings.
class AboutView extends WatchUi.View {

    function initialize() {
        View.initialize();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
        About.draw(dc, dc.getWidth(), dc.getHeight());
    }

}


class AboutDelegate extends WatchUi.BehaviorDelegate {

    // Set by the first back. One that follows quickly would close the menu below too.
    private var _closed as Boolean = false;

    function initialize() {
        BehaviorDelegate.initialize();
    }

    function onSelect() as Boolean {
        return true;
    }

    function onBack() as Boolean {
        if (!_closed) {
            _closed = true;
            SettingsMenu.covered = false;
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
        }
        return true;
    }

}
