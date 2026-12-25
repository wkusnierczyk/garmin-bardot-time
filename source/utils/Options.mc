using Toybox.Application.Properties;

import Toybox.Lang;


// The settings: which there are and in which order, each one's values, and its default. A setting is
// stored as its value's place in the list of labels.
//
// Both editions list them all in the watch's menu (SettingsMenu), in this order. The last four are
// Premium's (#22, #51): in Lite they are locked, fixed at their defaults, and all Lite has of them is
// their rows' texts: no property, nothing on the phone's screen, and none of the code or the fonts
// behind them (premium/source/StackedOptions.mc).
//
// This is the list the others follow: the menu is made from it, and tools/check-settings.py holds each
// edition's phone screen (settings.xml) and declared defaults (properties.xml) to it, those in
// resources/ and Premium's own in premium/resources-base/.
module Options {

    const DESIGN = "design";
    const LAYOUT = "layout";
    const THEME = "theme";
    const STACKED_COLOURS = "stackedColours";
    const STACKED_ALIGNMENT = "stackedAlignment";
    const STACKED_SIZE = "stackedSize";
    const AM_PM_BARS = "amPmBars";

    // The order everywhere, and each one's default, which is also what a value that is missing or
    // makes no sense reads as. A default is changed here and in properties.xml, which make check
    // holds to this. The default design was decided in #2. Premium's own start at their first value,
    // which is what Lite does and the only one it names.
    const KEYS = [DESIGN, LAYOUT, THEME, STACKED_COLOURS, STACKED_ALIGNMENT, STACKED_SIZE, AM_PM_BARS] as Array<String>;
    const DEFAULTS = [Designs.HOURGLASS, Layout.LINE, Themes.ORANGE, 0, 0, 0, 0] as Array<Number>;

    // How many of them Lite has: the first ones.
    const LITE = 3;

    // Whether the edition fixes the setting at its default: Premium's own, in Lite.
    function locked(key as String) as Boolean {
        return !Edition.isPremium() && KEYS.indexOf(key) >= LITE;
    }

    function name(key as String) as ResourceId {
        switch (key) {
            case DESIGN: return Rez.Strings.SettingDesign;
            case LAYOUT: return Rez.Strings.SettingLayout;
            case THEME: return Rez.Strings.SettingTheme;
            case STACKED_COLOURS: return Rez.Strings.SettingStackedColours;
            case STACKED_ALIGNMENT: return Rez.Strings.SettingStackedAlignment;
            case STACKED_SIZE: return Rez.Strings.SettingStackedSize;
        }
        return Rez.Strings.SettingAmPmBars;
    }

    // The names of the setting's values, in the order of the enum each is stored as.
    (:lite) function labels(key as String) as Array<ResourceId> {
        switch (key) {
            case DESIGN: return designs();
            case LAYOUT: return [Rez.Strings.LayoutLine, Rez.Strings.LayoutStacked] as Array<ResourceId>;
            case THEME: return [Rez.Strings.ThemeOrange, Rez.Strings.ThemeIce, Rez.Strings.ThemeMeadow,
                Rez.Strings.ThemeDusk, Rez.Strings.ThemePaper] as Array<ResourceId>;
        }
        return premiumLabels(key);
    }

    // Premium has all the values of its own settings, and more designs and themes.
    (:premium) function labels(key as String) as Array<ResourceId> {
        switch (key) {
            case DESIGN: return designs();
            case LAYOUT: return [Rez.Strings.LayoutLine, Rez.Strings.LayoutStacked] as Array<ResourceId>;
            case THEME: return themes();
        }
        return StackedOptions.labels(key);
    }

    // The designs the edition has: in Lite the first ones alone, so the number of another reads as the
    // default there (value). The development build's switch can turn Premium into Lite; the number is kept.
    function designs() as Array<ResourceId> {
        var labels = Designs.labels();
        return Edition.isPremium() ? labels : labels.slice(0, Designs.LITE);
    }

    // As the designs, for the themes; but Lite's program names none of Premium's own.
    (:premium) function themes() as Array<ResourceId> {
        var labels = MoreThemes.labels();
        return Edition.isPremium() ? labels : labels.slice(0, MoreThemes.SUN);
    }

    // Premium's own settings' values: in Lite the one each is fixed at.
    (:lite) function premiumLabels(key as String) as Array<ResourceId> {
        switch (key) {
            case STACKED_COLOURS: return [Rez.Strings.StackedColoursByRow] as Array<ResourceId>;
            case STACKED_ALIGNMENT: return [Rez.Strings.StackedAlignmentCentreLine] as Array<ResourceId>;
            case STACKED_SIZE: return [Rez.Strings.StackedSizeAsInOneLine] as Array<ResourceId>;
        }
        return [Rez.Strings.AmPmBarsSideBySide] as Array<ResourceId>;
    }

    // The value the face draws by: the stored one, or the default for anything else, and for a
    // setting the edition fixes, whatever is stored.
    function value(key as String) as Number {
        var fixed = DEFAULTS[KEYS.indexOf(key)];
        return locked(key) ? fixed : PropertyUtils.getChoice(key, fixed, labels(key).size());
    }

    // Whether the edition has the value for the setting: of one it fixes, none can be chosen.
    function offers(key as String, value as Number) as Boolean {
        return !locked(key) && value >= 0 && value < labels(key).size();
    }

    // Stores the value, and says whether it did: one the edition does not have is not written.
    function choose(key as String, value as Number) as Boolean {
        if (!offers(key, value)) {
            return false;
        }
        Properties.setValue(key, value);
        return true;
    }

    // Steps the setting to its next value, after the last back to the first, and says whether it
    // did: a setting the edition fixes stays as it is, and nothing is written.
    function step(key as String) as Boolean {
        return choose(key, (value(key) + 1) % labels(key).size());
    }

}
