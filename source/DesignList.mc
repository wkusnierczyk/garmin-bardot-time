using Toybox.Application;
using Toybox.WatchUi;

import Toybox.Lang;


// The list that select on Design opens, over the settings menu: every design's name with a picture of
// its 9 at the left, in the watch's own menu. The one in use says so on its second line, and the list
// opens on it. Select on a design uses it and goes back (DesignListDelegate).
//
// Lite lists Premium's designs too, after its own, marked as Premium's; select on one does nothing. Which
// they are is asked while the face runs, from Options, so the development build's switch counts here too.
//
// The pictures are drawn by tools/design-pictures.py, for each screen (docs/devices.md, The pictures of the
// designs). The watch keeps them outside the app's memory, in its graphics pool; what the list holds is let
// go when it closes.
class DesignList extends WatchUi.Menu2 {

    // The list while it is open, so that a change on the phone shows there too. Weak, so that a closed
    // one is freed.
    private static var _open as WeakReference? = null;

    // The row the list opens on, for the tests: a menu does not say which row has the focus.
    var focus as Number;

    // The picture is a Drawable: the simulator ends the app when it opens a menu whose icon is the loaded bitmap
    // itself, though the interface allows one (SDK 9.3.0).
    function initialize() {
        Menu2.initialize({:title => Application.loadResource(Rez.Strings.SettingDesign) as String});
        var names = Designs.labels();
        var lines = secondLines();
        var pictures = nines();
        for (var design = 0; design < names.size(); design++) {
            addItem(new WatchUi.IconMenuItem(Application.loadResource(names[design]) as String, lines[design], design,
                new WatchUi.Bitmap({:rezId => pictures[design], :locX => WatchUi.LAYOUT_HALIGN_CENTER,
                    :locY => WatchUi.LAYOUT_VALIGN_CENTER}), null));
        }
        focus = Options.value(Options.DESIGN);
        setFocus(focus);
        _open = weak();
    }

    // Each row's second line: on the design in use, and in Lite on each one that is Premium's.
    static function secondLines() as Array<String or Null> {
        var inUse = Application.loadResource(Rez.Strings.RowInUse) as String;
        var locked = Application.loadResource(Rez.Strings.RowLocked) as String;
        var used = Options.value(Options.DESIGN);
        var own = Options.designs().size();
        var count = Designs.labels().size();
        var lines = [] as Array<String or Null>;
        for (var design = 0; design < count; design++) {
            lines.add(design == used ? inUse : (design < own ? null : locked));
        }
        return lines;
    }

    // The lines again, after a change on the phone. The focus stays where the wearer has it.
    function refresh() as Void {
        var lines = secondLines();
        for (var design = 0; design < lines.size(); design++) {
            var item = getItem(design);
            if (item != null) {
                item.setSubLabel(lines[design]);
            }
        }
    }

    // For App.onSettingsChanged.
    static function refreshOpen() as Void {
        var open = _open;
        if (open != null && open.stillAlive()) {
            (open.get() as DesignList).refresh();
        }
    }

    // Each design's 9, in the order of the setting's values, as Designs.labels.
    static function nines() as Array<ResourceId> {
        return [Rez.Drawables.NineAbacus, Rez.Drawables.NineNotation, Rez.Drawables.NineBricks,
            Rez.Drawables.NineCushion, Rez.Drawables.NineHourglass, Rez.Drawables.NineBristle,
            Rez.Drawables.NineBrush, Rez.Drawables.NineHook, Rez.Drawables.NineNib, Rez.Drawables.NinePebble,
            Rez.Drawables.NinePennant, Rez.Drawables.NineQuill, Rez.Drawables.NineSpanner, Rez.Drawables.NineSway,
            Rez.Drawables.NineTempo, Rez.Drawables.NineTwig] as Array<ResourceId>;
    }

}


class DesignListDelegate extends WatchUi.Menu2InputDelegate {

    // Set as the list starts to go back, before the app is told and before anything is popped. A press that follows quickly still comes here: it
    // would store another design, or close the settings menu below too (seen in the simulator, SDK 9.3.0).
    private var _closed as Boolean = false;

    function initialize() {
        Menu2InputDelegate.initialize();
    }

    // The settings menu below shows the new design's name, since the app tells every open menu.
    function onSelect(item as WatchUi.MenuItem) as Void {
        if (!_closed && Options.choose(Options.DESIGN, item.getId() as Number)) {
            _closed = true;
            (Application.getApp() as App).onSettingsChanged();
            leave();
        }
    }

    function onBack() as Void {
        if (!_closed) {
            _closed = true;
            leave();
        }
    }

    private function leave() as Void {
        SettingsMenu.covered = false;
        pop();
    }

    // Apart from leave, so that a test can stand in for it: a watch face's tests have no view to go back to.
    function pop() as Void {
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }

}
