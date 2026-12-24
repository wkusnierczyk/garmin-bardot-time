#!/usr/bin/env bash
# The invariants of the store builds (wkusnierczyk/garmin-matrix-time#135): files that are only another
# build's must not change them.
#
#   tools/check-edition-invariant.sh lite|premium <product>...
#
# SDK_BIN, DEV_KEY and APP_COMMIT come from the environment; "make check-lite" and "make
# check-premium" pass them, and DEVICES as the product list.
#
# For each product, the edition is built twice as a release build: once from this tree, and
# once from a copy of it with every file deleted that is not the edition's: for Lite, Premium's and
# the development build's; for Premium, the development build's. The two PRGs must be
# identical. What that catches is such a file reaching the edition's build -- premium/
# on Lite's sourcePath or resourcePath, a Premium resource overriding a Lite one, a
# jungle change that leaks -- which nothing else would report, because the edition still
# compiles and still runs.
#
# Release builds, because only they are comparable: a debug build embeds the
# absolute build path and line numbers, so the copy would differ from the tree
# whatever it contained (wkusnierczyk/garmin-matrix-time#35, finding 4). The signature is deterministic for a given
# key, so both builds are signed with the same one.
#
# What this does NOT catch is a declaration in a shared file leaking into the wrong build, such as a
# (:premium) one into Lite: the copy has the same shared file and the same jungle, so both builds
# would leak alike. That is the jungle's exclusion, and the tests in source/tests/EditionTest.mc
# are what fails if it is dropped. The development build has no declaration in a shared
# file (tools/check-dev.py).
set -eu

# Every file the build reads that exists for Premium alone, and for the development build alone.
# Delete any of them and Lite must build exactly as before; delete the second and so must Premium. A
# new one outside premium/ or dev/ belongs on its list; a file no
# build reads, such as the store texts and images in store/premium/, does not.
PREMIUM_ONLY=(premium premium.jungle manifest-premium.xml)
DEV_ONLY=(dev dev.jungle manifest-dev.xml)

cd "$(dirname "$0")/.."

edition=${1:-}
case $edition in
    lite) others=("${PREMIUM_ONLY[@]}" "${DEV_ONLY[@]}") ;;
    premium) others=("${DEV_ONLY[@]}") ;;
    *) others=() ;;
esac
if [ $# -lt 2 ] || [ ${#others[@]} -eq 0 ]; then
    echo "usage: $0 lite|premium <product>..." >&2
    exit 2
fi
shift
: "${SDK_BIN:?SDK_BIN is not set; run this through \"make check-$edition\"}"
: "${DEV_KEY:?DEV_KEY is not set; run this through \"make check-$edition\"}"
# The commit both builds are stamped with: the copy has no .git to read one from.
: "${APP_COMMIT:?APP_COMMIT is not set; run this through \"make check-$edition\"}"

# Absolute, because the second build runs from the copy, where a relative key path
# would point somewhere else.
key="$(cd "$(dirname "$DEV_KEY")" && pwd)/$(basename "$DEV_KEY")"
test -f "$key" || { echo "Developer key not found: $DEV_KEY" >&2; exit 1; }

work=$(mktemp -d "${TMPDIR:-/tmp}/edition-invariant.XXXXXX")
trap 'rm -rf "$work"' EXIT

# The copy is what git would commit from here -- tracked files and new ones, as they
# are on disk, minus whatever .gitignore excludes -- not the whole directory, so
# build output, a developer key and .git itself stay behind. A tracked file deleted
# from disk is skipped rather than handed to tar, which would fail on it.
#
# safe.directory because in a CI container job the checkout belongs to another user,
# and git refuses to read a repository it does not own without being told to.
copy="$work/tree"
mkdir "$copy"
git -c safe.directory="$PWD" ls-files -z --cached --others --exclude-standard |
    while IFS= read -r -d '' f; do
        if [ -e "$f" ] || [ -L "$f" ]; then printf '%s\0' "$f"; fi
    done |
    tar --null -T - -cf - | tar -xf - -C "$copy"

for f in "${others[@]}"; do
    test -e "$f" || { echo "$f is not here: is it still a file of another build alone?" >&2; exit 1; }
    rm -rf "${copy:?}/$f"
done

build() {  # <directory> <product> <output>
    make -C "$1" --no-print-directory build EDITION="$edition" RELEASE=1 DEVICE="$2" \
         SDK_BIN="$SDK_BIN" DEV_KEY="$key" APP_COMMIT="$APP_COMMIT" OUTPUT="$3" > "$3.log" 2>&1 || {
        cat "$3.log"
        echo "FAIL  $2: the $edition build failed in $1" >&2
        exit 1
    }
}

echo "Building $edition with and without the files of the other builds (${others[*]})..."
status=0
for product in "$@"; do
    build . "$product" "$work/$product-with.prg"
    build "$copy" "$product" "$work/$product-without.prg"
    with=$(shasum -a 256 "$work/$product-with.prg" 2>/dev/null || sha256sum "$work/$product-with.prg")
    with=${with%% *}
    if cmp -s "$work/$product-with.prg" "$work/$product-without.prg"; then
        printf "  OK    %-24s %s\n" "$product" "${with:0:12}"
    else
        printf "  FAIL  %-24s %s\n" "$product" "the other builds' files change the $edition release build"
        status=1
    fi
done

if [ $status -ne 0 ]; then
    echo
    echo "A change to another build alone reached $edition; see \"Editions in the build\" in docs/development.md."
fi
exit $status
