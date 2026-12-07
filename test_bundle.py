"""Checks for the reproduction utility's protection and reporting behavior."""
from pathlib import Path
import json, subprocess, sys, tempfile, unittest
import reproduce

class BundleTests(unittest.TestCase):
    def test_nonempty_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'existing.txt';p.write_text('keep')
            with self.assertRaises(RuntimeError): reproduce.fresh_output('test',folder)
            self.assertEqual(p.read_text(),'keep')

    def test_reference_folders_are_protected(self):
        p=reproduce.ROOT/'Assessment_10'/'should_not_be_created'
        with self.assertRaises(RuntimeError): reproduce.fresh_output('test',p)
        self.assertFalse(p.exists())

    def test_optimized_python_is_rejected(self):
        result=subprocess.run([sys.executable,'-O',str(reproduce.ROOT/'reproduce.py'),'check'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('without -O',result.stderr)

    def test_smoke_report_uses_fresh_measurements(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            row=dict(case='example',policy='example_policy',mode='on_demand_checks',reachable=True,
                     work=dict(expansions=3,geometry_checks=4),median_search_ms=123.456)
            (p/'case_results.json').write_text(json.dumps([row]))
            (p/'manifest.json').write_text(json.dumps(dict(repetitions=1)))
            reproduce.fresh_report(10,p)
            report=(p/'Experiment_report.md').read_text(encoding='utf-8')
            self.assertIn('Smoke reproduction',report)
            self.assertIn('123.456',report)
            self.assertNotIn('4,032 measured searches',report)
            (p/'manifest.json').write_text(json.dumps(dict(measured_repetitions=1)))
            reproduce.fresh_report(3,p)
            self.assertIn('123.456',(p/'Experiment_report.md').read_text(encoding='utf-8'))

if __name__=='__main__': unittest.main()
