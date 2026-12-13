"""KiCad 10.0.8 DRC/ERC evidence for one self-contained project, not sign-off.

  python3 tools/kicad_evidence.py run INPUT_DIR carrier-clean-sheet NEW_OUTPUT
  python3 tools/kicad_evidence.py verify INPUT_DIR NEW_OUTPUT MANIFEST_SHA256

Use a dedicated input directory containing board, schematic, project, rules and
local libraries. Compare the manifest's input hashes with the intended commit
or archive. Pin the printed digest independently (e.g. reviewed Git commit).
Never reuse one project's results for a different project sharing the PCB.

Only trusted projects with self-contained dependencies: this does not discover
external references, freeze system libraries, reproduce custom probes or prove
rule coverage. Check ignored_checks and applicable limits separately. The
manifest is a tamper check, not proof of who ran KiCad. Exit 0 = four reported
counts zero, 1 = findings/nonzero KiCad result, 2 = unverifiable evidence.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

VERSION = '10.0.8'
FIELDS = ('violations', 'unconnected_items', 'schematic_parity')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    files = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f'unsupported project entry: {path}')
        if path.is_file() and path.suffix != '.kicad_prl':  # KiCad local UI state
            files[path.relative_to(root).as_posix()] = digest(path)
    return files


def inputs(root, stem):
    if not stem or stem.startswith('-') or Path(stem).name != stem:
        raise ValueError('expected a plain project stem')
    files = inventory(root)
    for ext in ('pcb', 'sch', 'pro'):
        name = f'{stem}.kicad_{ext}'
        if name not in files:
            raise ValueError(f'missing {name}')
    return files


def commands(stem):
    flags = ['--format', 'json', '--severity-all', '--exit-code-violations']
    return {
        'drc': ['pcb', 'drc', '--schematic-parity', '--all-track-errors', *flags,
                '-o', '../drc.json', stem + '.kicad_pcb'],
        'erc': ['sch', 'erc', *flags, '-o', '../erc.json', stem + '.kicad_sch'],
    }


def rows(report, key):
    result = report[key]
    if not isinstance(result, list):
        raise ValueError(f'expected array: {key}')
    return result


def summarize(path, kind, args, status):
    report = json.loads(path.read_bytes())
    if (report['source'] != args[-1] or report['kicad_version'] != VERSION
            or sorted(rows(report, 'included_severities')) != ['error', 'exclusion', 'warning']
            or type(status) is not int or status not in (0, 5)):
        raise ValueError(f'check {kind} source/version/severities/exit ({status})')
    if kind == 'drc':
        counts = {key: len(rows(report, key)) for key in FIELDS}
    else:
        sheets = rows(report, 'sheets')
        if not sheets:
            raise ValueError('no ERC sheets')
        counts = {'erc': sum(len(rows(page, 'violations')) for page in sheets)}
    return dict(args=args, exit=status, sha256=digest(path), counts=counts,
                ignored_checks=rows(report, 'ignored_checks'))


def run(root, stem, out, cli):
    before = inputs(root, stem)
    exe = shutil.which(cli)
    if not exe:
        raise ValueError(f'cannot find {cli}')
    exe = str(Path(exe).resolve())
    version = subprocess.check_output([exe, 'version'], text=True).strip()
    if version != VERSION:
        raise ValueError(f'expected KiCad {VERSION}, got {version}')
    if out.resolve().is_relative_to(root.resolve()):
        raise ValueError('output must be outside project')
    out.mkdir()  # Never accept a stale report from a previous run.
    reports = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / 'project'
        shutil.copytree(root, work, symlinks=True, ignore=shutil.ignore_patterns('*.kicad_prl'))
        if inputs(work, stem) != before:
            raise ValueError('copy differs from initial input')
        for kind, args in commands(stem).items():
            status = subprocess.run([exe, *args], cwd=work).returncode
            if inputs(work, stem) != before:
                raise ValueError(f'project changed during {kind}')
            path = out / (kind + '.json')
            shutil.copyfile(Path(tmp) / path.name, path)
            reports[kind] = summarize(path, kind, args, status)
    record = dict(version=version, stem=stem, inputs=before, reports=reports)
    manifest = out / 'manifest.json'
    manifest.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    pin = digest(manifest)
    print('manifest SHA-256:', pin)
    return verify(root, out, pin)


def verify(root, out, pin):
    manifest = out / 'manifest.json'
    if digest(manifest) != pin:
        raise ValueError('manifest SHA-256 mismatch')
    record = json.loads(manifest.read_bytes())
    stem = record['stem']
    if record['version'] != VERSION or record['inputs'] != inputs(root, stem):
        raise ValueError('input set, hash or version mismatch')
    findings = False
    for kind, args in commands(stem).items():
        saved = record['reports'][kind]
        actual = summarize(out / (kind + '.json'), kind, args, saved['exit'])
        if actual != saved:
            raise ValueError(f'{kind} report mismatch')
        findings |= bool(actual['exit'] or any(actual['counts'].values()))
        print(kind, actual['counts'], 'exit', actual['exit'], 'ignored:', actual['ignored_checks'])
    print('Host CAD only. No manufacturing, assembly or power-on authorization.')
    return int(findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(required=True)
    launch = sub.add_parser('run')
    launch.add_argument('project', type=Path)
    launch.add_argument('stem')
    launch.add_argument('output', type=Path)
    launch.add_argument('--cli', default='kicad-cli')
    check = sub.add_parser('verify')
    check.add_argument('project', type=Path)
    check.add_argument('output', type=Path)
    check.add_argument('sha256')
    args = parser.parse_args()
    try:
        if hasattr(args, 'stem'):
            return run(args.project, args.stem, args.output, args.cli)
        return verify(args.project, args.output, args.sha256)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError) as exc:
        print('UNVERIFIED:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
