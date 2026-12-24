import Toybox.Lang;


// The designs the face can draw; the wearer picks one (Options). Each design is a bitmap font,
// drawn by tools/make-fonts.py from design/geometry.json: its name in NAMES is the font's id
// (Fonts.id) and its key in the table of its metrics. Premium has more, after Lite's
// (premium/source/MoreDesigns.mc).
module Designs {

    // Both editions' five (issue #17), each with the lean it was saved with. In the order of NAMES, and
    // of the setting's values, which are stored as numbers.
    enum {
        ABACUS,
        NOTATION,
        BRICKS,
        CUSHION,
        HOURGLASS
    }

    // How many the edition has, and their names.
    (:lite) const COUNT = 5;
    (:lite) const NAMES = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass"];

    (:premium) const COUNT = 16;
    (:premium) const NAMES = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass", "Bristle", "Brush", "Hook",
        "Nib", "Pebble", "Pennant", "Quill", "Spanner", "Sway", "Tempo", "Twig"];

}
