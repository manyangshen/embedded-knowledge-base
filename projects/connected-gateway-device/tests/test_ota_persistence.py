import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / 'ota_persistence.py'
spec = importlib.util.spec_from_file_location('ota_persistence', path)
ota = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ota)


class PersistenceTest(unittest.TestCase):
    def test_reboots_and_disk_bytes(self):
        for checkpoint, image, source in [('before', 'old', 'config-v1.bin'),
                                          ('during', 'old', 'config-v1.bin'),
                                          ('complete', 'old', 'config-v1.bin'),
                                          ('confirmed', 'new', 'config-v2.bin')]:
            with self.subTest(checkpoint=checkpoint), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                output = ota.scenario(root, checkpoint)
                self.assertEqual(output, f'image={image} calibration=1375 source={source}')
                self.assertEqual(ota.read_record(root / source, 1 if image == 'old' else 2), 1375)
                if checkpoint == 'during':
                    self.assertEqual((root / 'config-v2.bin').stat().st_size, 5)
                if checkpoint == 'complete':
                    self.assertEqual(ota.read_record(root / 'config-v2.bin', 2), 1375)

    def test_all_persisted_prefixes(self):
        output = subprocess.check_output([sys.executable, str(path), '--sweep'], text=True)
        rows = output.splitlines()
        self.assertEqual(len(rows), 14)
        for i, row in enumerate(rows):
            self.assertTrue(row.startswith(f'bytes={i:2}/13 before=old '))
            self.assertTrue(row.endswith('confirm=no after=image=old calibration=1375 source=config-v1.bin'
                                         if i < 13 else
                                         'confirm=yes after=image=new calibration=1375 source=config-v2.bin'))

    def test_valid_but_wrong_value_cannot_be_confirmed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ota.invoke(root, 'init')
            new = root / 'config-v2.bin'
            ota.durable_write(new, ota.record(2, ota.DEFAULT))
            self.assertEqual(ota.read_record(new, 2), ota.DEFAULT)
            with self.assertRaisesRegex(RuntimeError, 'calibration changed'):
                ota.step(root, 'confirm')
            self.assertEqual(ota.invoke(root, 'boot'), 'image=old calibration=1375 source=config-v1.bin')
            # Compare against persisted v1, not a hard-coded test value.
            ota.durable_write(root / 'config-v1.bin', ota.record(1, 1490))
            ota.invoke(root, 'migrate')
            ota.invoke(root, 'confirm')
            self.assertEqual(ota.invoke(root, 'boot'), 'image=new calibration=1490 source=config-v2.bin')

    def test_bad_confirmation_byte_is_not_silently_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ota.invoke(root, 'init')
            ota.invoke(root, 'migrate')
            for state in (b'', b'\xff', b'\x01\x00'):
                with self.subTest(state=state):
                    ota.durable_write(root / 'boot.bin', state)
                    with self.assertRaisesRegex(RuntimeError, 'invalid boot metadata'):
                        ota.step(root, 'boot')

    def test_silent_default_is_caught_by_value_oracle(self):
        with tempfile.TemporaryDirectory() as d:
            actual = ota.scenario(Path(d), 'confirmed', buggy=True)
            self.assertIn('image=new', actual)  # boot success alone would pass
            with self.assertRaises(AssertionError):
                self.assertIn('calibration=1375 ', actual)
            self.assertIn('calibration=1000 ', actual)

    def test_incomplete_or_corrupt_data_cannot_be_confirmed_or_loaded(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ota.invoke(root, 'init')
            ota.invoke(root, 'partial')
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run([sys.executable, str(path), '--step', 'confirm', '--dir', d],
                               check=True, capture_output=True)
            ota.invoke(root, 'migrate')
            ota.invoke(root, 'confirm')
            data = bytearray((root / 'config-v2.bin').read_bytes())
            data[6] ^= 1
            (root / 'config-v2.bin').write_bytes(data)
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run([sys.executable, str(path), '--step', 'boot', '--dir', d],
                               check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main()
