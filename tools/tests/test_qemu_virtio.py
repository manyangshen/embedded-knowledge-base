"""Check real QEMU traces and negative controls, without requiring QEMU in CI."""
from pathlib import Path
import subprocess
import sys
import unittest

from tools.qemu_virtio_lab import verify

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / 'tools/data/qemu-virtio.txt'


class VirtioTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = TRACE.read_text(encoding='utf-8')

    def test_replay_never_boots(self):
        result = subprocess.run([sys.executable, 'tools/qemu_virtio_lab.py',
                                 '--replay', str(TRACE), '--qemu', 'no-such-qemu'],
                                cwd=ROOT, check=True, text=True, capture_output=True)
        self.assertIn('记录核对通过（未启动虚拟机）', result.stderr)
        self.assertIn('254:0', result.stderr)

    def test_numbers_are_not_fixed(self):
        changed = self.log.replace('virtio0', 'virtio12').replace('254:0', '252:16')
        self.assertEqual(verify(changed), '252:16')

    def test_missing_duplicate_and_swapped_observations(self):
        lines = self.log.splitlines()
        target = next(i for i, line in enumerate(lines) if line.startswith('OBS loaded bus=virtio'))
        loaded, mounted = lines[target:target+2]
        for pair in ([mounted], [loaded, loaded, mounted], [mounted, loaded]):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                verify('\n'.join(lines[:target] + pair + lines[target+2:]))

    def test_mismatched_evidence(self):
        for old, new in [('node=254:0', 'node=254:1'), ('driver=virtio_blk', 'driver=none'),
                         ('loaded bus=none module=1', 'loaded bus=none module=0'),
                         ('mounted bus=virtio0', 'mounted bus=virtio1'),
                         ('fs=devtmpfs node=254:0', 'fs=tmpfs node=254:0'),
                         ('GUEST kernel=', 'GUEST kernel=different-'),
                         ('END virtio', 'Kernel panic')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                verify(self.log.replace(old, new, 1))

    def test_qemu_exit_code_alone_is_not_evidence(self):
        for trace in ('', 'reboot: Power down\n', self.log.split('RUN disk=on')[0]):
            with self.assertRaises(ValueError):
                verify(trace)
