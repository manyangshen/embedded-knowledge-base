"""Offline contract tests. Synthetic fixtures, not product evidence."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import kicad_evidence as cad


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'input'
        self.root.mkdir()
        self.out = self.root.parent / 'result'
        for suffix in ('pcb', 'sch', 'pro', 'dru'):
            (self.root / ('board.kicad_' + suffix)).write_text(suffix)
        self.report = dict(source='board.kicad_pcb', kicad_version='10.0.8',
                           included_severities=['error', 'warning', 'exclusion'],
                           ignored_checks=[], violations=[], unconnected_items=[], schematic_parity=[])
        self.erc = dict(self.report, source='board.kicad_sch', sheets=[{'violations': []}])
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def capture(self):
        def execute(argv, cwd):
            kind = argv[2]
            report = self.report if kind == 'drc' else self.erc
            (cwd.parent / (kind + '.json')).write_text(json.dumps(report))
            return subprocess.CompletedProcess(argv, 5 if report.get('unconnected_items') else 0)

        with patch.object(cad.subprocess, 'check_output', return_value='10.0.8\n'), \
                patch.object(cad.subprocess, 'run', side_effect=execute):
            return cad.run(self.root, 'board', self.out, sys.executable)

    def test_zero_and_drift(self):
        self.assertEqual(self.capture(), 0)
        pin = cad.digest(self.out / 'manifest.json')
        for suffix in ('sch', 'pro', 'dru'):
            path = self.root / ('board.kicad_' + suffix)
            path.write_text('changed')
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, 'input set'):
                cad.verify(self.root, self.out, pin)
            path.write_text(suffix)
        (self.root / 'fp-lib-table').write_text('added')
        with self.assertRaisesRegex(ValueError, 'input set'):
            cad.verify(self.root, self.out, pin)

    def test_stale_and_swapped_report(self):
        self.capture()
        with self.assertRaises(FileExistsError):
            self.capture()
        pin = cad.digest(self.out / 'manifest.json')
        self.report['date'] = 'other report with same counts'
        (self.out / 'drc.json').write_text(json.dumps(self.report))
        with self.assertRaisesRegex(ValueError, 'report mismatch'):
            cad.verify(self.root, self.out, pin)
        with self.assertRaisesRegex(ValueError, 'manifest SHA'):
            cad.verify(self.root, self.out, '0' * 64)

    def test_exit_five_unconnected_without_geometry(self):
        self.report['unconnected_items'] = [{'severity': 'error'}]
        self.assertEqual(self.capture(), 1)

    def test_findings_even_on_zero_exit(self):
        self.erc['sheets'].append({'violations': [{'severity': 'warning'}]})
        self.assertEqual(self.capture(), 1)

    def test_missing_arrays_not_zero(self):
        del self.report['schematic_parity']
        with self.assertRaises(KeyError):
            self.capture()

    def test_empty_erc(self):
        self.erc['sheets'] = []
        with self.assertRaisesRegex(ValueError, 'no ERC sheets'):
            self.capture()

    def test_filter_or_source_or_version_drift(self):
        for field, value in [('included_severities', ['error']), ('source', 'other.kicad_pcb'),
                             ('kicad_version', '9.0.8')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                path = self.root.parent / 'drc.json'
                path.write_text(json.dumps(dict(self.report, **{field: value})))
                cad.summarize(path, 'drc', cad.commands('board')['drc'], 0)

    def test_missing_settings(self):
        (self.root / 'board.kicad_pro').unlink()
        with self.assertRaisesRegex(ValueError, 'missing board.kicad_pro'):
            self.capture()


if __name__ == '__main__':
    unittest.main()
