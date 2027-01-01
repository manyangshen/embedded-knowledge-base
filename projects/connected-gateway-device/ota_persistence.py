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


class InvalidRecord(RuntimeError):
    """Invalid serialized configuration bytes."""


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
    except (ValueError, struct.error) as exc:
        raise InvalidRecord(f'cannot read {path.name}: {exc}') from exc
    except OSError as exc:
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
        # This migration preserves the unit and scale. A valid record can still
        # contain the wrong value, e.g. a freshly generated factory default.
        if read_record(new, 2) != read_record(old, 1):
            raise RuntimeError('calibration changed during migration')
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


def sweep():
    """Keep every possible prefix of the new record. Boot in fresh processes."""
    length = len(record(2, CALIBRATION))
    for kept in range(length + 1):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            invoke(root, 'init')
            invoke(root, 'migrate')
            new = root / 'config-v2.bin'
            durable_write(new, new.read_bytes()[:kept])
            before = invoke(root, 'boot')
            # A separate check of whether this persisted state could be confirmed.
            try:
                step(root, 'confirm')
            except InvalidRecord:
                accepted = False
            else:
                accepted = True
            after = invoke(root, 'boot')
            old_boot = f'image=old calibration={CALIBRATION} source=config-v1.bin'
            new_boot = f'image=new calibration={CALIBRATION} source=config-v2.bin'
            if (before != old_boot or accepted != (kept == length)
                    or after != (new_boot if accepted else old_boot)
                    or (root / 'config-v1.bin').read_bytes() != record(1, CALIBRATION)):
                raise RuntimeError(f'unexpected persistence result at {kept} bytes: {before}, {accepted}, {after}')
            print(f'bytes={kept:2}/{length} before=old confirm={"yes" if accepted else "no"} after={after}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--sweep', action='store_true', help='test all persisted prefix lengths of v2')
    mode.add_argument('--step', choices=('init', 'partial', 'migrate', 'confirm', 'boot'))
    parser.add_argument('--dir', type=Path)
    parser.add_argument('--buggy', action='store_true', help='inject silent-default fault')
    args = parser.parse_args()
    if args.sweep:
        if args.dir or args.buggy:
            parser.error('--sweep uses independent temporary directories without --buggy')
        sweep()
    elif args.step:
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
