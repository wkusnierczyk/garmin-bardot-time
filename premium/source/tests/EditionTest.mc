using Toybox.Application;
using Toybox.Test;

import Toybox.Lang;


// premium/source is on premium.jungle's sourcePath and on no other, so this file is compiled
// into the Premium build alone. It is here to prove exactly that: that the directory
// compiles, and that it stays out of Lite. It was written before any Premium feature had put
// code there. On Lite's path it would run in the Lite suite and fail on the Lite name.
//
// It asserts that premium/resources-base/strings/strings.xml overrides Lite's AppName, which
// is what gives the Premium build a name of its own on the watch. The development build has
// premium/source too, but a name of its own, so it leaves this test out (dev.jungle excludes (:store)).
(:test :store)
function premiumSourceStaysOutOfLite(logger as Test.Logger) as Boolean {
    Test.assertEqualMessage(
        Application.loadResource(Rez.Strings.AppName), "BarDot Time Premium",
        "premium/source is compiled only into Premium, which is named BarDot Time Premium");
    Test.assertEqualMessage(
        Application.loadResource(Rez.Strings.SettingsTitle), "BarDot Premium",
        "the settings menu's title is Premium's own, short enough for every watch's");
    return true;
}
