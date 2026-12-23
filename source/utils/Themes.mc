import Toybox.Lang;


// The colour themes, and which digit takes which of a theme's two colours. A theme goes with any
// design: a design has no colours of its own.
//
// To change, add or drop a theme: its name here, its row in COLOURS, and its string (ThemeOrange
// for ORANGE), listed in Options.labels and on the phone's screen (resources/settings). make check
// (tools/check-settings.py) names whatever was left out, and holds every colour to the 64 that a
// MIP screen has, each channel 00, 55, AA or FF, so that a theme is the same on every screen, and
// to enough contrast that the thinnest bar and the smallest dot stay legible.
module Themes {

    enum {
        ORANGE,
        ICE,
        MEADOW,
        DUSK,
        PAPER
    }

    // How the stacked layout's digits take a theme's two colours.
    enum {
        BY_ROW,     // the hours in the first, the minutes in the second
        BY_COLUMN   // the tens in the first, the ones in the second
    }

    // A theme's row: the two digit colours, in the order above, and the background.
    const COLOURS = [
        [0xFFFFFF, 0xFF5500, 0x000000],
        [0xFFFFFF, 0x00AAFF, 0x000000],
        [0xFFFF00, 0x00AA00, 0x000000],
        [0xFFAA00, 0xFF0000, 0x000000],
        [0x000000, 0x0055FF, 0xFFFFFF]
    ] as Array<Array<Number>>;

    // The colours of the time's four digits, in TimeText.digits' order. In one line the hours and
    // the minutes always have a colour each, which is what tells them apart there: stackedColours
    // is for the stacked layout alone.
    function digits(theme as Number, layout as Number, stackedColours as Number) as Array<Number> {
        var a = COLOURS[theme][0];
        var b = COLOURS[theme][1];
        return layout == Layout.STACKED && stackedColours == BY_COLUMN ? [a, b, a, b] : [a, a, b, b];
    }

    function background(theme as Number) as Number {
        return COLOURS[theme][2];
    }

    // A digit's colour in always-on, where the background is always black: its own, but for the
    // colours of a theme with a light background, too dark there. make check holds every theme's to
    // the same contrast on black as on its own background.
    (:amoled)
    function onBlack(colour as Number) as Number {
        switch (colour) {
            case 0x000000: return 0xFFFFFF;
            case 0x0055FF: return 0x55AAFF;
        }
        return colour;
    }

}
