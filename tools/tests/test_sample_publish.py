"""Linux 主机上的发布顺序、拒用条件和锁的作用范围。"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tools import sample_publish as lab


@unittest.skipUnless(sys.platform == 'linux', '需要 Linux 本地文件锁')
class SamplePublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.current = self.root / 'current'
        self.current.write_text(lab.sample(8), encoding='ascii')
        self.candidate = self.root / 'pending'
        self.lock = self.root / 'publish.lock'

    def test_both_orders_and_lock_identity_from_standalone_script(self):
        script = self.root / 'sample_publish.py'
        script.write_bytes(Path(lab.__file__).read_bytes())
        output = subprocess.run([sys.executable, '-I', str(script)], cwd=self.root,
                                check=True, capture_output=True, text=True, timeout=60).stdout
        rows = output.splitlines()
        for pos, order in [(0, '9 then 10'), (5, '10 then 9')]:
            self.assertEqual(rows[pos], 'ORDER ' + order)
            pids = set()
            for i, n in enumerate((9, 10), 1):
                match = re.fullmatch(rf'READY request={n} pid=([1-9]\d*) snapshot=8', rows[pos + i])
                self.assertIsNotNone(match)
                pids.add(match[1])
            self.assertEqual(len(pids), 2)
        self.assertEqual(rows[3:5], [
            'STEP request=9 split=9 seen=8 action=publish current=9',
            'STEP request=10 split=10 seen=9 action=publish current=10',
        ])
        self.assertEqual(rows[8:], [
            'STEP request=10 split=10 seen=8 action=publish current=10',
            'STEP request=9 split=9 seen=10 action=stale current=10',
            'CHECK request=10 seen=8 action=invalid current=8',
            'CHECK request=9 seen=8 action=publish current=9',
            'CHECK request=9 seen=9 action=duplicate current=9',
            'LOCK target=current before=blocked same_inode=0 after=acquired released=acquired',
            'LOCK target=publish.lock before=blocked same_inode=1 after=blocked released=acquired',
            'EXIT point=before code=23 lock=acquired pending=1 seen=8 retry=publish current=9',
            'EXIT point=after code=23 lock=acquired pending=0 seen=9 retry=duplicate current=9',
        ])

    def test_rejection_leaves_the_published_file_in_place(self):
        before = self.current.stat()
        for record, reason in [
            (b'X:10:A3B3\n', 'invalid'), (b':10:A3B3\n', 'invalid'),
            (b'Y::A3B3\n', 'invalid'), (b'Y:10:A3\n', 'invalid'),
            (b'Y:10:A3B3\nY:9:A3B3\n', 'invalid'), (b'Y:010:A3B3\n', 'invalid'),
            (b'Y:9:A3B3\n', 'mismatch'),
        ]:
            with self.subTest(record=record):
                self.candidate.write_bytes(record)
                self.assertEqual(lab.publish(self.root, self.candidate, 10), (8, reason))
                self.assertEqual(self.current.stat().st_ino, before.st_ino)
                self.assertEqual(self.current.read_bytes(), b'Y:8:A3B3\n')
                self.assertEqual(lab.try_lock(self.lock), 'acquired')

    def test_compare_numeric_request_ids_and_reject_duplicates(self):
        for request, seen, action in [(10, 8, 'publish'), (9, 10, 'stale'), (10, 10, 'duplicate'),
                                      (99, 10, 'publish'), (100, 99, 'publish')]:
            before = self.current.stat()
            self.candidate.write_text(lab.sample(request), encoding='ascii')
            self.assertEqual(lab.publish(self.root, self.candidate, request), (seen, action))
            self.assertEqual(lab.number_in(self.current), max(request, seen))
            if action != 'publish':
                self.assertEqual(self.current.stat().st_ino, before.st_ino)

    def test_unknown_baseline_or_replace_error_never_claims_success(self):
        self.candidate.write_text(lab.sample(10), encoding='ascii')
        self.current.unlink()
        with self.assertRaises(FileNotFoundError):
            lab.publish(self.root, self.candidate, 10)
        self.current.write_bytes(b'Y::A3B3\n')
        with self.assertRaises(ValueError):
            lab.publish(self.root, self.candidate, 10)
        self.assertEqual(self.current.read_bytes(), b'Y::A3B3\n')
        self.current.write_text(lab.sample(8), encoding='ascii')
        with self.assertRaises(OSError):
            lab.publish(self.root, self.candidate, 10, replace=Mock(side_effect=OSError('injected')))
        self.assertEqual(lab.number_in(self.current), 8)
        self.assertEqual(lab.try_lock(self.lock), 'acquired')
        self.assertEqual(lab.publish(self.root, self.candidate, 10), (8, 'publish'))

    def test_lock_covers_read_and_replace_even_when_workers_take_turns(self):
        # 顺序放行本身发现不了漏锁。在真实读取和替换时用独立的 open 探测锁。
        original_read, original_replace = lab.number_in, lab.os.replace
        observed = []

        def read(path):
            observed.append((path, lab.try_lock(self.lock)))
            return original_read(path)

        def replace(src, dst):
            observed.append((dst, lab.try_lock(self.lock)))
            original_replace(src, dst)

        self.candidate.write_text(lab.sample(10), encoding='ascii')
        with patch.object(lab, 'publish_lock', wraps=lab.publish_lock) as lock:
            with patch.object(lab, 'number_in', read):
                lab.publish(self.root, self.candidate, 10, replace=replace)
        lock.assert_called_once_with(self.root)
        self.assertEqual(observed, [(self.current, 'blocked'), (self.candidate, 'blocked'),
                                    (self.current, 'blocked')])
        self.assertEqual(lab.try_lock(self.lock), 'acquired')
