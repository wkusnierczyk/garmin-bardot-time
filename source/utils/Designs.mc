import Toybox.Lang;


// The designs the face can draw; the wearer picks one (Options). Each design is a bitmap font per layout,
// drawn by tools/make-fonts.py from design/geometry.json and named <Design><Layout>
// (GeometricLine, RoundishUprightStacked, ...): Fonts.load and the FontMetrics key take the
// name from here.
module Designs {

    // Lite's five (issue #17), each with the lean it was saved with. In the order of NAMES, and of
    // the setting's values.
    enum {
        GEOMETRIC,
        NOTATION,
        ROUNDED_ROBOTIC,
        ROUNDISH_UPRIGHT,
        WAISTED_SLANTED
    }

    const COUNT = 5;
    const NAMES = ["Geometric", "Notation", "RoundedRobotic", "RoundishUpright", "WaistedSlanted"];

    // The font's id, and its key in FontMetrics.
    function fontName(design as Number, layout as Number) as String {
        return (NAMES[design] as String) + (layout == Layout.STACKED ? "Stacked" : "Line");
    }

}
