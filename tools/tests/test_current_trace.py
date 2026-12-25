import csv
from pathlib import Path
import subprocess
import sys
import unittest

from tools.current_trace import analyze, FIELDS

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'tools/data/wake-pulse.csv'


def rows(*values):
    return [dict(zip(FIELDS, map(str, item))) for item in values]


class TraceTests(unittest.TestCase):
    def test_charge_and_all_phases(self):
        with DATA.open() as f:
            duration, charge, means = analyze(csv.DictReader(f), 10)
        self.assertEqual((duration, charge), (2000, 420000))
        self.assertEqual(means, [10, 10, 1010, 1010] + [10] * 6)
        self.assertEqual(sum(means) / len(means), charge / duration)

    def test_weight_by_duration_not_row_count(self):
        values = rows((10, 11, 100), (11, 20, 0))
        self.assertEqual(analyze(values), (10, 100, []))
        with self.assertRaises(ValueError):
            analyze(values, 2)

    def test_do_not_fill_gaps(self):
        for bad in [(9, 20, 1), (11, 20, 1), (10, 10, 2), (10, 20, -1),
                    (10, 20, 'NaN'), (10, 20, ''), (10, 20, '1.1')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                analyze(rows((0, 10, 1), bad))
        for stride in (0, -1, 3):
            with self.assertRaises(ValueError):
                analyze(rows((0, 10, 0), (10, 20, 1)), stride)
        with self.assertRaises(ValueError):
            analyze([])

    def test_assistant_and_standalone_agree(self):
        for command in (['tools/current_trace.py', str(DATA)],
                        ['assistant/assistant.py', 'analyze', '--format', 'csv', '--input', str(DATA)]):
            result = subprocess.run([sys.executable, *command], cwd=ROOT, check=True,
                                    capture_output=True, text=True)
            self.assertIn('420.000 nC，平均电流 210.000 µA', result.stdout)
