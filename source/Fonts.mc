using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// The designs' fonts and their metrics, from this screen's resources-<shape>-<W>x<H>/fonts/,
// which tools/make-fonts.py writes. One font a design, the same digits in one line and stacked
// (issue #21), and one is loaded at a time: hours and minutes are the same font in two colours.
//
// A font is a number, Settings.font: the design. Premium has larger ones for the stacked time, with
// numbers after the designs' (premium/source/Largest.mc).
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

    (:lite) function load(font as Number) as Graphics.FontType {
        return WatchUi.loadResource(id(font)) as Graphics.FontType;
    }

    (:premium) function load(font as Number) as Graphics.FontType {
        return WatchUi.loadResource(font < Designs.COUNT ? id(font) : Largest.id(font)) as Graphics.FontType;
    }

    // The font's row of FontMetrics (Layout).
    (:lite) function metrics(font as Number) as Array<Number> {
        return row(Designs.NAMES[font] as String);
    }

    (:premium) function metrics(font as Number) as Array<Number> {
        return row(Largest.name(font));
    }

    // The whole table is read and only the row kept.
    function row(name as String) as Array<Number> {
        var table = WatchUi.loadResource(Rez.JsonData.FontMetrics) as Dictionary<String, Array<Number>>;
        return table[name] as Array<Number>;
    }

}
