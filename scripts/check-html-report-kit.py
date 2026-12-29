#!/usr/bin/env python3
"""Verify report bundling, data integrity, and actual browser interactions."""

import base64
from html import escape, unescape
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
        self.body.write_text('<img data-src="retained" alt="Observed &amp; verified; has src=fake.png inside" src="evidence image.png">')
        output = builder.build(self.body, "Evidence")
        self.assertIn('data-src="retained"', output)
        self.assertIn('src="data:image/png;base64,' + base64.b64encode(png).decode(), output)
        self.assertIn('alt="Observed &amp; verified; has src=fake.png inside"', output)
        parsed = builder.Fragment(self.body)
        parsed.feed(output.split('<main class="rk">', 1)[1].split('</main>', 1)[0])
        self.assertNotIn('src="evidence image.png"', "".join(parsed.parts))

    def test_offline_contract_and_fragment_boundary(self):
        for invalid in [
            '<img src="https://example.com/image.png">',
            '<script src="https://example.com/chart.js"></script>',
            '<link rel="stylesheet" href="theme.css">',
            '<img srcset="https://example.com/image.png 1x">',
            '<picture><source srcset="https://example.com/image.png"></picture>',
            '<svg><image href="https://example.com/image.svg"></svg>',
            '<video src="https://example.com/video.mp4"></video>',
            '<object data="https://example.com/document.pdf"></object>',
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
<div data-rk-tabs="Views"><section data-rk-panel="Overview">Summary</section><section id="evidence-anchor" data-rk-panel="Evidence">Details</section></div>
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
<div class="rk-scroll"><table class="rk-table" id="fraction-bars" data-rk-chart="bars"><thead><tr><th>Case</th><th>Duration</th></tr></thead><tbody><tr><th>A</th><td data-value="0.004">0.004 s</td></tr><tr><th>B</th><td data-value="0.002">0.002 s</td></tr></tbody></table></div>
<table id="fraction-line" data-rk-chart="line"><thead><tr><th>Stage</th><th>Duration</th></tr></thead><tbody><tr><th>A</th><td data-value="0.002">0.002 s</td></tr><tr><th>B</th><td data-value="0.004">0.004 s</td></tr></tbody></table>
<div class="rk-scroll"><table class="rk-table" id="date-line" data-rk-chart="line"><thead><tr><th>Month</th><th>Value</th></tr></thead><tbody>
<tr><th>2026-01</th><td data-value="1">1</td></tr><tr><th>2026-02</th><td data-value="2">2</td></tr><tr><th>2026-03</th><td data-value="3">3</td></tr><tr><th>2026-04</th><td data-value="4">4</td></tr><tr><th>2026-05</th><td data-value="5">5</td></tr><tr><th>2026-06</th><td data-value="6">6</td></tr><tr><th>2026-07</th><td data-value="7">7</td></tr><tr><th>2026-08</th><td data-value="8">8</td></tr>
</tbody></table></div>
''')
        probe = r'''
<script>
(async () => {
  const checks = {viewport: window.innerWidth === __RK_EXPECTED_WIDTH__};
  const inline = "__RK_MODE__" === "inline";
  const canvas = document.querySelector(inline ? ".rk-visual" : "main.rk");
  const style = getComputedStyle(canvas);
  const outer = getComputedStyle(document.documentElement);
  const transparent = "rgba(0, 0, 0, 0)";
  const black = "rgb(0, 0, 0)";
  checks.mode = document.documentElement.dataset.rkMode === "__RK_MODE__";
  checks.blackCanvas = (inline ? style : outer).backgroundColor === black;
  checks.palette = style.color === "rgb(244, 244, 245)" && style.colorScheme === "dark"
      && getComputedStyle(document.querySelector("#bars .rk-bar-cell:last-child .rk-bar")).backgroundColor === "rgb(45, 212, 191)";
  if (inline) {
    const rect = canvas.getBoundingClientRect();
    checks.clearMargin = outer.backgroundColor === transparent
        && getComputedStyle(document.body).backgroundColor === transparent
        && getComputedStyle(document.querySelector("main")).backgroundColor === transparent
        && rect.left > 0 && rect.right < innerWidth && rect.top > 0;
  }
  const tabs = [...document.querySelectorAll('[role=tab]')];
  tabs[0].focus();
  tabs[0].dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight',bubbles:true}));
  checks.keyboardTab = tabs[1].getAttribute('aria-selected') === 'true' && document.activeElement === tabs[1] && document.querySelectorAll('[role=tabpanel]:not([hidden])').length === 1;
  checks.existingAnchor = document.getElementById('evidence-anchor')?.getAttribute('role') === 'tabpanel';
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
  const partLegend = parts.previousElementSibling;
  checks.compositionLabels = partLegend.classList.contains('rk-legend') && partLegend.querySelectorAll('.rk-swatch').length === 3 && partLegend.textContent.includes('A: 40 (40%)') && partLegend.textContent.includes('Unallocated: 40 (40%)');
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
  const fractionBars = [...document.querySelectorAll('#fraction-bars .rk-bar')];
  checks.fractionBarScale = fractionBars[0].style.getPropertyValue('--rk-bar-size') === '100%' && fractionBars[1].style.getPropertyValue('--rk-bar-size') === '50%';
  const fractionLine = document.querySelector('#fraction-line').previousElementSibling;
  checks.fractionLineScale = fractionLine.querySelector('text').textContent === '0.004';
  await document.fonts.ready;
  const dateLabels = [...document.querySelector('#date-line').previousElementSibling.querySelectorAll('.rk-x-label')].map(n => n.getBoundingClientRect()).sort((a,b) => a.left-b.left);
  checks.dateLabelsDoNotOverlap = dateLabels.length >= 2 && dateLabels.every((box,i) => i === 0 || box.left >= dateLabels[i-1].right + 1);
  checks.font = document.fonts.check('14px "Report Inter"');
  checks.noOverflow = document.documentElement.scrollWidth <= window.innerWidth;
  parent.postMessage({kind:'rk-check-result',checks}, '*');
})();
</script>'''
        for mode, width in [("standalone", 390), ("standalone", 1280), ("inline", 390), ("inline", 1280)]:
            target = self.directory / f"browser-{mode}-{width}.html"
            child = builder.build(self.body, "Browser verification", mode=mode)
            if mode == "inline":
                # Simulate host tokens inherited from a light chat theme.
                host = '<style>:root{padding:8px;--background:white;--foreground:black;--chart-2:red;color-scheme:light}</style>'
                child = child.replace("</head>", host + "</head>")
            script = probe.replace("__RK_EXPECTED_WIDTH__", str(width)).replace("__RK_MODE__", mode)
            child = child.replace("</body>", script + "</body>")
            # Chromium can clamp top-level windows to 500px. An iframe supplies
            # an exact layout viewport, which the probe also verifies.
            target.write_text(
                '<!doctype html><meta charset="utf-8"><script>'
                "window.addEventListener('message', event => {if(event.data?.kind !== 'rk-check-result') return;"
                "const result=document.createElement('pre');result.id='rk-test-result';"
                "result.textContent=JSON.stringify(event.data.checks);document.body.append(result);});"
                '</script><iframe style="border:0;width:' + str(width) + 'px;height:1000px" srcdoc="'
                + escape(child, quote=True) + '"></iframe>'
            )
            profile = self.directory / f"profile-{mode}-{width}"
            result = subprocess.run([chromium, "--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--no-first-run", f"--user-data-dir={profile}", "--window-size=1400,1100", "--dump-dom", "--virtual-time-budget=3000", target.as_uri()], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            match = re.search(r'<pre id="rk-test-result">(.*?)</pre>', result.stdout, re.S)
            self.assertIsNotNone(match, "Browser verification did not finish")
            checks = json.loads(unescape(match.group(1)))
            for name, passed in checks.items():
                with self.subTest(mode=mode, viewport=width, behavior=name):
                    self.assertTrue(passed, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
