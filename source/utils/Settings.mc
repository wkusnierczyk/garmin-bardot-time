import Toybox.Lang;


// What a scene draws by, worked out from the wearer's settings (Options): read once when the face
// starts and again when a setting changes, never while drawing.
//
// It says where the digits go and which font they are in, for any scene: Layout.place(layout, ...)
// with Fonts.metrics(font), and Fonts.load(font). Premium's settings of the stacked time change these
// fields and nothing else (premium/source/StackedOptions.mc), so a scene draws by them alike.
class Settings {

    // The font, as Fonts takes it: the design, or one of Premium's largest.
    var font as Number;
    // What Layout.place takes: one line or stacked, or Premium's columns.
    var layout as Number;
    // The four digits' colours, in TimeText.digits' order.
    var colours as Array<Number>;
    var background as Number;

    function initialize(design as Number, layout as Number, theme as Number) {
        font = design;
        self.layout = layout;
        colours = Themes.digits(theme);
        background = Themes.background(theme);
    }

    (:lite) static function read() as Settings {
        return new Settings(Options.value(Options.DESIGN), Options.value(Options.LAYOUT),
            Options.value(Options.THEME));
    }

    (:premium) static function read() as Settings {
        return StackedOptions.settings(Options.value(Options.DESIGN), Options.value(Options.LAYOUT),
            Options.value(Options.THEME), Options.value(Options.STACKED_COLOURS),
            Options.value(Options.STACKED_ALIGNMENT), Options.value(Options.STACKED_SIZE));
    }

}
