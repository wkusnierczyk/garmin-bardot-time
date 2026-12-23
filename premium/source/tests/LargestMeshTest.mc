using Toybox.Graphics;
using Toybox.System;
using Toybox.Test;

import Toybox.Lang;


// Always-on with Premium's settings of the stacked time (#22), on AMOLED products alone, as MeshTest.
(:test, :amoled)
class LargestMeshTest {

    // The period each font needs, written out: 1 in 2 for the one-line digits, 1 in 3 for the largest,
    // and 1 in 4 for Rounded Robotic's on a rectangular screen.
    static function periodOf(design as Number, layout as Number, size as Number) as Number {
        if (layout == Layout.LINE || size == StackedOptions.AS_IN_ONE_LINE) {
            return 2;
        }
        var rectangular = System.getDeviceSettings().screenShape == System.SCREEN_SHAPE_RECTANGLE;
        return design == Designs.ROUNDED_ROBOTIC && rectangular ? 4 : 3;
    }

    // onUpdate, driven as the system drives it: asleep, in every design, layout, alignment and size, the
    // awake face's digits in their places, under the mesh of the right period, at each of five minutes in
    // a row, so that no other period agrees with them all.
    (:test)
    static function onUpdateUsesTheRightPeriodForEachSize(logger as Test.Logger) as Boolean {
        var screen = System.getDeviceSettings();
        var face = new ClockedFace(new Settings(Designs.GEOMETRIC, Layout.LINE, Themes.ORANGE));
        for (var design = 0; design < Designs.COUNT; design++) {
            for (var layout = Layout.LINE; layout <= Layout.STACKED; layout++) {
                for (var alignment = 0; alignment < 2; alignment++) {
                    for (var size = 0; size < 2; size++) {
                        var settings = StackedOptions.settings(design, layout, Themes.ORANGE, StackedOptions.BY_ROW, alignment, size);
                        var metrics = Fonts.metrics(settings.font);
                        var period = periodOf(design, layout, size);
                        var name = Largest.name(settings.font) + ", layout " + settings.layout;
                        Test.assertEqualMessage(Mesh.period(settings), period, name + ": the period");
                        face.use(settings);
                        for (face.minute = 11; face.minute < 16; face.minute++) {
                            var awake = FaceTest.update(face);
                            face.onEnterSleep();
                            var drawn = FaceTest.update(face);
                            face.onExitSleep();
                            var digits = TimeText.digits(23, face.minute, screen.is24Hour);
                            Test.assertEqualMessage(awake.pictures.size(), 0, name + ": no picture awake");
                            SettingsTest.assertSame(drawn.places, awake.places);
                            Test.assertMessage(drawn.fonts[0] == awake.fonts[0], name + ": the font");
                            MeshTest.assertCovered(drawn, digits, metrics, face.minute, period, name + " at " + face.minute);
                        }
                    }
                }
            }
        }
        return true;
    }

    // Each period has its own picture, as large as Mesh.SIDE. 1 in 4 is on the rectangular screens alone.
    (:test)
    static function eachPeriodHasItsPicture(logger as Test.Logger) as Boolean {
        Test.assert(LargestMesh.id(2) == Rez.Drawables.Mesh2);
        Test.assert(LargestMesh.id(3) == Rez.Drawables.Mesh3);
        var rectangular = System.getDeviceSettings().screenShape == System.SCREEN_SHAPE_RECTANGLE;
        Test.assertEqual(Rez.Drawables has :Mesh4, rectangular);
        if (Rez.Drawables has :Mesh4) {
            var four = Rez.Drawables.Mesh4 as ResourceId;
            Test.assert(LargestMesh.id(4) == four);
        }
        for (var period = 2; period <= (rectangular ? 4 : 3); period++) {
            Test.assertEqual(60 % period, 0);
            var picture = Mesh.load(period);
            Test.assertEqual(picture.getWidth(), Mesh.SIDE);
            Test.assertEqual(picture.getHeight(), Mesh.SIDE);
        }
        return true;
    }

    // A change of size while in always-on takes the other picture at the next update, and back; a change
    // that keeps the period keeps the picture that is loaded.
    (:test)
    static function aChangeOfSizeChangesThePicture(logger as Test.Logger) as Boolean {
        var digits = [2, 3, 4, 7] as Array<Number>;
        var face = new Face(stacked(Designs.GEOMETRIC, StackedOptions.BY_ROW, StackedOptions.AS_IN_ONE_LINE));
        var small = MeshTest.draw(face, 416, 416, digits, 47).bitmaps[0];
        face.use(stacked(Designs.GEOMETRIC, StackedOptions.BY_ROW, StackedOptions.LARGEST));
        var large = MeshTest.draw(face, 416, 416, digits, 47).bitmaps[0];
        face.use(stacked(Designs.NOTATION, StackedOptions.BY_COLUMN, StackedOptions.LARGEST));
        var other = MeshTest.draw(face, 416, 416, digits, 47).bitmaps[0];
        face.use(stacked(Designs.NOTATION, StackedOptions.BY_COLUMN, StackedOptions.AS_IN_ONE_LINE));
        var back = MeshTest.draw(face, 416, 416, digits, 47).bitmaps[0];
        Test.assertMessage(small != large, "another picture for the largest digits");
        Test.assertMessage(large == other, "the same for another design's");
        Test.assertMessage(other != back, "and another again for the one-line size");
        return true;
    }

    // By column the tens have the theme's first colour on black and the ones its second, as awake;
    // in one line the hours and the minutes do, whatever is stored.
    (:test)
    static function byColumnTheColoursOnBlackAreTheThemes(logger as Test.Logger) as Boolean {
        for (var theme = 0; theme < Themes.COLOURS.size(); theme++) {
            var a = theme == Themes.PAPER ? 0xFFFFFF : Themes.COLOURS[theme][0];
            var b = theme == Themes.PAPER ? 0x55AAFF : Themes.COLOURS[theme][1];
            for (var alignment = 0; alignment < 2; alignment++) {
                for (var size = 0; size < 2; size++) {
                    MeshTest.assertColours(StackedOptions.settings(Designs.GEOMETRIC, Layout.STACKED, theme,
                        StackedOptions.BY_COLUMN, alignment, size), [a, b, a, b]);
                    MeshTest.assertColours(StackedOptions.settings(Designs.GEOMETRIC, Layout.STACKED, theme,
                        StackedOptions.BY_ROW, alignment, size), [a, a, b, b]);
                    MeshTest.assertColours(StackedOptions.settings(Designs.GEOMETRIC, Layout.LINE, theme,
                        StackedOptions.BY_COLUMN, alignment, size), [a, a, b, b]);
                }
            }
        }
        return true;
    }

    static function stacked(design as Number, stackedColours as Number, size as Number) as Settings {
        return StackedOptions.settings(design, Layout.STACKED, Themes.ORANGE, stackedColours, StackedOptions.CENTRE_LINE, size);
    }

}
