import Toybox.Lang;


// The fonts of the stacked time's Largest size, Premium's alone (#22), from this screen's
// premium/resources-<shape>-<W>x<H>/fonts/, which tools/make-fonts.py writes: for each design, digits
// as large as every time of day fits the screen.
//
// One font serves both alignments, unless the columns could have digits more than 2 % larger: then
// they have a font of their own, and which designs do differs from screen to screen. So a screen's
// resources may lack it, which is what `has` asks here.
//
// Their numbers, as Fonts and Settings.font take them, follow the designs' own: a design's largest
// font is Designs.COUNT after it, and the one of its columns twice that.
module Largest {

    // The number of the design's largest font, for the columns or for the centre line. The same one
    // when they share it, so that a change of alignment loads nothing.
    function font(design as Number, columns as Boolean) as Number {
        return Designs.COUNT * (columns && ofColumns(design) != null ? 2 : 1) + design;
    }

    // The font of a number from Designs.COUNT on.
    function id(font as Number) as ResourceId {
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
            Rez.Fonts.HourglassLargest
        ];
        return ids[design] as ResourceId;
    }

    // The key of any font of Premium's in FontMetrics, a design's own among them.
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
        }
        return Rez.Fonts has :HourglassLargestColumns ? Rez.Fonts.HourglassLargestColumns : null;
    }

}
