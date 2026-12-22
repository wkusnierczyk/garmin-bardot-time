using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


(:test)
class SceneTest {

    // A MIP product: no getDisplayMode, so null, and the whole face whatever the flag says.
    (:test)
    static function withoutADisplayModeTheWholeFaceIsDrawn(logger as Test.Logger) as Boolean {
        Test.assertEqual(Scene.choose(null, false), Scene.WOKEN);
        Test.assertEqual(Scene.choose(null, true), Scene.WOKEN);
        return true;
    }

    // The DISPLAY_MODE constants exist only where getDisplayMode does, so on a MIP product
    // there is nothing to run here; the test above is that product's.
    (:test)
    static function theDisplayModeDecidesWithTheSleepFlag(logger as Test.Logger) as Boolean {
        if (!(System has :getDisplayMode)) {
            logger.debug("no System.getDisplayMode on this product: display modes not tested");
            return true;
        }
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_HIGH_POWER, false), Scene.WOKEN,
            "high power and awake is the whole face");
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_HIGH_POWER, true), Scene.LOW_POWER,
            "the sleep flag alone is enough for always-on");
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_LOW_POWER, false), Scene.LOW_POWER,
            "the display mode alone is enough for always-on, before onEnterSleep arrives");
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_LOW_POWER, true), Scene.LOW_POWER,
            "low power and asleep is always-on");
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_OFF, false), Scene.OFF,
            "a display that is off draws nothing");
        Test.assertEqualMessage(Scene.choose(System.DISPLAY_MODE_OFF, true), Scene.OFF,
            "a display that is off draws nothing, asleep or not");
        return true;
    }

}
