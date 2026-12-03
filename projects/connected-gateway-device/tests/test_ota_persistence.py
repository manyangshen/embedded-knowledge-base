import importlib.util
from pathlib import Path
import subprocess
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
                subprocess.run([__import__('sys').executable, str(path), '--step', 'confirm', '--dir', d],
                               check=True, capture_output=True)
            ota.invoke(root, 'migrate')
            ota.invoke(root, 'confirm')
            data = bytearray((root / 'config-v2.bin').read_bytes())
            data[6] ^= 1
            (root / 'config-v2.bin').write_bytes(data)
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run([__import__('sys').executable, str(path), '--step', 'boot', '--dir', d],
                               check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main()
