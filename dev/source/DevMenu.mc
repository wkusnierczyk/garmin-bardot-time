using Toybox.Application;
using Toybox.Application.Properties;
using Toybox.WatchUi;

import Toybox.Lang;


// The development build's menu: the edition's own (SettingsMenu), with the switch between the editions
// before it, and the figures after it.
class DevMenu extends SettingsMenu {

    static const FIGURES = "devPages";
    static const AGAIN = "devAgain";

    function initialize() {
        SettingsMenu.initialize();
        addItem(new WatchUi.MenuItem("Figures", DevPages.count() + " pages", FIGURES, null));
        addItem(new WatchUi.MenuItem("Measure again", running(), AGAIN, null));
    }

    // SettingsMenu adds its rows as it is made, and a row can only be added at the end, so the switch goes
    // in ahead of the first of them.
    function addItem(item as WatchUi.MenuItem) as Void {
        if (getItem(0) == null) {
            SettingsMenu.addItem(new WatchUi.MenuItem("Edition", Dev.edition(), Edition.SWITCH, null));
        }
        SettingsMenu.addItem(item);
    }

    // SettingsMenu's goes by the rows' places, which are one further down here.
    function refresh() as Void {
        relabel(Edition.SWITCH, Dev.edition());
        for (var i = 0; i < Options.KEYS.size(); i++) {
            relabel(Options.KEYS[i], labelOf(Options.KEYS[i]));
        }
        relabel(AGAIN, running());
    }

    private function relabel(id as String, label as String) as Void {
        var item = getItem(findItemById(id));
        if (item != null) {
            item.setSubLabel(label);
        }
    }

    static function running() as String {
        return "For " + DevPages.duration();
    }

    // As SettingsMenu.pageFor, for this build's pages: About has one more line here.
    static function pageFor(id as String) as [WatchUi.Views, WatchUi.InputDelegates] or Null {
        if (id.equals(About.ID)) {
            return [new DevAboutView(), new AboutDelegate()];
        }
        if (id.equals(FIGURES)) {
            var pages = new DevPages();
            return [pages, new DevPagesDelegate(pages)];
        }
        if (id.equals(AGAIN)) {
            return [new WatchUi.Confirmation("Start the measurement again?"), new DevAgainDelegate()];
        }
        return null;
    }

}


class DevMenuDelegate extends SettingsMenuDelegate {

    function initialize() {
        SettingsMenuDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId() as String;
        var page = DevMenu.pageFor(id);
        if (page != null) {
            WatchUi.pushView(page[0], page[1], WatchUi.SLIDE_LEFT);
        } else if (id.equals(Edition.SWITCH)) {
            Properties.setValue(Edition.SWITCH, !Edition.isPremium());
            (Application.getApp() as App).onSettingsChanged();
        } else {
            SettingsMenuDelegate.onSelect(item);
            // With the list of the designs beside the menu and the face the app holds more yet.
            Dev.read();
        }
    }

}


class DevAgainDelegate extends WatchUi.ConfirmationDelegate {

    function initialize() {
        ConfirmationDelegate.initialize();
    }

    // The figures so far go to the log first.
    function onResponse(response as WatchUi.Confirm) as Boolean {
        if (response == WatchUi.CONFIRM_YES) {
            Dev.end();
            Dev.again(Dev.ASKED);
            (Application.getApp() as App).onSettingsChanged();
        }
        return true;
    }

}
