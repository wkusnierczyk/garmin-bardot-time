using Toybox.Graphics;
using Toybox.WatchUi;

import Toybox.Lang;


// Always-on's protection against burn-in, on AMOLED products: a picture of black pixels with clear
// ones between them, laid over the digits. A pixel stays lit where x + y + minute is a multiple of
// the period, on the whole screen alike: 1 pixel of every `period`, along each row and each column,
// and never the same one in two minutes running. The pattern goes by the clock's minute, not by the
// updates, so it is the same however often the watch asks for one.
//
// The limits are 10 % of the screen's pixels, and 3 minutes for any one of them. tools/always-on.py
// draws the pictures and counts every minute of a day against both, with this file's PERIOD and
// SIDE (make check-always-on, part of make check).
//
// Premium's largest digits have a longer period, and a picture of their own
// (premium/source/LargestMesh.mc).
//
// Left out of a MIP product's build, with its picture (monkey.jungle).
(:amoled)
module Mesh {

    // 1 pixel of every so many is lit, for the digits both layouts have. A period must divide 60, or
    // the pattern would not move by 1 from one hour to the next.
    const PERIOD = 2;

    // The picture's width and height: a multiple of every period, so that one laid beside another
    // goes on with the pattern.
    const SIDE = 144;

    // How far past the digits the mesh goes, all round. The simulator draws a glyph a pixel lower
    // than it is asked to. On black, more mesh than needed is not seen.
    const MARGIN = 2;

    // The one place that chooses the period, by what the settings draw. Larger digits need a longer
    // one.
    (:lite) function period(settings as Settings) as Number {
        return PERIOD;
    }

    (:premium) function period(settings as Settings) as Number {
        return LargestMesh.period(settings);
    }

    // The picture for a period: tools/always-on.py draws one for each in its PICTURES.
    (:lite) function load(period as Number) as Graphics.BitmapType {
        return WatchUi.loadResource(Rez.Drawables.Mesh2) as Graphics.BitmapType;
    }

    (:premium) function load(period as Number) as Graphics.BitmapType {
        return WatchUi.loadResource(LargestMesh.id(period)) as Graphics.BitmapType;
    }

    // Where the picture's left edge goes, at x or up to period - 1 pixels left of it, when its top is
    // at y: its clear pixels, where its own x + y is a multiple of the period, are then the screen's
    // where x + y + minute is.
    function left(x as Number, y as Number, minute as Number, period as Number) as Number {
        return x - (x + y + minute) % period;
    }

    // Lays the picture over the digits and a 12-hour watch's am and pm bars, as Marks.place put them and wrote in
    // `at`: side by side from the top left of the box around them all until they are covered. The bars are to the
    // right of the digits or under them, never further left or higher.
    function lay(dc as Graphics.Dc, picture as Graphics.BitmapType, period as Number, minute as Number,
                 at as Array<Number>, metrics as Array<Number>, digits as Array<Number>) as Void {
        var x0 = (at[0] < at[4] ? at[0] : at[4]) - MARGIN;
        var y0 = at[1] - MARGIN;
        var x1 = at[2] + Layout.width(metrics, digits[1]);
        var x3 = at[6] + Layout.width(metrics, digits[3]);
        var right = (x1 > x3 ? x1 : x3) + MARGIN;
        var bottom = at[7] + metrics[Layout.HEIGHT] + MARGIN;
        if (Marks.with(digits)) {
            var past = (at[8] > at[10] ? at[8] : at[10]) + metrics[Marks.START + Marks.WIDTH] + MARGIN;
            var under = at[11] + metrics[Marks.START + Marks.HEIGHT] + MARGIN;
            right = past > right ? past : right;
            bottom = under > bottom ? under : bottom;
        }
        x0 = left(x0, y0, minute, period);
        for (var y = y0; y < bottom; y += SIDE) {
            for (var x = x0; x < right; x += SIDE) {
                dc.drawBitmap(x, y, picture);
            }
        }
    }

}
