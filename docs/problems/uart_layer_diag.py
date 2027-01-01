#!/usr/bin/env python3
"""读取标准输入的 JSON，按同一测试窗口内的计数增量提供排查方向。"""
import json
import sys

FIELDS = ("ore", "fe", "ne", "sequence_gaps", "ring_overwrites",
          "queue_full", "parse_drops", "dma_errors")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复字段: {key}")
        result[key] = value
    return result


def parse_counts(text):
    evidence = json.loads(text, object_pairs_hook=unique_fields)
    if not isinstance(evidence, dict):
        raise ValueError("输入必须是 JSON 对象")
    unknown = set(evidence) - set(FIELDS)
    if unknown:
        raise ValueError("未知字段: " + ", ".join(sorted(unknown)))
    for key, value in evidence.items():
        if type(value) is not int or value < 0:
            raise ValueError(f"{key} 必须是非负整数增量")
    return evidence


def findings(evidence):
    """同时保留各层线索。不从缺失的字段推断该层正常。"""
    if evidence.get("ore"):
        yield "UART 接收溢出（ORE）有增长。", "测最坏 ISR/DMA 服务延迟，对照 FIFO 剩余容量和字节到达周期。"
    if evidence.get("fe") or evidence.get("ne"):
        yield "帧错误或噪声错误有增长。", "核对帧格式和波特率，在接收端测电平及波形。"
    if evidence.get("dma_errors"):
        yield "DMA 错误有增长。", "检查错误标志、请求映射、长度和缓冲区所有权。"
    if evidence.get("ring_overwrites"):
        yield "环形缓冲发生覆盖。", "检查生产/消费速率、读写指针和缓冲高水位。"
    if evidence.get("parse_drops"):
        yield "解析层有丢弃。", "保存丢弃前原始字节，核对帧边界、长度和校验规则。"
    if evidence.get("queue_full"):
        yield "应用队列满有增长。", "测队列高水位与消费者处理时间，核对容量和满时策略。"


def next_probe(evidence):
    if "ore" not in evidence:
        return "ORE 计数是否上涨？"
    if evidence.get("sequence_gaps"):
        return "在 ISR/DMA、环形缓冲、解析和队列边界记录同一序号，找首次缺口。"
    return "确认发送端连续序号，并在各层边界采集同一测试窗口的计数。"


def main():
    try:
        evidence = parse_counts(sys.stdin.read())
    except ValueError as error:
        print(f"输入错误: {error}", file=sys.stderr)
        return 2

    clues = list(findings(evidence))
    if clues:
        for observation, check in clues:
            print(f"{observation}下一步：{check}")
        print("这些是优先排查线索，可能多层同时丢失；按时间和序号确认首个缺口。")
    else:
        summary = "证据不足。" if "ore" not in evidence else "现有计数未定位丢失层。"
        if evidence.get("sequence_gaps"):
            summary = "观察到序号缺口，" + summary
        print(f"{summary}下一步：{next_probe(evidence)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
