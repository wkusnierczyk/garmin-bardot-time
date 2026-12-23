using Toybox.Application.Properties;

import Toybox.Lang;


// The settings the wearer can change, in both editions: which there are and in which order, each
// one's values, and its default. A setting is stored as its value's place in the list of labels.
//
// This is the list the others follow: the watch's menu (SettingsMenu) is made from it, and
// tools/check-settings.py holds the phone's screen (resources/settings/settings.xml) and the
// declared defaults (resources/properties/properties.xml) to it.
module Options {

    const DESIGN = "design";
    const LAYOUT = "layout";
    const THEME = "theme";
    const COLOURING = "colouring";

    // The order everywhere, and each one's default, which is also what a value that is missing or
    // makes no sense reads as. A default is changed here and in properties.xml, which make check
    // holds to this. The default design is chosen after the legibility check (#2, #4).
    const KEYS = [DESIGN, LAYOUT, THEME, COLOURING] as Array<String>;
    const DEFAULTS = [Designs.GEOMETRIC, Layout.LINE, Themes.ORANGE, Themes.BY_GROUP] as Array<Number>;

    function name(key as String) as ResourceId {
        switch (key) {
            case DESIGN: return Rez.Strings.SettingDesign;
            case LAYOUT: return Rez.Strings.SettingLayout;
            case THEME: return Rez.Strings.SettingTheme;
        }
        return Rez.Strings.SettingColouring;
    }

    // The names of the setting's values, in the order of the enum each is stored as.
    function labels(key as String) as Array<ResourceId> {
        switch (key) {
            case DESIGN: return [Rez.Strings.DesignGeometric, Rez.Strings.DesignNotation,
                Rez.Strings.DesignRoundedRobotic, Rez.Strings.DesignRoundishUpright,
                Rez.Strings.DesignWaistedSlanted] as Array<ResourceId>;
            case LAYOUT: return [Rez.Strings.LayoutLine, Rez.Strings.LayoutStacked] as Array<ResourceId>;
            case THEME: return [Rez.Strings.ThemeOrange, Rez.Strings.ThemeIce, Rez.Strings.ThemeMeadow,
                Rez.Strings.ThemeDusk, Rez.Strings.ThemePaper] as Array<ResourceId>;
        }
        return [Rez.Strings.ColouringByGroup, Rez.Strings.ColouringByPosition] as Array<ResourceId>;
    }

    // The value the face draws by: the stored one, or the default for anything else.
    function value(key as String) as Number {
        return PropertyUtils.getChoice(key, DEFAULTS[KEYS.indexOf(key)], labels(key).size());
    }

    // Steps the setting to its next value, after the last back to the first.
    function step(key as String) as Void {
        Properties.setValue(key, (value(key) + 1) % labels(key).size());
    }

}
