#!/usr/bin/env python3
"""Test tools/check-dev.py and what tools/check-manifests.py says of the development build: one made-up
mistake at a time, each of which must be refused.

The tree itself must pass. Each test copies the files the checks read, makes one change in the copy, and
expects the check to fail and to name what is wrong.

    tools/test-check-dev.py    (make test-check-dev, part of make check)

Pure Python, no SDK.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The fonts and the pictures are left out: neither check reads them.
SKIPPED = shutil.ignore_patterns('*.png', '*.fnt', '*.json', 'resources-stamp')
DIRECTORIES = ('source', 'premium', 'dev', 'resources', 'resources-always-on', 'resources-round-416x416')
FILES = ('monkey.jungle', 'lite.jungle', 'premium.jungle', 'dev.jungle',
         'manifest.xml', 'manifest-premium.xml', 'manifest-dev.xml')


class Checks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tree = os.path.join(directory.name, 'tree')
        os.mkdir(self.tree)
        for path in DIRECTORIES:
            shutil.copytree(os.path.join(ROOT, path), os.path.join(self.tree, path), ignore=SKIPPED)
        for path in FILES:
            shutil.copy(os.path.join(ROOT, path), self.tree)

    def write(self, path, text, mode='w'):
        full = os.path.join(self.tree, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, mode, encoding=None if 'b' in mode else 'utf-8') as handle:
            handle.write(text)

    def change(self, path, pattern, replacement):
        with open(os.path.join(self.tree, path), encoding='utf-8') as handle:
            text = handle.read()
        changed, count = re.subn(pattern, replacement, text, count=1, flags=re.M)
        self.assertEqual(count, 1, f'{pattern} is in {path}')
        self.write(path, changed)

    def check(self, *arguments):
        return subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'check-dev.py'), '--root', self.tree, *arguments],
                              capture_output=True, text=True, check=False)

    def manifests(self):
        return subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'check-manifests.py')],
                              cwd=self.tree, capture_output=True, text=True, check=False)

    def refused(self, result, *said):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        failures = '\n'.join(line for line in result.stdout.splitlines() if 'FAIL' in line)
        for text in said:
            self.assertIn(text, failures)


class CheckDev(Checks):
    def test_the_tree_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_an_exclusion_lost_swapped_or_changed_for_one_product(self):
        self.change('lite.jungle', r';premium$', ';lite')
        self.refused(self.check(), 'lite.jungle must leave out (:premium)')
        self.change('lite.jungle', r';lite$', '')
        self.refused(self.check(), 'lite.jungle must leave out (:premium)')
        self.change('dev.jungle', r';lite;store$', ';lite')
        self.refused(self.check(), 'dev.jungle must leave out (:lite, :store)')
        self.write('premium.jungle', '\nfenix7x.excludeAnnotations = amoled\n', 'a')
        self.refused(self.check(), 'premium.jungle must leave out (:lite)')

    def test_a_store_build_given_the_development_build_s_directories(self):
        for jungle, line in (('monkey.jungle', 'base.sourcePath = source;dev/source'),
                             ('lite.jungle', 'base.resourcePath = $(base.resourcePath);dev/resources-base'),
                             ('premium.jungle', 'fenix7x.sourcePath = $(fenix7x.sourcePath);dev/source'),
                             ('premium.jungle', 'base.sourcePath = .'),
                             ('premium.jungle', 'base.resourcePath = $(base.resourcePath);premium/../dev/resources-base')):
            with self.subTest(line):
                self.write(jungle, f'\n{line}\n', 'a')
                self.refused(self.check(), f'{jungle} must name no path')

    def test_a_class_of_the_development_build_s_in_shared_code(self):
        self.write('source/Extra.mc', 'class Extra extends DevFace {}\n')
        self.refused(self.check(), 'DevFace in source/Extra.mc')

    def test_the_figures_named_in_premium_s_code(self):
        self.write('premium/source/Extra.mc', 'module Extra { function f() as Void { Dev.read(); } }\n')
        self.refused(self.check(), 'Dev in premium/source/Extra.mc')

    def test_a_name_in_a_comment_is_no_matter(self):
        self.write('source/Extra.mc', '// As DevFace does.\nmodule Extra {}\n')
        self.assertEqual(self.check().returncode, 0)

    def test_the_switch_s_property_in_a_store_build(self):
        self.write('resources/properties/more.xml', '<properties><property id="devPremium" type="boolean">true</property></properties>')
        self.refused(self.check(), 'devPremium in resources/properties/more.xml')

    def test_the_switch_read_in_shared_code(self):
        self.change('source/Edition.mc', r'return false;', 'return PropertyUtils.getPropertyElseDefault("devPremium", false) == true;')
        self.refused(self.check(), '"devPremium" in source/Edition.mc')

    def test_a_store_build_named_as_the_development_build(self):
        for path in ('resources/strings/strings.xml', 'premium/resources-base/strings/strings.xml'):
            with self.subTest(path):
                self.change(path, r'(<string id="AppName">)[^<]*', r'\1BarDot Dev')
                self.refused(self.check(), f'BarDot Dev" in {path}')

    def test_a_store_build_named_dev_in_another_way(self):
        self.change('resources/strings/strings.xml', r'(<string id="AppName">)[^<]*', r'\1BarDot Time Dev')
        self.refused(self.check(), 'Dev in resources/strings/strings.xml')

    def test_a_declaration_for_the_development_build_in_shared_code(self):
        self.write('source/Extra.mc', 'module Extra {\n    (:dev) function f() as Void {\n    }\n}\n')
        self.refused(self.check(), '(:dev) in source/Extra.mc')

    def test_a_line_for_the_log_in_shared_code(self):
        self.write('source/Extra.mc', 'module Extra { function f() as Void { System.println("here"); } }\n')
        self.refused(self.check(), 'a line for the log in source/Extra.mc')

    def test_more_left_out_of_the_development_build(self):
        self.write('source/Extra.mc', '(:store)\nmodule Extra {}\n')
        self.refused(self.check(), 'source/Edition.mc alone')

    def test_a_name_of_the_development_build_s_that_is_not_listed(self):
        self.write('dev/source/Extra.mc', 'class DevExtra {}\n')
        self.refused(self.check(), "NAMES lists, and Edition: not listed ['DevExtra']")

    def test_the_development_build_s_code_moved_into_the_shared_sources(self):
        for name in ('Dev', 'DevPages', 'DevMenu'):
            for home in ('source', 'premium/source'):
                with self.subTest(name, home=home):
                    here, there = (os.path.join(self.tree, d, f'{name}.mc') for d in ('dev/source', home))
                    shutil.move(here, there)
                    self.refused(self.check(), "must declare what this check's NAMES lists", f'{name} in {home}/{name}.mc')
                    shutil.move(there, here)


class Builds(Checks):
    """The builds, played by files that hold the texts a build would."""

    def setUp(self):
        super().setUp()
        self.texts = b'\0'.join([b'BarDot Dev', b'devPremium'])
        source = b''
        for name in sorted(os.listdir(os.path.join(self.tree, 'dev', 'source'))):
            if name.endswith('.mc'):
                with open(os.path.join(self.tree, 'dev', 'source', name), 'rb') as handle:
                    source += handle.read()
        self.texts += source
        for name, content in (('dev', self.texts), ('lite', b'BarDot Time'), ('premium', b'BarDot Time Premium')):
            self.write(f'bin/{name}-fenix7x.prg', content, 'wb')

    def run_check(self):
        return self.check('--builds', os.path.join(self.tree, 'bin'), 'fenix7x')

    def test_clean_builds_pass(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_name_or_a_text_in_a_store_build(self):
        for text in ('BarDot Dev', 'Measure again', 'devAgain'):
            for edition in ('lite', 'premium'):
                with self.subTest(text, edition=edition):
                    self.write(f'bin/{edition}-fenix7x.prg', b'BarDot Time\0' + text.encode(), 'wb')
                    self.refused(self.run_check(), f"{edition}-fenix7x.prg must have none: ['{text}']")
                    self.write(f'bin/{edition}-fenix7x.prg', b'BarDot Time', 'wb')

    def test_a_text_in_a_store_build_s_source_too_is_no_excuse(self):
        self.write('source/Extra.mc', 'module Extra { const TEXT = "Measure again"; }\n')
        self.write('bin/lite-fenix7x.prg', b'BarDot Time\0Measure again', 'wb')
        self.refused(self.run_check(), "lite-fenix7x.prg must have none: ['Measure again']")

    def test_a_text_missing_from_the_development_build(self):
        self.write('bin/dev-fenix7x.prg', self.texts.replace(b'Measure again', b''), 'wb')
        self.refused(self.run_check(), 'dev-fenix7x.prg must have every one')

    def test_a_build_missing(self):
        os.remove(os.path.join(self.tree, 'bin', 'premium-fenix7x.prg'))
        self.refused(self.run_check(), 'premium-fenix7x.prg must be there')


class CheckManifests(Checks):
    def test_the_tree_passes(self):
        result = self.manifests()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_an_id_that_is_not_its_own(self):
        lite, dev = '882a1eec-19b4-41a4-b832-c7ef8fa0446b', '53948682-f458-4f45-8c1f-a63c123dfb5f'
        self.change('manifest-dev.xml', dev, lite)
        self.refused(self.manifests(), 'manifest-dev.xml must carry its own application id')
        self.change('manifest-dev.xml', lite, dev)
        self.change('manifest.xml', lite, dev)
        self.refused(self.manifests(), 'manifest.xml must carry its own application id')

    def test_the_wrong_entry(self):
        self.change('manifest-dev.xml', 'entry="DevApp"', 'entry="App"')
        self.refused(self.manifests(), 'manifest-dev.xml must have DevApp')
        self.change('manifest-premium.xml', 'entry="App"', 'entry="DevApp"')
        self.refused(self.manifests(), 'manifest-premium.xml must have App')

    def test_a_product_missing(self):
        self.change('manifest-dev.xml', r' *<iq:product id="fenix7x"/>\n', '')
        self.refused(self.manifests(), 'manifest-dev.xml must match manifest.xml')

    def test_a_version_left_behind(self):
        self.change('manifest.xml', r' version="\d+\.\d+\.\d+"', ' version="9.0.0"')
        self.refused(self.manifests(), 'manifest-dev.xml must have the later version')

    def test_a_screen_the_development_build_lacks(self):
        self.change('dev.jungle', r'^round-280x280\..*\n', '')
        self.refused(self.manifests(), 'dev.jungle must give each screen')


if __name__ == '__main__':
    unittest.main()
