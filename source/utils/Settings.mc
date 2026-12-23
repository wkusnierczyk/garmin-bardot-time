import Toybox.Lang;


// What a scene draws by, worked out from the wearer's settings (Options): read once when the face
// starts and again when a setting changes, never while drawing.
class Settings {

    var design as Number;
    var layout as Number;
    // The four digits' colours, in TimeText.digits' order, whichever way the wearer has them applied.
    var colours as Array<Number>;
    var background as Number;

    function initialize(design as Number, layout as Number, theme as Number, colouring as Number) {
        self.design = design;
        self.layout = layout;
        colours = Themes.digits(theme, colouring);
        background = Themes.background(theme);
    }

    static function read() as Settings {
        return new Settings(Options.value(Options.DESIGN), Options.value(Options.LAYOUT),
            Options.value(Options.THEME), Options.value(Options.COLOURING));
    }

}
