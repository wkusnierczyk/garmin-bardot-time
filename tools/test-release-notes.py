#!/usr/bin/env python3
"""Test tools/release-notes.py, the check in front of a release (#11).

Adapted from Heartrate Time's (wkusnierczyk/garmin-heartrate-time#12). Lite and
Premium are released together (#40), so each thing a tag needs of an edition is
tried missing in the one and in the other. Unlike Heartrate Time's, a tag must equal
both manifests' version: no bundle is "carried over" at an earlier one. A CHANGELOG heading inside an
HTML comment or a fenced code block does not count.

release.yml runs on v* tags alone, so no pull request exercises the check it starts
with, and the first real run is the day a release is cut. This runs the script as the
workflow and `make check-release` do, in made-up trees, and holds it to its refusals:
each thing a tag needs, missing or wrong, must stop it and be named, and a complete tree
must pass and give the notes and the bundle list. It also holds the script's editions to
the repository's own manifests and the release workflow's globs, so that the made-up
trees are not all it was tried on.

    tools/test-release-notes.py        (make test-release, part of make check)

Pure Python, no SDK.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'tools', 'release-notes.py')

MANIFEST = '''<?xml version="1.0"?>
<iq:manifest version="3" xmlns:iq="http://www.garmin.com/xml/connectiq">
    <iq:application id="00000000-0000-0000-0000-000000000000" type="watchface"
        name="@Strings.AppName" entry="App" version="{version}" minApiLevel="5.0.0">
    </iq:application>
</iq:manifest>
'''
CHANGELOG = '''# Changelog

## 0.2.0 -- 2026-12-24

### Added

- The second thing.

## 0.1.0 -- 2026-12-03

### Added

- The first thing.
'''


# What the script calls each edition, and the files it needs of it.
EDITIONS = (('Lite', 'manifest.xml', 'store/lite'), ('Premium', 'manifest-premium.xml', 'store/premium'))


# The bundle list of the made-up trees' release, as the workflow's matrix takes it.
BUNDLES = [{'edition': 'lite', 'app': 'BarDotTime', 'version': '0.2.0'},
           {'edition': 'premium', 'app': 'BarDotTimePremium', 'version': '0.2.0'}]


def editions():
    """The script's own MANIFESTS, APPS and NAMES, loaded in a separate interpreter
    in the repository's root, as the workflow runs it."""
    result = subprocess.run(
        [sys.executable, '-c',
         'import importlib.util, json, sys\n'
         'spec = importlib.util.spec_from_file_location("notes", sys.argv[1])\n'
         'notes = importlib.util.module_from_spec(spec)\n'
         'spec.loader.exec_module(notes)\n'
         'print(json.dumps([notes.MANIFESTS, notes.APPS, notes.NAMES]))', SCRIPT],
        cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        # A complete tree for v0.2.0: both editions at 0.2.0, the section, their store texts.
        self.write('CHANGELOG.md', CHANGELOG)
        self.version('0.2.0')
        for _, _, store in EDITIONS:
            self.write(f'{store}/description.txt', 'The description.\n')

    def version(self, version):
        """Both editions' manifests at a version, with its What's New."""
        for _, manifest, store in EDITIONS:
            self.write(manifest, MANIFEST.format(version=version))
            self.write(f'{store}/whats-new-{version}.txt', 'What is new.\n')

    def each(self):
        """For each edition, its name, its manifest and its store directory, on a complete tree every time."""
        for name, manifest, store in EDITIONS:
            yield name, manifest, store
            self.setUp()

    def path(self, name):
        return os.path.join(self.directory.name, name)

    def write(self, name, text):
        os.makedirs(os.path.dirname(self.path(name)) or self.directory.name, exist_ok=True)
        with open(self.path(name), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def run_script(self, *arguments):
        return subprocess.run([sys.executable, SCRIPT, *arguments], cwd=self.directory.name,
                              capture_output=True, text=True, check=False)

    def bundles(self):
        with open(self.path('bundles.json'), encoding='utf-8') as handle:
            return json.load(handle)

    def refused(self, tag, *expected):
        result = self.run_script(tag)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout, '', 'a refused tag must print no notes')
        for text in expected:
            self.assertIn(text, result.stderr)
        return result.stderr

    def test_complete_tree_passes(self):
        result = self.run_script('v0.2.0', '-b', 'bundles.json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('- The second thing.', result.stdout)
        self.assertNotIn('The first thing', result.stdout)
        self.assertNotIn('## 0.2.0', result.stdout)
        self.assertIn('`BarDotTime-0.2.0.iq`: Lite 0.2.0.', result.stdout)
        self.assertIn('`BarDotTimePremium-0.2.0.iq`: Premium 0.2.0.', result.stdout)
        self.assertEqual(self.bundles(), BUNDLES)

    def test_the_development_build_is_not_released(self):
        # Its manifest is not read, so one ahead of the tag stops nothing, and its bundle is on no release.
        self.write('manifest-dev.xml', MANIFEST.format(version='9.0.0'))
        result = self.run_script('v0.2.0', '-b', 'bundles.json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([b['edition'] for b in self.bundles()], ['lite', 'premium'])

    def test_tag_without_v(self):
        self.refused('0.2.0', 'does not start with "v"')

    def test_tag_not_a_version(self):
        self.refused('v0.2', 'is not MAJOR.MINOR.PATCH')
        self.refused('v0.2.0-rc1', 'is not MAJOR.MINOR.PATCH')
        self.refused('v0.02.0', 'is not MAJOR.MINOR.PATCH')

    def test_manifest_ahead_of_tag(self):
        self.refused('v0.1.0', ' manifest.xml is at 0.2.0, not 0.1.0', ' manifest-premium.xml is at 0.2.0, not 0.1.0')

    def test_one_manifest_ahead_of_tag(self):
        for _, manifest, _ in self.each():
            self.write(manifest, MANIFEST.format(version='0.3.0'))
            said = self.refused('v0.2.0', f' {manifest} is at 0.3.0, not 0.2.0')
            self.assertEqual(said.count('is at'), 1, said)

    def test_manifest_missing_or_without_version(self):
        for _, manifest, _ in self.each():
            self.write(manifest, '<iq:manifest/>\n')
            self.refused('v0.2.0', f'no iq:application version found in {manifest}')
            os.remove(self.path(manifest))
            self.refused('v0.2.0', f'cannot read {manifest}')

    def test_manifest_version_not_a_version(self):
        for _, manifest, _ in self.each():
            self.write(manifest, MANIFEST.format(version='0.2.0 beta'))
            self.refused('v0.2.0', f"{manifest} version '0.2.0 beta' is not MAJOR.MINOR.PATCH")

    def test_no_changelog_section(self):
        self.version('0.3.0')
        self.refused('v0.3.0', 'CHANGELOG.md has no section headed "## 0.3.0 -- YYYY-MM-DD"')

    def test_changelog_heading_in_another_form(self):
        # Keep a Changelog's own form, and a section still being written.
        for heading in ('## [0.2.0] - 2026-12-24', '## 0.2.0 - 2026-12-24', '## 0.2.0 -- TBD',
                        '## 0.2.0'):
            self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0 -- 2026-12-24', heading))
            self.refused('v0.2.0', 'CHANGELOG.md has no section headed')

    def test_empty_changelog_section(self):
        self.write('CHANGELOG.md', CHANGELOG.replace('### Added\n\n- The second thing.\n', ''))
        self.refused('v0.2.0', "CHANGELOG.md's section for 0.2.0 is empty")

    def test_no_description(self):
        for name, _, store in self.each():
            os.remove(self.path(f'{store}/description.txt'))
            self.refused('v0.2.0', f"{store}/description.txt ({name}'s store description) does not exist")

    def test_empty_description(self):
        for name, _, store in self.each():
            self.write(f'{store}/description.txt', ' \n')
            self.refused('v0.2.0', f"{store}/description.txt ({name}'s store description) is empty")

    def test_no_whats_new_for_a_new_version(self):
        for name, _, store in self.each():
            os.remove(self.path(f'{store}/whats-new-0.2.0.txt'))
            self.refused('v0.2.0', f"{store}/whats-new-0.2.0.txt ({name} 0.2.0's What's New) does not exist")

    def test_empty_whats_new(self):
        for name, _, store in self.each():
            self.write(f'{store}/whats-new-0.2.0.txt', '\n \n')
            self.refused('v0.2.0', f"{store}/whats-new-0.2.0.txt ({name} 0.2.0's What's New) is empty")

    def test_manifest_behind_the_tag(self):
        # A release of the tooling or of the other edition alone, a manifest left at 0.1.0
        # and no What's New for 0.2.0: refused, never signed as a "carried over"
        # BarDotTime-0.1.0.iq built from newer code (Codex review of #11).
        for _, manifest, store in self.each():
            self.write(manifest, MANIFEST.format(version='0.1.0'))
            os.remove(self.path(f'{store}/whats-new-0.2.0.txt'))
            self.refused('v0.2.0', f' {manifest} is at 0.1.0, not 0.2.0', 'tag v0.1.0')
            result = self.run_script('v0.2.0', '-o', 'notes.md', '-b', 'bundles.json')
            self.assertEqual(result.returncode, 1)
            self.assertFalse(os.path.exists(self.path('bundles.json')))

    def test_forgotten_manifest_bump(self):
        # Everything written for 0.2.0, a manifest left at 0.1.0.
        for _, manifest, _ in self.each():
            self.write(manifest, MANIFEST.format(version='0.1.0'))
            self.refused('v0.2.0', f' {manifest} is at 0.1.0, not 0.2.0')

    def test_a_heading_in_a_comment(self):
        # A section written and commented out is not a section, whatever its date.
        self.version('0.3.0')
        for commented in ('<!--\n## 0.3.0 -- 2026-12-30\n\n- A placeholder.\n-->\n',
                          '<!-- draft\n## 0.3.0 -- 2026-12-30\n- A placeholder. -->\n',
                          '<!-- never closed\n## 0.3.0 -- 2026-12-30\n\n- A placeholder.\n'):
            self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0', commented + '## 0.2.0'))
            self.refused('v0.3.0', 'CHANGELOG.md has no section headed "## 0.3.0 -- YYYY-MM-DD"')

    def test_a_heading_in_a_fenced_block(self):
        self.version('0.3.0')
        for fenced in ('```\n## 0.3.0 -- 2026-12-30\n\n- A placeholder.\n```\n',
                       '~~~markdown\n## 0.3.0 -- 2026-12-30\n- A placeholder.\n~~~\n',
                       # Closed only by a fence of the same character, at least as long.
                       '````\n```\n## 0.3.0 -- 2026-12-30\n~~~~\n- A placeholder.\n````\n'):
            self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0', fenced + '## 0.2.0'))
            self.refused('v0.3.0', 'CHANGELOG.md has no section headed "## 0.3.0 -- YYYY-MM-DD"')

    def test_an_indented_heading(self):
        # Up to three spaces before a heading still make it one: it opens the
        # section, and an indented next heading still closes it.
        self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0', '   ## 0.2.0')
                   .replace('## 0.1.0', '  ## 0.1.0'))
        result = self.run_script('v0.2.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('- The second thing.', result.stdout)
        self.assertNotIn('The first thing', result.stdout)
        # Four make it code, not a heading.
        self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0', '    ## 0.2.0'))
        self.refused('v0.2.0', 'CHANGELOG.md has no section headed')

    def test_a_comment_opener_shown_in_a_block(self):
        # "<!--" inside a fenced block is code to show, and opens no comment: the
        # section after it still counts, and the block stays in the notes.
        self.write('CHANGELOG.md', CHANGELOG.replace(
            '## 0.2.0', '```html\n<!-- an example\n```\n\n## 0.2.0').replace(
            '- The second thing.\n', '- The second thing.\n\n```\n<!--\n```\n'))
        result = self.run_script('v0.2.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('- The second thing.', result.stdout)
        self.assertIn('```\n<!--\n```', result.stdout)
        self.assertNotIn('The first thing', result.stdout)

    def test_a_fence_inside_a_comment(self):
        # A fence inside a comment opens no block: the heading after the comment counts.
        self.write('CHANGELOG.md', CHANGELOG.replace('## 0.2.0', '<!--\n```\n-->\n\n## 0.2.0'))
        result = self.run_script('v0.2.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('- The second thing.', result.stdout)

    def test_a_section_commented_out_is_empty(self):
        self.write('CHANGELOG.md', CHANGELOG.replace(
            '### Added\n\n- The second thing.\n', '<!--\n### Added\n\n- The second thing.\n-->\n'))
        self.refused('v0.2.0', "CHANGELOG.md's section for 0.2.0 is empty")

    def test_a_heading_in_a_comment_or_a_block_does_not_end_the_section(self):
        self.write('CHANGELOG.md', CHANGELOG.replace(
            '- The second thing.\n',
            '- The second thing.\n\n<!--\n## Unreleased\n-->\n\n```\n## Example\n```\n\n'
            '- The third thing.\n'))
        result = self.run_script('v0.2.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('- The second thing.', result.stdout)
        self.assertIn('```\n## Example\n```', result.stdout)
        self.assertIn('- The third thing.', result.stdout)
        self.assertNotIn('Unreleased', result.stdout)
        self.assertNotIn('The first thing', result.stdout)

    def test_notes_stop_at_an_undated_heading(self):
        # A heading that is not a dated section, after the release's own.
        for heading in ('## Unreleased', '## 0.1.1 -- TBD', '## [0.1.0] - 2026-12-03', '##'):
            self.write('CHANGELOG.md', CHANGELOG.replace(
                '## 0.1.0 -- 2026-12-03', heading + '\n\n- Not in these notes.\n\n## 0.1.0 -- 2026-12-03'))
            result = self.run_script('v0.2.0')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('- The second thing.', result.stdout)
            self.assertIn('### Added', result.stdout)
            self.assertNotIn('Not in these notes', result.stdout, heading)
            self.assertNotIn('The first thing', result.stdout, heading)

    def test_the_workflow_s_invocation(self):
        # As release.yml runs it: the notes to a file, the bundles to another, and
        # nothing but a summary on the standard streams.
        result = self.run_script('v0.2.0', '-o', 'notes.md', '-b', 'bundles.json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertIn('v0.2.0: Lite, Premium 0.2.0; notes written to notes.md', result.stderr)
        with open(self.path('notes.md'), encoding='utf-8') as handle:
            notes = handle.read()
        self.assertTrue(notes.startswith('### Added\n\n- The second thing.\n'), notes)
        self.assertTrue(notes.endswith(
            '### Bundles\n\n- `BarDotTime-0.2.0.iq`: Lite 0.2.0.\n'
            '- `BarDotTimePremium-0.2.0.iq`: Premium 0.2.0.\n'),
            notes)
        self.assertEqual(self.bundles(), BUNDLES)

    def test_a_refused_tag_writes_no_files(self):
        os.remove(self.path('store/lite/description.txt'))
        result = self.run_script('v0.2.0', '-o', 'notes.md', '-b', 'bundles.json')
        self.assertEqual(result.returncode, 1)
        self.assertFalse(os.path.exists(self.path('notes.md')))
        self.assertFalse(os.path.exists(self.path('bundles.json')))

    def test_everything_missing_is_named_at_once(self):
        # The manifests left at 0.2.0 as well: named with the rest, not instead of it.
        for _, _, store in EDITIONS:
            os.remove(self.path(f'{store}/description.txt'))
        self.refused('v0.3.0', ' manifest.xml is at 0.2.0, not 0.3.0', ' manifest-premium.xml is at 0.2.0, not 0.3.0',
                     'CHANGELOG.md has no section headed',
                     'store/lite/description.txt', 'store/lite/whats-new-0.3.0.txt',
                     'store/premium/description.txt', 'store/premium/whats-new-0.3.0.txt')

    def test_the_editions_are_this_repository_s(self):
        # Against the real tree: every edition the script releases has its manifest and
        # the Makefile's app name for it.
        manifests, apps, names = editions()
        self.assertEqual(list(manifests), ['lite', 'premium'])
        self.assertEqual(set(manifests), set(apps))
        self.assertEqual(set(manifests), set(names))
        with open(os.path.join(ROOT, 'Makefile'), encoding='utf-8') as handle:
            makefile = handle.read()
        for edition, manifest in manifests.items():
            self.assertTrue(os.path.isfile(os.path.join(ROOT, manifest)), manifest)
            self.assertIn(f'ifeq ($(EDITION),{edition})\n  MANIFEST := {manifest}\n'
                          f'  APP := {apps[edition]}\n', makefile)

    def test_the_workflow_carries_every_bundle(self):
        # release.yml uploads and attaches the bundles by a glob: every released
        # edition's bundle name must match each glob, or a bundle would be built,
        # signed and left behind.
        _, apps, _ = editions()
        with open(os.path.join(ROOT, '.github', 'workflows', 'release.yml'),
                  encoding='utf-8') as handle:
            workflow = handle.read()
        globs = re.findall(r'(?:export|artifacts)/(\S+\.iq)\s*$', workflow, re.M)
        self.assertEqual(len(globs), 2, globs)
        for pattern in globs:
            for app in apps.values():
                self.assertTrue(fnmatch.fnmatchcase(f'{app}-1.0.0.iq', pattern), (app, pattern))


if __name__ == '__main__':
    unittest.main()
