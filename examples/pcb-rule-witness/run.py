"""Check a single synthetic KiCad track-width rule against three controls."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

VERSION = '10.0.8'
FIXTURE = Path(__file__).resolve().parent
TRACK = '01234567-1234-4123-8123-000000000010'


def run(working, cli):
    env = os.environ.copy()
    env['LC_ALL'] = 'C'
    for label in ('DATA', 'CACHE', 'CONFIG'):
        directory = working / label.lower()
        directory.mkdir()
        env[f'XDG_{label}_HOME'] = str(directory)
    version = subprocess.check_output([cli, 'version'], env=env, text=True).strip()
    if version != VERSION:
        raise ValueError(f'require KiCad {VERSION}, found {version}')

    for stem, board, has_rule, expected_rc in (
        ('pass', 'pass', True, 0),
        ('fail', 'fail', True, 5),
        ('control', 'fail', False, 0),
    ):
        shutil.copyfile(FIXTURE / f'{board}.kicad_pcb', working / f'{stem}.kicad_pcb')
        (working / f'{stem}.kicad_pro').write_text('{}\n', encoding='utf-8')
        if has_rule:
            shutil.copyfile(FIXTURE / 'sense.kicad_dru', working / f'{stem}.kicad_dru')
        report_path = working / f'{stem}.json'
        proc = subprocess.run(
            [cli, 'pcb', 'drc', '--format', 'json', '--severity-all', '--all-track-errors',
             '--exit-code-violations', '-o', report_path.name, f'{stem}.kicad_pcb'],
            cwd=working, env=env, text=True, capture_output=True, timeout=60)
        if proc.returncode != expected_rc:
            raise ValueError(f'{stem}: expected exit {expected_rc}, got {proc.returncode}\n'
                             f'{proc.stdout}\n{proc.stderr}')
        report = json.loads(report_path.read_text(encoding='utf-8'))
        if (report['kicad_version'] != VERSION or report['source'] != f'{stem}.kicad_pcb'
                or report['unconnected_items']):
            raise ValueError(f'{stem}: unexpected report source, version or connectivity')
        hits = report['violations']
        if expected_rc:
            if len(hits) != 1:
                raise ValueError(f'{stem}: expected exactly one violation, got {len(hits)}')
            hit = hits[0]
            if (hit['type'] != 'track_width' or hit['severity'] != 'error'
                    or 'sense_width' not in hit['description']
                    or [item['uuid'] for item in hit['items']] != [TRACK]):
                raise ValueError(f'{stem}: rule did not match the expected object: {hit}')
        elif hits:
            raise ValueError(f'{stem}: expected zero violations, got {len(hits)}')
        print(f'{stem}: KiCad exit {proc.returncode}, track-width hits {len(hits)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cli', default='kicad-cli', help='KiCad 10.0.8 executable')
    ap.add_argument('--output', type=Path, help='new directory to retain all fixture reports')
    args = ap.parse_args()
    cli = shutil.which(args.cli)
    if not cli:
        ap.error('cannot find KiCad executable')
    cli = str(Path(cli).absolute())
    try:
        if args.output is not None:
            args.output.mkdir()
            run(args.output.resolve(), cli)
        else:
            with tempfile.TemporaryDirectory(prefix='kicad-rule-witness-') as tmp:
                run(Path(tmp), cli)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        ap.exit(1, f'UNVERIFIED: {error}\n')
    print('Synthetic host CAD rule witness only; not product or manufacturing evidence.')


if __name__ == '__main__':
    main()
