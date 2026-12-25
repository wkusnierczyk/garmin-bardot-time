# Adapted from Matrix Time's (wkusnierczyk/garmin-matrix-time): build, sim, run, test,
# sideload, export, the checks, clean and help, for the two editions and the development build. Its release
# tooling, check-release and test-release, came with CI (#11), from Heartrate Time's.

# ================= CONFIGURATION =================
# Path to the Connect IQ SDK 'bin' folder.
# Resolved from the SDK manager's own pointer, so it follows whatever SDK is
# currently selected and needs no edit when the SDK is updated.
#   ~/Library/Application Support/Garmin/ConnectIQ/current-sdk.cfg
# macOS only. On another platform, pass CIQ_HOME or SDK_BIN explicitly.
# Override for CI or a pinned build:  make build SDK_BIN=/path/to/sdk/bin
## The SDK manager's directory: SDK_BIN's default, and the device definitions sideload and icons read
CIQ_HOME ?= $(HOME)/Library/Application Support/Garmin/ConnectIQ
# Trailing slashes are stripped in the shell: the file's format is not guaranteed,
# and make's own text functions split on whitespace, which the macOS path contains.
## The Connect IQ SDK's bin directory, for every target that runs the SDK locally
SDK_BIN  ?= $(shell sed -e 's:/*$$::' "$(CIQ_HOME)/current-sdk.cfg" 2>/dev/null)/bin

# The developer key; pass DEV_KEY= to use another. The default is relative to the main
# checkout, found through git's common directory, which is the main checkout's .git from
# any worktree, where a plain ../ would point inside the repository.
# Without git it is ../ from here. KEY expands a leading ~/ in make, since zsh leaves the
# ~ of DEV_KEY=~/... unexpanded and the path is quoted from here on.
MAIN_CHECKOUT := $(shell d=$$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) && dirname "$$d")
## The developer key every local build signs with
DEV_KEY ?= $(if $(MAIN_CHECKOUT),$(MAIN_CHECKOUT),.)/../garmin-keys/developer_key
KEY := $(patsubst ~/%,$(HOME)/%,$(DEV_KEY))

# The device to simulate (must match one in the manifest): the epix Pro (Gen 2) 47 mm, one of
# the two watches the development build is worn on.
## The product to build for, one of the manifest's
DEVICE ?= epix2pro47mm

# Which build to make: lite, the free edition; premium, the paid one; or dev, the
# development build, which is both with a switch between them, and is never released. One
# source tree builds all three. EDITION picks the jungle list, the manifest -- and so the
# application id -- and the output names, so none overwrites another. dev is the default,
# so a slip never builds a store edition: whatever makes one names it, and export refuses dev.
#
# The edition jungle comes LAST in the list, always. It appends its exclusion to
# base.excludeAnnotations; a jungle layered after it that replaced the list would
# silently drop it. See monkey.jungle.
#
# Taken from the command line only: EDITION is a plausible name for an environment
# variable, and one exported in the shell would otherwise silently build another app.
# Its origin is "environment", or "environment override" under make -e.
## dev, the development build; lite, the free edition; or premium, the paid one
EDITION ?= dev
ifneq ($(findstring environment,$(origin EDITION)),)
  $(warning EDITION=$(EDITION) from the environment is ignored and dev is built; pass it as make <target> EDITION=lite)
  override EDITION := dev
endif
# The development build alone keeps a device log (DEVICE_LOG): a store edition writes no line.
override LOGS :=
ifeq ($(EDITION),lite)
  MANIFEST := manifest.xml
  APP := BarDotTime
else ifeq ($(EDITION),premium)
  MANIFEST := manifest-premium.xml
  APP := BarDotTimePremium
else ifeq ($(EDITION),dev)
  MANIFEST := manifest-dev.xml
  APP := BarDotTimeDev
  override LOGS := 1
else
  $(error EDITION must be dev, lite or premium, not "$(EDITION)")
endif
JUNGLES := monkey.jungle;$(EDITION).jungle

# Output filename
OUTPUT := $(APP).prg

# RELEASE=1 builds the .prg the way "make export" builds the bundle: -r, no debug
# information. Only a release build can be compared byte for byte -- a debug build
# embeds the absolute build path and line numbers -- which is what "make check-lite"
# does with it. Empty, the default, keeps the debug symbols the simulator and the
# profiler use.
## Non-empty builds the .prg without debug information, as export does
RELEASE ?=

# The store bundle "make export" produces: one signed package covering every
# product in the edition's manifest, not one device's binary. Written under export/,
# which "make clean" already removes -- it is an upload artefact, not a build tree.
EXPORT_DIR := export

# The bundle's name carries the edition's version, read from its manifest:
# export/BarDotTime-0.1.0.iq. No "v": that is the tag's spelling, and an export reads the
# manifest, often on a commit no tag names. Recursive, so the manifest is read only when
# export asks for the name.
#
# Only MAJOR.MINOR.PATCH is taken. The name goes unquoted into rm and mv, so a version such
# as "0.1.0 beta" would otherwise split into two arguments. The manifest is flattened to one
# line first, so an <iq:application> start tag rewrapped across lines still reads. Then
# every such start tag is taken, and a version is given only when there is exactly one and
# it carries MAJOR.MINOR.PATCH. Anything else reads as no version, which export refuses
# before any command sees the name.
#
# override, so that nothing on the command line or in the environment (make -e) can replace
# it: the manifest is the one record of the version, and recipes splice this value into the
# shell, which is safe only because the sed lets nothing but digits and dots through.
override APP_VERSION = $(shell tr '\n\r\t' '   ' < "$(MANIFEST)" \
  | grep -oE '<iq:application[[:space:]][^>]*>' \
  | awk '{ tag = $$0 } END { if (NR == 1) print tag }' \
  | sed -nE 's/.*[[:space:]]version="((0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*))".*/\1/p')
EXPORT = $(EXPORT_DIR)/$(APP)-$(APP_VERSION).iq

# The release "make check-release" checks, as x.y.z. From the command line only, like
# EDITION: VERSION is a likely name for an environment variable, and a stale one would
# be checked in place of the release meant.
## The release check-release checks: x.y.z, without the tag's v
VERSION ?=
ifneq ($(findstring environment,$(origin VERSION)),)
  override VERSION :=
endif

# monkeyc names the .prg files inside a bundle after the bundle itself, and the bundle's
# manifest lists each product by that name: -o export/BarDotTime-0.1.0.iq would pack
# BarDotTime-0.1.0.prg (wkusnierczyk/garmin-matrix-time#221). So the bundle is built as
# <app>.iq here and moved to its versioned name after, which keeps the inner names
# <app>.prg. One directory per edition, so two exports cannot clear each other's staged
# bundle.
EXPORT_STAGE = $(EXPORT_DIR)/.stage/$(APP)

# The products "make check-lite" and "make check-premium" compare the store builds on. One is
# enough to catch a file on the wrong path; CI passes one product per device family
# (tools/ci-devices.py). "make check-store" reads the strings of the same products' builds.
## The products check-lite, check-premium and check-store build
DEVICES ?= $(DEVICE)

# "make sideload" does not give up on a watch that is slow to show up
# (wkusnierczyk/garmin-matrix-time#254). A watch just plugged in or restarted can take
# tens of seconds to offer MTP: it is first absent from the USB bus, then present as
# Garmin 091e:0003 rather than its MTP id, and the first MTP access once it answers can
# still fail.
#
# WAIT is how long it looks for a watch before giving up, 300 s by default and at
# most 3600, and it can run up to 5 s over (tools/sideload.sh, cmd_wait); WAIT=0
# (or empty, or no) skips the wait and goes straight to the detection, which still
# retries (TRIES=1 as well looks once). WAIT=1 is "yes" rather than one second, the
# script's own 300 s; tools/sideload.sh carries the spelling. EVERY is the gap between
# one look and the next, at most 600 s: a look is a single mtp-detect, which answers
# in well under a second, and 5 s finds the watch soon after it appears. TRIES is how many times
# detection, installation and the device log are attempted while they fail in a way another
# attempt may not (no watch answered, or a read or transfer that failed), at most 20;
# BACKOFF is the gap before the second attempt, at most 600 s, doubled after each
# failure: 5, 10, 20, 40 and 80 s by default. A build that fails is not retried.
## How long sideload waits for a watch: 1 for 300 s, 0 for no wait, or a number of seconds
WAIT ?= 300
## Seconds between sideload's looks for a watch
EVERY ?= 5
## Attempts at detecting the watch, at installing, and at creating the device log
TRIES ?= 6
## Seconds sideload waits before its second attempt, doubled after each failure
BACKOFF ?= 5

# The device log make sideload creates on the watch, GARMIN/Apps/LOGS/<prg name>.TXT: a
# sideloaded app's System.println lines reach it only if it exists, and nothing on the
# watch creates it. For the development build alone: it writes what it measures there, and
# the store editions write nothing.
DEVICE_LOG := $(APP).TXT

# Where make sideload keeps a copy of each .prg it sends, with its .prg.debug.xml, the map
# that turns the addresses in a crash log on the watch back into lines of source. Named by
# the commit the build was stamped with, as its About page shows it (STAMP), and the product:
# read from the stamp, since the tree may have changed while make waited for the watch. Under
# .dev, which is never committed.
SIDELOADS := .dev/sideloads
GIT := git -c safe.directory="$(CURDIR)"

# The settings' About page shows the version installed on the watch and the commit it was built
# from (#8), and an app can read neither for itself: Connect IQ has no call for its version, and
# the manifest's never reaches the .prg. So every build first writes both into a string
# resource, STAMP, whose directory each edition's jungle puts last on its resource path, so
# that it replaces the Unknown fallbacks in resources/strings. From Matrix Time's
# (wkusnierczyk/garmin-matrix-time#181), one directory per edition, since their versions differ.
#
# The commit is the first seven hex digits of HEAD, cut rather than git's --short, whose length
# grows with the repository, with -dirty after it when the tree differs from that commit. Only
# a checkout of this repository counts, one whose top is this directory (an empty prefix): a
# source archive unpacked inside another repository would be stamped with that one's commit. The
# commit rather than the day, so that a build is a function of its commit. APP_COMMIT can be
# given on the command line, for a build in a copy with no .git (make check-lite); so a recipe
# reads it from its environment and checks its shape with case, which matches the whole
# value. APP_VERSION can be spliced in: it is override, and only ever digits and dots.
#
# The stamp is written beside its place and renamed into it, so that two builds run in
# parallel never read a half-written one.
STAMP := $(EDITION)/resources-stamp/strings/stamp.xml
APP_COMMIT := $(shell test -z "$$($(GIT) rev-parse --show-prefix 2>/dev/null)" || exit 0; \
  commit=$$($(GIT) rev-parse HEAD 2>/dev/null | cut -c1-7); \
  test -z "$$commit" || { test -z "$$($(GIT) status --porcelain 2>/dev/null)" && echo "$$commit" || \
  echo "$$commit-dirty"; })
export APP_COMMIT
# Spelt out: a range such as [a-f] matches capitals too in some locales, macOS's among them.
HEXDIGIT := [0123456789abcdef]
HEX := $(HEXDIGIT)$(HEXDIGIT)$(HEXDIGIT)$(HEXDIGIT)$(HEXDIGIT)$(HEXDIGIT)$(HEXDIGIT)
define stamp
@test -n "$(APP_VERSION)" || { echo "No MAJOR.MINOR.PATCH application version found in $(MANIFEST)."; exit 1; }
@test -n "$$APP_COMMIT" || { echo "No git commit to stamp into the About page: build from a git checkout, or pass APP_COMMIT."; exit 1; }
@case "$$APP_COMMIT" in $(HEX) | $(HEX)-dirty) ;; *) \
  printf 'APP_COMMIT must be seven hex digits, with -dirty or not, not "%s".\n' "$$APP_COMMIT"; exit 1 ;; esac
@mkdir -p $(dir $(STAMP)) && printf '%s\n' \
  '<!-- Written by make before every build; see STAMP in the Makefile. -->' \
  '<resources>' \
  '    <string id="AppVersion">$(APP_VERSION)</string>' \
  "    <string id=\"AppCommit\">$$APP_COMMIT</string>" \
  '</resources>' > $(STAMP).$$$$ && mv -f $(STAMP).$$$$ $(STAMP)
endef

# TCP port the Connect IQ simulator listens on. Probing the port reports that the
# simulator is accepting connections, which is what monkeydo needs -- the app being
# launched is not enough, since "open -a" returns long before the port is up.
# Fixed rather than overridable: monkeydo takes no port argument and always connects
# to the simulator's own default, so a different port here could only make the probe
# watch something monkeydo never uses.
override SIM_PORT := 1234
# =================================================

# Commands
MONKEYC := "$(SDK_BIN)/monkeyc"
MONKEYDO := "$(SDK_BIN)/monkeydo"
CONNECTIQ := "$(SDK_BIN)/connectiq"

# The sub-make sideload runs, held at one remove on purpose. make executes a
# recipe line that literally contains "$$(MAKE)" even under -n, so spelling it
# directly there would make "make -n sideload" detect the watch and transfer to
# it -- a dry run with a side effect on hardware. Behind a variable the line is
# only printed, and the flags a sub-make needs still reach it through MAKEFLAGS,
# which is exported either way.
SUBMAKE := $(MAKE)

# Fail with a readable message rather than "No such file or directory".
# Checked inside the recipes rather than at parse time, so targets that need no
# SDK -- clean, help, and every check but check-lite -- still work on a machine without one.
# The test goes through the shell with the path quoted: make's own text functions
# split on whitespace, and the macOS path contains "Application Support".
define require_sdk
@test -x "$(SDK_BIN)/monkeyc" || { \
  if [ "$(SDK_BIN)" = "/bin" ]; then \
    echo "No SDK selected: \"$(CIQ_HOME)/current-sdk.cfg\" was not found or is empty."; \
  else \
    echo "Connect IQ SDK not found at \"$(SDK_BIN)\"."; \
  fi; \
  echo "Open the SDK manager and select an SDK, or override:"; \
  echo "  make $@ SDK_BIN=/path/to/sdk/bin"; \
  exit 1; }
endef

# Without a key monkeyc fails with "Unable to load private key" and its whole usage text.
define require_key
@test -f "$(KEY)" || { \
  echo "No developer key at \"$(KEY)\"."; \
  echo "Pass its path:  make $@ DEV_KEY=/path/to/developer_key"; \
  exit 1; }
endef

# Flags
# -w: warn, -y: private key, -d: device, -f: jungle file, -o: output
BUILD_FLAGS := $(if $(RELEASE),-r,) -w -y "$(KEY)" -d $(DEVICE) -f "$(JUNGLES)"
TEST_FLAGS := -w -y "$(KEY)" -d $(DEVICE) -f "$(JUNGLES)" --unit-test
# -e: package the app, -r: strip debug information. No -d: the package covers every
# product the edition's manifest names, which is the whole point of it. -r is the difference
# between this and build: the .prg keeps its debug symbols so the simulator and the
# profiler can say something useful, and the shipped bundle has no use for them.
EXPORT_FLAGS := -e -r -w -y "$(KEY)" -f "$(JUNGLES)"

.PHONY: all build sim run test sideload export check check-manifests check-lite check-premium \
        check-dev check-store test-check-dev test-sideload \
        check-release test-release check-tracked test-ci-devices version clean help check-help \
        fonts check-fonts design-pictures check-design-pictures test-design-pictures fonts-geometry always-on check-always-on test-always-on icons check-icons \
        test-graphics check-settings test-check-settings graphics check-graphics prove-graphics check-description test-listing

## The default: build [DEVICE EDITION RELEASE]
all: build

## Build the .prg for DEVICE and EDITION [DEVICE EDITION RELEASE DEV_KEY]
build:
	$(require_sdk)
	$(require_key)
	$(stamp)
	@echo "Building $(EDITION) for $(DEVICE)..."
	@$(MONKEYC) $(BUILD_FLAGS) -o "$(OUTPUT)"
	@echo "Build complete: $(OUTPUT)"

# monkeydo only pushes a .prg into a simulator that is already running, so both
# run and test depend on this target. It starts the simulator when the port is
# closed and waits, bounded, for it to accept connections. The launcher is checked
# separately from require_sdk, which only covers monkeyc: a partial SDK without
# connectiq would otherwise fail silently in the background and be reported, sixty
# seconds later, as a port that never opened.
## Start the simulator unless it is running
sim:
	$(require_sdk)
	@if nc -z 127.0.0.1 $(SIM_PORT) 2>/dev/null; then \
	  echo "Simulator already running."; \
	else \
	  test -x $(CONNECTIQ) || { \
	    echo "Simulator launcher not found at $(CONNECTIQ)."; \
	    echo "Open the SDK manager and select an SDK, or override:"; \
	    echo "  make $@ SDK_BIN=/path/to/sdk/bin"; \
	    exit 1; }; \
	  echo "Starting simulator..."; \
	  $(CONNECTIQ) & \
	  n=0; \
	  until nc -z 127.0.0.1 $(SIM_PORT) 2>/dev/null; do \
	    n=$$((n+1)); \
	    test $$n -lt 60 || { \
	      echo "Simulator did not open port $(SIM_PORT) within $$n seconds."; \
	      echo "Start it by hand and retry:  $(CONNECTIQ)"; \
	      echo "If another program holds port $(SIM_PORT), free it first: monkeydo connects nowhere else."; \
	      exit 1; }; \
	    sleep 1; \
	  done; \
	  echo "Simulator ready."; \
	fi

# monkeydo does not return once the .prg is pushed. It spawns the SDK's own "shell",
# which stays attached for the life of the app session and relays the app's console
# output to this terminal, so the command sits in the foreground while the watch face
# runs. Announce that up front: there is no point at which the push can be observed
# to have finished.
## Build, start the simulator, load the face [DEVICE EDITION RELEASE]
run: build sim
	@echo "Loading $(OUTPUT) into simulator..."
	@echo "monkeydo then stays attached to relay the app's console output, so this"
	@echo "command does not return -- press Ctrl-C when you are done with the run."
	@$(MONKEYDO) "$(OUTPUT)" $(DEVICE)

# monkeydo's output is printed rather than piped straight into grep: piping hid
# every real failure behind a bare "Error 1" from grep matching nothing.
#
# Its exit status is not consulted, because it carries nothing: monkeydo exits 1 on a
# suite that passes every test and 1 on a suite that fails one, measured both ways on
# SDK 9.2.0 (Matrix Time). The summary line is the only signal there is, and it is
# unambiguous -- "PASSED (passed=N, failed=0, errors=0)" or "FAILED (...)" in the
# first column -- so the grep is anchored there rather than matching the word anywhere
# in the log, where a test name could supply it. It also asks for at least one test
# passed, so a suite that compiled to nothing does not pass as "passed=0". The output is printed with printf
# rather than echo, whose sh variant reads backslash escapes, both in macOS's /bin/sh and
# in dash: echo "a\cb" prints "a" and drops the rest, the summary line with it
# (wkusnierczyk/garmin-matrix-time#255).
## Run the unit tests in the simulator [DEVICE EDITION]
test: sim
	$(require_sdk)
	$(require_key)
	$(stamp)
	@echo "Running Unit Tests..."
	@$(MONKEYC) $(TEST_FLAGS) -o test_build.prg
	@echo "Loading tests into simulator..."
	@output=$$($(MONKEYDO) test_build.prg $(DEVICE) -t 2>&1); \
	  printf '%s\n' "$$output"; \
	  printf '%s\n' "$$output" | grep -qE '^PASSED \(passed=[1-9][0-9]*, failed=0, errors=0\)' || { \
	    echo "Unit tests did not report PASSED with at least one test run."; exit 1; }

# Sideloading goes over MTP rather than mass storage. macOS does not mount MTP
# devices as volumes, and the epix Pro (Gen 2) presents nothing macOS will mount:
# with the watch attached, /Volumes stays empty and the watch answers as MTP. The
# transfer therefore needs libmtp ("brew install libmtp"); tools/sideload.sh says so
# if it is missing, and carries the rest of the detail.
#
# The device is read off the watch rather than assumed, because a .prg built for
# another product installs without complaint and only fails once the watch tries
# to run it. DEVICE is therefore resolved from the watch by default. An explicit
# DEVICE -- on the command line or in the environment, which "origin" separates
# from this file's own default -- is honoured but checked against the watch, so a
# mismatch is reported rather than silently overridden either way. A watch this
# face does not support is caught here too, against the manifest, rather than
# left to surface as a compiler error about an unknown product.
#
# An explicit DEVICE is also the way out when detection cannot answer -- a watch
# whose device definition is not downloaded, say. That is why the script separates
# "no watch answered" (exit 2) from "something went wrong" (exit 1): the first is
# fatal whatever DEVICE says, since there is nothing to install to, while the
# second is exactly what naming the device is for.
#
# The wait is a separate call ahead of all that, and unconditional: with WAIT=0
# the script returns without looking at anything or printing anything.
#
# Detection, installation and the device log each go through "tools/sideload.sh retry",
# which runs them again, with the backoff, while they fail in a way another attempt may
# not: no watch answered (exit 2), or the watch answered and then a read or a transfer
# failed (exit 3). Exit 1 is not retried: it would fail the same way again. After the
# retries, 2 is fatal and 3 counts as 1, so an explicit DEVICE stands in for a watch that
# answers but cannot be identified. Any other status -- 4, a TRIES or BACKOFF that is not
# a number or is out of range -- is fatal, and the two are checked before the wait, so a
# mistyped one is refused at once. The build sits between detection and installation
# and is not retried: a compiler error does not go away on a second try.
#
# build is reached through a sub-make (SUBMAKE, see above) rather than named as a
# prerequisite: the device has to be known before the binary is compiled, and a
# prerequisite would have built for the default DEVICE before the watch was ever
# consulted.
#
# Once installed, the .prg and its .prg.debug.xml are kept as sent (SIDELOADS), and the
# development build's device log is created on the watch when it is not there (DEVICE_LOG). Every failure of
# the log step after its file was sent is exit 1, never retried, since a retry would find
# the file it had just sent and pass without the check. The face is installed by then, so
# a failure says so.
## Build for the plugged-in watch, install it, keep a copy, create the development build's device log [DEVICE EDITION RELEASE DEV_KEY WAIT EVERY TRIES BACKOFF CIQ_HOME]
sideload:
	$(require_sdk)
	$(require_key)
	@tools/sideload.sh retry "$(TRIES)" "$(BACKOFF)" && tools/sideload.sh wait "$(WAIT)" "$(EVERY)" || exit 1
	@watch=$$(CIQ_HOME="$(CIQ_HOME)" tools/sideload.sh retry "$(TRIES)" "$(BACKOFF)" detect) && rc=0 || rc=$$?; \
	if [ $$rc -eq 1 ] || [ $$rc -eq 3 ]; then \
	  test "$(origin DEVICE)" != "file" || exit 1; \
	  watch=$(DEVICE); \
	  echo "Building for DEVICE=$$watch as asked; the watch could not confirm it."; \
	elif [ $$rc -ne 0 ]; then \
	  exit 1; \
	else \
	  if [ "$(origin DEVICE)" != "file" ] && [ "$$watch" != "$(DEVICE)" ]; then \
	    echo "DEVICE=$(DEVICE) was asked for, but the watch is a $$watch."; \
	    echo "A .prg built for another product fails on the watch rather than at"; \
	    echo "install time, so this is refused. Drop DEVICE to build for the watch."; \
	    exit 1; \
	  fi; \
	  echo "Watch detected: $$watch"; \
	fi; \
	grep -q '<iq:product id="'"$$watch"'"/>' $(MANIFEST) || { \
	  echo "The watch is a $$watch, which this face does not support:"; \
	  echo "$(MANIFEST) lists no <iq:product> for it, so there is nothing to build."; \
	  echo "docs/devices.md lists the watches it runs on, and why."; \
	  exit 1; }; \
	$(SUBMAKE) --no-print-directory build DEVICE=$$watch && \
	tools/sideload.sh retry "$(TRIES)" "$(BACKOFF)" install "$(OUTPUT)" || exit 1; \
	commit=$$(sed -n 's:.*"AppCommit">\([^<]*\)<.*:\1:p' $(STAMP)); \
	kept=$(SIDELOADS)/$(APP)-$$commit-$$watch; mkdir -p $(SIDELOADS) && \
	  cp "$(OUTPUT)" "$$kept.prg" && \
	  { test ! -f "$(OUTPUT).debug.xml" || cp "$(OUTPUT).debug.xml" "$$kept.prg.debug.xml"; } && \
	  echo "Kept as sent: $$kept.prg, with its map of crash addresses, if the build wrote one." || { \
	  echo "$(OUTPUT) is installed, but the copy kept for crash analysis could not be written to $(SIDELOADS)."; exit 1; }; \
	test -z "$(LOGS)" || tools/sideload.sh retry "$(TRIES)" "$(BACKOFF)" log "$(DEVICE_LOG)" || { \
	  echo "$(OUTPUT) is installed, but its device log $(DEVICE_LOG) was not created (above)."; exit 1; }

# The store bundle. "export" is also a GNU make directive, but only when what
# follows on the line is a variable name or an assignment; with a colon it is an
# ordinary rule, and has been since 3.81, the make macOS ships. Do not rename it
# on that suspicion.
#
# This is the one build whose output is uploaded, and the only one that compiles
# every product rather than one, so it is also where a device that breaks the
# packaging step shows up. The manifests are checked first: their pinned ids are what
# keeps one edition's bundle from being built under the other's listing.
#
# monkeyc prints one progress line per device, "<n> OUT OF <total> DEVICES BUILT",
# with the counter left-aligned, so the whole line jogs right as n gains a digit.
# Pad n to the width of the total and the column stands still. Three things the
# filter must not break, hence its shape:
#
#   - monkeyc's exit status. A pipeline reports its LAST command's status, so a
#     plain "monkeyc | awk" would report awk's and make every failed export look
#     successful. "set -o pipefail" is not portable to every shell make might run
#     a recipe under, so the status crosses the pipe as a sentinel that awk
#     strips and exits with. It is matched where it ends a line, followed by
#     digits only, not only at the start: when monkeyc's last line of output has
#     no newline, the sentinel joins it, and awk strips it, takes the status after
#     it, and handles what comes before it as any other line. Only a sentinel on
#     the last line counts, since every line clears the status. No sentinel at
#     all, as when the shell running monkeyc is killed before it prints one, fails
#     the export rather than reading as status 0 (wkusnierczyk/garmin-matrix-time#255);
#   - stderr, which stays out of the pipe entirely. Only stdout carries the
#     progress lines, so a compiler error reaches the terminal unfiltered. It is
#     kept in a file and printed when monkeyc ends, to be read for one warning first:
#     a launcher icon that is not the size the product asks for, which monkeyc only
#     scales. make check-icons catches that where the device definitions are, but CI's
#     checks run where they are not, and an export always has them;
#   - live output. The counter is the only sign the build is moving, so awk
#     flushes per line rather than holding them until the end.
#
# Any line the pattern does not match passes through untouched: BUILD SUCCESSFUL,
# warnings, errors, and whatever monkeyc adds next.
#
# awk takes EXPORT_STATUS as part of a regular expression, so it must contain no
# regular-expression metacharacters: letters, digits, "_" and ":" only.
EXPORT_STATUS := __monkeyc_status__:

# The development build goes to no store, so EDITION's default is refused, before anything is
# built or removed: an export names its edition.
## Build the signed .iq store bundle of EDITION, lite or premium [EDITION DEV_KEY]
export: check-manifests
	@test "$(EDITION)" != dev || { \
	  echo "The development build is never exported: it has no store listing. Name an edition:"; \
	  echo "  make export EDITION=lite"; echo "  make export EDITION=premium"; exit 1; }
	@test -n "$(APP_VERSION)" || { echo "No MAJOR.MINOR.PATCH application version found in $(MANIFEST)."; exit 1; }
	@rm -f $(EXPORT)
	$(require_sdk)
	$(require_key)
	$(stamp)
	@echo "Exporting $(EXPORT) for every product in $(MANIFEST)..."
	@rm -rf "$(EXPORT_STAGE)" && mkdir -p "$(EXPORT_STAGE)"
	@{ $(MONKEYC) $(EXPORT_FLAGS) -o "$(EXPORT_STAGE)/$(APP).iq" 2>"$(EXPORT_STAGE)/stderr"; echo "$(EXPORT_STATUS)$$?"; } | awk -v s='$(EXPORT_STATUS)' '\
	  { status = "" } \
	  match($$0, s "[0-9]+$$") { status = substr($$0, RSTART + length(s)); if (RSTART == 1) next; \
	    $$0 = substr($$0, 1, RSTART - 1) } \
	  $$0 ~ /^[0-9]+ OUT OF [0-9]+ DEVICES BUILT$$/ { \
	    printf "%*d OUT OF %s DEVICES BUILT\n", length($$4), $$1, $$4; fflush(); next } \
	  { print; fflush() } \
	  END { if (status == "") { print "monkeyc reported no exit status." > "/dev/stderr"; exit 1 } \
	    exit status }'; status=$$?; cat "$(EXPORT_STAGE)/stderr" >&2; test $$status -eq 0 || exit $$status; \
	  if grep -qi 'launcher icon' "$(EXPORT_STAGE)/stderr"; then \
	    echo "A launcher icon is not the size its product asks for (above): run make icons."; exit 1; fi
	@mkdir -p $(dir $(EXPORT)) && mv "$(EXPORT_STAGE)/$(APP).iq" $(EXPORT)
	@echo "Export complete: $(EXPORT)"

## Run the consistency checks, which need no SDK: the manifests, the fonts, the designs' pictures, always-on's picture and the pixels it lights, the launcher icons, what those checks refuse, the fonts' spacing, the icons' drawing, the pictures of the store and the page, the store's description, what those two checks refuse, the settings, the development build kept out of the store ones, sideload's device log step, the release check's refusals, CI's device set, no tracked build output, and the help
check: check-manifests check-fonts check-design-pictures test-design-pictures check-always-on check-icons test-graphics test-always-on check-graphics check-description test-listing check-settings test-check-settings check-dev test-check-dev test-sideload test-release test-ci-devices check-tracked check-help

# The time's digits are bitmap fonts of our own, one per design and resolution, in
# resources-<shape>-<W>x<H>/fonts/ (design/rendering.md). tools/make-fonts.py draws them from
# design/geometry.json, which tools/export-geometry.py exports from the mock. Drawing needs
# Pillow, and check-fonts the version the fonts were drawn with, since it compares pixels: the
# one garmin-graphics-generator's environment has (as Cateye Time's artwork).
GRAPHICS_PILLOW_VERSION := 11.3.0
## garmin-graphics-generator's virtual environment, which draws the fonts and the icons
GRAPHICS_VENV ?= $(HOME)/.local/share/venvs/garmin-graphics-generator
## The Python the fonts and the icons are drawn with: GRAPHICS_VENV's, else python3
GRAPHICS_PYTHON ?= $(shell test -x "$(GRAPHICS_VENV)/bin/python" && printf '%s' "$(GRAPHICS_VENV)/bin/python" || echo python3)

define require_pillow
@have=$$("$(GRAPHICS_PYTHON)" -c 'import PIL; print(PIL.__version__)' 2>/dev/null); \
  test "$$have" = "$(GRAPHICS_PILLOW_VERSION)" || { \
  echo "make $@ needs Pillow $(GRAPHICS_PILLOW_VERSION); $(GRAPHICS_PYTHON) has $${have:-none}."; \
  echo "Install it there (pip install -r tools/requirements.txt), or name another Python with GRAPHICS_PYTHON."; exit 1; }
endef

## Draw the digits' fonts for every resolution, from design/geometry.json [GRAPHICS_PYTHON]
fonts:
	$(require_pillow)
	@echo "Drawing the fonts..."
	@"$(GRAPHICS_PYTHON)" tools/make-fonts.py

## Check that the fonts are what tools/make-fonts.py draws [GRAPHICS_PYTHON]
check-fonts:
	$(require_pillow)
	@echo "Checking the fonts..."
	@"$(GRAPHICS_PYTHON)" tools/make-fonts.py --check

# The pictures in the list of the designs on the watch (source/DesignList.mc): a 9 in each, per screen, in
# resources-<shape>-<W>x<H>/drawables/, from the same geometry as the fonts. The size is what the menu gives
# an icon, which the check reads from the SDK's device definitions, and leaves out where they are not (CI).
## Draw the designs' pictures for the list on the watch, for every resolution, from design/geometry.json [GRAPHICS_PYTHON]
design-pictures:
	$(require_pillow)
	@echo "Drawing the designs' pictures..."
	@"$(GRAPHICS_PYTHON)" tools/design-pictures.py

## Check that the designs' pictures are what tools/design-pictures.py draws, and fit the watches' menus [GRAPHICS_PYTHON CIQ_HOME]
check-design-pictures:
	$(require_pillow)
	@echo "Checking the designs' pictures..."
	@"$(GRAPHICS_PYTHON)" tools/design-pictures.py --check --devices "$(CIQ_HOME)/Devices"

## Test how the designs' pictures are drawn, and what check-design-pictures refuses, on made-up trees [GRAPHICS_PYTHON]
test-design-pictures:
	$(require_pillow)
	@echo "Testing the designs' pictures..."
	@"$(GRAPHICS_PYTHON)" tools/test-design-pictures.py

# Always-on's mesh (source/Mesh.mc): the picture of black and clear pixels laid over the digits, and
# the count of what is left lit, every minute of a day, against the limits that turn an AMOLED
# screen off. The count reads the committed fonts and picture, so it runs whenever either changes.
## Draw always-on's picture, laid over the digits [GRAPHICS_PYTHON]
always-on:
	$(require_pillow)
	@echo "Drawing always-on's picture..."
	@"$(GRAPHICS_PYTHON)" tools/always-on.py

## Check always-on's picture, and count the pixels it leaves lit in a day on every AMOLED screen [GRAPHICS_PYTHON]
check-always-on:
	$(require_pillow)
	@echo "Counting the pixels always-on lights..."
	@"$(GRAPHICS_PYTHON)" tools/always-on.py --check

## Test the count, and what check-always-on refuses, on made-up trees [GRAPHICS_PYTHON]
test-always-on:
	$(require_pillow)
	@echo "Testing the count of always-on's pixels..."
	@"$(GRAPHICS_PYTHON)" tools/test-always-on.py

# Not part of check: it needs Google Chrome (the environment's CHROME names another binary),
# whose canvas measures the ink the mock spaces dots by.
## Export the digits' geometry from the mock to design/geometry.json; then make fonts
fonts-geometry:
	@echo "Exporting the geometry from the mock..."
	@python3 tools/export-geometry.py

# The launcher icons, one per size the products ask for. The size is per product, not per
# screen, so monkey.jungle maps each product to its resources-icon-<size>/. All of it is written
# by garmin-graphics-generator's icons command, from the sizes in the SDK's device definitions and
# the drawing in tools/launcher_icon.py: the icons, the fallback resources/drawables/launcher_icon.png
# (the largest size), the block between the markers in monkey.jungle, and the table in
# docs/devices.md after the sentence in ICONS_TABLE.
#
# Those are Lite's. Premium's have a star, and the same command draws them too, with the renderer in
# premium/tools/launcher_icon.py: into premium/resources-icon-<size>/, mapped in premium.jungle, whose
# line for a product comes after monkey.jungle's and wins. There is no fallback of Premium's: a product
# without a line fails the check. The development build has Lite's icons, by monkey.jungle's lines.
#
# Its check needs no SDK: it compares the mapping with the device definitions where they are, and
# skips that where they are not (CI). It looks at sizes, not pixels, so the renderer's own check
# follows. The tool runs in GRAPHICS_PYTHON, whose Pillow draws the fonts too; 0.8.1 is the first
# release that writes the renderer into the jungle's "Regenerate with:" line, so every machine
# writes that line alike.
GRAPHICS_TOOL_VERSION := 0.8.1
ICONS_TOOL = "$(GRAPHICS_PYTHON)" -c 'import sys; from garmin_graphics_generator.cli import main; \
  sys.argv[0] = "garmin-graphics-generator"; sys.exit(main())'
# Where the definitions are, so that CIQ_HOME serves here too. The tool leaves it out of the
# command it records in monkey.jungle, so no machine's path is ever written there.
ICONS_DEVICES = -d "$(CIQ_HOME)/Devices"
PREMIUM_ICONS := --manifest manifest-premium.xml --jungle premium.jungle --icon-root premium --no-fallback-icon
ICONS_TABLE := --readme docs/devices.md --readme-anchor 'Each product gets the launcher icon its device asks for'

define require_icons_tool
@have=$$("$(GRAPHICS_PYTHON)" -c 'from importlib.metadata import version; print(version("garmin-graphics-generator"))' 2>/dev/null); \
  test "$$have" = "$(GRAPHICS_TOOL_VERSION)" || { \
  echo "make $@ needs garmin-graphics-generator $(GRAPHICS_TOOL_VERSION); $(GRAPHICS_PYTHON) has $${have:-none}."; \
  echo "Install it there:"; \
  echo "  pip install --no-deps git+https://github.com/wkusnierczyk/garmin-graphics-generator@v$(GRAPHICS_TOOL_VERSION)"; \
  echo "or name another Python with GRAPHICS_PYTHON."; exit 1; }
endef

## Draw both editions' launcher icons, and write their mappings and docs/devices.md's table, from the SDK's device definitions [GRAPHICS_PYTHON CIQ_HOME]
icons:
	$(require_pillow)
	$(require_icons_tool)
	@echo "Drawing the launcher icons..."
	@$(ICONS_TOOL) icons $(ICONS_DEVICES) -R tools/launcher_icon.py $(ICONS_TABLE)
	@echo "Drawing Premium's..."
	@$(ICONS_TOOL) icons $(ICONS_DEVICES) -R premium/tools/launcher_icon.py $(PREMIUM_ICONS)

## Check both editions' launcher icons, their mappings and docs/devices.md's table [GRAPHICS_PYTHON CIQ_HOME]
check-icons:
	$(require_pillow)
	$(require_icons_tool)
	@echo "Checking the launcher icons..."
	@$(ICONS_TOOL) icons $(ICONS_DEVICES) $(ICONS_TABLE) --check
	@"$(GRAPHICS_PYTHON)" tools/launcher_icon.py check
	@echo "Checking Premium's..."
	@$(ICONS_TOOL) icons $(ICONS_DEVICES) $(PREMIUM_ICONS) --check
	@"$(GRAPHICS_PYTHON)" premium/tools/launcher_icon.py check

# check-fonts and check-icons pass on the repository, so nothing there shows that they would
# fail: this runs them on made-up trees with fonts left over from a dropped screen, and with
# icons that are transparent. It also tests the fonts' spacing, and the
# drawing of the two editions' icons: colours, shapes and spacing at every size. Needs Pillow; no SDK.
## Test what check-fonts and check-icons refuse, on made-up trees, the fonts' spacing and the icons' drawing [GRAPHICS_PYTHON]
test-graphics:
	$(require_pillow)
	@echo "Testing the checks of the fonts and the icons, the fonts' spacing and the icons' drawing..."
	@"$(GRAPHICS_PYTHON)" tools/test-graphics.py

# The pictures of the store's listing, the README and the product page (#13), and docs/digits.js, which
# the page's clock is drawn from. tools/make-graphics.py draws the watch's screen from the committed fonts,
# as source/Face.mc and Layout.mc do (tools/watch_screen.py), so run graphics after a change of the face, and
# look at them; check-graphics says when it is due. Drawing needs the SDK's pictures of the watches, from
# its device definitions; the check does without where there are none (CI). It needs uv's uvx too, and the
# network the first time, for Premium's hero, which garmin-hero-generator makes; the check never does.
## Draw the pictures of the store, the README and the product page, from the committed fonts [GRAPHICS_PYTHON CIQ_HOME]
graphics:
	$(require_pillow)
	@echo "Drawing the pictures..."
	@"$(GRAPHICS_PYTHON)" tools/make-graphics.py --devices "$(CIQ_HOME)/Devices"

## Check that the pictures are of the face as it is now, and within the store's limits [GRAPHICS_PYTHON CIQ_HOME]
check-graphics:
	$(require_pillow)
	@echo "Checking the pictures of the store and the page..."
	@"$(GRAPHICS_PYTHON)" tools/make-graphics.py --check --devices "$(CIQ_HOME)/Devices"

# Not part of check: it needs Docker, and the image CI builds and tests in, which is private and for amd64
# alone, so an arm64 machine runs it emulated, in some minutes. When all is the same it records the code it
# was so for, in tools/graphics-proof.json, and check-graphics asks for it again once that code changes. A new
# font needs graphics alone. It builds Lite and Premium, whatever EDITION says: tools/watch_screen.py names the
# edition of each sample.
## Compare samples of the drawn screens with the simulator's, in CI's image, and record it for check-graphics [GRAPHICS_PYTHON]
prove-graphics:
	$(require_pillow)
	$(require_icons_tool)
	@"$(GRAPHICS_PYTHON)" tools/make-graphics.py --prove \
	  "$$(sed -n 's/^ *image: *\([^ ]*\).*/\1/p' .github/workflows/build.yml | sort -u | head -1)" linux/amd64

## Check both editions' store descriptions: length and symbols, and that each names its designs, layouts, themes and other settings
check-description:
	@echo "Checking the store's descriptions..."
	@python3 tools/check-description.py

## Test what check-graphics and check-description refuse [GRAPHICS_PYTHON]
test-listing:
	$(require_pillow)
	@echo "Testing the checks of the pictures and of the store's descriptions..."
	@"$(GRAPHICS_PYTHON)" tools/test-listing.py

# manifest-premium.xml and manifest-dev.xml duplicate manifest.xml's product list, and
# everything else in it but the application id and version, and the development build's
# entry. dev.jungle duplicates premium.jungle's lines for each screen. Checked rather than
# generated: the duplicates are small, a generator would be one more step to forget before a
# commit, and a check cannot be forgotten. The ids are pinned in the script. Pure Python, no SDK.
## Check that the three manifests agree, and carry their own ids, and that dev.jungle has what premium.jungle has
check-manifests:
	@echo "Checking the manifests and the jungles against each other..."
	@python3 tools/check-manifests.py

# Each setting is written down four times: in source/utils/Options.mc, which the watch's menu is
# made from, on the phone's screen, among the properties with its default, and in the strings.
# One that is left out of any of them fails without a word, on that side alone. The list is the same
# in both editions; Lite locks Premium's settings, the last of it, and has their rows' texts alone.
# Pure Python, no SDK.
## Check that each edition's phone screen, defaults and watch's menu agree, that Lite locks Premium's settings, and the themes
check-settings:
	@echo "Checking the settings..."
	@python3 tools/check-settings.py

# Its refusals, one made-up mistake at a time, on a copy of the files it reads.
## Test the refusals of the settings check
test-check-settings:
	@echo "Testing the settings check..."
	@python3 tools/test-check-settings.py

# The invariants of the store builds: what is only Premium's or only the development
# build's must leave the Lite release build byte for byte what it was, and what is only the
# development build's, the Premium one. The script builds the edition twice per product, here
# and in a copy of the tree with those files deleted, and compares the release PRGs. Release,
# not debug, because a debug build embeds the build path.
define invariant
	$(require_sdk)
	$(require_key)
	@SDK_BIN="$(SDK_BIN)" DEV_KEY="$(KEY)" tools/check-edition-invariant.sh $(1) $(DEVICES)
endef

## Check that the files of Premium and of the development build leave the Lite build alone [DEVICES DEV_KEY]
check-lite:
	$(call invariant,lite)

## Check that the development build's files leave the Premium build alone [DEVICES DEV_KEY]
check-premium:
	$(call invariant,premium)

# tools/check-dev.py: nothing of the development build is in a store build. What a store
# build compiles names nothing of dev/ (check-dev, which needs no SDK, part of check), and the
# store builds themselves hold none of its strings and are not named as it is (check-store,
# which builds all three, for DEVICES, into bin/store/).
## Check that nothing a store build compiles is the development build's
check-dev:
	@echo "Checking that the store builds leave out the development build's code..."
	@python3 tools/check-dev.py

## Test the refusals of the development build's check
test-check-dev:
	@echo "Testing the development build's check..."
	@python3 tools/test-check-dev.py

## Build all three, and check that the store builds hold no string of the development build's [DEVICES DEV_KEY]
check-store:
	@mkdir -p bin/store
	@for device in $(DEVICES); do for edition in lite premium dev; do \
	  $(SUBMAKE) --no-print-directory build EDITION=$$edition RELEASE=1 DEVICE=$$device \
	    OUTPUT=bin/store/$$edition-$$device.prg || exit 1; done; done
	@python3 tools/check-dev.py --builds bin/store $(DEVICES)

# tools/sideload.sh log, which make sideload runs on the watch and nothing else exercises:
# the device log is created empty when absent, one that is there, in any case, is never
# sent again nor touched, and no failure after the send is retried. Played against stubs
# of the libmtp tools on a made-up listing, so no watch is reached. Needs sh, awk and
# perl; no SDK.
## Test the device log step of sideload against a made-up watch
test-sideload:
	@echo "Testing the device log step of sideload..."
	@python3 tools/test-sideload.py

# What release.yml checks before it builds anything, run here before the tag exists: both
# editions' manifests (manifest.xml, Lite's, and manifest-premium.xml, Premium's) are
# at exactly VERSION, CHANGELOG.md has a dated, non-empty section
# "## VERSION -- YYYY-MM-DD" outside any HTML comment or fenced code block, and
# store/lite/ and store/premium/ each have the description and VERSION's What's New. On success
# it prints the notes the draft release would get. Pure Python, no SDK. It does not check that the tag would be on main: the workflow
# does, when there is a tag.
## Check that VERSION (x.y.z, no v) can be tagged: both manifests, CHANGELOG.md and both editions' store texts [VERSION]
check-release:
	@test -n "$(VERSION)" || { echo "Name the release:  make check-release VERSION=x.y.z"; exit 1; }
	@python3 tools/release-notes.py "v$(VERSION)"

# tools/release-notes.py is the gate in front of the signed release, and release.yml runs
# on tags alone, so no pull request exercises it. Its refusals are tested here instead, on
# made-up trees. Pure Python, no SDK.
## Test the refusals of the release check, tools/release-notes.py
test-release:
	@echo "Testing the release check..."
	@python3 tools/test-release-notes.py

# tools/ci-devices.py gives CI its build set, one product per deviceFamily, and the build
# job builds that and nothing else, so a product it missed would never be compiled and the
# job would still pass. Tested on made-up manifests and device definitions. Pure Python,
# no SDK.
## Test CI's device set, tools/ci-devices.py, on made-up manifests
test-ci-devices:
	@echo "Testing CI's device set..."
	@python3 tools/test-ci-devices.py

# The edition's version as export reads it (APP_VERSION), so that CI names the bundle
# make export wrote with the same parser rather than a second one. Fails, on stderr,
# when the manifest gives no MAJOR.MINOR.PATCH version. Run it with -s.
## Print the edition's version, read from its manifest as export reads it [EDITION]
version:
	@test -n "$(APP_VERSION)" || { echo "No MAJOR.MINOR.PATCH application version found in $(MANIFEST)." >&2; exit 1; }
	@echo "$(APP_VERSION)"

# No package or build output is ever committed: a .prg or an .iq in the history is a
# binary built from some other commit, and a wheel or a .pyc is someone's local tooling.
# .gitignore keeps them out of a plain "git add"; this catches one added anyway
# ("git add -f"), staged or committed, since git ls-files reads the index. A pathspec
# such as '*.prg' matches in every directory. Needs git alone.
## Check that no package or build output is tracked: *.whl, *.pyc, *.prg, *.iq
check-tracked:
	@echo "Checking that no package or build output is tracked..."
	@tracked=$$($(GIT) ls-files -- '*.whl' '*.pyc' '*.prg' '*.iq') || exit 1; \
	test -z "$$tracked" || { \
	  echo "Tracked, and never to be committed:"; printf '%s\n' "$$tracked" | sed 's/^/  /'; \
	  echo "Take each out of the index, keeping the file:  git rm --cached <file>"; exit 1; }

## Remove every build output
clean:
	@rm -Rf BarDotTime.prg BarDotTimePremium.prg BarDotTimeDev.prg BarDotTime*-settings.json test_build* *.debug.xml bin/ deploy/ gen/ internal-mir/ external-mir/ export/ \
	  lite/resources-stamp premium/resources-stamp dev/resources-stamp
	@echo "Clean complete."

# The help is the "## " line above each target and each ?= variable, so a description
# cannot drift from what it describes; tools/make-help.py reads them out. make passes
# the variables' values in, since only make can resolve them -- SDK_BIN, for one, is
# read from the SDK manager. Needs no SDK: SDK_BIN without one is only a path that
# leads nowhere, which is said rather than tripping require_sdk.
## List the targets and the variables
help:
	@python3 tools/make-help.py Makefile \
	  $(foreach v,$(shell python3 tools/make-help.py Makefile --variables),'$(v)=$(subst ','\'',$($(v)))')
	@test -x "$(SDK_BIN)/monkeyc" || echo "No Connect IQ SDK at SDK_BIN: the targets that run the SDK locally need one."

# Fails on a target in .PHONY, or a ?= variable, with no "## " line above it.
## Check that every target and variable has help
check-help:
	@echo "Checking the help..."
	@python3 tools/make-help.py Makefile --check
