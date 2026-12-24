using Toybox.Application;
using Toybox.WatchUi;

import Toybox.Lang;


// The development build's application, its manifest's entry (manifest-dev.xml): the store builds' App
// with a face that times itself (DevFace) and a menu with more rows (DevMenu). It extends App, so App
// stays as the store builds have it.
class DevApp extends App {

    // App's two, for this build's face and menu. App's own stay null, so its onSettingsChanged is left
    // with nothing but the redraw.
    private var _devFace as DevFace? = null;
    private var _devMenu as WeakReference? = null;

    function initialize() {
        App.initialize();
    }

    function onStart(state as Dictionary?) as Void {
        App.onStart(state);
        Dev.start();
    }

    function onStop(state as Dictionary?) as Void {
        Dev.stop();
        App.onStop(state);
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        var face = new DevFace(Settings.read());
        _devFace = face;
        return [ face ];
    }

    function getSettingsView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] or Null {
        var menu = new DevMenu();
        _devMenu = menu.weak();
        // With the menu beside the face the app holds the most.
        Dev.read();
        return [ menu, new DevMenuDelegate() ];
    }

    // The switch is a setting like the others: the menu's delegate calls this for it too.
    function onSettingsChanged() as Void {
        var face = _devFace;
        if (face != null) {
            face.use(Settings.read());
        }
        var menu = _devMenu;
        if (menu != null && menu.stillAlive()) {
            (menu.get() as DevMenu).refresh();
        }
        Dev.changed();
        App.onSettingsChanged();
    }

}
