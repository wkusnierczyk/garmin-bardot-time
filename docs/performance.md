# Performance

What the face costs, measured on a watch: an epix Pro (Gen 2) 47 mm (AMOLED, 416 × 416 px), worn, with its always-on
display set. The [development build](development.md#the-development-build), at `618a8af`, ran as Lite with the settings as
installed: Hourglass, one line, Orange. It measured for 19 h 32 min in December 2026: an afternoon and evening, the night and
the morning after, without a charge. The update has grown since, by the bars of am and pm that a watch set to 12 hours shows:
[The weakest watches](devices.md#the-weakest-watches) says how many instructions it takes now.

In short: an update takes about a hundredth of a second. While the always-on display is on, all of them together take an
estimated 40 seconds in an hour, and the whole watch uses about 1 % of its battery an hour.

## The updates

Times are in ms, of the face's own code in an update. What the watch does afterwards to show the picture is not in them, and
neither is the first update after a start of the face, which is below the table
([how they are taken](development.md#the-development-build)). Half of the updates took no longer than the median, and 95 in 100 no
longer than the 95th percentile.

| | Updates | Median | 95th percentile | Longest |
|:--|--:|--:|--:|--:|
| Awake | 3,348 | 10 | 11 | 212 |
| Always-on | 25,489 | 13 | 15 | 272 |

- **Always-on was on for only a part of the time:** the first eight hours, and one hour in the morning. In the other hours there
  were some 1,000 updates awake, about 45 with the display off, and none in always-on.
- **The watch decides how often.** The face asks for an update only when it goes to sleep, wakes, or a setting changes. The
  always-on picture changes once a minute, but in the first eight hours the watch asked for 23,324, about 3,000 an hour or one
  every 1.2 seconds. It also asked for 2,089 awake, about 270 an hour.
- **In all** that is about 40 seconds of work in an hour, 1.1 % of the time, and over the whole measurement about 19 seconds in an
  hour, 0.5 %. These are estimates, the number of updates times their median: the sum of the times was not recorded, and the
  few long updates add to it.
- **The first update after a start**, which in always-on also loads the pattern of lit pixels, took at most 13 ms awake (12
  starts) and 16 ms in always-on (2). So the longest, 212 and 272 ms, are not from the first loading. What they are from, and how
  many came near them, was not recorded.

## Memory

About 30 KB in use with the face showing, of the 124 KB this watch gives a face. The largest reading, 33.9 KB, was with the
development build's own page of figures open. The memory is read once a minute, and when the menu or a page opens, so a short peak
inside an update is not seen. This build has the code of both editions and its own, and a store build uses less:
[The weakest watches](devices.md#the-weakest-watches) has the store builds' memory, on other watches, from the simulator.

## Background work

None. The face has no background service and no timer, asks for no permissions, and sends nothing. The store builds
store a setting when it is changed, and nothing else. The development build also keeps its figures and a log, which is part of the
cost of measuring.

## Battery

This is the battery of the whole watch, with everything else it does, and with the measuring.

| | Hours | Battery, % | An hour |
|:--|--:|--:|--:|
| The first hours, with always-on | 7.8 | 99.2 to 91.2 | 1.0 |
| The rest, all but an hour without | 11.7 | 91.2 to 84.9 | 0.5 |
| In all | 19.5 | 99.2 to 84.9 | 0.7 |

At these rates a day with 16 hours of always-on and 8 without would take about 20 %, and a full battery would last some five days.
Garmin gives this watch [up to 6 days](https://www8.garmin.com/manuals/webhelp/GUID-E5C62F3F-DCE3-4197-8CA5-E419B2A55D12/EN-US/epix_(Gen_2)_Series_OM_EN-US.pdf)
with the always-on display, which is 17 % a day.

## Not measured

- The face's own share of the battery. That needs a second day on one of the watch's own faces, with the same settings and
  the same use.
- Premium, and any other watch. In the simulator [the weakest watches](devices.md#the-weakest-watches) run both editions far
  within their limits.
