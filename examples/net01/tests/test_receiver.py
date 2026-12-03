#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'receiver'))
from receiver import Receiver, crc16

BINARY = os.environ.get('E2E_SOURCE', '/tmp/offline_e2e_source')
GROUPS = [[101, 202, 303, 404], [65535, 0, 0x1234, 0xa502]]


def frames(group, online):
    p = subprocess.run([BINARY, str(group), str(online)], check=True,
                       text=True, capture_output=True)
    return [bytes.fromhex(s) for s in p.stdout.splitlines()], p.stderr.strip()


def decode(raw):
    receiver = Receiver()
    records = []
    # Deliberately split across frame boundaries and marker bytes.
    for i in range(0, len(raw), 3):
        records.extend(receiver.feed(raw[i:i + 3]))
    return records, receiver.finish()


class EndToEnd(unittest.TestCase):
    def test_scenarios(self):
        for group, expected in enumerate(GROUPS):
            with self.subTest(group=group):
                normal, normal_status = frames(group, 1)
                offline, offline_status = frames(group, 0)
                records, stats = decode(b''.join(normal))
                self.assertEqual([r['value'] for r in records], expected)
                self.assertEqual((stats['accepted'], stats['crc_failed']), (4, 0))
                print(f'group={group} normal: values={expected} accepted=4; {normal_status}')
                self.assertIn('offline queue=4 dropped=0 frames=0', offline_status)
                print(f'group={group} offline: {offline_status.splitlines()[0]}')
                records, stats = decode(b''.join(offline))
                self.assertEqual([r['value'] for r in records], expected)
                self.assertEqual((stats['accepted'], stats['crc_failed'], stats['possible_duplicates']), (4, 0, 0))
                self.assertIn('final queue=0 dropped=0', offline_status)
                print(f'group={group} recovery: values={[r["value"] for r in records]} accepted=4 queue=0 dropped=0 fifth=0')
                bad = bytearray(offline[1]); bad[2] ^= 1
                records, stats = decode(offline[0] + bad + b''.join(offline[2:]))
                self.assertEqual([r['value'] for r in records], [expected[0], *expected[2:]])
                self.assertEqual((stats['accepted'], stats['crc_failed']), (3, 1))
                print(f'group={group} corruption: accepted=3 crc_failed=1 values={[r["value"] for r in records]}')
                records, stats = decode(offline[0] + offline[0] + b''.join(offline[1:]))
                self.assertEqual([r['value'] for r in records], [expected[0], *expected])
                self.assertEqual([r['possible_duplicate'] for r in records], [False, True, False, False, False])
                self.assertEqual((stats['accepted'], stats['possible_duplicates']), (5, 1))
                print(f'group={group} duplicate: accepted=5 possible_duplicates=1 retained=1 (identity ambiguous)')
                print(f'group={group} frames: {" ".join(f.hex() for f in offline)}')

    def test_boundaries_and_cli(self):
        self.assertEqual(crc16(b'123456789'), 0x29b1)
        fs, _ = frames(1, 0)
        rec, stats = decode(b'\x00\xa5\x03' + fs[2] + fs[0][:3])
        self.assertEqual([r['value'] for r in rec], [0x1234])
        self.assertEqual((stats['discarded_bytes'], stats['truncated_bytes']), (3, 3))
        p = subprocess.run([sys.executable, str(ROOT / 'receiver/receiver.py')],
                           input=fs[0]+fs[0], capture_output=True, check=True)
        lines = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([x['type'] for x in lines], ['sample', 'sample', 'summary'])
        self.assertTrue(lines[1]['possible_duplicate'])
        self.assertEqual(lines[2]['accepted'], 2)
        print('boundary/CLI: CRC vector, invalid header, truncation, streaming and JSON PASS')


if __name__ == '__main__':
    unittest.main(verbosity=2)
