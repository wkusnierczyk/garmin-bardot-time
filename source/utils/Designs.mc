import Toybox.Lang;


// The designs the face draws, and which one it draws. Each design is a bitmap font per layout,
// drawn by tools/make-fonts.py from design/geometry.json and named <Design><Layout>
// (GeometricLine, RoundishUprightStacked, ...): Fonts.load and the FontMetrics key take the
// name from here.
module Designs {

    // Lite's five (issue #17), each with the lean it was saved with. In the order of NAMES.
    enum {
        GEOMETRIC,
        NOTATION,
        ROUNDED_ROBOTIC,
        ROUNDISH_UPRIGHT,
        WAISTED_SLANTED
    }

    const COUNT = 5;
    const NAMES = ["Geometric", "Notation", "RoundedRobotic", "RoundishUpright", "WaistedSlanted"];

    // Provisional: the default design is chosen after the legibility check (#4), and the wearer
    // picks the design and the layout once there are settings (#8).
    const DESIGN = GEOMETRIC;
    const LAYOUT = Layout.LINE;

    // Provisional too, until the colour settings (#8): hours in one colour, minutes in another,
    // Geometric's as saved (design/settings/geometric.json).
    const HOURS_COLOUR = 0xFFFFFF;
    const MINUTES_COLOUR = 0xFE6A48;

    // The font's id, and its key in FontMetrics.
    function fontName(design as Number, layout as Number) as String {
        return (NAMES[design] as String) + (layout == Layout.STACKED ? "Stacked" : "Line");
    }

}
