using Toybox.Graphics;
using Toybox.Test;

import Toybox.Lang;


// The fonts on this product's screen against their metrics, as tools/make-fonts.py wrote both:
// each font Fonts.id names is the one whose row Designs.fontName keys, measured by a real Dc.
(:test)
class FontsTest {

    (:test)
    static function everyFontIsAsHighAndWideAsItsMetricsSay(logger as Test.Logger) as Boolean {
        var bitmap = Graphics.createBufferedBitmap({:width => 1, :height => 1}).get() as Graphics.BufferedBitmap;
        var dc = bitmap.getDc();
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                var name = Designs.fontName(design, layout);
                var font = Fonts.load(design, layout);
                var m = Fonts.metrics(design, layout);
                Test.assertEqualMessage(m.size(), Layout.ADVANCES + 10, name + ": the metrics' length");
                Test.assertEqualMessage(Graphics.getFontHeight(font), m[Layout.HEIGHT], name + ": the height");
                for (var digit = 0; digit < 10; digit++) {
                    Test.assertEqualMessage(dc.getTextWidthInPixels(digit.toString(), font),
                        Layout.advance(m, digit), name + ": the advance of " + digit);
                }
            }
        }
        return true;
    }

    (:test)
    static function theDesignsNameTheirFonts(logger as Test.Logger) as Boolean {
        Test.assertEqual(Designs.fontName(Designs.GEOMETRIC, Layout.LINE), "GeometricLine");
        Test.assertEqual(Designs.fontName(Designs.ROUNDISH_UPRIGHT, Layout.STACKED), "RoundishUprightStacked");
        Test.assertEqual(Designs.fontName(Designs.WAISTED_SLANTED, Layout.LINE), "WaistedSlantedLine");
        Test.assertEqual(Designs.NAMES.size(), Designs.COUNT);
        return true;
    }

}
