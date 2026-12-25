using Toybox.Application;
using Toybox.WatchUi;

import Toybox.Lang;


// The settings on the watch, what App.getSettingsView returns in both editions: the watch's own
// menu, a row per setting in Options' order, its value under its name, and About last. Select on the
// design opens the list of them (DesignList), and steps any other setting to its next value. In Lite,
// Premium's settings are listed in the same places: the value Lite uses, marked as Premium's, and select
// on them does nothing. The phone and the watch read and write the same properties. After Matrix Time's
// and Zipper Time's, the marked rows after Heartrate Time's.
class SettingsMenu extends WatchUi.Menu2 {

    // Whether a page is over the menu, from the select that opens it until it goes back. A press that follows
    // quickly still comes to the menu below: without this, each more select opened the page once more, and
    // back closed it unseen (seen in the simulator, SDK 9.3.0). A page's delegate clears it as it goes
    // back, and so does a new menu.
    static var covered as Boolean = false;

    function initialize() {
        covered = false;
        Menu2.initialize({:title => Application.loadResource(Rez.Strings.SettingsTitle) as String});
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var key = Options.KEYS[i];
            addItem(new WatchUi.MenuItem(Application.loadResource(Options.name(key)) as String, labelOf(key), key, null));
        }
        // Its line says that it leads to a page, where every row above it has a value.
        addItem(new WatchUi.MenuItem(Application.loadResource(Rez.Strings.AboutTitle) as String,
            Application.loadResource(Rez.Strings.AboutSubLabel) as String, About.ID, null));
    }

    // The name of the value the face draws by, which is not always the one stored (Options.value);
    // marked, "By row · Premium", on a setting the edition fixes.
    static function labelOf(key as String) as String {
        var value = Application.loadResource(Options.labels(key)[Options.value(key)]) as String;
        return Options.locked(key)
            ? Lang.format(Application.loadResource(Rez.Strings.LockedValue) as String, [value]) : value;
    }

    // Every row's value again, after a change made here, or on the phone while the menu is open.
    function refresh() as Void {
        for (var i = 0; i < Options.KEYS.size(); i++) {
            var item = getItem(i);
            if (item != null) {
                item.setSubLabel(labelOf(Options.KEYS[i]));
            }
        }
    }

    // The page a row opens, or null for a setting that select steps. Apart from the delegate's onSelect so
    // that a test can check it: a watch face's tests may not push a view.
    static function pageFor(id as String) as [WatchUi.Views, WatchUi.InputDelegates] or Null {
        if (id.equals(Options.DESIGN)) {
            return [new DesignList(), new DesignListDelegate()];
        }
        return id.equals(About.ID) ? [new AboutView(), new AboutDelegate()] : null;
    }

}


class SettingsMenuDelegate extends WatchUi.Menu2InputDelegate {

    // Set by the first back. One that follows quickly still comes here, and with no view left to close the
    // watch would end the app (seen in the simulator, SDK 9.3.0).
    private var _closed as Boolean = false;

    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        if (_closed || SettingsMenu.covered) {
            return;
        }
        var id = item.getId() as String;
        var page = SettingsMenu.pageFor(id);
        if (page != null) {
            SettingsMenu.covered = true;
            push(page);
            return;
        }
        // The system calls onSettingsChanged for a change from the phone alone. It tells the face,
        // and this menu.
        if (Options.step(id)) {
            (Application.getApp() as App).onSettingsChanged();
        }
    }

    function onBack() as Void {
        if (!_closed && !SettingsMenu.covered) {
            _closed = true;
            pop();
        }
    }

    // Apart from onBack and onSelect, so that a test can stand in for the two.
    function pop() as Void {
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }

    function push(page as [WatchUi.Views, WatchUi.InputDelegates]) as Void {
        WatchUi.pushView(page[0], page[1], WatchUi.SLIDE_LEFT);
    }

}
