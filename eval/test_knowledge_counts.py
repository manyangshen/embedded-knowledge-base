"""Check that the counting CLIs include the registry and reject invalid metadata."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def run_counter(root, script):
    return subprocess.run(
        [sys.executable, str(root / 'eval' / script)],
        cwd=root, capture_output=True, text=True,
    )


class KnowledgeCountTest(unittest.TestCase):
    def test_current_counters_cover_every_registered_knowledge_entity(self):
        registry = (ROOT / 'docs/id-registry.md').read_text(encoding='utf-8')
        total = len(re.findall(r'^\| ekb-(?:doc|fault)-\d+ \|', registry, re.M))

        coverage = run_counter(ROOT, 'count_coverage.py')
        self.assertEqual(coverage.returncode, 0, coverage.stderr)
        domains = re.findall(r'^(D\d{2}) (\d+)$', coverage.stdout, re.M)
        self.assertEqual([domain for domain, _ in domains], [f'D{i:02}' for i in range(1, 15)])
        self.assertEqual(sum(int(count) for _, count in domains), total)
        self.assertIn(f'领域合计： {total}\n', coverage.stdout)

        verification = run_counter(ROOT, 'count_verification_levels.py')
        self.assertEqual(verification.returncode, 0, verification.stderr)
        levels = re.findall(r'^([a-z-]+): (\d+)$', verification.stdout, re.M)
        self.assertEqual(
            [level for level, _ in levels],
            ['host-compiled', 'simulated', 'source-listed', 'pending'],
        )
        self.assertEqual(sum(int(count) for _, count in levels), total)
        self.assertIn(f'合计: {total}\n', verification.stdout)

    def test_coverage_rejects_invalid_mappings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'eval').mkdir()
            (root / 'docs').mkdir()
            shutil.copyfile(ROOT / 'eval/count_coverage.py', root / 'eval/count_coverage.py')
            (root / 'docs/case.md').write_text('---\nid: ekb-doc-000200\n---\n', encoding='utf-8')
            matrix = root / 'docs/coverage-matrix.md'
            row = '| ekb-doc-000200 | 案例 | D06 |\n'
            for rows, diagnostic in (
                ('', '领域映射与文档不一致'),
                (row * 2, '重复领域映射'),
                (row.replace('D06', 'D15'), '无效主领域'),
            ):
                with self.subTest(diagnostic=diagnostic):
                    matrix.write_text(rows, encoding='utf-8')
                    result = run_counter(root, 'count_coverage.py')
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertIn('ekb-doc-000200', result.stderr)

    def test_verification_accepts_compiled_evidence_and_rejects_unknown_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'eval').mkdir()
            (root / 'docs').mkdir()
            script = 'count_verification_levels.py'
            shutil.copyfile(ROOT / 'eval' / script, root / 'eval' / script)
            (root / 'docs/id-registry.md').write_text(
                '| ekb-doc-000200 | docs/case.md | 案例 |\n', encoding='utf-8',
            )
            case = root / 'docs/case.md'
            case.write_text('---\nid: ekb-doc-000200\nverification_level: host-compiled\n---\n', encoding='utf-8')
            result = run_counter(root, script)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('host-compiled: 1\n', result.stdout)
            self.assertIn('合计: 1\n', result.stdout)

            case.write_text('---\nid: ekb-doc-000200\nverification_level: host-tested\n---\n', encoding='utf-8')
            result = run_counter(root, script)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('ID 或 verification_level 无效: docs/case.md', result.stderr)


if __name__ == '__main__':
    unittest.main()
