using Toybox.Application;
using Toybox.Test;

import Toybox.Lang;


// The edition exclusions, guarded from the one resource the two editions are known to
// disagree on: the application name. From Matrix Time's (wkusnierczyk/garmin-matrix-time#135).
//
// Each build excludes the other edition's annotation by appending it to monkey.jungle's
// exclusion list -- lite.jungle appends (:premium), premium.jungle appends (:lite). A jungle
// layered after the edition jungle that replaced the list instead would drop that exclusion
// without a word, and Lite would carry Premium code or the reverse. So each test below is
// annotated with one edition and asserts that edition's name: compiled into the other
// edition's suite, it fails there. Neither exclusion can be dropped quietly.
//
// The development build compiles what is (:premium) too, under a name of its own, so Premium's test is
// also (:store), which dev.jungle excludes; its own is in dev/source/tests.
//
// Module-level functions, not a module of tests: a module that holds nothing but tests stays
// in the release PRG, and Lite's hash would move (wkusnierczyk/garmin-ferrata-time#294). Unit
// tests are stripped from a release build, so this file leaves the Lite release PRG byte for
// byte what it was (make check-lite).
(:test :lite)
function liteDeclarationsStayOutOfPremium(logger as Test.Logger) as Boolean {
    Test.assertEqualMessage(
        Application.loadResource(Rez.Strings.AppName), "BarDot Time",
        "a (:lite) declaration is compiled only into Lite, which is named BarDot Time");
    Test.assertMessage(!Edition.isPremium(), "Lite behaves as Lite");
    return true;
}


(:test :premium :store)
function premiumDeclarationsStayOutOfLite(logger as Test.Logger) as Boolean {
    Test.assertEqualMessage(
        Application.loadResource(Rez.Strings.AppName), "BarDot Time Premium",
        "a (:premium) declaration is compiled only into Premium, which is named BarDot Time Premium");
    Test.assertMessage(Edition.isPremium(), "Premium behaves as Premium");
    return true;
}
