using Toybox.Application.Properties;

import Toybox.Lang;


// The settings the wearer can change: which there are and in which order, each one's values, and its
// default. A setting is stored as its value's place in the list of labels. Premium has Lite's, and
// three of its own after them, whose names and labels are in premium/source/StackedOptions.mc, so
// that Lite carries none of them (#22).
//
// This is the list the others follow, one for each edition: the watch's menu (SettingsMenu) is made
// from it, and tools/check-settings.py holds the phone's screen (settings.xml) and the declared
// defaults (properties.xml), both in resources/ and Premium's own in premium/resources-base/, to it.
module Options {

    const DESIGN = "design";
    const LAYOUT = "layout";
    const THEME = "theme";

    // The order everywhere, and each one's default, which is also what a value that is missing or
    // makes no sense reads as. A default is changed here and in properties.xml, which make check
    // holds to this. The default design was decided in #2. Premium's list starts with Lite's.
    (:lite) const KEYS = [DESIGN, LAYOUT, THEME] as Array<String>;
    (:lite) const DEFAULTS = [Designs.WAISTED_SLANTED, Layout.LINE, Themes.ORANGE] as Array<Number>;
    (:premium) const KEYS = [DESIGN, LAYOUT, THEME,
        StackedOptions.COLOURS, StackedOptions.ALIGNMENT, StackedOptions.SIZE] as Array<String>;
    (:premium) const DEFAULTS = [Designs.WAISTED_SLANTED, Layout.LINE, Themes.ORANGE,
        StackedOptions.BY_ROW, StackedOptions.CENTRE_LINE, StackedOptions.AS_IN_ONE_LINE] as Array<Number>;

    (:lite) function name(key as String) as ResourceId {
        return sharedName(key);
    }

    (:premium) function name(key as String) as ResourceId {
        return StackedOptions.includes(key) ? StackedOptions.name(key) : sharedName(key);
    }

    // The names of the setting's values, in the order of the enum each is stored as.
    (:lite) function labels(key as String) as Array<ResourceId> {
        return sharedLabels(key);
    }

    (:premium) function labels(key as String) as Array<ResourceId> {
        return StackedOptions.includes(key) ? StackedOptions.labels(key) : sharedLabels(key);
    }

    function sharedName(key as String) as ResourceId {
        switch (key) {
            case DESIGN: return Rez.Strings.SettingDesign;
            case LAYOUT: return Rez.Strings.SettingLayout;
        }
        return Rez.Strings.SettingTheme;
    }

    function sharedLabels(key as String) as Array<ResourceId> {
        switch (key) {
            case DESIGN: return [Rez.Strings.DesignGeometric, Rez.Strings.DesignNotation,
                Rez.Strings.DesignRoundedRobotic, Rez.Strings.DesignRoundishUpright,
                Rez.Strings.DesignWaistedSlanted] as Array<ResourceId>;
            case LAYOUT: return [Rez.Strings.LayoutLine, Rez.Strings.LayoutStacked] as Array<ResourceId>;
        }
        return [Rez.Strings.ThemeOrange, Rez.Strings.ThemeIce, Rez.Strings.ThemeMeadow,
            Rez.Strings.ThemeDusk, Rez.Strings.ThemePaper] as Array<ResourceId>;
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
