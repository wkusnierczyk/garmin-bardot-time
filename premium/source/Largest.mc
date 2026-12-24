using Toybox.WatchUi;

import Toybox.Lang;


// The fonts of the stacked time's Largest size, Premium's alone (#22), from this screen's
// premium/resources-<shape>-<W>x<H>/fonts/, which tools/make-fonts.py writes: for each design, digits
// as large as every time of day fits the screen.
//
// One font serves both alignments, unless the columns could have digits more than 2 % larger: then
// they have a font of their own, and which designs do differs from screen to screen. So a screen's
// resources may lack it, which is what `has` asks here.
//
// And, for every font Premium has, a design's own among them, what Fonts asks: the font of a number, its
// name and its metrics.
//
// Their numbers, as Fonts and Settings.font take them, follow the designs' own: a design's largest
// font is Designs.COUNT after it, and the one of its columns twice that.
module Largest {

    // The number of the design's largest font, for the columns or for the centre line. The same one
    // when they share it, so that a change of alignment loads nothing.
    function font(design as Number, columns as Boolean) as Number {
        return Designs.COUNT * (columns && ofColumns(design) != null ? 2 : 1) + design;
    }

    // Any font of Premium's by its number, a design's own among them.
    function id(font as Number) as ResourceId {
        if (font < Designs.COUNT) {
            return font < MoreDesigns.BRISTLE ? Fonts.id(font) : MoreDesigns.id(font);
        }
        var design = font % Designs.COUNT;
        var own = font < 2 * Designs.COUNT ? null : ofColumns(design);
        if (own != null) {
            return own;
        }
        var ids = [
            Rez.Fonts.AbacusLargest,
            Rez.Fonts.NotationLargest,
            Rez.Fonts.BricksLargest,
            Rez.Fonts.CushionLargest,
            Rez.Fonts.HourglassLargest,
            Rez.Fonts.BristleLargest,
            Rez.Fonts.BrushLargest,
            Rez.Fonts.HookLargest,
            Rez.Fonts.NibLargest,
            Rez.Fonts.PebbleLargest,
            Rez.Fonts.PennantLargest,
            Rez.Fonts.QuillLargest,
            Rez.Fonts.SpannerLargest,
            Rez.Fonts.SwayLargest,
            Rez.Fonts.TempoLargest,
            Rez.Fonts.TwigLargest
        ];
        return ids[design] as ResourceId;
    }

    // The metrics of any font of Premium's (Layout, Columns): its row of its design's table, which is read
    // whole. One table for all the designs would take 20 KB more while it is read (docs/devices.md).
    function metrics(font as Number) as Array<Number> {
        return table(font % Designs.COUNT)[name(font)] as Array<Number>;
    }

    // The metrics of a design's two or three fonts, by their names.
    function table(design as Number) as Dictionary<String, Array<Number>> {
        var ids = [
            Rez.JsonData.AbacusMetrics,
            Rez.JsonData.NotationMetrics,
            Rez.JsonData.BricksMetrics,
            Rez.JsonData.CushionMetrics,
            Rez.JsonData.HourglassMetrics,
            Rez.JsonData.BristleMetrics,
            Rez.JsonData.BrushMetrics,
            Rez.JsonData.HookMetrics,
            Rez.JsonData.NibMetrics,
            Rez.JsonData.PebbleMetrics,
            Rez.JsonData.PennantMetrics,
            Rez.JsonData.QuillMetrics,
            Rez.JsonData.SpannerMetrics,
            Rez.JsonData.SwayMetrics,
            Rez.JsonData.TempoMetrics,
            Rez.JsonData.TwigMetrics
        ];
        return WatchUi.loadResource(ids[design] as ResourceId) as Dictionary<String, Array<Number>>;
    }

    // The name of any font of Premium's, a design's own among them: its key in the design's table.
    function name(font as Number) as String {
        var design = Designs.NAMES[font % Designs.COUNT] as String;
        if (font < Designs.COUNT) {
            return design;
        }
        return design + (font < 2 * Designs.COUNT ? "Largest" : "LargestColumns");
    }

    // The largest font of the design's columns alone, or null on a screen where they share one.
    function ofColumns(design as Number) as ResourceId or Null {
        switch (design) {
            case Designs.ABACUS:
                return Rez.Fonts has :AbacusLargestColumns ? Rez.Fonts.AbacusLargestColumns : null;
            case Designs.NOTATION:
                return Rez.Fonts has :NotationLargestColumns ? Rez.Fonts.NotationLargestColumns : null;
            case Designs.BRICKS:
                return Rez.Fonts has :BricksLargestColumns ? Rez.Fonts.BricksLargestColumns : null;
            case Designs.CUSHION:
                return Rez.Fonts has :CushionLargestColumns ? Rez.Fonts.CushionLargestColumns : null;
            case Designs.HOURGLASS:
                return Rez.Fonts has :HourglassLargestColumns ? Rez.Fonts.HourglassLargestColumns : null;
            case MoreDesigns.BRISTLE:
                return Rez.Fonts has :BristleLargestColumns ? Rez.Fonts.BristleLargestColumns : null;
            case MoreDesigns.BRUSH:
                return Rez.Fonts has :BrushLargestColumns ? Rez.Fonts.BrushLargestColumns : null;
            case MoreDesigns.HOOK:
                return Rez.Fonts has :HookLargestColumns ? Rez.Fonts.HookLargestColumns : null;
            case MoreDesigns.NIB:
                return Rez.Fonts has :NibLargestColumns ? Rez.Fonts.NibLargestColumns : null;
            case MoreDesigns.PEBBLE:
                return Rez.Fonts has :PebbleLargestColumns ? Rez.Fonts.PebbleLargestColumns : null;
            case MoreDesigns.PENNANT:
                return Rez.Fonts has :PennantLargestColumns ? Rez.Fonts.PennantLargestColumns : null;
            case MoreDesigns.QUILL:
                return Rez.Fonts has :QuillLargestColumns ? Rez.Fonts.QuillLargestColumns : null;
            case MoreDesigns.SPANNER:
                return Rez.Fonts has :SpannerLargestColumns ? Rez.Fonts.SpannerLargestColumns : null;
            case MoreDesigns.SWAY:
                return Rez.Fonts has :SwayLargestColumns ? Rez.Fonts.SwayLargestColumns : null;
            case MoreDesigns.TEMPO:
                return Rez.Fonts has :TempoLargestColumns ? Rez.Fonts.TempoLargestColumns : null;
        }
        return Rez.Fonts has :TwigLargestColumns ? Rez.Fonts.TwigLargestColumns : null;
    }

}
