import Toybox.Lang;


// Where the four digits go. Pure arithmetic on a font's metrics, so that it can be tested for
// every time without a screen.
//
// The metrics are a font's row of FontMetrics, written by tools/make-fonts.py beside the font
// (resources-<shape>-<W>x<H>/fonts/metrics.json), in pixels:
// [height, gap, rows, inside, apart, the advances of 0 to 9]. A digit's ink is inside its
// advance: the watch cuts a glyph's ink outside it.
module Layout {

    enum {
        LINE,       // HH MM in one line, across the middle
        STACKED     // HH above MM
    }

    // The metrics' fields.
    enum {
        HEIGHT,     // a digit's height, the font's line
        GAP,        // between two digits' advances, side by side
        ROWS,       // between the stacked layout's two rows
        INSIDE,     // the widest white between a dot and its stem, inside a digit
        APART,      // the least ink separation of two digits side by side, GAP apart
        ADVANCES    // the advance of 0; of 9 at ADVANCES + 9
    }

    function advance(metrics as Array<Number>, digit as Number) as Number {
        return metrics[ADVANCES + digit];
    }

    // The top left of each digit, [x0, y0, x1, y1, x2, y2, x3, y3], for drawText with
    // TEXT_JUSTIFY_LEFT, written into `out` (eight numbers) and returned: the face passes the
    // same array at every update, so placing the time allocates nothing. digits is
    // TimeText.digits'.
    //
    // In one line the four digits are spaced by the gap alone: the hours and the minutes are
    // told apart by their colours, so they need no wider gap between them (issue #4). Stacked,
    // the two rows are ROWS apart (the design's own gap; GAP may be wider, to keep digits side by
    // side apart), centred together on the screen, and each pair is centred on its row. (The mock
    // centres the rows at 3/10 and 7/10 of the height, which puts the corners of the widest
    // stacked design a pixel past a round screen's edge.) The rule is the same on a rectangular
    // screen, whose width and height are taken apart: its fonts are sized so that the width
    // bounds the one-line time and the height the stacked one (tools/make-fonts.py, SHARES).
    // A variable-width design's time moves as its digits change, centred each minute; a
    // monotype one stands still.
    function place(layout as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>,
                   out as Array<Number>) as Array<Number> {
        var gap = metrics[GAP];
        var h = metrics[HEIGHT];
        var w0 = metrics[ADVANCES + digits[0]];
        var w1 = metrics[ADVANCES + digits[1]];
        var w2 = metrics[ADVANCES + digits[2]];
        var w3 = metrics[ADVANCES + digits[3]];
        if (layout == STACKED) {
            var top = (height - (2 * h + metrics[ROWS])) / 2;
            var bottom = top + h + metrics[ROWS];
            var hours = (width - (w0 + gap + w1)) / 2;
            var minutes = (width - (w2 + gap + w3)) / 2;
            out[0] = hours;
            out[1] = top;
            out[2] = hours + w0 + gap;
            out[3] = top;
            out[4] = minutes;
            out[5] = bottom;
            out[6] = minutes + w2 + gap;
            out[7] = bottom;
            return out;
        }
        var x = (width - (w0 + w1 + w2 + w3 + 3 * gap)) / 2;
        var y = (height - h) / 2;
        out[0] = x;
        out[2] = x + w0 + gap;
        out[4] = out[2] + w1 + gap;
        out[6] = out[4] + w2 + gap;
        out[1] = y;
        out[3] = y;
        out[5] = y;
        out[7] = y;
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
