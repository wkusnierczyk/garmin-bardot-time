using Toybox.Graphics;
using Toybox.Test;

import Toybox.Lang;


// The fonts on this product's screen against their metrics, as tools/make-fonts.py wrote both:
// each font Fonts.id names is the one whose row Designs.NAMES keys, measured by a real Dc.
(:test)
class FontsTest {

    (:test)
    static function everyFontIsAsHighAndWideAsItsMetricsSay(logger as Test.Logger) as Boolean {
        var bitmap = Graphics.createBufferedBitmap({:width => 1, :height => 1}).get() as Graphics.BufferedBitmap;
        var dc = bitmap.getDc();
        Test.assertEqual(Designs.NAMES.size(), Designs.COUNT);
        for (var design = 0; design < Designs.COUNT; design++) {
            var name = Designs.NAMES[design] as String;
            var font = Fonts.load(design);
            var m = Fonts.metrics(design);
            // Premium's have the columns' numbers after them (Columns).
            Test.assertMessage(m.size() >= Layout.FIELDS, name + ": the metrics' length");
            Test.assertEqualMessage(Graphics.getFontHeight(font), m[Layout.HEIGHT], name + ": the height");
            for (var digit = 0; digit < 10; digit++) {
                Test.assertEqualMessage(dc.getTextWidthInPixels(digit.toString(), font),
                    Layout.width(m, digit), name + ": the width of " + digit);
            }
        }
        return true;
    }

}
