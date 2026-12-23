using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The designs' fonts and their metrics, from this screen's resources-<shape>-<W>x<H>/fonts/,
// which tools/make-fonts.py writes. One font a design, the same digits in one line and stacked
// (issue #21), and one is loaded at a time: hours and minutes are the same font in two colours.
module Fonts {

    // Each design's font, in Designs' order. FontsTest holds each to the name Designs.NAMES gives,
    // by its metrics.
    function id(design as Number) as ResourceId {
        var ids = [
            Rez.Fonts.Geometric,
            Rez.Fonts.Notation,
            Rez.Fonts.RoundedRobotic,
            Rez.Fonts.RoundishUpright,
            Rez.Fonts.WaistedSlanted
        ];
        return ids[design] as ResourceId;
    }

    function load(design as Number) as Graphics.FontType {
        return WatchUi.loadResource(id(design)) as Graphics.FontType;
    }

    // The font's row of FontMetrics (Layout). The whole table is read and only the row kept.
    function metrics(design as Number) as Array<Number> {
        var table = WatchUi.loadResource(Rez.JsonData.FontMetrics) as Dictionary<String, Array<Number>>;
        return table[Designs.NAMES[design] as String] as Array<Number>;
    }

}
