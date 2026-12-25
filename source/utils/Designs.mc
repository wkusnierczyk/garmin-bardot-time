import Toybox.Lang;


// The designs the face can draw; the wearer picks one (Options). Each design is a bitmap font,
// drawn by tools/make-fonts.py from design/geometry.json: its name in NAMES is the font's id
// (Fonts.id) and its key in the table of its metrics. Premium has more, after Lite's
// (premium/source/MoreDesigns.mc): Lite has none of those but their names and their pictures, for its
// list of the designs (DesignList).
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

    // How many of them Lite has: the first ones.
    const LITE = 5;

    // How many the build has fonts for, and their names.
    (:lite) const COUNT = 5;
    (:lite) const NAMES = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass"];

    (:premium) const COUNT = 16;
    (:premium) const NAMES = ["Abacus", "Notation", "Bricks", "Cushion", "Hourglass", "Bristle", "Brush", "Hook",
        "Nib", "Pebble", "Pennant", "Quill", "Spanner", "Sway", "Tempo", "Twig"];

    // The names the wearer reads, of every design there is, Premium's own too, in the order of the setting's
    // values. Those the edition has are Options.designs.
    function labels() as Array<ResourceId> {
        return [Rez.Strings.DesignAbacus, Rez.Strings.DesignNotation, Rez.Strings.DesignBricks,
            Rez.Strings.DesignCushion, Rez.Strings.DesignHourglass, Rez.Strings.DesignBristle, Rez.Strings.DesignBrush,
            Rez.Strings.DesignHook, Rez.Strings.DesignNib, Rez.Strings.DesignPebble, Rez.Strings.DesignPennant,
            Rez.Strings.DesignQuill, Rez.Strings.DesignSpanner, Rez.Strings.DesignSway, Rez.Strings.DesignTempo,
            Rez.Strings.DesignTwig] as Array<ResourceId>;
    }

}
