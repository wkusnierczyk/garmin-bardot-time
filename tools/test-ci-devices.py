#!/usr/bin/env python3
"""Test tools/ci-devices.py, the CI build set: one product per deviceFamily (#11).

The build job builds what the script prints and nothing else, so a product it misses
is a product CI never compiles, and the job still passes. This runs the script on
made-up manifests against made-up device definitions (a HOME holding
.Garmin/ConnectIQ/Devices/<product>/compiler.json, the Linux layout the script probes)
and holds it to reading the manifest as XML: a tag wrapped across lines, an id in
single quotes, a product commented out, a manifest that names none.

    tools/test-ci-devices.py        (make test-ci-devices, part of make check)

Pure Python, no SDK.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'tools', 'ci-devices.py')

FAMILIES = {
    'epix2pro47mm': 'round-416x416',
    'fenix7x': 'round-280x280',
    'fenix7xpro': 'round-280x280',
    'venusq2': 'rectangle-320x360',
}

MANIFEST = '''<?xml version="1.0"?>
<iq:manifest version="3" xmlns:iq="http://www.garmin.com/xml/connectiq">
    <iq:application id="00000000-0000-0000-0000-000000000000" type="watchface"
        name="@Strings.AppName" entry="App" version="0.1.0" minApiLevel="5.0.0">
        <iq:products>
{products}
        </iq:products>
    </iq:application>
</iq:manifest>
'''


class CiDevices(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.home = os.path.join(self.directory.name, 'home')
        for product, family in FAMILIES.items():
            folder = os.path.join(self.home, '.Garmin', 'ConnectIQ', 'Devices', product)
            os.makedirs(folder)
            with open(os.path.join(folder, 'compiler.json'), 'w', encoding='utf-8') as handle:
                json.dump({'deviceFamily': family}, handle)

    def run_script(self, products):
        with open(os.path.join(self.directory.name, 'manifest.xml'), 'w',
                  encoding='utf-8') as handle:
            handle.write(MANIFEST.format(products=products))
        return subprocess.run([sys.executable, SCRIPT], cwd=self.directory.name,
                              env={**os.environ, 'HOME': self.home},
                              capture_output=True, text=True, check=False)

    def families(self, products):
        result = self.run_script(products)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_one_product_per_family(self):
        self.assertEqual(self.families(
            '<iq:product id="fenix7xpro"/><iq:product id="fenix7x"/>'
            '<iq:product id="epix2pro47mm"/>'),
            ['round-280x280 fenix7x', 'round-416x416 epix2pro47mm'])

    def test_a_wrapped_tag(self):
        self.assertEqual(self.families(
            '<iq:product id="epix2pro47mm"/>\n<iq:product\n    id="venusq2"\n/>'),
            ['rectangle-320x360 venusq2', 'round-416x416 epix2pro47mm'])

    def test_single_quotes(self):
        self.assertEqual(self.families("<iq:product id='fenix7x'/>"),
                         ['round-280x280 fenix7x'])

    def test_a_commented_out_product(self):
        self.assertEqual(self.families(
            '<iq:product id="fenix7x"/>\n<!-- <iq:product id="venusq2"/> -->'),
            ['round-280x280 fenix7x'])

    def test_no_product(self):
        result = self.run_script('<!-- <iq:product id="fenix7x"/> -->')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('names no <iq:product>', result.stderr)

    def test_a_product_without_an_id(self):
        result = self.run_script('<iq:product id="fenix7x"/><iq:product/>')
        self.assertEqual(result.returncode, 1)
        self.assertIn('without an id', result.stderr)

    def test_a_manifest_that_is_not_xml(self):
        result = self.run_script('<iq:product id="fenix7x">')
        self.assertEqual(result.returncode, 1)
        self.assertIn('cannot read manifest.xml', result.stderr)

    def test_a_product_with_no_definition(self):
        result = self.run_script('<iq:product id="fenix7x"/><iq:product id="fr965"/>')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('no device definition', result.stderr)
        self.assertIn('fr965', result.stderr)

    def test_the_repository_s_manifests(self):
        # Both manifests parse and name products, the same ones (make check-manifests
        # holds them to that), without any device definitions: the manifest is read
        # first, so this needs no SDK.
        import importlib.util
        spec = importlib.util.spec_from_file_location('ci_devices', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        lite = module.products(os.path.join(ROOT, 'manifest.xml'))
        premium = module.products(os.path.join(ROOT, 'manifest-premium.xml'))
        self.assertTrue(lite)
        self.assertEqual(lite, premium)


if __name__ == '__main__':
    unittest.main()
