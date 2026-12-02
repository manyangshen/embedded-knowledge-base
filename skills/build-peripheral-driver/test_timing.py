#!/usr/bin/env python3
"""边界验证：调用命令行并检查输入错误与数值比较。"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SAMPLE = json.loads((HERE / 'input.json').read_text(encoding='utf-8'))


class TimingTest(unittest.TestCase):
    def run_case(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            path.write_text(json.dumps(data), encoding='utf-8')
            return subprocess.run([sys.executable, str(HERE / 'timing.py'), str(path)],
                                  capture_output=True, text=True, check=False)

    def test_i2c_zero_hold_limit_and_measurement(self):
        data = copy.deepcopy(SAMPLE)
        data['i2c'].update(min_hold_ns=0, hold_ns=0)
        result = self.run_case(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('hold: 0 ns，最低 0 ns，合格', result.stdout)
        self.assertIn('表注、具体器件要求及实际波形', result.stdout)

    def test_positive_hold_still_compared(self):
        data = copy.deepcopy(SAMPLE)
        data['i2c'].update(min_hold_ns=80, hold_ns=79)
        result = self.run_case(data)
        self.assertEqual(result.returncode, 0)
        self.assertIn('hold: 79 ns，最低 80 ns，不合格', result.stdout)

    def test_invalid_hold_limits(self):
        for value in (-1, True, float('inf'), float('nan'), '0'):
            with self.subTest(value=value):
                data = copy.deepcopy(SAMPLE)
                data['i2c']['min_hold_ns'] = value
                self.assertEqual(self.run_case(data).returncode, 2)

    def test_other_limits_remain_positive(self):
        for bus, key in (('i2c', 'min_setup_ns'), ('spi', 'min_hold_ns')):
            with self.subTest(bus=bus, key=key):
                data = copy.deepcopy(SAMPLE)
                data[bus][key] = 0
                self.assertEqual(self.run_case(data).returncode, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
