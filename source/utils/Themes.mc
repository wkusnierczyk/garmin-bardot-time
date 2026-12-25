import Toybox.Lang;


// The colour themes, and which digit takes which of a theme's two colours. A theme goes with any
// design: a design has no colours of its own. Premium has more, after Lite's
// (premium/source/MoreThemes.mc): Lite has neither their names nor their colours.
//
// To change, add or drop a theme: its name here, its row in both COLOURS, and its string (ThemeOrange
// for ORANGE), listed in Options.labels, in MoreThemes.labels and on each edition's phone screen
// (resources/settings, premium/resources-base/settings). For one of Premium's own: its name in
// MoreThemes, its row in Premium's COLOURS, and its string in premium/resources-base/. make check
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

    // A theme's row: the two digit colours, in the order above, and the background. Premium's are Lite's,
    // then its own.
    (:lite) const COLOURS = [
        [0xFFFFFF, 0xFF5500, 0x000000],
        [0xFFFFFF, 0x00AAFF, 0x000000],
        [0xFFFF00, 0x00AA00, 0x000000],
        [0xFFAA00, 0xFF0000, 0x000000],
        [0x000000, 0x0055FF, 0xFFFFFF]
    ] as Array<Array<Number>>;

    (:premium) const COLOURS = [
        [0xFFFFFF, 0xFF5500, 0x000000],
        [0xFFFFFF, 0x00AAFF, 0x000000],
        [0xFFFF00, 0x00AA00, 0x000000],
        [0xFFAA00, 0xFF0000, 0x000000],
        [0x000000, 0x0055FF, 0xFFFFFF],
        [0xFFFFFF, 0xFFAA00, 0x000000],
        [0xFFFFFF, 0x00AA00, 0x000000],
        [0xFF0000, 0xAAAAAA, 0x000000],
        [0xAAAAFF, 0xAA55FF, 0x000000]
    ] as Array<Array<Number>>;

    // The colours of the time's four digits, in TimeText.digits' order: the hours in the first, the
    // minutes in the second, which is what tells them apart in one line. Premium can colour the
    // stacked time by column instead (premium/source/StackedOptions.mc).
    function digits(theme as Number) as Array<Number> {
        var a = COLOURS[theme][0];
        var b = COLOURS[theme][1];
        return [a, a, b, b];
    }

    function background(theme as Number) as Number {
        return COLOURS[theme][2];
    }

    // The grey of the am or pm bar that does not hold (Marks): dark on a black background, always-on's too, and
    // light on a white one.
    function unlit(background as Number) as Number {
        return background == 0x000000 ? 0x555555 : 0xAAAAAA;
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
