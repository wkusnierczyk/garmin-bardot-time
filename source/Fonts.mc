using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The designs' fonts and their metrics, from this screen's resources-<shape>-<W>x<H>/fonts/,
// which tools/make-fonts.py writes. One font is loaded at a time: hours and minutes are the
// same font in two colours.
module Fonts {

    // Each design's fonts, Line then Stacked, in Designs' order. FontsTest holds each to the
    // name Designs.fontName gives, by its metrics.
    function id(design as Number, layout as Number) as ResourceId {
        var ids = [
            Rez.Fonts.GeometricLine, Rez.Fonts.GeometricStacked,
            Rez.Fonts.NotationLine, Rez.Fonts.NotationStacked,
            Rez.Fonts.RoundedRoboticLine, Rez.Fonts.RoundedRoboticStacked,
            Rez.Fonts.RoundishUprightLine, Rez.Fonts.RoundishUprightStacked,
            Rez.Fonts.WaistedSlantedLine, Rez.Fonts.WaistedSlantedStacked
        ];
        return ids[2 * design + (layout == Layout.STACKED ? 1 : 0)] as ResourceId;
    }

    function load(design as Number, layout as Number) as Graphics.FontType {
        return WatchUi.loadResource(id(design, layout)) as Graphics.FontType;
    }

    // The font's row of FontMetrics: [height, gap, rows, inside, apart, advances of 0 to 9]
    // (Layout). The whole table is read and only the row kept.
    function metrics(design as Number, layout as Number) as Array<Number> {
        var table = WatchUi.loadResource(Rez.JsonData.FontMetrics) as Dictionary<String, Array<Number>>;
        return table[Designs.fontName(design, layout)] as Array<Number>;
    }

}
