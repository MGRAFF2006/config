#!/usr/bin/env python3
"""Verify report bundling, data integrity, and actual browser interactions."""

import base64
from html import unescape
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "agent/skills/html"
spec = importlib.util.spec_from_file_location("report_builder", SKILL / "scripts/build_report.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class ReportKitChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="report-kit-check-")
        self.directory = Path(self.temp.name)
        self.body = self.directory / "report.body.html"
        self.body.write_text("<h1>Evidence</h1><p>Unverified stays unverified.</p>")

    def tearDown(self):
        self.temp.cleanup()

    def test_bundle_is_deterministic_and_contains_font_license(self):
        document = builder.build(self.body, "Evidence <draft>")
        self.assertEqual(document, builder.build(self.body, "Evidence <draft>"))
        self.assertIn("<title>Evidence &lt;draft&gt;</title>", document)
        self.assertIn("data:font/woff2;base64,", document)
        self.assertIn("SIL OPEN FONT LICENSE", document)
        self.assertIn("Unverified stays unverified.", document)
        self.assertNotIn('<script src=', document)

    def test_image_resolves_beside_body_and_preserves_other_attributes(self):
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==")
        (self.directory / "evidence image.png").write_bytes(png)
        self.body.write_text('<img data-src="retained" src="evidence image.png" alt="Observed &amp; verified">')
        output = builder.build(self.body, "Evidence")
        self.assertIn('data-src="retained"', output)
        self.assertIn('src="data:image/png;base64,' + base64.b64encode(png).decode(), output)
        self.assertIn('alt="Observed &amp; verified"', output)

    def test_offline_contract_and_fragment_boundary(self):
        for invalid in [
            '<img src="https://example.com/image.png">',
            '<script src="https://example.com/chart.js"></script>',
            '<link rel="stylesheet" href="theme.css">',
            '<html><body>Wrong input</body></html>',
        ]:
            with self.subTest(invalid=invalid):
                self.body.write_text(invalid)
                with self.assertRaises(ValueError):
                    builder.build(self.body, "Invalid report")

    def test_cli_preserves_existing_output_and_source(self):
        output = self.directory / "report.html"
        output.write_text("Keep existing report")
        original = self.body.read_bytes()
        command = ["python3", str(SKILL / "scripts/build_report.py"), "--body", str(self.body), "--title", "Evidence", "--output", str(output)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(output.read_text(), "Keep existing report")
        self.assertEqual(self.body.read_bytes(), original)
        result = subprocess.run(command + ["--force"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("<h1>Evidence</h1>", output.read_text())
        same = subprocess.run(command[:-1] + [str(self.body), "--force"], capture_output=True, text=True)
        self.assertNotEqual(same.returncode, 0)
        self.assertEqual(self.body.read_bytes(), original)

    def test_browser_behavior_and_numeric_boundaries(self):
        chromium = shutil.which("chromium") or shutil.which("chromium-browser")
        if not chromium:
            self.skipTest("Chromium unavailable: browser behavior was not verified")
        self.body.write_text('''
<h1>Report interaction checks</h1>
<div data-rk-tabs="Views"><section data-rk-panel="Overview">Summary</section><section data-rk-panel="Evidence">Details</section></div>
<div class="rk-controls"><label>Search<input type="search" data-rk-filter="search-cases"></label></div>
<div class="rk-scroll"><table id="search-cases" class="rk-table"><thead><tr><th>Case</th></tr></thead><tbody><tr><td>Cold reopen</td></tr><tr><td>Warm resume</td></tr></tbody></table></div>
<table id="bars" data-rk-chart="bars"><thead><tr><th>Case</th><th data-series="neutral">Before</th><th data-series="2">After</th></tr></thead><tbody><tr><th>Reopen</th><td data-value="100">100 ms</td><td data-value="25">25 ms</td></tr></tbody></table>
<table id="parts" data-rk-chart="composition" data-total="100"><thead><tr><th>Part</th><th>Value</th></tr></thead><tbody><tr><th>A</th><td data-value="40">40</td></tr><tr><th>B</th><td data-value="20">20</td></tr></tbody></table>
<table id="lines" data-rk-chart="line" data-unit="ms"><caption>Missing observations</caption><thead><tr><th>Stage</th><th>Duration</th></tr></thead><tbody><tr><th>A</th><td data-value="10">10</td></tr><tr><th>B</th><td>Not measured</td></tr><tr><th>C</th><td data-value="5">5</td></tr></tbody></table>
<table id="invalid" data-rk-chart="composition" data-total="10"><thead><tr><th>Part</th><th>Value</th></tr></thead><tbody><tr><th>A</th><td data-value="11">11</td></tr></tbody></table>
<table id="zero-scale" data-rk-chart="bars" data-scale-max="0"><thead><tr><th>Case</th><th>Value</th></tr></thead><tbody><tr><th>A</th><td data-value="0">0</td></tr></tbody></table>
<div class="rk-scroll"><table class="rk-table" id="equal-bars" data-rk-chart="bars"><thead><tr><th>Case</th><th>A very long column heading that could distort the physical scale</th><th>After</th></tr></thead><tbody><tr><th>Equal values</th><td data-value="100">100</td><td data-value="100">100</td></tr></tbody></table></div>
<table id="decimals" data-rk-chart="composition" data-total="0.3"><thead><tr><th>Part</th><th>Value</th></tr></thead><tbody><tr><th>A</th><td data-value="0.1">0.1</td></tr><tr><th>B</th><td data-value="0.2">0.2</td></tr></tbody></table>
<table id="small-line" data-rk-chart="line" data-scale-max="0.004"><thead><tr><th>Stage</th><th>Duration</th></tr></thead><tbody><tr><th>A</th><td data-value="0.001">0.001</td></tr><tr><th>B</th><td data-value="0.004">0.004</td></tr></tbody></table>
''')
        probe = r'''
<script>
(async () => {
  const checks = {};
  const tabs = [...document.querySelectorAll('[role=tab]')];
  tabs[0].focus();
  tabs[0].dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight',bubbles:true}));
  checks.keyboardTab = tabs[1].getAttribute('aria-selected') === 'true' && document.activeElement === tabs[1] && document.querySelectorAll('[role=tabpanel]:not([hidden])').length === 1;
  const input = document.querySelector('[data-rk-filter]');
  input.value = 'cold'; input.dispatchEvent(new Event('input'));
  checks.filter = document.querySelectorAll('#search-cases tbody tr:not([hidden])').length === 1 && document.querySelector('output').textContent === '1 of 2 rows';
  input.value = 'absent'; input.dispatchEvent(new Event('input'));
  checks.empty = document.querySelector('output').textContent === '0 of 2 rows' && [...document.querySelectorAll('.rk-caption')].some(n => !n.hidden && n.textContent.startsWith('No matching'));
  input.value = ''; input.dispatchEvent(new Event('input'));
  checks.reset = document.querySelectorAll('#search-cases tbody tr:not([hidden])').length === 2;
  const bars = [...document.querySelectorAll('#bars .rk-bar')];
  checks.sharedScale = bars[0].style.getPropertyValue('--rk-bar-size') === '100%' && bars[1].style.getPropertyValue('--rk-bar-size') === '25%';
  checks.exactValues = document.querySelector('#bars').textContent.includes('100 ms') && document.querySelector('#bars').textContent.includes('25 ms');
  const parts = document.querySelector('#parts').previousElementSibling;
  checks.denominator = parts.children.length === 3 && parts.getAttribute('aria-label').includes('Unallocated: 40 (40%)');
  const line = document.querySelector('#lines').previousElementSibling;
  checks.missingBreaksLine = (line.querySelector('path').getAttribute('d').match(/M/g)||[]).length === 2 && line.querySelectorAll('circle').length === 2;
  checks.invalidTotal = document.querySelector('#invalid').previousElementSibling.textContent.includes('Composition total must') && document.querySelector('#invalid').textContent.includes('11');
  checks.zeroScale = document.querySelector('#zero-scale').previousElementSibling.textContent.includes('Declared scale must be positive');
  const equalBars = [...document.querySelectorAll('#equal-bars .rk-bar')].map(n => n.getBoundingClientRect().width);
  checks.physicalScale = equalBars.length === 2 && equalBars[0] > 0 && Math.abs(equalBars[0] - equalBars[1]) < 0.1;
  const decimalChart = document.querySelector('#decimals').previousElementSibling;
  checks.fractionalTotal = decimalChart.classList.contains('rk-composition') && decimalChart.children.length === 2 && !decimalChart.getAttribute('aria-label').includes('Unallocated');
  const smallLabels = [...document.querySelector('#small-line').previousElementSibling.querySelectorAll('text')].slice(0,5).map(n => n.textContent);
  checks.smallAxisPrecision = new Set(smallLabels).size === 5 && smallLabels.includes('0.004');
  await document.fonts.ready;
  checks.font = document.fonts.check('14px "Report Inter"');
  checks.noOverflow = document.documentElement.scrollWidth <= window.innerWidth;
  const result = document.createElement('pre'); result.id='rk-test-result'; result.textContent=JSON.stringify(checks); document.body.append(result);
})();
</script>'''
        document = builder.build(self.body, "Browser verification").replace("</body>", probe + "</body>")
        target = self.directory / "browser.html"
        target.write_text(document)
        for width in [390, 1280]:
            profile = self.directory / f"profile-{width}"
            result = subprocess.run([chromium, "--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--no-first-run", f"--user-data-dir={profile}", f"--window-size={width},1000", "--dump-dom", "--virtual-time-budget=3000", target.as_uri()], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            match = re.search(r'<pre id="rk-test-result">(.*?)</pre>', result.stdout, re.S)
            self.assertIsNotNone(match, "Browser verification did not finish")
            checks = json.loads(unescape(match.group(1)))
            for name, passed in checks.items():
                with self.subTest(viewport=width, behavior=name):
                    self.assertTrue(passed, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
