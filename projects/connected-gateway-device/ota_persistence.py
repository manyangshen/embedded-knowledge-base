#!/usr/bin/env python3
"""Host OTA model: each firmware invocation reloads actual persisted bytes."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

DEFAULT = 1000
CALIBRATION = 1375  # milliscale, deliberately not the factory default


def record(version, value):
    body = struct.pack('<4sBi', b'CAL!', version, value)
    return body + struct.pack('<I', zlib.crc32(body))


def read_record(path, version):
    try:
        data = path.read_bytes()
        if len(data) != 13 or zlib.crc32(data[:9]) != struct.unpack('<I', data[9:])[0]:
            raise ValueError('invalid length or CRC')
        magic, actual, value = struct.unpack('<4sBi', data[:9])
        if magic != b'CAL!' or actual != version:
            raise ValueError('invalid schema')
        return value
    except (OSError, ValueError, struct.error) as exc:
        raise RuntimeError(f'cannot read {path.name}: {exc}') from exc


def durable_write(path, data):
    with path.open('wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def step(root, action, buggy=False):
    old, new, meta = root / 'config-v1.bin', root / 'config-v2.bin', root / 'boot.bin'
    if action == 'init':
        durable_write(old, record(1, CALIBRATION))
        durable_write(meta, b'\x00')  # old confirmed, new trial pending
    elif action in ('partial', 'migrate'):
        value = read_record(old, 1)
        migrated = record(2, value)
        durable_write(new, migrated[:5] if action == 'partial' else migrated)
    elif action == 'confirm':
        read_record(new, 2)  # refuse to confirm incomplete data
        durable_write(meta, b'\x01')
    elif action == 'boot':
        state = meta.read_bytes()
        if state not in (b'\x00', b'\x01'):
            raise RuntimeError('invalid boot metadata')
        if state == b'\x00':
            image, source, value = 'old', 'config-v1.bin', read_record(old, 1)
        else:
            image, source, value = 'new', 'config-v2.bin', read_record(new, 2)
        if buggy:
            value, source = DEFAULT, 'BUG: silent factory default'
        print(f'image={image} calibration={value} source={source}')


def invoke(root, action, buggy=False):
    cmd = [sys.executable, str(Path(__file__).resolve()), '--step', action, '--dir', str(root)]
    if buggy:
        cmd.append('--buggy')
    return subprocess.check_output(cmd, text=True).strip()


def scenario(root, checkpoint, buggy=False):
    invoke(root, 'init')
    if checkpoint in ('during', 'complete', 'confirmed'):
        invoke(root, 'partial' if checkpoint == 'during' else 'migrate')
    if checkpoint == 'confirmed':
        invoke(root, 'confirm')
    return invoke(root, 'boot', buggy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step', choices=('init', 'partial', 'migrate', 'confirm', 'boot'))
    parser.add_argument('--dir', type=Path)
    parser.add_argument('--buggy', action='store_true', help='inject silent-default fault')
    args = parser.parse_args()
    if args.step:
        if args.dir is None:
            parser.error('--step requires --dir')
        step(args.dir, args.step, args.buggy)
    else:
        for checkpoint in ('before', 'during', 'complete', 'confirmed'):
            with tempfile.TemporaryDirectory() as d:
                print(f'{checkpoint}: {scenario(Path(d), checkpoint)}')
        with tempfile.TemporaryDirectory() as d:
            actual = scenario(Path(d), 'confirmed', True)
            print(f'fault injection: {actual}; value oracle: {"FAIL detected" if f"calibration={CALIBRATION} " not in actual else "MISSED"}')


if __name__ == '__main__':
    main()
