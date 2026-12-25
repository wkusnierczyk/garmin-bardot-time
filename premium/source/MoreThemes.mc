import Toybox.Lang;


// Premium's own themes (#46, #52), after the five both editions have (Themes): their numbers, which go on from
// Lite's, so that a number is the same theme in both, and the names the wearer reads. Their colours are the
// last rows of Premium's Themes.COLOURS. Lite has nothing of them.
module MoreThemes {

    // In the order of the setting's values, which are stored as numbers.
    enum {
        SUN = 5,
        LEAF = 6,
        EMBER = 7,
        LAVENDER = 8
    }

    // The names of every theme there is, in the order of the setting's values. Those the edition has are
    // Options.themes.
    function labels() as Array<ResourceId> {
        return [Rez.Strings.ThemeOrange, Rez.Strings.ThemeIce, Rez.Strings.ThemeMeadow, Rez.Strings.ThemeDusk,
            Rez.Strings.ThemePaper, Rez.Strings.ThemeSun, Rez.Strings.ThemeLeaf, Rez.Strings.ThemeEmber,
            Rez.Strings.ThemeLavender] as Array<ResourceId>;
    }

}
