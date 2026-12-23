import Toybox.Lang;


// Which edition this build behaves as. What can be chosen while the face runs asks here, rather than
// being compiled for one edition, so that a build that can be either has one place to answer from.
// Code, strings and fonts that Lite must not carry are kept out by the build instead: in premium/, or
// annotated (:premium).
//
// Each build compiles one of the two, the one its jungle does not exclude.
module Edition {

    (:lite) function isPremium() as Boolean {
        return false;
    }

    (:premium) function isPremium() as Boolean {
        return true;
    }

}
