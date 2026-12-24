"""用同一缺口的不同解释和交换应答方的反例检查助理。"""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / 'assistant/assistant.py'


def analyze(fmt, text, *, success=True):
    result = subprocess.run([sys.executable, str(CLI), 'analyze', '--format', fmt],
                            cwd=ROOT, input=text, text=True, capture_output=True)
    if result.returncode != (0 if success else 2):
        raise AssertionError((text, result.returncode, result.stdout, result.stderr))
    return result.stdout


class CommunicationTest(unittest.TestCase):
    def test_both_layers_and_explicit_zero(self):
        output = analyze('uart', '{"ore":1,"queue_full":1,"sequence_gaps":1}')
        self.assertIn('接收溢出', output)
        self.assertIn('队列满', output)
        self.assertIn('序号缺口 1 帧', output)
        self.assertIn('证据不足', output)
        output = analyze('uart', '{"ore":0,"queue_full":1,"sequence_gaps":1}')
        self.assertNotIn('接收溢出', output)
        self.assertIn('消费者', output)
        self.assertNotIn('ore、', output)

    def test_unknown_and_zero_are_distinct(self):
        self.assertIn('ore、', analyze('uart', '{"queue_full":1}'))
        self.assertIn('ORE 计数是否上涨', analyze('uart', '{}'))
        self.assertIn('未定位', analyze('uart', '{"ore":0,"queue_full":0}'))
        self.assertIn('首次缺口', analyze('uart', '{"ore":0,"sequence_gaps":3}'))

    def test_standalone_and_assistant_share_other_layers(self):
        data = '{"fe":1,"ne":1,"ring_overwrites":1,"parse_drops":1,"dma_errors":2}'
        output = analyze('uart', data)
        script = ROOT / 'docs/problems/uart_layer_diag.py'
        result = subprocess.run([sys.executable, str(script)], text=True, capture_output=True,
                                check=True, input=data)
        for clue in ('噪声错误', '环形缓冲发生覆盖', '解析层有丢弃', 'DMA 错误'):
            self.assertIn(clue, result.stdout)
            self.assertIn(clue, output)

    def test_invalid_counts(self):
        for text in ['[]', '{"ore":true}', '{"ore":0.5}', '{"ore":-1}', '{"ore":1,"ore":0}',
                     '{"ores":1}', '{"ore":null}', 'ore=0']:
            with self.subTest(text=text):
                self.assertEqual('', analyze('uart', text, success=False))

    def test_repeated_start_keeps_count_and_changes_direction(self):
        output = analyze('i2c', 'S A0 A 10 A Sr A1 A 12 A 34 N P')
        self.assertIn('0x50 写，第 9 拍地址 ACK', output)
        self.assertIn('0x50 读，第 27 拍地址 ACK', output)
        self.assertIn('第 45 拍主机 NACK', output)
        self.assertNotIn('地址 NACK', output)
        self.assertIn('请求长度', output)

    def test_nack_phases_and_missing_final_nack(self):
        for trace, expected in [('s a1 n p', '第 9 拍地址 NACK'),
                                ('S A0 A 10 N P', '第 18 拍写数据 NACK'),
                                ('S A0 A 10 A Sr A1 N P', '第 27 拍地址 NACK'),
                                ('S A1 A 12 A P', '未见预期的读结束 NACK'),
                                ('S A0 A P', '本段仅有地址'),
                                ('S A1 A 12 N Sr A3 A 34 N P', '第 36 拍主机 NACK')]:
            with self.subTest(trace=trace):
                self.assertIn(expected, analyze('i2c', trace))

    def test_incomplete_or_out_of_scope_has_no_partial_diagnosis(self):
        for text in ['S P', 'A0 A P', 'S A0 A', 'S A0 P', 'S A1 A P', 'S A1 A 12 P',
                     'S A0 A Sr P', 'S A0 A Sr A1 ? P', 'S A0 N 11 A P', 'S G1 A P',
                     'S F0 A 23 A P', 'S 00 A P', 'S A0 A P S A1 N P']:
            with self.subTest(trace=text):
                self.assertEqual('', analyze('i2c', text, success=False))


if __name__ == '__main__':
    unittest.main()
