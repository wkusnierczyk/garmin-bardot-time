using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The development build's About: the edition in use over About's version and build, drawn alike.
module DevAbout {

    function page() as Array<String> {
        var lines = ["Edition", Dev.edition()] as Array<String>;
        lines.addAll(About.page());
        return lines;
    }

    // As About.draw, which draws its own page alone.
    function draw(dc as Graphics.Dc, width as Number, height as Number) as Void {
        var lines = page();
        var labelHeight = dc.getFontHeight(About.LABEL_FONT);
        var valueHeight = dc.getFontHeight(About.VALUE_FONT);
        var y = (height - lines.size() / 2 * (labelHeight + valueHeight)) / 2;
        for (var i = 0; i < lines.size(); i += 2) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, y, About.LABEL_FONT, lines[i], Graphics.TEXT_JUSTIFY_CENTER);
            y += labelHeight;
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, y, About.VALUE_FONT, lines[i + 1], Graphics.TEXT_JUSTIFY_CENTER);
            y += valueHeight;
        }
    }

}


class DevAboutView extends WatchUi.View {

    function initialize() {
        View.initialize();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
        DevAbout.draw(dc, dc.getWidth(), dc.getHeight());
    }

}
