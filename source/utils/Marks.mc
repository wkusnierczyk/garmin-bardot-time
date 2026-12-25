import Toybox.Lang;


// On a 12-hour watch, the two small bars that say am or pm (#51): the design's own bar, about half as high as a
// digit, the first for am and the second for pm. The one that holds has the hours' colour, and the other is grey
// (Themes.unlit). They are a glyph of the digits' font.
//
// Where they go is worked out by tools/make-fonts.py (marks_of), which puts its numbers after each font's
// others; the watch only adds them up, after Layout has placed the digits. Lite has them side by side. Premium has
// more places for them (premium/source/MoreMarks.mc).
module Marks {

    // The places, as Settings.marks and the setting (Options.AM_PM_BARS) have them.
    enum {
        SIDE_BY_SIDE,           // after the minutes, or stacked after the hours, at the foot of the digits
        ONE_ABOVE_THE_OTHER,    // there too, am at the top of the digits and pm at their foot
        UNDER_THE_TIME          // side by side, in the middle under all the digits
    }

    // Where the bars' numbers start in a font's metrics: after Layout's, and in Premium after Columns' too.
    (:lite) const START = 35;
    (:premium) const START = 46;

    // The numbers, in pixels, from START on. From BESIDE on, for each way the digits are placed (Layout's two, then
    // Columns), three: how far the time goes to the left, so that the bars and the time are centred together, and
    // the left edges of the am and of the pm bar, from `after`.
    enum {
        WIDTH = 0,      // a bar's ink's width
        HEIGHT = 1,     // its height
        BESIDE = 2,     // for the bars side by side
        FIELDS = 8      // as many as Lite has
    }

    // Whether TimeText's digits are a 12-hour watch's, with the bars.
    function with(digits as Array<Number>) as Boolean {
        return digits.size() > 4;
    }

    // As Layout.place, and with a 12-hour watch's digits the top left of the am bar and of the pm bar after them:
    // out[8] to out[11].
    (:lite) function place(layout as Number, marks as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>, out as Array<Number>) as Array<Number> {
        if (!with(digits)) {
            return Layout.place(layout, width, height, metrics, digits, out);
        }
        var field = START + BESIDE + 3 * layout;
        Layout.place(layout, width - 2 * metrics[field], height, metrics, digits, out);
        return beside(field, after(layout, metrics, digits, out), metrics, out);
    }

    (:premium) function place(layout as Number, marks as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>, out as Array<Number>) as Array<Number> {
        return with(digits)
            ? MoreMarks.place(layout, marks, width, height, metrics, digits, out)
            : Layout.place(layout, width, height, metrics, digits, out);
    }

    // Where the bars beside the time are counted from: in one line the right side of the last digit's box, to the
    // nearest pixel; stacked, the right edge of the wider of the two ones.
    function after(layout as Number, metrics as Array<Number>, digits as Array<Number>, out as Array<Number>) as Number {
        var last = digits[3];
        if (layout == Layout.LINE) {
            return out[6] + (metrics[Layout.LEADS + last] + metrics[Layout.SPANS + last] + Layout.SUBPIXELS / 2) / Layout.SUBPIXELS;
        }
        var hours = out[2] + metrics[Layout.WIDTHS + digits[1]];
        var minutes = out[6] + metrics[Layout.WIDTHS + last];
        return hours > minutes ? hours : minutes;
    }

    // Both bars at the foot of the hours, by the three numbers at `field`, from x.
    function beside(field as Number, x as Number, metrics as Array<Number>, out as Array<Number>) as Array<Number> {
        var y = out[3] + metrics[Layout.HEIGHT] - metrics[START + HEIGHT];
        out[8] = x + metrics[field + 1];
        out[9] = y;
        out[10] = x + metrics[field + 2];
        out[11] = y;
        return out;
    }

}
