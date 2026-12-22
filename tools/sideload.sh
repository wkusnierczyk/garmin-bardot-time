#!/bin/sh
# Copy a built .prg onto a USB-connected Garmin watch. Driven by "make sideload".
#
# Matrix Time's (wkusnierczyk/garmin-matrix-time#254, #264, #265), with Heartrate Time's
# log step (wkusnierczyk/garmin-heartrate-time#68) ported onto its exit statuses.
#
# The transport is MTP, not mass storage. macOS does not mount MTP devices as
# volumes, and the epix Pro (Gen 2) does not present itself as anything macOS will
# mount: with the watch attached, /Volumes stays empty and mtp-detect reports
# "Garmin EPIX Pro ... Device recognized as MTP". So the transfer goes through
# libmtp rather than cp.
#
# Five subcommands. The first two are split apart because the target has to know
# which device to build for before it builds:
#
#   detect            print the Connect IQ device id of the attached watch
#   install <prg>     replace <prg> in GARMIN/Apps, then verify what landed
#   log <name>        make sure GARMIN/Apps/LOGS/<name> exists: create it empty when
#                     it is not there, leave it as it is when it is
#   wait <spec> [n]   block until a watch is connected, at most <spec> seconds,
#                     looking every n seconds (default 5)
#   retry <tries> <backoff> [detect | install <prg> | log <name>]
#                     run detect, install or log up to <tries> times, as long as it
#                     fails in a way another attempt may not (exit 2 or 3, below),
#                     <backoff> seconds before the second attempt, doubling after each
#                     failure; with none of them, only check the two values
#
# A watch just plugged in or restarted can take tens of seconds to offer MTP (epix
# Pro (Gen 2), 2026-11-11, wkusnierczyk/garmin-matrix-time#254): at first it is not on the USB bus at all, then it is
# there as Garmin 091e:0003 rather than its MTP id 091e:50d9 and libmtp cannot open it,
# and the first MTP access once it can may still fail ("Could not read
# GarminDevice.xml"). Hence the wait, the retries, and a time limit on every libmtp
# call (bounded, below).
#
# libmtp's exit statuses carry almost nothing here, so every check below reads
# the output instead: mtp-sendfile exits 0 whether it transferred the file or
# skipped it entirely, mtp-delfile exits 1 for a file that was simply not there,
# and mtp-detect exits 0 with no device attached. Measured with libmtp 1.1.23.

set -eu

# Where Connect IQ apps live on the watch. Over MTP the folder is spelled "Apps",
# not the "APPS" of the mass-storage layout.
APPS=/GARMIN/Apps

# Where a sideloaded app's System.println lines go: GARMIN/Apps/LOGS/<prg name>.TXT, and
# only if that file already exists, which nothing on the watch creates. The crash log,
# CIQ_LOG.YAML, is kept there too.
LOGS=$APPS/LOGS

# mtp-folders separates an id from its name with a tab.
TAB=$(printf '\t')

# The SDK's per-device definitions, used to turn the watch's part number into a
# Connect IQ device id. Same default as the Makefile's CIQ_HOME, which passes its
# own value in.
CIQ_HOME=${CIQ_HOME:-$HOME/Library/Application Support/Garmin/ConnectIQ}

# The exit statuses, which the caller tells apart:
#
#   1  this went wrong, and would again: not retried. An explicit DEVICE is a usable
#      answer to a watch that answers but cannot be identified.
#   2  no watch answered, which includes a listing that failed or did not finish:
#      retried, then fatal whatever DEVICE says, since there is nothing to install to.
#   3  the watch answered, then a read or a transfer failed or was stopped: retried,
#      since a watch that has only just started to offer MTP can fail its first access
#      and answer the next; then treated as 1.
#   4  a value make passed in is not usable (WAIT, EVERY, TRIES, BACKOFF): not a
#      number, or out of range. Fatal.
#
# A libmtp call that crashed is exit 1: libmtp failing, not a watch being slow.
#
# Without the split between 1 and 3, every failure would be retried, and a run that
# can only fail the same way -- a watch whose device definition is not downloaded --
# would spend minutes of backoff before saying so.
#
# Once the log step has sent its file, no failure is 2 or 3 any more: a retry would find
# the file it had just sent and pass without the check, or, with a listing that does not
# show it yet, send a second one. So after a send die_no_watch and die_again exit 1, and
# say why (AFTER_SEND).
say() {
  for line in "$@"; do printf '%s\n' "$line"; done >&2
}

AFTER_SEND=

after_send() {
  [ -z "$AFTER_SEND" ] || { say "$AFTER_SEND"; exit 1; }
}

die()          { say "$@"; exit 1; }
die_no_watch() { say "$@"; after_send; exit 2; }
die_again()    { say "$@"; after_send; exit 3; }
die_value()    { say "$@"; exit 4; }

# The tool to look for is an argument because the subcommands do not all use the
# same one: the wait loop polls with mtp-detect. They ship in the same package, so
# whichever is asked about answers for libmtp as a whole.
#
# perl is asked about here too, since every libmtp call goes through it (bounded).
require_libmtp() {
  tool=${1:-mtp-files}
  command -v "$tool" >/dev/null 2>&1 || die \
    "libmtp not found: $tool is not on PATH." \
    "The watch is an MTP device and macOS does not mount it as a volume, so the" \
    "transfer needs a CLI MTP client:" \
    "  brew install libmtp"
  command -v perl >/dev/null 2>&1 || die \
    "perl not found: it puts a time limit on every libmtp call, which can otherwise" \
    "hang for minutes against a watch that is still starting its MTP."
}

# Run a command, killed after $1 seconds. A libmtp call can hang for minutes against a
# watch that is on the bus but not yet offering MTP: one mtp-detect against the 0003
# state above hung for about 290 s and used up a whole 300 s wait. macOS has no
# timeout(1), so perl's alarm does it, which survives the exec. The exec names the
# program apart from its arguments, so it is run directly, never through a shell.
#
# A killed call exits 128 + 14 (SIGALRM), which sh, bash and dash all report as 142
# (STOPPED), and may have printed part of its output, so its caller checks the status
# as well as the output. Only 142 means "stopped on the time limit": any other status
# of 128 or more is a call that crashed -- a dyld abort after a libmtp upgrade, a
# segfault -- and ends the run with exit 1 (crashed, below), showing what the call
# printed and the signal: it is never retried, and never taken for a watch that is
# slow to answer. That holds for mtp-delfile too, whose other statuses are ignored
# (delete_ids). A crash after a send first removes what the send may have left
# (send_failed), and a crash in that removal ends the run with exit 1 as well.
# Every libmtp call in this script goes through here, with one of these limits:
STOPPED=142
LIMIT_DETECT=15    # mtp-detect, which answers in about 0.2 s
LIMIT_LIST=60      # mtp-files, mtp-folders (about 4 s), mtp-getfile, mtp-delfile,
                   # and the log's send, which is of an empty file
LIMIT_SEND=300     # mtp-sendfile: a .prg is a few hundred kilobytes
LOOK_FLOOR=5       # the shortest limit a look in the wait is given (cmd_wait)

bounded() {
  secs=$1; shift
  perl -e 'alarm shift; exec { $ARGV[0] } @ARGV or exit 127' "$secs" "$@"
}

# The last lines a failed call printed, to stderr, so a failure says what libmtp said;
# nothing at all when it printed nothing.
tail_of() {
  last=$(printf '%s\n' "$1" | quiet | tail -n 5)
  [ -z "$last" ] || printf '%s\n' "$last" >&2
}

# Report a libmtp call that crashed: $1 the tool, $2 its status (128 or more, not
# STOPPED), $3 what it printed. crashed also ends the run, with exit 1.
crash_report() {
  tail_of "$3"
  sig=$(kill -l $(($2 - 128)) 2>/dev/null || true)
  say "$1 crashed (exit $2${sig:+, SIG$sig}): libmtp itself failed, not the watch." \
      "Check the libmtp install (brew reinstall libmtp), then try again."
}

crashed() {
  crash_report "$@"
  after_send
  exit 1
}

# Every libmtp tool prefixes its real output with one of these per folder on the
# device -- around 150 lines on a watch -- which buries everything worth reading.
quiet() {
  grep -v 'MTP extended association type' || true
}

# One listing of every file on the watch, reused by both subcommands and left in
# LISTING rather than written to stdout: the check below has to be able to end the
# run, and inside a command substitution "exit" would only end the subshell, which
# left the caller to carry on and report a second, wrong reason for the failure.
#
# mtp-files exits 0 with or without a device, so the listing itself is the signal:
# a watch that answers always has files on it. Its status still counts the other way:
# a listing that failed, or was stopped on the time limit, may have printed some
# records before it stopped, and a partial listing must not pass for the watch's
# files, since the install deletes and verifies by what it lists.
LISTING=

load_listing() {
  # The status is taken before the filter: at the end of a pipe it would be the filter's.
  status=0
  raw=$(bounded $LIMIT_LIST mtp-files 2>&1) || status=$?
  LISTING=$(printf '%s\n' "$raw" | quiet)
  if [ "$status" -eq $STOPPED ]; then
    die_no_watch "The watch did not finish listing its files within ${LIMIT_LIST}s (mtp-files was stopped)."
  elif [ "$status" -ge 128 ]; then
    crashed mtp-files "$status" "$raw"
  elif [ "$status" -ne 0 ]; then
    tail_of "$raw"
    die_no_watch "Listing the files on the watch failed (mtp-files exited $status)."
  fi
  case $LISTING in
    *"File ID:"*) ;;
    *) die_no_watch "No watch found: libmtp lists no files on a device." \
                    "Connect the watch by USB and try again." ;;
  esac
}

# Resolve a folder path to its object id. mtp-folders prints "<id>\t<indent><name>",
# two spaces per level of nesting, so the path is rebuilt from the indent depth
# rather than assumed. Needed because mtp-files reports a Parent ID but no folder
# names, and scoping a delete to a folder is the whole point of having it.
#
# A second argument "ci" compares regardless of case. The log's lookup uses it: the
# folder is written LOGS here, but the watch's own spelling of it has not been read off
# the listing, and the file system there ignores case, so "Logs" would be the same
# folder, not a missing one.
#
# The id is left in FOLDER, for the reason LISTING is: a listing that failed has to
# end the run as "no watch answered", and inside a command substitution it would
# only end the subshell, leaving the caller to report the folder as missing.
# mtp-folders's status is taken as load_listing takes mtp-files's, and a listing with
# no folder at all is no watch either: an answering watch always has GARMIN.
FOLDER=

load_folder() {
  status=0
  raw=$(bounded $LIMIT_LIST mtp-folders 2>&1) || status=$?
  if [ "$status" -eq $STOPPED ]; then
    die_no_watch "The watch did not finish listing its folders within ${LIMIT_LIST}s (mtp-folders was stopped)."
  elif [ "$status" -ge 128 ]; then
    crashed mtp-folders "$status" "$raw"
  elif [ "$status" -ne 0 ]; then
    tail_of "$raw"
    die_no_watch "Listing the folders on the watch failed (mtp-folders exited $status)."
  fi
  folders=$(printf '%s\n' "$raw" | quiet)
  case $folders in
    *"$TAB"*) ;;
    *) die_no_watch "No watch found: libmtp lists no folders on a device." \
                    "Connect the watch by USB and try again." ;;
  esac
  FOLDER=$(printf '%s\n' "$folders" | awk -F'\t' -v want="$1" -v ci="${2:-}" '
    NF < 2 { next }
    {
      name = $2
      depth = match(name, /[^ ]/) - 1
      sub(/^ +/, "", name)
      path[depth] = name
      full = ""
      for (d = 0; d <= depth; d += 2) full = full "/" path[d]
      if (full == want || (ci == "ci" && tolower(full) == tolower(want))) { print $1; exit }
    }')
}

# Object ids of the files named $2 directly inside folder id $1, newest last.
# Filename is read off the rest of the line rather than as a field, so a name
# containing spaces still matches; it precedes Parent ID in each record, so the
# decision waits for the parent. A third argument "ci" matches the name regardless
# of case, as load_folder does.
ids_in_folder() {
  printf '%s\n' "$LISTING" | awk -v parent="$1" -v want="$2" -v ci="${3:-}" '
    /^File ID:/ { id = $3; fname = "" }
    $1 == "Filename:" { fname = $0; sub(/^[ \t]*Filename:[ \t]*/, "", fname) }
    $1 == "Parent" && $2 == "ID:" && $3 == parent &&
      (fname == want || (ci == "ci" && tolower(fname) == tolower(want))) { print id }'
}

# The size of object id $1 in the listing, or nothing if it is not listed.
size_of() {
  printf '%s\n' "$LISTING" | awk -v want="$1" '
    /^File ID:/                                     { found = $3 }
    found == want && $1 == "File" && $2 == "size"   { print $3; exit }'
}

# How long "WAIT=1" waits. A bare 1 is the plain "yes, please wait" spelling
# rather than one second: a one-second wait is indistinguishable from no wait at
# all, so the useful reading of the value is the one taken. Five minutes is long
# enough to go and fetch the watch, and it is still bounded, which is the part
# that matters -- an unbounded poll left in a terminal is a hung build.
WAIT_DEFAULT=300

# Seconds to keep looking for a watch, resolved from the WAIT spec. Held in a
# variable rather than echoed out of a function for the same reason LISTING is:
# resolving can refuse the value, and inside a command substitution "die" would
# end only the subshell.
WAIT_SECONDS=0

# The longest WAIT and EVERY taken: an hour of waiting, ten minutes between looks.
MAX_WAIT=3600
MAX_EVERY=600

# Trim the leading zeros off a digit string, because shell arithmetic reads them
# as octal: untrimmed, WAIT=010 waits 8 seconds while printing "010s", and
# WAIT=08 is not a number at all -- this /bin/sh ends the run with "value too
# great for base (error token is "08")". Both arrive the moment someone writes a
# duration with a zero in front of it, so every digit string that is going to be
# used as a number goes through here first. An all-zero string trims to "0"
# rather than to nothing.
#
# The argument must already be digits only: this trims, it does not validate, and
# a non-digit string comes back unchanged to fail at whatever arithmetic uses it.
# Both callers screen with a *[!0-9]* case first, and tell the user what to type
# instead; a new one has to do the same.
DECIMAL=0

decimal() {
  DECIMAL=$1
  while :; do
    case $DECIMAL in
      0[0-9]*) DECIMAL=${DECIMAL#0} ;;
      *)       break ;;
    esac
  done
}

resolve_wait() {
  case $1 in
    ''|0|no|false|off) WAIT_SECONDS=0 ;;
    1|yes|true|on)     WAIT_SECONDS=$WAIT_DEFAULT ;;
    *[!0-9]*)          die_value "WAIT=$1 is neither a number of seconds nor a yes/no." \
                           "  make sideload WAIT=1      look for up to ${WAIT_DEFAULT}s" \
                           "  make sideload WAIT=<n>    look for up to <n> seconds" ;;
    *)                 decimal "$1"; WAIT_SECONDS=$DECIMAL ;;
  esac
  # Length first, as in cmd_retry: a digit string too long for the shell's
  # arithmetic is refused before any test reads it as a number.
  [ ${#WAIT_SECONDS} -le 4 ] && [ "$WAIT_SECONDS" -le $MAX_WAIT ] || die_value \
    "WAIT=$1 is longer than the ${MAX_WAIT}s a wait may last."
}

# Is there a watch on the bus? mtp-detect is the cheapest call that answers: it
# reports "No raw devices found." in about 0.2 s, where the listing load_listing
# uses takes some four seconds against the epix Pro, and the loop below can run
# its probe many times over.
#
# That one phrase is the whole test, and anything else counts as a watch. A
# libmtp that fails some other way therefore ends the wait immediately and is
# reported by the detection that follows, rather than being polled at, silently,
# for the whole budget. A watch in the 0003 state can end the wait this way, and the
# detection that follows then finds no watch and is retried (retry, below).
#
# A probe stopped on its time limit, $1 seconds, is "not yet", whatever it printed
# first: that is the 0003 state, and the next look may find the watch ready. A probe
# that crashed (any other status of 128 or more) ends the run (crashed, above),
# rather than the wait being taken as answered or polled out in silence.
watch_present() {
  status=0
  out=$(bounded "$1" mtp-detect 2>&1) || status=$?
  [ "$status" -ne $STOPPED ] || return 1
  [ "$status" -lt 128 ] || crashed mtp-detect "$status" "$out"
  case $out in
    ''|*"No raw devices found."*) return 1 ;;
    *)                            return 0 ;;
  esac
}

# Block until a watch answers, or until the budget runs out. Every look and the
# time spent so far are printed, so a run left in a terminal says what it is
# doing rather than sitting silent for minutes.
cmd_wait() {
  resolve_wait "$1"
  [ "$WAIT_SECONDS" -gt 0 ] || return 0

  # Trimmed the same way, and only then tested for zero: "00" is not the string
  # "0", so a literal test lets it through, and "sleep 00" turns the loop below
  # into a busy one that probes the USB bus thousands of times a minute.
  given=${2:-5}
  case $given in
    *[!0-9]*|'') every=0 ;;
    *)           decimal "$given"; every=$DECIMAL
                 [ ${#every} -le 3 ] || every=0 ;;
  esac
  [ "$every" -gt 0 ] && [ "$every" -le $MAX_EVERY ] || die_value \
    "The polling interval must be a number of seconds from 1 to $MAX_EVERY," \
    "and EVERY=$given is not."

  require_libmtp mtp-detect

  start=$(date +%s)
  deadline=$((start + WAIT_SECONDS))
  echo "Waiting up to ${WAIT_SECONDS}s for a watch to be connected..."
  while :; do
    # A look starts only before the deadline, and its time limit is cut to what is
    # left of the budget, but never below LOOK_FLOOR: a watch can take a couple of
    # seconds to answer mtp-detect, and a last look cut to one second would miss it.
    # So the wait can run past WAIT by up to LOOK_FLOOR seconds, never by the full
    # LIMIT_DETECT of a probe that hangs: WAIT=2 is over in at most 5 s, not 15.
    now=$(date +%s)
    [ "$now" -lt "$deadline" ] || break
    limit=$((deadline - now))
    [ "$limit" -ge $LOOK_FLOOR ] || limit=$LOOK_FLOOR
    [ "$limit" -le $LIMIT_DETECT ] || limit=$LIMIT_DETECT
    if watch_present "$limit"; then
      echo "Watch connected after $(($(date +%s) - start))s."
      return 0
    fi
    now=$(date +%s)
    [ "$now" -lt "$deadline" ] || break
    # Nap what is left of the budget when that is less than a full interval, so the
    # last look starts a second before the deadline rather than short of it. With
    # less than a one-second nap left there is no last look: a nap of 0 would probe
    # again at once, over and over, until the deadline.
    nap=$every
    if [ $((now + nap)) -ge "$deadline" ]; then
      nap=$((deadline - now - 1))
      [ "$nap" -ge 1 ] || break
    fi
    # Said before the nap rather than after it, so each line announces the wait
    # it is about to sit through instead of reporting one that has just ended --
    # which would put a "still waiting" immediately above "Watch connected".
    echo "No watch yet after $((now - start))s of ${WAIT_SECONDS}s; looking again in ${nap}s."
    sleep "$nap"
  done

  die_no_watch "No watch was connected within ${WAIT_SECONDS}s." \
               "Connect the watch by USB and try again, or allow longer:" \
               "  make sideload WAIT=<seconds>"
}

cmd_detect() {
  require_libmtp

  # GarminDevice.xml carries the part number, which is the only identifier on the
  # watch that maps cleanly onto a Connect IQ device id. Its object id is not
  # fixed, so it is looked up by name.
  #
  # The names libmtp itself reports are not usable for this. They come from its own
  # USB device table, which names a hardware family rather than a Connect IQ
  # product, and nothing maps one to the other: a fenix 7X Solar is announced as
  # "Garmin Euduro 2" -- Enduro 2 is a genuine sibling of that family, sharing both
  # the USB product id and the fenix7x device definition, but the spelling is
  # libmtp's own typo. The part number in this file, 006-B3907-00, resolves to
  # fenix7x with no guessing at all.
  load_listing
  id=$(printf '%s\n' "$LISTING" | awk '
    /^File ID:/                                    { found = $3 }
    $1 == "Filename:" && $2 == "GarminDevice.xml"  { print found; exit }')
  # Retried (exit 3) rather than final: a watch that has only just started to offer
  # MTP can list its files before it lists them all. A watch that really has no
  # GarminDevice.xml costs the retries, and then DEVICE stands in, as the message says.
  [ -n "$id" ] || die_again \
    "GARMIN/GarminDevice.xml is not on the watch, so the device cannot be identified." \
    "Name the device yourself and the detection is skipped:" \
    "  make sideload DEVICE=<device>"

  # A full template with the X's last: "mktemp -t sideload" works on macOS only, where
  # -t takes a prefix; GNU mktemp wants at least three X's ending the template.
  tmpdir=${TMPDIR:-/tmp}
  tmp=$(mktemp "${tmpdir%/}/sideload.XXXXXX") || die "Could not create a temporary file."
  trap 'rm -f "$tmp"' EXIT
  # dash does not run the EXIT trap when a signal ends the script, so a Ctrl-C
  # would leave the file behind; exiting from a signal's own trap runs it.
  trap 'exit 130' INT
  trap 'exit 143' TERM
  trap 'exit 129' HUP
  # The first read right after the watch starts offering MTP can fail, and the next
  # succeed, so a failed read is worth another attempt (exit 3). A read stopped on
  # its time limit may have left part of the file, so it is refused rather than
  # parsed. Its other statuses are not measured, so they are not trusted on their
  # own: what was read decides. A read that failed and left part of the file is
  # caught below, when the part number is not in it.
  status=0
  raw=$(bounded $LIMIT_LIST mtp-getfile "$id" "$tmp" 2>&1) || status=$?
  [ "$status" -ne $STOPPED ] || die_again "Reading GarminDevice.xml off the watch did not finish within ${LIMIT_LIST}s."
  [ "$status" -lt 128 ] || crashed mtp-getfile "$status" "$raw"
  if [ ! -s "$tmp" ]; then
    tail_of "$raw"
    die_again "Could not read GarminDevice.xml off the watch (mtp-getfile exited $status)."
  fi

  # There is exactly one <Model> element, so the anchor is unambiguous. The plain
  # <PartNumber> is not: the file carries some 140 more of them, belonging to maps
  # and other installed content. No part number in a read that failed is a file cut
  # short, worth another attempt; in a read that succeeded it is the file itself.
  part=$(sed -n 's|.*<Model><PartNumber>\([^<]*\)</PartNumber>.*|\1|p' "$tmp")
  if [ -z "$part" ]; then
    [ "$status" -eq 0 ] || { tail_of "$raw"; die_again \
      "Reading GarminDevice.xml off the watch failed (mtp-getfile exited $status) and left no part number."; }
    die "GarminDevice.xml has no <Model><PartNumber>."
  fi

  # Part numbers are unique across the SDK's device definitions -- 151 of them
  # across the 89 devices installed when this was written, no collisions -- so a
  # plain match over compiler.json names the device without parsing the JSON.
  [ -d "$CIQ_HOME/Devices" ] || die \
    "No device definitions at $CIQ_HOME/Devices, so part number $part cannot be looked up." \
    "Point CIQ_HOME at the SDK manager's directory, the one that holds Devices/:" \
    "  make sideload CIQ_HOME=/path/to/ConnectIQ" \
    "Or name the device yourself, which skips the detection:" \
    "  make sideload DEVICE=<device>"
  matches=$(grep -l -F "$part" "$CIQ_HOME"/Devices/*/compiler.json 2>/dev/null || true)
  count=$(printf '%s' "$matches" | grep -c . || true)
  case $count in
    1) ;;
    0) die "The watch reports part number $part, which matches no device definition in" \
           "  $CIQ_HOME/Devices" \
           "Download that device in the SDK manager. Or name it yourself, which" \
           "skips the detection entirely:" \
           "  make sideload DEVICE=<device>" ;;
    *) die "Part number $part matches more than one device definition:" "$matches" ;;
  esac

  basename "$(dirname "$matches")"
}

# Delete the objects with the ids given, ignoring each delete's status, which carries
# little (mtp-delfile exits 1 for an object already gone, as an alias of one deleted
# a moment before is): the caller re-reads the folder to see what is left. A crash
# is the exception, reported as one (crash_report): the deletes stop there, and
# CRASHED is set, for the caller to end the run with exit 1.
CRASHED=

delete_ids() {
  for id in "$@"; do
    status=0
    raw=$(bounded $LIMIT_LIST mtp-delfile -n "$id" 2>&1) || status=$?
    if [ "$status" -ge 128 ] && [ "$status" -ne $STOPPED ]; then
      crash_report mtp-delfile "$status" "$raw"
      CRASHED=$status
      return 0
    fi
  done
}

# The ids of the copies of $base in the Apps folder, $apps, read afresh off the watch.
# Run in a command substitution, so that a listing that fails returns to the caller,
# with its message, rather than ending the run before the caller can say what is
# left. Its status is then load_listing's: 1 only for a crash (crashed), 2 for a
# listing that was stopped, failed or found no watch.
copies_left() {
  load_listing
  ids_in_folder "$apps" "$base"
}

# Remove what a failed send may have left, $1 being the id it printed, if any. A
# send that was stopped or crashed can have created the object without printing its
# id, so the folder is re-read too, and every object named like the .prg in it is
# deleted, as before the send. Succeeds when a final re-read finds no copy left.
#
# A listing that crashed sets CRASHED, as a delete that crashed does: inside the
# command substitution its exit 1 would otherwise come back as a plain failure, and
# the run be retried against a libmtp that crashes.
partial_removed() {
  if [ -n "$1" ]; then
    delete_ids "$1"
    [ -z "$CRASHED" ] || return 1
  fi
  left=$(copies_left) || { [ $? -ne 1 ] || CRASHED=1; return 1; }
  [ -n "$left" ] || return 0
  # shellcheck disable=SC2086 # object ids, digits only, one per word
  delete_ids $left
  [ -z "$CRASHED" ] || return 1
  left=$(copies_left) || { [ $? -ne 1 ] || CRASHED=1; return 1; }
  [ -z "$left" ]
}

# End the run for a send that failed, or whose copy's size could not be read back
# (that copy may be complete): say why ($2...), remove what the send may have left,
# say whether that worked, and exit with $1 -- or with 1 if a libmtp call crashed on
# the way. The old copy was deleted before the send, so once the removal of what the
# send left is confirmed, the watch has no copy of the .prg rather than part of one;
# a half-written .prg would fail on the watch rather than at install time. When the
# removal cannot be confirmed -- a delete or a listing stopped, failed or crashed,
# or a listing that found no watch -- the run says a partial copy may be left, which
# the next run's pre-send deletion removes.
send_failed() {
  code=$1; shift
  [ $# -eq 0 ] || say "$@"
  if partial_removed "$newid"; then
    say "No copy of $base is left on the watch: whatever the transfer left was removed."
  else
    say "A partial copy of $base may be left in $APPS on the watch. The next" \
        "make sideload removes it before sending; or delete it with an MTP client."
  fi
  [ -z "$CRASHED" ] || exit 1
  exit "$code"
}

cmd_install() {
  prg=$1
  [ -f "$prg" ] || die "No such file: $prg"
  require_libmtp

  base=$(basename "$prg")
  size=$(wc -c < "$prg" | tr -d ' ')

  # The listing is loaded before anything else so that an absent watch is reported
  # as an absent watch, rather than as the missing Apps folder it would otherwise
  # look like a moment later.
  load_listing

  # Everything below is scoped to this one folder. Resolving it first also turns a
  # watch with no Apps folder into a refusal here, before anything is deleted or
  # sent, rather than into the silent skip mtp-sendfile would answer with.
  load_folder "$APPS"
  apps=$FOLDER
  [ -n "$apps" ] || die \
    "$APPS does not exist on the watch, so there is nowhere to install to." \
    "Connect a watch that runs Connect IQ apps."

  # Sending does not overwrite: the watch adds a second object under the same name
  # and leaves the first in place, one more on every transfer, so the old copies go
  # first. They are matched on folder as well as name -- deleting every object that
  # merely shares the basename would reach unrelated files elsewhere on the watch,
  # and a wrongly named build would then destroy one of them.
  #
  # They are deleted by object id rather than by path, because deleting by path
  # resolves the name to whichever handle the device lists first, and that one can
  # be stale -- "Found a bad handle" -- while the file itself stays put. Deleting
  # the oldest id removes the file and every alias of it at once, which is why the
  # rest of the loop is expected to fail and its failures are ignored. What is not
  # ignored is the result: the folder is re-read afterwards, and anything still
  # standing stops the run rather than being papered over with a duplicate.
  old=$(ids_in_folder "$apps" "$base")
  if [ -n "$old" ]; then
    # shellcheck disable=SC2086 # object ids, digits only, one per word
    delete_ids $old
    [ -z "$CRASHED" ] || die "Nothing was sent: the copy of $base already on the watch may still be there."
    load_listing
    still=$(ids_in_folder "$apps" "$base")
    [ -z "$still" ] || die_again \
      "Could not remove the copy of $base already on the watch; nothing was sent," \
      "since that would leave two files of that name. Should this keep failing," \
      "disconnect the watch and connect it again."
  fi

  # mtp-sendfile resolves its destination as an object that already exists, so a
  # full destination path is refused -- "Parent folder could not be found" -- for
  # a file that is not on the watch yet. Naming the folder works instead, and the
  # name on the watch is then the local basename. That refusal exits 0 like every
  # other outcome, so the new object id is what says the transfer happened.
  #
  # Bounded too, generously: a .prg is a few hundred kilobytes and goes over in
  # seconds. Its status is taken before the filter, as load_listing takes mtp-files's:
  # a transfer stopped on its time limit, or one that exited non-zero (it exits 0 for
  # a transfer and for a skip alike, so non-zero is a failure), counts as failed even
  # when it printed a new id, since the size check below could pass on what it left.
  # A failed transfer is retried (exit 3), and is safe to retry: should it have left
  # a copy behind, the next attempt finds it in the folder and deletes it before
  # sending, as it does an old copy.
  #
  # The old copy is gone by now, so every failure from here on goes through
  # send_failed, which removes whatever the send left before the run ends: on the
  # last attempt, with TRIES=1 or after a crash, nothing else would (wkusnierczyk/garmin-matrix-time#265).
  status=0
  raw=$(bounded $LIMIT_SEND mtp-sendfile "$prg" "$APPS" 2>&1) || status=$?
  out=$(printf '%s\n' "$raw" | quiet)
  newid=$(printf '%s\n' "$out" | sed -n 's/^New file ID: \([0-9][0-9]*\)$/\1/p')
  if [ "$status" -eq $STOPPED ]; then
    send_failed 3 "The transfer of $base did not finish within ${LIMIT_SEND}s (mtp-sendfile was stopped)."
  elif [ "$status" -ge 128 ]; then
    crash_report mtp-sendfile "$status" "$raw"
    send_failed 1
  elif [ "$status" -ne 0 ]; then
    tail_of "$raw"
    send_failed 3 "Transfer failed: mtp-sendfile exited $status."
  fi
  if [ -z "$newid" ]; then
    printf '%s\n' "$out" >&2
    send_failed 3 "Transfer failed: $base is not on the watch."
  fi

  # Verify rather than trust: read the size back off the watch and compare. A
  # short file means the transfer stopped partway, and a half-written .prg fails
  # on the watch rather than at install time, so it is removed instead of left.
  # The listing runs in a command substitution, as copies_left does, so that one
  # that fails goes through send_failed too: exit 1 if it crashed, else 3.
  status=0
  listing=$(load_listing && printf '%s\n' "$LISTING") || status=$?
  if [ "$status" -eq 1 ]; then
    send_failed 1 "The size of $base on the watch could not be read back: the listing crashed."
  elif [ "$status" -ne 0 ]; then
    send_failed 3 "The size of $base on the watch could not be read back: the listing failed."
  fi
  landed=$(printf '%s\n' "$listing" | awk -v want="$newid" '
    /^File ID:/                                     { found = $3 }
    found == want && $1 == "File" && $2 == "size"   { print $3; exit }')
  if [ "$landed" != "$size" ]; then
    send_failed 3 "Transfer of $base was incomplete: $size bytes sent, ${landed:-nothing} on the watch."
  fi

  echo "Installed $base ($size bytes) to $APPS."
}

# A log that is there is left exactly as it is, whatever its size: it holds what the
# build logged so far, and sending would not replace it anyway but add a second object
# of the same name (as for the .prg above). It is looked for regardless of case, so
# that one created by hand as "bardottime.txt" is not doubled either. Only when there
# is none is an empty file sent, and then checked: one object of that name in the
# folder, of 0 bytes.
#
# The statuses are install's until the send: a listing that failed or found no watch
# is 2, and retried. From the send on every failure is 1 (AFTER_SEND, above), and
# nothing is deleted: the file the send may have left is what is wanted, and one that
# is not empty, or a second one, is for the owner to look at, not for this to guess at.
cmd_log() {
  name=$1
  case $name in
    ''|*/*) die "The log's name must be a file name, not \"$name\"." ;;
  esac
  require_libmtp
  load_listing

  load_folder "$LOGS" ci
  logs=$FOLDER
  [ -n "$logs" ] || die \
    "$LOGS does not exist on the watch, so the device log $name cannot be created there." \
    "Create the folder, and an empty $name in it, with an MTP client (OpenMTP, for one)."

  have=$(ids_in_folder "$logs" "$name" ci)
  if [ -n "$have" ]; then
    count=$(printf '%s\n' "$have" | grep -c .)
    first=$(printf '%s\n' "$have" | head -n 1)
    if [ "$count" -eq 1 ]; then
      echo "The device log $LOGS/$name is on the watch already ($(size_of "$first") bytes); left as it is."
    else
      # Not tidied up, and not a failure: the build logs to one of them either way, which
      # one is not known, and deleting the wrong one would lose what it logged.
      # shellcheck disable=SC2086 # split on purpose: the ids, one per line, on one line
      echo "Warning: the device log $LOGS/$name is on the watch $count times (object ids" $have");" \
           "left as they are. Keep one, with an MTP client."
    fi
    return 0
  fi

  # mtp-sendfile names the file on the watch after the local file, and takes the folder
  # as its destination (see cmd_install), so the empty file is made under that name in a
  # directory of its own. A full template, as in cmd_detect. dash does not run the EXIT
  # trap when a signal ends the script, so each signal's own trap cleans up and then
  # raises the signal again, so that the script still dies of it and a caller sees that.
  dir=$(mktemp -d "${TMPDIR:-/tmp}/sideload.XXXXXX") || die "Could not create a temporary directory."
  trap 'rm -rf "$dir"' EXIT
  trap 'rm -rf "$dir"; trap - EXIT INT; kill -INT $$' INT
  trap 'rm -rf "$dir"; trap - EXIT TERM; kill -TERM $$' TERM
  trap 'rm -rf "$dir"; trap - EXIT HUP; kill -HUP $$' HUP
  : > "$dir/$name"

  # mtp-sendfile resolves the folder's path itself. Should it not find the folder spelled
  # $LOGS where the lookup above found it only regardless of case, it refuses, prints no
  # new id, and that is reported below; nothing is sent elsewhere. Its status is taken
  # before the filter, as cmd_install takes it: a send that was stopped, crashed or exited
  # non-zero is a failure even when it printed a new id.
  AFTER_SEND="The empty $name may have been sent before this: look at $LOGS with an MTP client before running again."
  status=0
  raw=$(bounded $LIMIT_LIST mtp-sendfile "$dir/$name" "$LOGS" 2>&1) || status=$?
  out=$(printf '%s\n' "$raw" | quiet)
  newid=$(printf '%s\n' "$out" | sed -n 's/^New file ID: \([0-9][0-9]*\)$/\1/p')
  if [ "$status" -eq $STOPPED ]; then
    die "Sending the device log did not finish within ${LIMIT_LIST}s (mtp-sendfile was stopped)." "$AFTER_SEND"
  elif [ "$status" -ge 128 ]; then
    crash_report mtp-sendfile "$status" "$raw"
    die "$AFTER_SEND"
  elif [ "$status" -ne 0 ]; then
    tail_of "$raw"
    die "Sending the device log failed (mtp-sendfile exited $status)." "$AFTER_SEND"
  fi
  if [ -z "$newid" ]; then
    printf '%s\n' "$out" >&2
    die "Could not create the device log: $LOGS/$name is not on the watch." \
        "Create an empty $name in $LOGS by hand with an MTP client (OpenMTP, for one)."
  fi

  load_listing
  now=$(ids_in_folder "$logs" "$name" ci)
  count=$(printf '%s\n' "$now" | grep -c . || true)
  landed=$(size_of "$newid")
  [ "$count" -eq 1 ] && [ "$landed" = 0 ] || die \
    "The device log was sent, but the watch now lists $count file(s) named $name in $LOGS," \
    "and ${landed:-nothing} bytes under the new object id $newid, where one empty file was meant." \
    "Nothing was deleted: look at $LOGS with an MTP client."

  echo "Created the device log $LOGS/$name, empty: the build's System.println lines go there."
}

# Run detect, install or log again while it fails in a way another attempt may not: no
# watch answered (2), or the watch answered and then a read or a transfer failed (3).
# Anything else ends the run at once with the attempt's own status, success included,
# so the caller reads the same statuses as from a single attempt. The gaps double from
# <backoff>: 5, 10, 20, 40 and 80 s between six attempts by default, which outlasts a
# watch that takes a minute or two to settle without stretching a real failure out
# much further. Each attempt is a fresh run of this script, so a failure that ends it
# with exit cannot end the loop as well.
#
# TRIES and BACKOFF are screened and trimmed as WAIT and EVERY are, held to at most
# MAX_TRIES and MAX_BACKOFF -- so the doubled gap stays a number sleep takes, and a
# mistyped 99999999999999999999 is refused rather than overflowing -- and refused with
# their own status (4): a usage error must not read as a watch that cannot be
# identified, which an explicit DEVICE would then stand in for. Called with none of
# detect, install and log, it checks them and does nothing else, so make sideload can
# refuse a mistyped value before it waits minutes for a watch rather than after.
MAX_TRIES=20
MAX_BACKOFF=600

cmd_retry() {
  given_tries=$1; given_backoff=$2; shift 2
  # Length first: a digit string too long for the shell's arithmetic is refused
  # before any test reads it as a number.
  case $given_tries in
    *[!0-9]*|'') tries=0 ;;
    *)           decimal "$given_tries"; tries=$DECIMAL
                 [ ${#tries} -le 2 ] || tries=0 ;;
  esac
  [ "$tries" -gt 0 ] && [ "$tries" -le $MAX_TRIES ] || die_value \
    "TRIES must be a number of attempts from 1 to $MAX_TRIES, and TRIES=$given_tries is not."
  case $given_backoff in
    *[!0-9]*|'') gap=-1 ;;
    *)           decimal "$given_backoff"; gap=$DECIMAL
                 [ ${#gap} -le 3 ] || gap=-1 ;;
  esac
  [ "$gap" -ge 0 ] && [ "$gap" -le $MAX_BACKOFF ] || die_value \
    "BACKOFF must be a number of seconds from 0 to $MAX_BACKOFF, and BACKOFF=$given_backoff is not."
  case ${1:-} in
    '')      [ $# -eq 0 ] || die_value "usage: $0 retry <tries> <backoff> [detect | install <prg> | log <name>]"; return 0 ;;
    detect)  [ $# -eq 1 ] || die_value "usage: $0 retry <tries> <backoff> detect"; what="Detecting the watch" ;;
    install) [ $# -eq 2 ] || die_value "usage: $0 retry <tries> <backoff> install <prg>"; what="Installing" ;;
    log)     [ $# -eq 2 ] || die_value "usage: $0 retry <tries> <backoff> log <name>"; what="Creating the device log" ;;
    *)       die_value "usage: $0 retry <tries> <backoff> [detect | install <prg> | log <name>]" ;;
  esac

  n=1
  while :; do
    status=0
    "$0" "$@" || status=$?
    case $status in
      2|3) ;;
      *)   exit "$status" ;;
    esac
    if [ "$n" -ge "$tries" ]; then
      if [ "$tries" -eq 1 ]; then
        say "$what failed; not tried again (TRIES=1)."
      else
        say "$what failed $tries times; giving up."
      fi
      exit "$status"
    fi
    say "$what failed (attempt $n of $tries); trying again in ${gap}s."
    sleep "$gap"
    n=$((n + 1))
    # Doubled, but never past an hour, however many attempts are left.
    gap=$((gap * 2))
    [ "$gap" -le 3600 ] || gap=3600
  done
}

case ${1:-} in
  detect)  cmd_detect ;;
  install) [ $# -eq 2 ] || die "usage: $0 install <prg>"; cmd_install "$2" ;;
  log)     [ $# -eq 2 ] || die "usage: $0 log <name>"; cmd_log "$2" ;;
  wait)    [ $# -ge 2 ] && [ $# -le 3 ] || die "usage: $0 wait <spec> [interval]"
           cmd_wait "$2" "${3:-}" ;;
  retry)   [ $# -ge 3 ] || die_value "usage: $0 retry <tries> <backoff> [detect | install <prg> | log <name>]"
           shift; cmd_retry "$@" ;;
  *)       die "usage: $0 detect | install <prg> | log <name> | wait <spec> [interval] | retry <tries> <backoff> ..." ;;
esac
