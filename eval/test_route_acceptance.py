#!/usr/bin/env python3
"""检验路线验收的进程退出码和探索性题目的门槛。"""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import run_route_acceptance as acceptance

ROOT = Path(__file__).resolve().parents[1]


class RouteAcceptanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(acceptance.CONFIG.read_text(encoding='utf-8'))
        cls.groups = acceptance.read_queries(acceptance.QUERIES)

    def run_acceptance(self, config, groups):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            config_path = tmp / 'config.json'
            queries_path = tmp / 'queries.md'
            output = tmp / 'results.md'
            config_path.write_text(json.dumps(config, ensure_ascii=False), encoding='utf-8')
            queries_path.write_text('\n'.join(
                f"## {name}\n\n" + '\n'.join(f'- {q}' for q in questions)
                for name, questions in groups.items()) + '\n', encoding='utf-8')
            proc = subprocess.run(
                [sys.executable, str(ROOT / 'eval/run_route_acceptance.py'),
                 '--config', str(config_path), '--queries', str(queries_path),
                 '--output', str(output)], cwd=ROOT, capture_output=True, text=True)
            self.assertTrue(output.exists(), proc.stderr)
            return proc, output.read_text(encoding='utf-8')

    def test_default_report_preserves_historical_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'checkout'
            eval_dir = root / 'eval'
            eval_dir.mkdir(parents=True)
            runner = eval_dir / 'run_route_acceptance.py'
            shutil.copyfile(acceptance.__file__, runner)
            history = eval_dir / 'route-regression-results-2026-12-03.md'
            snapshot = '不可覆盖的历史快照\n'.encode()
            history.write_bytes(snapshot)
            (eval_dir / 'route-regression-queries.md').write_text(
                '## 测试路线\n- 测试查询\n', encoding='utf-8')
            (eval_dir / 'route-acceptance-config.json').write_text(json.dumps({
                '测试路线': [{'id': 'fixture', 'section_keywords': ['判据']}],
            }, ensure_ascii=False), encoding='utf-8')
            (root / 'assistant').mkdir()
            (root / 'assistant' / 'assistant.py').write_text(
                'print("引用：fixture / 判据 / fixture.md")\n', encoding='utf-8')
            reports = Path(tmp) / 'reports'
            reports.mkdir()
            proc = subprocess.run([sys.executable, str(runner)], cwd=root,
                                  env={**os.environ, 'TMPDIR': str(reports),
                                       'TEMP': str(reports), 'TMP': str(reports)},
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(history.read_bytes(), snapshot)
            generated = list(reports.glob('*/route-regression-results.md'))
            self.assertEqual(len(generated), 1, proc.stdout)
            self.assertIn(f'结果已写入 {generated[0]}', proc.stdout)
            self.assertIn('判定：**正确小节**', generated[0].read_text(encoding='utf-8'))

    def test_all_wrong_document_ids_fail(self):
        config = copy.deepcopy(self.config)
        for answers in config.values():
            if isinstance(answers, list):
                for answer in answers:
                    answer['id'] = 'impossible-document-id-for-acceptance-test'
        proc, report = self.run_acceptance(config, self.groups)
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(f'承诺路线（失败计入门槛）：正确小节 0 题；命中文章但错小节 0 题；未命中 {sum(len(q) for name, q in self.groups.items() if isinstance(self.config[name], list))} 题。', proc.stdout)
        self.assertIn('新增 CLI 三类：通过 3 题；失败 0 题', report)

    def test_wrong_section_fails_and_exploratory_does_not(self):
        name = 'I2C 提速读错'
        answers = copy.deepcopy(self.config[name])
        for answer in answers:
            answer['section_keywords'] = ['impossible-section-for-acceptance-test']
        groups = {name: self.groups[name][:1]}
        proc, _ = self.run_acceptance({name: answers}, groups)
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('命中文章但错小节 1 题', proc.stdout)
        proc, report = self.run_acceptance({name: {'route': 'exploratory', 'accepted': answers}}, groups)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('探索性路线（不计入门槛）：正确小节 0 题；命中文章但错小节 1 题', report)

    def test_failed_cli_assertion_still_fails(self):
        name = 'CLI 文件后缀'
        config = copy.deepcopy(self.config[name])
        config['id'] = 'impossible-document-id-for-acceptance-test'
        proc, _ = self.run_acceptance({name: config}, {name: self.groups[name]})
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('失败 1 题', proc.stdout)

    def test_no_results_and_wrong_document_are_misses(self):
        accepted = [{'id': 'expected', 'section_keywords': ['section']}]
        self.assertEqual(acceptance.judge([], accepted)[0], '未命中')
        self.assertEqual(acceptance.judge([('wrong', 'section', 'path')], accepted)[0], '未命中')


if __name__ == '__main__':
    unittest.main()
