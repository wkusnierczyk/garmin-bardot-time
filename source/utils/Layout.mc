import Toybox.Lang;


// Where the four digits go. Pure arithmetic on a font's metrics, so that it can be tested for
// every time without a screen.
//
// Every gap is measured between the digits themselves, ink to ink, and the digits of both layouts
// are the same (issue #21). The metrics are a font's row of its table, written by
// tools/make-fonts.py beside the font (resources-<shape>-<W>x<H>/fonts/metrics.json): the tool
// works out every size and gap, and the watch only adds them up. A digit's glyph is its ink's box,
// so its advance is the ink's width.
//
// Premium has one more way to place the stacked digits, in columns (premium/source/Columns.mc).
module Layout {

    enum {
        LINE,       // HH MM in one line, across the middle
        STACKED     // HH above MM
    }

    // The metrics' fields, in pixels but for the last two.
    enum {
        HEIGHT = 0,             // a digit's height, the font's line
        GAP = 1,                // between two digits side by side: the digit gap
        HOURS_TO_MINUTES = 2,   // in one line, between the hours and the minutes
        TO_LINE = 3,            // stacked, from the line both rows share to the digit on either side
        BETWEEN_ROWS = 4,       // stacked, between the two rows
        WIDTHS = 5,             // the ink's width of 0; of 9 at WIDTHS + 9
        LEADS = 15,             // of 0 to 9: from the ink's left edge to the box's left side, in SUBPIXELS
        SPANS = 25,             // of 0 to 9: from the box's left side to its right one, in SUBPIXELS
        FIELDS = 35
    }

    // The parts of a pixel that leads and spans count in. In one line two digits are as far apart as
    // their boxes. An upright design's box is its ink's. A leaning design's leans with it, or the
    // gaps would look uneven, and its sides fall between pixels.
    const SUBPIXELS = 4096;

    function width(metrics as Array<Number>, digit as Number) as Number {
        return metrics[WIDTHS + digit];
    }

    // The top left of each digit's ink, [x0, y0, x1, y1, x2, y2, x3, y3], for drawText with
    // TEXT_JUSTIFY_LEFT, written into `out` (eight numbers) and returned: the face passes the
    // same array at every update, so placing the time allocates nothing. digits is
    // TimeText.digits'; where a 12-hour watch has no tens of the hours, nothing is drawn at their place,
    // which is within the box around the others. The time is centred on the screen each minute, so it moves when a digit
    // changes to one of another width. A round and a rectangular screen follow the same rules.
    (:lite) function place(layout as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>,
                   out as Array<Number>) as Array<Number> {
        return layout == STACKED
            ? stacked(width, height, metrics, digits, out)
            : inLine(width, height, metrics, digits, out);
    }

    (:premium) function place(layout as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>,
                   out as Array<Number>) as Array<Number> {
        if (layout == Columns.LAYOUT) {
            return Columns.place(width, height, metrics, digits, out);
        }
        return layout == STACKED
            ? stacked(width, height, metrics, digits, out)
            : inLine(width, height, metrics, digits, out);
    }

    // The digits' boxes GAP apart, and the hours HOURS_TO_MINUTES from the minutes. Added up in
    // SUBPIXELS, and each digit rounded to the nearest pixel by itself, so that nothing builds up.
    function inLine(width as Number, height as Number, metrics as Array<Number>,
                    digits as Array<Number>, out as Array<Number>) as Array<Number> {
        var d0 = digits[0];
        var d1 = digits[1];
        var d2 = digits[2];
        var d3 = digits[3];
        var tens = d0 != TimeText.NONE;
        var gap = metrics[GAP] * SUBPIXELS;
        var groups = metrics[HOURS_TO_MINUTES] * SUBPIXELS;
        var half = SUBPIXELS / 2;
        // The left side of each digit's box in turn.
        var side = (width * SUBPIXELS - (tens ? metrics[SPANS + d0] + gap : 0) - metrics[SPANS + d1]
            - metrics[SPANS + d2] - metrics[SPANS + d3] - gap - groups) / 2;
        if (tens) {
            out[0] = (side - metrics[LEADS + d0] + half) / SUBPIXELS;
            side += metrics[SPANS + d0] + gap;
        }
        out[2] = (side - metrics[LEADS + d1] + half) / SUBPIXELS;
        if (!tens) {
            out[0] = out[2];
        }
        side += metrics[SPANS + d1] + groups;
        out[4] = (side - metrics[LEADS + d2] + half) / SUBPIXELS;
        side += metrics[SPANS + d2] + gap;
        out[6] = (side - metrics[LEADS + d3] + half) / SUBPIXELS;
        var y = (height - metrics[HEIGHT]) / 2;
        out[1] = y;
        out[3] = y;
        out[5] = y;
        out[7] = y;
        return out;
    }

    // In both rows the tens end, and the ones start, TO_LINE from one vertical line, which is where
    // it centres the box around all four digits on the screen, to half a pixel.
    function stacked(width as Number, height as Number, metrics as Array<Number>,
                     digits as Array<Number>, out as Array<Number>) as Array<Number> {
        var w0 = digits[0] == TimeText.NONE ? 0 : metrics[WIDTHS + digits[0]];
        var w1 = metrics[WIDTHS + digits[1]];
        var w2 = metrics[WIDTHS + digits[2]];
        var w3 = metrics[WIDTHS + digits[3]];
        var line = (width + (w0 > w2 ? w0 : w2) - (w1 > w3 ? w1 : w3)) / 2;
        var tens = line - metrics[TO_LINE];
        var ones = line + metrics[TO_LINE];
        var h = metrics[HEIGHT];
        var top = (height - 2 * h - metrics[BETWEEN_ROWS]) / 2;
        var bottom = top + h + metrics[BETWEEN_ROWS];
        out[0] = tens - w0;
        out[1] = top;
        out[2] = ones;
        out[3] = top;
        out[4] = tens - w2;
        out[5] = bottom;
        out[6] = ones;
        out[7] = bottom;
        return out;
    }

    // Whether the box from (x0, y0) to (x1, y1), pixel edges, is on the screen: inside a round
    // one's circle, or a rectangle's edges. tools/make-fonts.py sizes the fonts by the same rule.
    function onScreen(round as Boolean, x0 as Number, y0 as Number, x1 as Number, y1 as Number,
                      width as Number, height as Number) as Boolean {
        return round
            ? insideCircle(x0, y0, x1, y1, width)
            : (x0 >= 0 && y0 >= 0 && x1 <= width && y1 <= height);
    }

    // Whether the box from (x0, y0) to (x1, y1), pixel edges, is inside a round screen of
    // side `side`: all four corners within the circle. Doubled, so that the centre of an odd
    // side is a whole number.
    function insideCircle(x0 as Number, y0 as Number, x1 as Number, y1 as Number,
                          side as Number) as Boolean {
        var r2 = side * side;
        var xs = [2 * x0 - side, 2 * x1 - side];
        var ys = [2 * y0 - side, 2 * y1 - side];
        for (var i = 0; i < 2; i++) {
            for (var j = 0; j < 2; j++) {
                if (xs[i] * xs[i] + ys[j] * ys[j] > r2) {
                    return false;
                }
            }
        }
        return true;
    }

}
