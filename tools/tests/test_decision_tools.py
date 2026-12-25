import importlib.util
from fractions import Fraction
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], text=True, capture_output=True, check=True).stdout


class BudgetTest(unittest.TestCase):
    def test_baseline(self):
        out = run(ROOT / 'tools/uart_buffer_budget.py', '--baud', '921600', '--blackout-ms', '3', '--writable', '277')
        self.assertIn('921600 / 10 = 92160', out)
        self.assertIn('92160 × 0.003 s = 276.480', out)
        self.assertIn('capacity lower bound = 277', out)

    def test_flow_and_frame(self):
        out = run(ROOT / 'tools/uart_buffer_budget.py', '--baud', '115200', '--data-bits', '7', '--parity', 'even', '--stop-bits', '2', '--blackout-ms', '10', '--writable', '20', '--flow', 'rtscts', '--reaction-ms', '1', '--inflight-bytes', '2')
        self.assertIn('= 11', out)
        self.assertIn('capacity lower bound = 13', out)
        self.assertIn('sufficient for model', out)


class RepairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('repairs', ROOT / 'tools/repair_groups.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.repairs = module

    def test_equal_strata_but_overall_increase(self):
        _, groups, totals = self.repairs.analyze(ROOT / 'tools/data/repair-simpson.csv')
        _, rates = self.repairs.standardized_rates(groups)
        self.assertEqual(rates, {'new': Fraction(1, 4), 'old': Fraction(1, 4)})
        for hw in ('A', 'B'):
            old_r, old_n = groups['old', hw]
            new_r, new_n = groups['new', hw]
            self.assertEqual(old_r * new_n, new_r * old_n)
        old_r, old_n = totals['old']
        new_r, new_n = totals['new']
        self.assertGreater(new_r * old_n, old_r * new_n)
        self.assertIn('overall firmware=new: returns=37/100 (37.0%)', run(ROOT / 'tools/repair_groups.py'))

    def test_unbalanced_standard_weights(self):
        groups = {('new', 'A'): [1, 5], ('new', 'B'): [3, 5],
                  ('old', 'A'): [5, 25], ('old', 'B'): [2, 5]}
        weights, rates = self.repairs.standardized_rates(groups)
        self.assertEqual(weights, {'A': Fraction(3, 4), 'B': Fraction(1, 4)})
        self.assertEqual(rates, {'new': Fraction(3, 10), 'old': Fraction(1, 4)})

    def test_missing_cell_does_not_mean_zero(self):
        groups = {('new', 'A'): [1, 5], ('new', 'B'): [3, 5], ('old', 'A'): [5, 25]}
        with self.assertRaisesRegex(ValueError, '固件=old 硬件=B'):
            self.repairs.standardized_rates(groups)
        self.assertIn('未做硬件构成标准化', self.repairs.mix_summary(groups))
        self.assertEqual(len(groups), 3)

    def test_malformed_repair_file_exits_cleanly(self):
        sample = (ROOT / 'tools/data/repair-simpson.csv').read_text()
        bad = [sample.rsplit(',', 1)[0], sample.replace('returns,', 'returns,returns,'),
               sample.replace('observed', 'unknown'), sample.replace('A,10,1,', 'A,10,11,'),
               sample + sample.splitlines()[1], sample.replace('03-31', '03-30', 1),
               sample.replace('A,10,1,', 'A,10,1,1,')]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rows.csv'
            for i, text in enumerate(bad):
                with self.subTest(case=i):
                    path.write_text(text)
                    p = subprocess.run([sys.executable, str(ROOT / 'tools/repair_groups.py'), str(path)],
                                       capture_output=True, text=True)
                    self.assertEqual(p.returncode, 2, p.stdout)
                    self.assertNotIn('Traceback', p.stderr)
                    self.assertFalse(p.stdout)


if __name__ == '__main__':
    unittest.main()
