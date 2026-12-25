import Toybox.Lang;


// Premium's own settings. Three are of the stacked time (#22): how its digits take the theme's two
// colours, how the two rows are aligned, and how large the digits are. They matter in the stacked layout alone;
// in one line the stored values are kept, and show again once the layout is stacked. The fourth is where a
// 12-hour watch has the am and pm bars (#51), in both layouts: its values are in Marks. Lite always draws by the
// first value of each, and has nothing of this.
//
// Their keys, their names, their place in the list and their defaults are in Options, since Lite's
// menu lists them too, locked.
module StackedOptions {

    enum {
        BY_ROW,     // the hours in the theme's first colour, the minutes in its second
        BY_COLUMN   // the tens in the first, the ones in the second
    }

    enum {
        CENTRE_LINE,    // both rows share one line between the tens and the ones (Layout.stacked)
        COLUMNS         // the stems under each other (Columns)
    }

    enum {
        AS_IN_ONE_LINE, // the digits of the one-line time
        LARGEST         // as large as every time of day fits the screen (Largest)
    }

    // As Options.labels, for these four.
    function labels(key as String) as Array<ResourceId> {
        switch (key) {
            case Options.STACKED_COLOURS: return [Rez.Strings.StackedColoursByRow,
                Rez.Strings.StackedColoursByColumn] as Array<ResourceId>;
            case Options.STACKED_ALIGNMENT: return [Rez.Strings.StackedAlignmentCentreLine,
                Rez.Strings.StackedAlignmentColumns] as Array<ResourceId>;
            case Options.STACKED_SIZE: return [Rez.Strings.StackedSizeAsInOneLine,
                Rez.Strings.StackedSizeLargest] as Array<ResourceId>;
        }
        return [Rez.Strings.AmPmBarsSideBySide, Rez.Strings.AmPmBarsOneAboveTheOther,
            Rez.Strings.AmPmBarsUnderTheTime] as Array<ResourceId>;
    }

    // What a scene draws by (Settings), with the three of the stacked time: in one line, as Lite does.
    function settings(design as Number, layout as Number, theme as Number, stackedColours as Number,
                      alignment as Number, size as Number) as Settings {
        var settings = new Settings(design, layout, theme);
        if (layout == Layout.STACKED) {
            if (stackedColours == BY_COLUMN) {
                var a = settings.colours[0];
                var b = settings.colours[2];
                settings.colours = [a, b, a, b];
            }
            if (alignment == COLUMNS) {
                settings.layout = Columns.LAYOUT;
            }
            if (size == LARGEST) {
                settings.font = Largest.font(design, alignment == COLUMNS);
                settings.font12 = Largest.font12(design);
            }
        }
        return settings;
    }

}
