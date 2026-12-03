import importlib.util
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
    def test_equal_strata_but_overall_increase(self):
        spec = importlib.util.spec_from_file_location('repairs', ROOT / 'tools/repair_groups.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _, groups, totals = module.analyze(ROOT / 'tools/data/repair-simpson.csv')
        for hw in ('A', 'B'):
            old_r, old_n = groups['old', hw]
            new_r, new_n = groups['new', hw]
            self.assertEqual(old_r * new_n, new_r * old_n)
        old_r, old_n = totals['old']
        new_r, new_n = totals['new']
        self.assertGreater(new_r * old_n, old_r * new_n)
        self.assertIn('overall firmware=new: returns=37/100 (37.0%)', run(ROOT / 'tools/repair_groups.py'))


if __name__ == '__main__':
    unittest.main()
