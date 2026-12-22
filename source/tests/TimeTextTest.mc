using Toybox.Test;

import Toybox.Lang;


(:test)
class TimeTextTest {

    (:test)
    static function aTwentyFourHourWatchShowsTheHourAsItIs(logger as Test.Logger) as Boolean {
        assertDigits(TimeText.digits(0, 0, true), [0, 0, 0, 0]);
        assertDigits(TimeText.digits(9, 5, true), [0, 9, 0, 5]);
        assertDigits(TimeText.digits(18, 6, true), [1, 8, 0, 6]);
        assertDigits(TimeText.digits(23, 59, true), [2, 3, 5, 9]);
        return true;
    }

    (:test)
    static function aTwelveHourWatchReadsTwelveAtMidnightAndNoon(logger as Test.Logger) as Boolean {
        assertDigits(TimeText.digits(0, 0, false), [1, 2, 0, 0]);
        assertDigits(TimeText.digits(12, 30, false), [1, 2, 3, 0]);
        assertDigits(TimeText.digits(13, 7, false), [0, 1, 0, 7]);
        assertDigits(TimeText.digits(23, 59, false), [1, 1, 5, 9]);
        return true;
    }

    // 6 o'clock unpadded would have the bars and dots of 18 (design/README.md).
    (:test)
    static function theHoursAlwaysHaveTwoDigits(logger as Test.Logger) as Boolean {
        assertDigits(TimeText.digits(6, 0, false), [0, 6, 0, 0]);
        assertDigits(TimeText.digits(18, 0, false), [0, 6, 0, 0]);
        assertDigits(TimeText.digits(6, 0, true), [0, 6, 0, 0]);
        for (var hour = 0; hour < 24; hour++) {
            for (var twentyFour = 0; twentyFour < 2; twentyFour++) {
                var d = TimeText.digits(hour, 0, twentyFour == 1);
                Test.assertEqualMessage(d.size(), 4, "four digits at " + hour);
                Test.assertMessage(d[0] >= 0 && d[0] <= 2 && d[1] >= 0 && d[1] <= 9,
                    "two digits of hours at " + hour + ": " + d);
            }
        }
        return true;
    }

    static function assertDigits(got as Array<Number>, want as Array<Number>) as Void {
        Test.assertEqualMessage(got.size(), want.size(), "the number of digits");
        for (var i = 0; i < want.size(); i++) {
            Test.assertEqualMessage(got[i], want[i], "digit " + i + " of " + got);
        }
    }

}
