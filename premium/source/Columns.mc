import Toybox.Lang;


// Stacked, with the digits in columns: Premium's second alignment (#22). A digit has three columns,
// the left dots, the stem and the right dots, and the middle ones line up in both rows, for the tens
// and for the ones; the dots of 0 and 8 are in the middle one. The two lines of stems stand still,
// as far to the left of the screen's middle as to its right, and the widest digit's slot is one digit
// gap from the next. A leaning stem counts by its middle, at half its height.
//
// tools/make-fonts.py works out where that puts each digit (columns_of) and writes it after the
// metrics of every font of Premium's.
module Columns {

    // What Settings.layout holds for it, after Layout's own two.
    const LAYOUT = 2;

    // The metrics' fields after Layout's, in pixels.
    enum {
        APART = 35,     // from the tens' line of stems to the ones'
        STARTS = 36,    // of 0 to 9: from the screen's middle to the ink's left edge, among the tens
        FIELDS = 46
    }

    // As Layout.place. The rows are where Layout.stacked puts them.
    function place(width as Number, height as Number, metrics as Array<Number>,
                   digits as Array<Number>, out as Array<Number>) as Array<Number> {
        Layout.stacked(width, height, metrics, digits, out);
        var tens = width / 2;
        var ones = tens + metrics[APART];
        out[2] = ones + metrics[STARTS + digits[1]];
        out[0] = digits[0] == TimeText.NONE ? out[2] : tens + metrics[STARTS + digits[0]];
        out[4] = tens + metrics[STARTS + digits[2]];
        out[6] = ones + metrics[STARTS + digits[3]];
        return out;
    }

}
