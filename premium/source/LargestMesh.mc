import Toybox.Lang;


// Always-on's mesh for the stacked time's largest digits, Premium's alone (#22): they light so many
// pixels that 1 in 2 of them could be over the limit of 10 % of the screen (Mesh), so 1 in 3 is lit.
// On a rectangular screen, where the digits fill more of it, 1 in 3 of the densest design's would
// still be 11 %, so there 1 in 4 is. Every other font of Premium's, its own designs' among them, has
// Lite's mesh, in columns too.
//
// The pictures are in premium/resources-always-on/, which premium.jungle gives the AMOLED screens, and
// premium/resources-always-on-rectangle/, for the rectangular ones: a screen that has the second uses
// it, which is what `has` asks here. tools/always-on.py draws both, and counts what the digits light by
// this file's constants and the jungle. A MIP product's build leaves this out, as it does Mesh.
(:amoled)
module LargestMesh {

    const PERIOD = 3;
    const LONGER_PERIOD = 4;

    // The design whose digits have the most ink.
    const DENSEST = Designs.BRICKS;

    // Mesh.period, for Premium: by the font, since the pixels lit are the digits'.
    function period(settings as Settings) as Number {
        if (settings.font < Designs.COUNT) {
            return Mesh.PERIOD;
        }
        return settings.font % Designs.COUNT == DENSEST && Rez.Drawables has :Mesh4 ? LONGER_PERIOD : PERIOD;
    }

    // The picture for each of the periods.
    function id(period as Number) as ResourceId {
        if (period == LONGER_PERIOD && Rez.Drawables has :Mesh4) {
            return Rez.Drawables.Mesh4;
        }
        return period == PERIOD ? Rez.Drawables.Mesh3 : Rez.Drawables.Mesh2;
    }

}
