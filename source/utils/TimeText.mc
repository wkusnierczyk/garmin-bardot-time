import Toybox.Lang;


// The time's four digits, as the face draws them.
module TimeText {

    // [hours tens, hours units, minutes tens, minutes units]. hour is 0 to 23, as
    // System.getClockTime gives it. A 12-hour watch reads 12 at midnight and noon.
    //
    // The hours always have two digits, on a 12-hour watch too: without the leading zero,
    // 6 and 18 have the same bars and dots in the same order (design/README.md, Reading and
    // ambiguity).
    function digits(hour as Number, minute as Number, is24Hour as Boolean) as Array<Number> {
        var h = hour;
        if (!is24Hour) {
            h = hour % 12;
            if (h == 0) {
                h = 12;
            }
        }
        return [h / 10, h % 10, minute / 10, minute % 10];
    }

}
