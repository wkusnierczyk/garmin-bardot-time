import Toybox.Lang;


// The colour themes, and which digit takes which of a theme's two colours.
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

    // How a theme's two colours are given to the digits.
    enum {
        BY_GROUP,       // the hours in the first, the minutes in the second
        BY_POSITION     // the first digit of each in the first, the second digit of each in the second
    }

    // A theme's row: the two digit colours, in the order above, and the background.
    const COLOURS = [
        [0xFFFFFF, 0xFF5500, 0x000000],
        [0xFFFFFF, 0x00AAFF, 0x000000],
        [0xFFFF00, 0x00AA00, 0x000000],
        [0xFFAA00, 0xFF0000, 0x000000],
        [0x000000, 0x0055FF, 0xFFFFFF]
    ] as Array<Array<Number>>;

    // The colours of the time's four digits, in TimeText.digits' order.
    function digits(theme as Number, colouring as Number) as Array<Number> {
        var a = COLOURS[theme][0];
        var b = COLOURS[theme][1];
        return colouring == BY_POSITION ? [a, b, a, b] : [a, a, b, b];
    }

    function background(theme as Number) as Number {
        return COLOURS[theme][2];
    }

}
