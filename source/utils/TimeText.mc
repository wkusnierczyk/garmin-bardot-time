import Toybox.Lang;


// The time's digits, as the face draws them.
module TimeText {

    // In place of the tens of an hour from 1 to 9 on a 12-hour watch.
    const NONE = -1;

    // [hours tens, hours units, minutes tens, minutes units]. hour is 0 to 23, as
    // System.getClockTime gives it. On a 12-hour watch a fifth number follows, 0 for am and 1 for pm: which of
    // the two small bars is lit (Marks). It reads 12 at midnight, which is am, and at noon, which is pm.
    //
    // The hours of a 24-hour watch always have two digits: without the leading zero,
    // 6 and 18 have the same bars and dots in the same order (design/README.md, Reading and
    // ambiguity). A 12-hour watch has no 18, so there the hours have none (#51).
    function digits(hour as Number, minute as Number, is24Hour as Boolean) as Array<Number> {
        if (is24Hour) {
            return [hour / 10, hour % 10, minute / 10, minute % 10];
        }
        var h = hour % 12;
        if (h == 0) {
            h = 12;
        }
        return [h > 9 ? 1 : NONE, h % 10, minute / 10, minute % 10, hour / 12];
    }

}
