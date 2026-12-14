"""完整小节定位与自然症状检索应分别受保护。"""
import contextlib
import io
from pathlib import Path
import unittest

from assistant.assistant import direct_section, heading_key, index, search


def first(query, documents):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        search(query, 1, documents)
    return output.getvalue()


class SectionRetrievalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = list(index())

    def test_full_headings_across_domains(self):
        for heading, path in [
            ('ADC 循环 DMA：先分清旧数据在何处被覆盖', 'docs/deep/interrupt-and-dma.md'),
            ('Jetson Orin Nano 载板 J2 的 PCIe 对内偏斜', 'docs/deep/pcb-channel-change-review.md'),
            ('最终数字（产品仓目录复验，KiCad 10.0.0）', 'docs/pcb-integration-step1-signoff-2026-12-06.md'),
            ('从硬件连接到运行节点', '02-进阶知识/设备树编写与调试.md'),
            ('可编译示例：更新状态转换', '02-进阶知识/Bootloader与OTA.md'),
        ]:
            with self.subTest(heading=heading):
                self.assertIn(f' / {heading} / {path}', first(heading, self.docs))

    def test_normalized_heading_and_symptoms(self):
        for query in ('adc循环dma:先分清旧数据在何处被覆盖',
                      'ADC 循环 DMA 旧数据被覆盖',
                      'ADC 循环 DMA 回调只把半缓冲地址入队，消费者慢时读到新一轮数据'):
            with self.subTest(query=query):
                result = first(query, self.docs)
                self.assertIn(' / ADC 循环 DMA：先分清旧数据在何处被覆盖 / docs/deep/interrupt-and-dma.md', result)
                self.assertIn('半缓冲区', result)

    def test_ambiguous_short_and_code_only_headings(self):
        name = '核对引脚复用与时钟门控'
        body = '先核对引脚复用，再检查外设是否已经开启时钟。'
        doc = (Path('pins.md'), {}, '时钟', [(name, body), ('检查步骤', body)])
        self.assertIsNone(direct_section('检查步骤', [doc]))
        self.assertIsNone(direct_section(name, [doc, (Path('other.md'), {}, '复用', [(name, body)])]))
        code = '```c\nint counter = 0;\n```'
        mixed = [(Path('mixed.md'), {}, '时钟', [(name, code), (name, body)])]
        self.assertEqual(direct_section(name, mixed), ('mixed.md', name))
        self.assertIn(body, first(name, mixed))

    def test_topic_alone_or_a_weak_or_negated_clue_cannot_pin_a_section(self):
        name = 'SPI 外接 Flash：读数据时序异常'
        docs = [(Path('chip.md'), {}, '时序', [(name, '检查片选拉低到首个边沿的建立时间是否满足规格。')])]
        self.assertEqual(direct_section('SPI 外接 Flash 片选拉低多久', docs), ('chip.md', name))
        for query in ('SPI 外接 Flash', 'SPI 外接 Flash 数据', '未使用 SPI 外接 Flash 片选拉低',
                      'QSPI 外接 Flash 片选拉低'):
            with self.subTest(query=query):
                self.assertIsNone(direct_section(query, docs))
        self.assertNotEqual(heading_key('USB D+'), heading_key('USB D-'))
        self.assertNotEqual(heading_key('CAN FD'), heading_key('CANFD'))

    def test_disabled_prerequisite_is_not_overridden(self):
        docs = [
            (Path('special.md'), {'requires': ['DMA']}, '外设检查',
             [('未启用 DMA 的接收错误', '该示例必须事先启用 DMA 才能复现。')]),
            (Path('generic.md'), {}, '接收错误',
             [('接收错误', '先分开排查中断接收与外设的硬件错误。')]),
        ]
        self.assertIn(' / generic.md', first('未启用 DMA 的接收错误', docs))


if __name__ == '__main__':
    unittest.main()
