import Toybox.Lang;


// Premium's own designs (#31), beside the five both editions have (Designs): their numbers, which go on
// from Lite's, so that a number is the same design in both; their fonts, from this screen's
// premium/resources-<shape>-<W>x<H>/fonts/; and the labels of all of them. Their names are the last ones
// of Premium's Designs.NAMES.
module MoreDesigns {

    // In the order of the setting's values, which are stored as numbers.
    enum {
        BRISTLE = 5,
        BRUSH = 6,
        HOOK = 7,
        NIB = 8,
        PEBBLE = 9,
        PENNANT = 10,
        QUILL = 11,
        SPANNER = 12,
        SWAY = 13,
        TEMPO = 14,
        TWIG = 15
    }

    // Each one's font, as Fonts.id for Lite's.
    function id(design as Number) as ResourceId {
        var ids = [
            Rez.Fonts.Bristle,
            Rez.Fonts.Brush,
            Rez.Fonts.Hook,
            Rez.Fonts.Nib,
            Rez.Fonts.Pebble,
            Rez.Fonts.Pennant,
            Rez.Fonts.Quill,
            Rez.Fonts.Spanner,
            Rez.Fonts.Sway,
            Rez.Fonts.Tempo,
            Rez.Fonts.Twig
        ];
        return ids[design - BRISTLE] as ResourceId;
    }

    // The names of all the setting's values in Premium, Lite's first.
    function labels() as Array<ResourceId> {
        return [Rez.Strings.DesignAbacus, Rez.Strings.DesignNotation, Rez.Strings.DesignBricks,
            Rez.Strings.DesignCushion, Rez.Strings.DesignHourglass, Rez.Strings.DesignBristle, Rez.Strings.DesignBrush,
            Rez.Strings.DesignHook, Rez.Strings.DesignNib, Rez.Strings.DesignPebble, Rez.Strings.DesignPennant,
            Rez.Strings.DesignQuill, Rez.Strings.DesignSpanner, Rez.Strings.DesignSway, Rez.Strings.DesignTempo,
            Rez.Strings.DesignTwig] as Array<ResourceId>;
    }

}
