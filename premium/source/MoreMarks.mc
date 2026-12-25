import Toybox.Lang;


// Premium's places for the am and pm bars of a 12-hour watch (#51), beside Lite's one (Marks): one above the
// other, and under the time; and all three for the digits in columns, whose bars stand still as the columns do.
module MoreMarks {

    // The numbers after Lite's, from Marks.START on. Lite's three for each way of placing the digits go on with
    // the columns' and then with those of the bars one above the other: PLACE of them for each place.
    const PLACE = 9;

    enum {
        UNDER_FIRST = 20,   // the left edges of the am and of the pm bar under the time, from the screen's middle
        UNDER_SECOND = 21,
        UNDER_LINE = 22,    // how far under the top of the time they are, in one line and stacked
        UNDER_STACKED = 23,
        RISE = 24,          // how far up the stacked time goes for them; in one line it stays in the middle
        FIELDS = 25
    }

    // Marks.place, for a 12-hour watch's digits.
    function place(layout as Number, marks as Number, width as Number, height as Number,
                   metrics as Array<Number>, digits as Array<Number>, out as Array<Number>) as Array<Number> {
        if (marks == Marks.UNDER_THE_TIME) {
            var line = layout == Layout.LINE;
            Layout.place(layout, width, line ? height : height - 2 * metrics[Marks.START + RISE], metrics, digits, out);
            var y = out[3] + metrics[Marks.START + (line ? UNDER_LINE : UNDER_STACKED)];
            out[8] = width / 2 + metrics[Marks.START + UNDER_FIRST];
            out[9] = y;
            out[10] = width / 2 + metrics[Marks.START + UNDER_SECOND];
            out[11] = y;
            return out;
        }
        var field = Marks.START + Marks.BESIDE + PLACE * marks + 3 * layout;
        var narrowed = width - 2 * metrics[field];
        Layout.place(layout, narrowed, height, metrics, digits, out);
        Marks.beside(field, layout == Columns.LAYOUT ? narrowed / 2 : Marks.after(layout, metrics, digits, out), metrics, out);
        if (marks == Marks.ONE_ABOVE_THE_OTHER) {
            out[9] = out[3];
        }
        return out;
    }

}
