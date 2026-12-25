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
        assertDigits(TimeText.digits(0, 0, false), [1, 2, 0, 0, 0]);
        assertDigits(TimeText.digits(12, 30, false), [1, 2, 3, 0, 1]);
        assertDigits(TimeText.digits(13, 7, false), [-1, 1, 0, 7, 1]);
        assertDigits(TimeText.digits(23, 59, false), [1, 1, 5, 9, 1]);
        return true;
    }

    // An hour from 1 to 9 has no tens there, and the last number says am, 0, or pm, 1, which turn at 12.
    (:test)
    static function aTwelveHourWatchHasNoLeadingZero(logger as Test.Logger) as Boolean {
        assertDigits(TimeText.digits(9, 59, false), [-1, 9, 5, 9, 0]);
        assertDigits(TimeText.digits(10, 0, false), [1, 0, 0, 0, 0]);
        assertDigits(TimeText.digits(11, 59, false), [1, 1, 5, 9, 0]);
        assertDigits(TimeText.digits(12, 0, false), [1, 2, 0, 0, 1]);
        for (var hour = 0; hour < 24; hour++) {
            var d = TimeText.digits(hour, 0, false);
            var shown = d[0] == TimeText.NONE ? d[1] : 10 * d[0] + d[1];
            Test.assertMessage(d[0] == TimeText.NONE || d[0] == 1, "no 0 before " + hour);
            Test.assertEqualMessage(shown, hour == 0 || hour == 12 ? 12 : hour % 12, "the hour at " + hour);
            Test.assertEqualMessage(d[4], hour < 12 ? 0 : 1, "am or pm at " + hour);
        }
        return true;
    }

    // On a 24-hour watch 6 o'clock unpadded would have the bars and dots of 18 (design/README.md).
    (:test)
    static function theHoursOfATwentyFourHourWatchAlwaysHaveTwoDigits(logger as Test.Logger) as Boolean {
        assertDigits(TimeText.digits(6, 0, true), [0, 6, 0, 0]);
        for (var hour = 0; hour < 24; hour++) {
            assertDigits(TimeText.digits(hour, 0, true), [hour / 10, hour % 10, 0, 0]);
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
