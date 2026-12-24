"""日志线索与设备号对照只验证可观测事实。"""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock
import unittest

from assistant.assistant import excerpt, index, search
from docs.problems.linux_boot_log_diag import findings
from docs.problems.linux_device_check import compare, inspect

ROOT = Path(__file__).resolve().parents[2]


class LinuxLogTests(unittest.TestCase):
    def test_separate_devices_do_not_form_one_diagnosis(self):
        data = 'sensor0 probe success\nsensor1 /dev node missing'
        for args in (['docs/problems/linux_boot_log_diag.py'],
                     ['assistant/assistant.py', 'analyze', '--format', 'linux']):
            result = subprocess.run([sys.executable, *args], input=data, cwd=ROOT,
                                    text=True, check=True, capture_output=True)
            self.assertIn('第 1 行 驱动 probe 层', result.stdout)
            self.assertIn('第 2 行 用户接口层', result.stdout)
            self.assertNotIn('probe 成功但', result.stdout)

    def test_negation_and_near_matches(self):
        for message in ['no compatible mismatch', '未见 compatible 不匹配', '没有compatible 不匹配',
                        'incompatible mismatch', 'module loaded', 'no probe success',
                        'probe not -517', 'error -517', 'probe error -5170', 'probe -517.5',
                        'probe -EPROBE_DEFERRED', 'probe success; sensor2: error -517']:
            with self.subTest(message=message):
                clues = list(findings(message))
                if message.startswith('probe success;'):
                    self.assertEqual(len(clues), 1)
                    self.assertIn('探测成功', clues[0][1])
                else:
                    self.assertEqual(clues, [])

    def test_defer_and_retry_are_independent(self):
        for reason in ('probe error -517', 'probe failed with error -517', '-EPROBE_DEFER'):
            clues = list(findings(f'foo {reason}\nfoo probe success'))
            self.assertEqual([c[0] for c in clues], [1, 2])
            self.assertIn('延迟探测', clues[0][1])
            self.assertIn('探测成功', clues[1][1])

    def test_multiple_observations_survive(self):
        clues = list(findings('sysfs: compatible mismatch; module not loaded'))
        self.assertEqual(len(clues), 2)
        self.assertIn('不匹配', clues[0][1])
        self.assertIn('未加载', clues[1][1])


class DeviceNumberTests(unittest.TestCase):
    def test_number_and_type_must_both_match(self):
        node = SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=os.makedev(1, 3))
        self.assertIn('一致', compare('1:3', node, False))
        self.assertIn('与 sysfs 不符', compare('1:5', node, False))
        self.assertIn('类型不符', compare('1:3', node, True))
        node.st_mode = stat.S_IFBLK
        self.assertIn('一致', compare('1:3', node, True))

    def test_absent_and_permission_denied_are_distinct(self):
        attr, node = Mock(), Mock()
        attr.read_text.return_value = '4:64\n'
        node.stat.side_effect = FileNotFoundError
        output = StringIO()
        with redirect_stdout(output):
            inspect(attr, node, False)
            node.stat.side_effect = PermissionError
            with self.assertRaises(PermissionError):
                inspect(attr, node, False)
        self.assertIn('当前视图中不存在', output.getvalue())
        attr.read_text.side_effect = FileNotFoundError
        node.reset_mock()
        with redirect_stdout(output):
            inspect(attr, node, False)
        node.stat.assert_not_called()
        self.assertIn('缺少 sysfs', output.getvalue())


class LinuxSearchTests(unittest.TestCase):
    def test_complete_device_path_prefers_specific_section(self):
        documents = list(index())
        for query, expected in [
            ('QEMU 没有 /dev/vda', 'QEMU 没有 /dev/vda'),
            ('QEMU 找不到 /dev/vda', 'QEMU 没有 /dev/vda'),
            ('QEMU 没有 /dev/vda1', '分支判据'),
            ('Linux /dev 节点找不到', '分支判据'),
            ('Waiting for root device', 'Buildroot 串口登录'),
            ('cannot use stdio by multiple character devices', 'Buildroot 串口登录'),
        ]:
            with self.subTest(query=query):
                output = StringIO()
                with redirect_stdout(output):
                    search(query, 1, documents)
                self.assertIn(' / ' + expected + ' / ', output.getvalue())

    def test_excerpt_preserves_sysfs_placeholders(self):
        snippet = excerpt('<summary>先读取 `/sys/class/<类>/<设备>/dev` 中的设备号。</summary>',
                          ['dev'], [], set())
        self.assertIn('/sys/class/<类>/<设备>/dev', snippet)
        self.assertNotIn('summary', snippet)
