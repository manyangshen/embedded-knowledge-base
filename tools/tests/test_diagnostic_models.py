"""主机教学模型的观测值回归，不代表目标板验证。"""
from pathlib import Path
import subprocess
import tempfile
import unittest


PROBLEMS = Path(__file__).resolve().parents[2] / 'docs/problems'


def run_model(source, *args):
    with tempfile.TemporaryDirectory() as directory:
        exe = Path(directory) / 'demo'
        subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic',
                        '-O2', str(PROBLEMS / source), '-o', str(exe)], check=True)
        return subprocess.run([str(exe), *args], text=True, capture_output=True, check=True).stdout


class ModelTests(unittest.TestCase):
    def test_equal_completion_different_causes(self):
        output = run_model('rtos_priority_sim.c', '--compare')
        rows = [dict(pair.split('=') for pair in line.split())
                for line in output.splitlines() if line.startswith('busy=')]
        self.assertEqual(len(rows), 4)
        observed = {(r['busy'], r['inherit']): (r['ready'], r['acquired'], r['done'],
                                                r['release_delay'], r['lock_wait'])
                    for r in rows}
        self.assertEqual(observed, {
            ('0', '0'): ('1', '5', '6', '0', '4'),
            ('0', '1'): ('1', '2', '3', '0', '1'),
            ('3', '0'): ('4', '8', '9', '3', '4'),
            ('3', '1'): ('4', '5', '6', '3', '1'),
        })

    def test_cache_directions(self):
        self.assertEqual(run_model('dma_cache_sim.c').splitlines(), [
            'DMA写入2: invalidate前CPU=1, invalidate后CPU=2',
            'CPU写入11: clean前DMA=10, clean后DMA=11',
        ])

    def test_shared_line_can_lose_either_object(self):
        self.assertEqual(run_model('dma_cache_sim.c', '--sharing').splitlines(), [
            'discard: seq=2 counter=0',
            'writeback: seq=1 counter=1',
            'isolated: seq=2 counter=1',
        ])
