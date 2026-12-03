#!/usr/bin/env python3
"""Decode a binary byte stream from the current six-byte node protocol."""
import argparse
import json
import sys


def crc16(data):
    crc = 0xffff
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ (0x1021 if crc & 0x8000 else 0)) & 0xffff
    return crc


class Receiver:
    def __init__(self):
        self.buffer = bytearray()
        self.seen = set()
        self.stats = dict(accepted=0, crc_failed=0, possible_duplicates=0,
                          discarded_bytes=0, truncated_bytes=0)

    def feed(self, data):
        self.buffer.extend(data)
        records = []
        while self.buffer:
            if self.buffer[0] != 0xa5:
                del self.buffer[0]
                self.stats['discarded_bytes'] += 1
                continue
            if len(self.buffer) < 2:
                break
            if self.buffer[1] != 2:
                del self.buffer[0]
                self.stats['discarded_bytes'] += 1
                continue
            if len(self.buffer) < 6:
                break
            frame = bytes(self.buffer[:6])
            if crc16(frame[:4]) != int.from_bytes(frame[4:], 'big'):
                self.stats['crc_failed'] += 1
                del self.buffer[0]
                self.stats['discarded_bytes'] += 1
                continue
            del self.buffer[:6]
            possible = frame in self.seen
            self.seen.add(frame)
            self.stats['accepted'] += 1
            self.stats['possible_duplicates'] += int(possible)
            records.append(dict(value=int.from_bytes(frame[2:4], 'big'),
                                frame=frame.hex(), possible_duplicate=possible))
        return records

    def finish(self):
        self.stats['truncated_bytes'] += len(self.buffer)
        self.buffer.clear()
        return dict(self.stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', nargs='?', default='-', help='binary capture, or - for stdin')
    args = parser.parse_args()
    receiver = Receiver()
    try:
        stream = sys.stdin.buffer if args.input == '-' else open(args.input, 'rb')
        try:
            read = getattr(stream, 'read1', stream.read)
            while chunk := read(4096):
                for record in receiver.feed(chunk):
                    print(json.dumps(dict(type='sample', **record)))
        finally:
            if stream is not sys.stdin.buffer:
                stream.close()
        print(json.dumps(dict(type='summary', **receiver.finish())))
    except OSError as exc:
        print(f'input error: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
