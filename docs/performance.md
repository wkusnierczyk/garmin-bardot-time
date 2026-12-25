# Performance

What the face costs, measured on a watch: an epix Pro (Gen 2) 47 mm (AMOLED, 416 × 416 px), worn, with its always-on
display set. The [development build](development.md#the-development-build), at `618a8af`, ran as Lite with the settings as
installed: Hourglass, one line, Orange. It measured for 19 h 32 min, from 14:09 on 24 December 2026 to 09:41 the next
morning, the night included and without a charge.

In short: an update takes about a hundredth of a second. While the always-on display is on, all of them together take an
estimated 40 seconds in an hour, and the whole watch uses about 1 % of its battery an hour.

## The updates

Times are in ms, of the face's own code in an update; [development.md](development.md#the-development-build) says how they are taken.
The first update after each start of the face is apart, below the table, and in none of its figures.

| | Updates | Median | 95th percentile | Longest |
|:--|--:|--:|--:|--:|
| Awake | 3,348 | 10 | 11 | 212 |
| Always-on | 25,489 | 13 | 15 | 272 |

- **Always-on was not on all the time.** Its updates came from 14:09 to 22:00 and between 06:00 and 07:00. For the rest of the
  time the watch asked for none, and for only some fifty with its display off.
- **The watch decides how often.** The face asks for an update only when it goes to sleep, wakes, or a setting changes. The
  always-on picture changes once a minute, but from 14:09 to 22:00 the watch asked for 23,324, about 3,000 an hour or one
  every 1.2 seconds. It also asked for 2,089 awake, about 270 an hour.
- **In all** that is about 40 seconds of work in an hour, 1.1 % of the time, and over the whole 19 and a half hours about 19 seconds
  in an hour, 0.5 %. These are estimates, the number of updates times their median: the sum of the times was not recorded.
- **The first update after a start**, which in always-on also loads the pattern of lit pixels, took at most 13 ms awake (12
  starts) and 16 ms in always-on (2). So the longest, 212 and 272 ms, are not from loading. They are rare; what they are from
  was not measured.

## Memory

The largest reading was 33.9 KB in use, of the 124 KB this watch gives a face. The memory is read once a minute, so a short peak
inside an update is not seen. The reading is of the development build, which has the code of both editions and its own; a store
build uses less. [The weakest watches](devices.md#the-weakest-watches) has the figures for those, from the simulator.

## Background work

None. The face has no background service and no timer, asks for no permissions, and sends nothing. The store builds
store a setting when it is changed, and nothing else. The development build also keeps its figures and a log, which is part of the
cost of measuring.

## Battery

This is the battery of the whole watch, with everything else it does, and with the measuring.

| | Hours | Battery, % | An hour |
|:--|--:|--:|--:|
| 14:09 to 22:00, always-on | 7.8 | 99.2 to 91.2 | 1.0 |
| 22:00 to 09:41, nearly all without always-on | 11.7 | 91.2 to 84.9 | 0.5 |
| In all | 19.5 | 99.2 to 84.9 | 0.7 |

At these rates a day with 16 hours of always-on and 8 without takes about 20 %, so a full battery lasts some five days. Garmin
gives this watch [up to 6 days](https://www8.garmin.com/manuals/webhelp/GUID-E5C62F3F-DCE3-4197-8CA5-E419B2A55D12/EN-US/epix_(Gen_2)_Series_OM_EN-US.pdf)
with the always-on display, which is 17 % a day.

## Not measured

- The face's own share of the battery. That needs a second day on one of the watch's own faces, with the same settings and
  the same use.
- Premium, and any other watch. In the simulator [the weakest watches](devices.md#the-weakest-watches) run both editions far
  within their limits.
