"""明确不满足案例前提时，保留通用分层路线。"""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from assistant.assistant import negated_requirement


class ApplicabilityTest(unittest.TestCase):
    def test_negation_is_local_and_explicit(self):
        for query in ('没有使用 DMA', '未启用 D-Cache', 'DMA 已关闭', '非 DMA'):
            with self.subTest(query=query):
                self.assertTrue(any(negated_requirement(query, x) for x in ('DMA', 'D-Cache')))
        for query in ('DMA 接收', '没有示波器，使用 DMA', 'DMA 没有丢包'):
            self.assertFalse(negated_requirement(query, 'DMA'))

    def test_serial_without_case_prerequisite(self):
        queries = ('串口偶发丢字节', 'STM32F7 Zephyr 3.7.0 串口中断接收没有使用 DMA 丢字节',
                   'STM32F7 Zephyr 3.7.0 没有启用 D-Cache 串口接收丢字节')
        for query in queries:
            with self.subTest(query=query):
                proc = subprocess.run([sys.executable, str(ROOT / 'assistant/assistant.py'), 'search', query, '--top', '5'], cwd=ROOT, capture_output=True, text=True, check=True)
                references = [line for line in proc.stdout.splitlines() if '引用：' in line]
                self.assertTrue(any('ekb-fault-000001' in line or 'ekb-doc-000192' in line for line in references), proc.stdout)
                self.assertNotIn('ekb-doc-000199', '\n'.join(references), proc.stdout)
                if '没有使用 DMA' in query:
                    self.assertIn('ekb-doc-000192', references[0], proc.stdout)


if __name__ == '__main__':
    unittest.main()
