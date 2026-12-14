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
        self.assertIn('921600 / 10 = 92160 frames/s', out)
        self.assertIn('92160 × 0.003 s = 276.480 frames; ceil = 277', out)
        self.assertIn('capacity lower bound = 277', out)

    def test_flow_and_frame(self):
        out = run(ROOT / 'tools/uart_buffer_budget.py', '--baud', '115200', '--data-bits', '7', '--parity', 'even', '--stop-bits', '2', '--blackout-ms', '10', '--writable', '20', '--flow', 'rtscts', '--reaction-ms', '1', '--inflight-bytes', '2')
        self.assertIn('= 11', out)
        self.assertIn('capacity lower bound = 13', out)
        self.assertIn('sufficient for model', out)

    def test_nine_bit_halfword_capacity(self):
        for writable, verdict in ((10, 'insufficient'), (20, 'sufficient for model')):
            with self.subTest(writable=writable):
                out = run(ROOT / 'tools/uart_buffer_budget.py', '--baud', '110000',
                          '--data-bits', '9', '--blackout-ms', '1', '--writable', writable)
                self.assertIn('10000 frames/s', out)
                self.assertIn('buffered frames = 10 + 0 extra in-flight = 10; storage = 2 bytes/frame', out)
                self.assertIn(f'capacity lower bound = 20 writable bytes; available = {writable}; {verdict}', out)

    def test_nine_bit_flow_with_explicit_storage_width(self):
        out = run(ROOT / 'tools/uart_buffer_budget.py', '--baud', '110000', '--data-bits', '9',
                  '--blackout-ms', '10', '--writable', '48', '--flow', 'rtscts',
                  '--reaction-ms', '1', '--storage-bytes-per-frame', '4', '--inflight-bytes', '8')
        self.assertIn('buffered frames = 10 + 2 extra in-flight = 12; storage = 4 bytes/frame', out)
        self.assertIn('capacity lower bound = 48 writable bytes; available = 48; sufficient for model', out)

    def test_nine_bit_invalid_storage_inputs(self):
        for extra_args, diagnostic in (
            (('--storage-bytes-per-frame', '1'), 'must be at least 2 for 9 data bits'),
            (('--flow', 'rtscts', '--reaction-ms', '1', '--inflight-bytes', '1'), 'must be a whole multiple'),
        ):
            with self.subTest(extra_args=extra_args):
                result = subprocess.run(
                    [sys.executable, str(ROOT / 'tools/uart_buffer_budget.py'), '--baud', '110000',
                     '--data-bits', '9', '--blackout-ms', '1', '--writable', '20', *extra_args],
                    text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(diagnostic, result.stderr)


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
