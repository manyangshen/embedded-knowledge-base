"""评测产物不得进入检索结果或参与构造检索词表。"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from assistant import assistant


class CorpusIsolationTest(unittest.TestCase):
    def test_index_excludes_evaluation_artifacts_not_engineering_evidence(self):
        excluded = {
            'eval/public/questions.md',
            'eval/holdout/answers.md',
            'docs/batch-log-2099-01-01.md',
            'docs/quality-upgrade-eval-2099-01-01.md',
            'evidence/eval-old-vs-new-20990101/scoring.md',
            'evidence/retest-20990101/answers/task.md',
            'evidence/new-comparison/scoring.md',
            'assistant/examples/01-exact-qa/run-record.md',
        }
        included = {
            'docs/problems/can.md',
            'docs/quality-upgrade-round1-review-2099-01-01.md',
            'evidence/pcb-engineering-20990101/README.md',
            'skills/example/SKILL.md',
            'skills/example/run-record.md',
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(assistant, 'ROOT', Path(tmp)):
            for name in excluded | included:
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('# Example\nCAN\n', encoding='utf-8')
            self.assertEqual({path.as_posix() for path, *_ in assistant.index()}, included)

    def test_can_search_does_not_quote_prior_scores(self):
        result = subprocess.run(
            [sys.executable, 'assistant/assistant.py', 'search', 'CAN 热插拔', '--top', '5'],
            cwd=ROOT, text=True, capture_output=True, check=True)
        self.assertIn('ekb-doc-000144 /', result.stdout)
        self.assertNotIn('/scoring.md', result.stdout)
        self.assertNotIn('quality-upgrade-eval-', result.stdout)


if __name__ == '__main__':
    unittest.main()
