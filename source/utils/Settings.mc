import Toybox.Lang;


// What a scene draws by, worked out from the wearer's settings (Options): read once when the face
// starts and again when a setting changes, never while drawing.
//
// It says where the digits go and which font they are in, for any scene: Marks.place(layout, marks, ...)
// with Fonts.metrics(font), and Fonts.load(font). Whether the watch shows 12 or 24 hours is not a setting of the
// face's, and may change while it runs, so the font is said for each. Premium's own settings change these
// fields and nothing else (premium/source/StackedOptions.mc), so a scene draws by them alike.
class Settings {

    // The font, as Fonts takes it: the design, or one of Premium's largest.
    var font as Number;
    // The font on a 12-hour watch: the same, but for Premium's largest digits, which are smaller there, to leave
    // the am and pm bars room.
    var font12 as Number;
    // What Layout.place takes: one line or stacked, or Premium's columns.
    var layout as Number;
    // Where a 12-hour watch has the am and pm bars (Marks). Side by side in Lite.
    var marks as Number = Marks.SIDE_BY_SIDE;
    // The four digits' colours, in TimeText.digits' order.
    var colours as Array<Number>;
    var background as Number;

    function initialize(design as Number, layout as Number, theme as Number) {
        font = design;
        font12 = design;
        self.layout = layout;
        colours = Themes.digits(theme);
        background = Themes.background(theme);
    }

    (:lite) static function read() as Settings {
        return new Settings(Options.value(Options.DESIGN), Options.value(Options.LAYOUT),
            Options.value(Options.THEME));
    }

    (:premium) static function read() as Settings {
        var settings = StackedOptions.settings(Options.value(Options.DESIGN), Options.value(Options.LAYOUT),
            Options.value(Options.THEME), Options.value(Options.STACKED_COLOURS),
            Options.value(Options.STACKED_ALIGNMENT), Options.value(Options.STACKED_SIZE));
        settings.marks = Options.value(Options.AM_PM_BARS);
        return settings;
    }

}
