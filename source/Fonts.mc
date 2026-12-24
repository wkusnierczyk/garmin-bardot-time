using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The designs' fonts and their metrics, from this screen's resources-<shape>-<W>x<H>/fonts/,
// which tools/make-fonts.py writes. One font a design, the same digits in one line and stacked
// (issue #21), and one is loaded at a time: hours and minutes are the same font in two colours.
//
// A font is a number, Settings.font: the design. Premium has more designs (premium/source/MoreDesigns.mc),
// and larger fonts for the stacked time, with numbers after the designs' (premium/source/Largest.mc).
module Fonts {

    // Each design's font, in Designs' order. FontsTest holds each to the name Designs.NAMES gives,
    // by its metrics.
    function id(design as Number) as ResourceId {
        var ids = [
            Rez.Fonts.Abacus,
            Rez.Fonts.Notation,
            Rez.Fonts.Bricks,
            Rez.Fonts.Cushion,
            Rez.Fonts.Hourglass
        ];
        return ids[design] as ResourceId;
    }

    (:lite) function load(font as Number) as Graphics.FontType {
        return WatchUi.loadResource(id(font)) as Graphics.FontType;
    }

    (:premium) function load(font as Number) as Graphics.FontType {
        return WatchUi.loadResource(Largest.id(font)) as Graphics.FontType;
    }

    // The font's metrics (Layout): its row of FontMetrics in Lite, and of its design's table in Premium.
    (:lite) function metrics(font as Number) as Array<Number> {
        return row(Designs.NAMES[font] as String);
    }

    (:premium) function metrics(font as Number) as Array<Number> {
        return Largest.metrics(font);
    }

    // The whole table is read and only the row kept.
    (:lite) function row(name as String) as Array<Number> {
        var table = WatchUi.loadResource(Rez.JsonData.FontMetrics) as Dictionary<String, Array<Number>>;
        return table[name] as Array<Number>;
    }

}
