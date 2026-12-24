using Toybox.Application;
using Toybox.WatchUi;

import Toybox.Lang;


class App extends Application.AppBase {

    // The face, so that a changed setting can reach it. Null when the system opens the settings
    // without it.
    private var _face as Face? = null;

    // The settings menu while it is open, so that a change on the phone shows there too. Weak, so
    // that a closed menu is freed.
    private var _menu as WeakReference? = null;

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state as Dictionary?) as Void {
    }

    function onStop(state as Dictionary?) as Void {
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        var face = new Face(Settings.read());
        _face = face;
        return [ face ];
    }

    // The watch's own settings for the face. settings.xml gives the phone its screen; without this
    // the watch has none.
    function getSettingsView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] or Null {
        var menu = new SettingsMenu();
        _menu = menu.weak();
        return [ menu, new SettingsMenuDelegate() ];
    }

    // A setting changed: the system calls this for a change on the phone, SettingsMenuDelegate and
    // DesignListDelegate for one on the watch.
    function onSettingsChanged() as Void {
        var face = _face;
        if (face != null) {
            face.use(Settings.read());
        }
        var menu = _menu;
        if (menu != null && menu.stillAlive()) {
            (menu.get() as SettingsMenu).refresh();
        }
        DesignList.refreshOpen();
        WatchUi.requestUpdate();
    }

}
