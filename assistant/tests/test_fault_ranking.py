import contextlib
import io
from pathlib import Path
import unittest

from assistant.assistant import branch_matches, index, query_terms, search


class FaultRankingTests(unittest.TestCase):
    def test_branch_requires_two_independent_clues(self):
        query = '总线空闲时SCL拉低不释放，复位从机后恢复'
        _, terms, expanded, _ = query_terms(query, [])
        self.assertTrue(branch_matches(query, '总线 SCL 高低时间和电平', ['总线'], terms, expanded))
        self.assertFalse(branch_matches(query, '复位入口和复位路径', ['复位'], terms, expanded))

    def test_parameter_symptom_prefers_relevant_branch_section(self):
        documents = [
            (Path('docs/diagnosis/bus.md'), {'id': 'fault', 'keywords': ['上拉']}, '总线诊断',
             [('分支决策表', '上拉波形及灌电流需要测量。')]),
            (Path('docs/problems/bus.md'), {'id': 'problem', 'keywords': []}, '总线问题',
             [('背景', '这里描述上拉波形和其他背景信息。'),
              ('分支判据：电气条件', '观察上拉波形，核算灌电流及设备限制。')]),
            (Path('docs/problems/other.md'), {'id': 'other', 'keywords': ['复位']}, '启动问题',
             [('分支判据', '复位入口的内容需要确认复位路径。')]),
        ]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            search('上拉波形变陡后器件发烫，复位后仍然发热', 3, documents)
        self.assertIn('引用：problem / 分支判据：电气条件', output.getvalue().split('2. ')[0])

    def test_spoken_synonyms(self):
        for query, expected in [('上帧没更新', '旧数据'), ('引脚有尖峰', '毛刺'),
                                ('器件发烫', '温升'), ('信号拉低不释放', '总线挂死'),
                                ('换长线或短线', '线长'), ('乒乓缓冲交替', '缓冲切半'),
                                ('旧半区', '旧数据'), ('缓冲区切换', '所有权')]:
            _, terms, _, _ = query_terms(query, [])
            self.assertIn(expected, terms)

    def test_spoken_symptoms_return_relevant_problem_branch_first(self):
        documents = list(index())
        cases = [
            ('I2C 换了较长的线缆后数据不对，短线正常如何排查',
             'docs/problems/i2c-speedup-read-errors.md'),
            ('I2C 短线读取正常，长线读数异常，怎么查',
             'docs/problems/i2c-speedup-read-errors.md'),
            ('DMA 乒乓缓冲交替后拿到旧半区，怎么定位',
             'docs/problems/dma-cache-stale-data.md'),
            ('DMA 双缓冲切换后拿到上一个半区的数据，哪里出错',
             'docs/problems/dma-cache-stale-data.md'),
        ]
        for query, path in cases:
            with self.subTest(query=query):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    search(query, 3, documents)
                first = output.getvalue().split('2. ', 1)[0]
                self.assertIn(' / 分支判据 / ' + path, first)

    def test_spoken_clue_does_not_promote_unrelated_branch(self):
        query = 'DMA 双缓冲切换后旧半区的数据不对'
        _, terms, expanded, _ = query_terms(query, [])
        self.assertFalse(branch_matches(query, '总线线长影响上升时间。', [], terms, expanded))


if __name__ == '__main__':
    unittest.main()
