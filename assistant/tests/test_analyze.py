"""CLI contracts for raw evidence and conservative conclusions."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / 'assistant/assistant.py'


class AnalyzeTest(unittest.TestCase):
    def run_cli(self, *args, text=None):
        return subprocess.run([sys.executable, str(CLI), 'analyze', *args], input=text,
                              text=True, capture_output=True, cwd=ROOT)

    def assert_contract(self, output):
        for label in ('引用位置：', '适用条件：', '当前判断：', '仍缺的证据：', '成本最低的下一次验证：', '证据不足'):
            self.assertIn(label, output)

    def test_raw_error_stdin(self):
        result = self.run_cli(text='Rx buffer should be placed in a nocache memory region\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_contract(result.stdout)
        self.assertIn('上游现象与证据', result.stdout)
        self.assertIn('不能仅凭报错', result.stdout)

    def test_insufficient_and_configuration(self):
        for text in ('设备不工作', 'CONFIG_DCACHE=y'):
            with self.subTest(text=text):
                result = self.run_cli(text=text)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_contract(result.stdout)
        self.assertIn('片段不能证明', self.run_cli(text='CONFIG_DCACHE=y').stdout)

    def test_csv_file_and_stdin(self):
        path = ROOT / 'tools/data/repair-simpson.csv'
        for args, data in ((('--format', 'csv', '--input', str(path)), None),
                           (('--format', 'csv'), path.read_text())):
            result = self.run_cli(*args, text=data)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_contract(result.stdout)
            self.assertIn('固件=new 总体: 37/100 (37.0%)', result.stdout)
            self.assertIn('固件=new 硬件=A: 1/10 (10.0%)', result.stdout)
            self.assertIn('标准化返修比例为 new=25.0%、old=25.0%', result.stdout)

    def test_csv_missing_cohort_keeps_observed_counts(self):
        lines = (ROOT / 'tools/data/repair-simpson.csv').read_text().splitlines()
        result = self.run_cli('--format', 'csv', text='\n'.join(lines[:-1]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('固件=old 总体: 13/100', result.stdout)
        self.assertIn('缺少固件=new 硬件=B', result.stdout)
        self.assertNotIn('标准化返修比例为', result.stdout)

    def test_csv_invalid_and_unknown_schema(self):
        result = self.run_cli('--format', 'csv', text='firmware,hardware,observed,returns,window_start,window_end\nx,A,1,2,2026-01-01,2026-01-02\n')
        self.assertEqual(result.returncode, 2)
        result = self.run_cli('--format', 'csv', text='time,current\n1,20\n')
        self.assertEqual(result.returncode, 0)
        self.assert_contract(result.stdout)
        self.assertIn('未推断数据含义', result.stdout)

    def test_empty(self):
        self.assertEqual(self.run_cli(text=' ').returncode, 2)


if __name__ == '__main__':
    unittest.main()
