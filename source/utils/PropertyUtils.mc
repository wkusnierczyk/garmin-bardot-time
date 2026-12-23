using Toybox.Application.Properties;

import Toybox.Lang;


module PropertyUtils {

    // Typed with Properties.ValueType, which is what Properties.getValue returns and
    // therefore the widest thing this can honestly hand back -- it is wider than
    // Application.PropertyValueType, which does not admit Array<Properties.ValueType>.
    // Copied from Matrix Time.
    function getPropertyElseDefault(
        propertyName as String,
        defaultValue as Properties.ValueType
    ) as Properties.ValueType {
        try {
            var value = Properties.getValue(propertyName);
            return (value != null) ? value : defaultValue;
        } catch (_) {
            return defaultValue;
        }
    }

    // A list setting's value, 0 to count - 1, or the default (choice).
    function getChoice(propertyName as String, defaultValue as Number, count as Number) as Number {
        return choice(getPropertyElseDefault(propertyName, defaultValue), defaultValue, count);
    }

    // value when it is a Number from 0 to count - 1, else the default: a missing value, one of
    // another type, or one of a list that was longer in another version.
    function choice(value as Properties.ValueType or Null, defaultValue as Number, count as Number) as Number {
        return (value instanceof Lang.Number && value >= 0 && value < count) ? value : defaultValue;
    }

}
