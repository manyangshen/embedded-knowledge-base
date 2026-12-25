import contextlib
import io
from pathlib import Path
import unittest

from assistant.assistant import branch_matches, index, query_terms, search, sections


class FaultRankingTests(unittest.TestCase):
    def test_link_anchor_does_not_compete_with_its_target(self):
        question = '外设拔出后收不到新数据'
        source = f'## 使用方法\n请先进入[下一节](guide.md#{question})查看具体的操作方法。'
        docs = [(Path('a.md'), {}, '演示', sections(source)),
                (Path('b.md'), {}, '诊断', sections(f'## {question}\n核对驱动的当前状态及事件记录。'))]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            search(question, 1, docs)
        self.assertIn(f' / {question} / b.md', output.getvalue())
        self.assertIn('[下一节](guide.md)', docs[0][3][0][1])
        sample = '`[示例](guide.md#标题)`\n```text\n[示例](guide.md#标题)\n```'
        self.assertEqual(sections(sample)[0][1], sample)

    def test_complete_chinese_fault_clause_overrides_partial_branch_match(self):
        question = '拔出后没有停止采集'
        heading = '节点已消失，' + question
        for candidate, body, expected in [
            (heading, '拔出后检查服务进程和设备的最后一次采集记录。', heading),
            (heading + '的原因还没查清', '拔出后检查服务进程和设备的最后一次采集记录。', '分支判据'),
            (heading, '此处仅提供其他常见问题的导航。', '分支判据'),
        ]:
            docs = [(Path('docs/problems/device.md'), {}, '设备检查', [
                ('分支判据', '先核对设备拔出后是否还在工作，查看采集记录。'),
                (candidate, body)])]
            output = io.StringIO()
            with self.subTest(candidate=candidate, body=body), contextlib.redirect_stdout(output):
                search(question, 1, docs)
                self.assertIn(f' / {expected} / ', output.getvalue())

    def test_exact_clause_beats_cross_page_synonyms_only_with_body_evidence(self):
        question = '交换通道后读错配置'
        other = (Path('docs/problems/bus.md'), {'keywords': ['读错', '读回错误', '数据错误']},
                 '总线读错', [('分支判据', '读错和数据错误都要检查总线波形与应答。')])
        for body, expected in [
            ('交换通道前后分别记录通道、设备身份和所选增益。', 'channel.md'),
            ('这里只有一个导航入口，详情请看其他章节。', 'bus.md'),
        ]:
            docs = [other, (Path('channel.md'), {}, '通道编号', [(question + '，先看哪项', body)])]
            output = io.StringIO()
            with self.subTest(body=body), contextlib.redirect_stdout(output):
                search(question, 1, docs)
                self.assertIn(expected, output.getvalue())

    def test_fragment_only_link_keeps_readable_text_in_excerpt(self):
        source = '## 简介\n查阅[当前设备的观察步骤](#观察步骤)，记录事件的开始和结束时间。'
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            search('当前设备', 1, [(Path('a.md'), {}, '演示', sections(source))])
        self.assertIn('查阅当前设备的观察步骤，', output.getvalue())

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
