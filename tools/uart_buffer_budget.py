#!/usr/bin/env python3
"""Estimate free receive space needed during a service blackout."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_CEILING


def decimal_number(text):
    try:
        result = Decimal(text)
        if not result.is_finite():
            raise ValueError
        return result
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError('must be a finite number')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baud', type=decimal_number, required=True)
    p.add_argument('--data-bits', type=int, choices=range(5, 10), default=8)
    p.add_argument('--parity', choices=('none', 'even', 'odd'), default='none')
    p.add_argument('--stop-bits', type=decimal_number, choices=(Decimal('1'), Decimal('1.5'), Decimal('2')), default=Decimal('1'))
    p.add_argument('--blackout-ms', type=decimal_number, required=True)
    p.add_argument('--writable', type=int, required=True, help='free bytes at blackout start')
    p.add_argument('--storage-bytes-per-frame', type=int,
                   help='bytes used for each stored frame (default: data bits rounded up to whole bytes)')
    p.add_argument('--flow', choices=('none', 'rtscts'), default='none')
    p.add_argument('--reaction-ms', type=decimal_number, help='worst time after stop signal until last frame arrives')
    p.add_argument('--inflight-bytes', type=int, default=0,
                   help='storage bytes for extra whole frames not covered by reaction time')
    a = p.parse_args()
    if a.baud <= 0 or a.blackout_ms < 0 or a.writable < 0 or a.inflight_bytes < 0:
        p.error('baud must be positive; times and capacities must be nonnegative')
    if a.flow == 'rtscts' and (a.reaction_ms is None or a.reaction_ms < 0):
        p.error('rtscts requires nonnegative --reaction-ms')
    if a.flow == 'none' and (a.reaction_ms is not None or a.inflight_bytes):
        p.error('reaction and inflight apply only to flow control')
    minimum_storage = (a.data_bits + 7) // 8
    storage_bytes = a.storage_bytes_per_frame
    if storage_bytes is None:
        storage_bytes = minimum_storage
    if storage_bytes < minimum_storage:
        p.error(f'--storage-bytes-per-frame must be at least {minimum_storage} for {a.data_bits} data bits')
    extra_frames, remainder = divmod(a.inflight_bytes, storage_bytes)
    if remainder:
        p.error('--inflight-bytes must be a whole multiple of --storage-bytes-per-frame')

    bits = Decimal(1 + a.data_bits + (a.parity != 'none')) + a.stop_bits
    rate = a.baud / bits
    duration = a.blackout_ms if a.flow == 'none' else min(a.blackout_ms, a.reaction_ms)
    seconds = duration / 1000
    arrival = a.baud * seconds / bits
    rounded_frames = int(arrival.to_integral_value(rounding=ROUND_CEILING))
    buffered_frames = rounded_frames + extra_frames
    needed = buffered_frames * storage_bytes
    print(f'frame bits = 1 start + {a.data_bits} data + {int(a.parity != "none")} parity + {a.stop_bits} stop = {bits}')
    print(f'frame rate = {a.baud} / {bits} = {rate} frames/s')
    print(f'arrivals = {rate} × {seconds} s = {arrival} frames; ceil = {rounded_frames}')
    print(f'buffered frames = {rounded_frames} + {extra_frames} extra in-flight = {buffered_frames}; storage = {storage_bytes} bytes/frame')
    print(f'capacity lower bound = {needed} writable bytes; available = {a.writable}; {"sufficient for model" if a.writable >= needed else "insufficient"}')
    print('Measure: worst blackout, initial occupancy, peer stop latency/in-flight frames, FIFO/DMA behavior and safety margin.')
    if a.flow == 'rtscts':
        print('Assumption: stop asserted at blackout start, peer obeys within reaction time and stays stopped; extra frames do not overlap reaction time.')


if __name__ == '__main__':
    main()
