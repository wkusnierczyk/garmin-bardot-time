import Toybox.Lang;


// The development build's Edition, in place of the store builds' (source/Edition.mc, which dev.jungle
// leaves out): its switch answers, so every part of the face that asks which edition it is gets the
// chosen one. The rest of the code is Premium's, which draws as Lite does when Premium's settings read
// as their defaults, as they do in Lite (Options.value). EditionDrawingTest holds both to what the store
// builds draw.
module Edition {

    // The switch: a property of the development build's alone (dev/resources-base/properties), kept as
    // the settings are.
    const SWITCH = "devPremium";

    // Lite at first, and for anything there but true.
    function isPremium() as Boolean {
        var on = PropertyUtils.getPropertyElseDefault(SWITCH, false);
        return on instanceof Lang.Boolean && on;
    }

}
