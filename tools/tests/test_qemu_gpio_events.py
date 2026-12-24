"""ARM64 真实串口记录和删改观测的反例。测试本身不启动 QEMU。"""
from pathlib import Path
import unittest

from tools.qemu_gpio_events import verify


LOG = (Path(__file__).resolve().parents[1] / 'data/qemu-gpio-events.txt').read_text(encoding='utf-8')


class GpioEventTests(unittest.TestCase):
    def test_replay_and_dynamic_numbering(self):
        verify(LOG)
        verify(LOG.replace('input0=', 'input5=').replace('event0', 'event13').replace('13:64', '13:77'))

    def test_missing_or_inconsistent_evidence(self):
        for original, replacement in [
            ('gpio_keys.ko:\n', ''),
            ('alias platform:gpio-keys', 'alias platform:other'),
            ('OBS alias module=no', 'OBS alias module=yes'),
            ("STEP by-name rc=1", "STEP by-name rc=0"),
            ('OBS by-name module=yes driver=gpio-keys', 'OBS by-name module=yes driver=none'),
            ('OBS input evdev=no event=none node=none\n', ''),
            ('evdev=yes', 'evdev=no'),
            ('node=13:64', 'node=13:65'),
            ('READY /dev/input/event0', 'READY /dev/input/event1'),
            ('OBS linux,code=115', 'OBS linux,code=116'),
            ('k73,', 'k74,'),
            ('EVENT 1 115 1', 'EVENT 1 116 1'),
            ('EVENT 1 116 0\n', ''),
            ('EVENT 1 116 0', 'EVENT 1 116 2'),
            ('EVENT 0 0 0\n', ''),
            ('EVENT 0 0 0', 'EVENT 0 3 0'),
            ('END gpio', 'Kernel panic'),
        ]:
            with self.subTest(original=original):
                self.assertIn(original, LOG)
                with self.assertRaises(ValueError):
                    verify(LOG.replace(original, replacement, 1))

    def test_no_mixing_runs(self):
        first, missing, power, volume = LOG.split('RUN ')[1:]
        for runs in [[], [first], [first, missing, volume, power], [first, missing, power, volume, volume]]:
            with self.subTest(count=len(runs)), self.assertRaises(ValueError):
                verify(''.join('RUN ' + run for run in runs))
