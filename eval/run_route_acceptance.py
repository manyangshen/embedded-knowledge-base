#!/usr/bin/env python3
"""按公开原句运行检索，并以独立配置逐题评估前五条的小节。"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
QUERIES = ROOT / "eval/route-regression-queries.md"
CONFIG = ROOT / "eval/route-acceptance-config.json"
DEFAULT_OUTPUT = ROOT / "eval/route-regression-results-2026-12-03.md"
REFERENCE = re.compile(r"^\s*引用：(.+?) / (.+?) / (.+?)\s*$", re.M)
EXCERPT = re.compile(r"^\s*答案摘录：(.+?)\s*$", re.M)


def read_queries(path):
    groups = {}
    group = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            group = line[3:].strip()
            if group in groups:
                raise ValueError(f"重复的问题归属：{group}")
            groups[group] = []
        elif line.startswith("- "):
            if group is None:
                raise ValueError("题目缺少问题归属")
            groups[group].append(line[2:])
    if not groups or any(not qs for qs in groups.values()):
        raise ValueError("每个问题归属至少包含一条原句")
    # CLI 摘录用例有意复用已有问题，其他题目仍要求互不相同。
    questions = [q for name, qs in groups.items() if name != 'CLI 答案摘录' for q in qs]
    if len(set(questions)) != len(questions):
        raise ValueError("问题必须互不相同")
    return groups


def judge(results, accepted):
    matching_docs = {item["id"] for item in accepted}
    for rank, (doc_id, section, _path) in enumerate(results, 1):
        for answer in accepted:
            if doc_id == answer["id"] and all(k in section for k in answer["section_keywords"]):
                return "正确小节", f"第 {rank} 条的文档 ID 为 {doc_id}，小节包含配置关键词：{'、'.join(answer['section_keywords'])}。"
    for rank, (doc_id, section, _path) in enumerate(results, 1):
        if doc_id in matching_docs:
            return "命中文章但错小节", f"第 {rank} 条命中文档 {doc_id}，返回小节“{section}”不符合其配置的小节关键词；其他返回条目也无完整匹配。"
    return "未命中", "前五条没有返回配置中的可接受文档 ID。"


def judge_cli(results, output, config):
    kind = config['cli_assertion']
    excerpts = EXCERPT.findall(output)
    if kind == 'excerpts':
        ok = bool(results) and len(excerpts) == len(results) and all(
            text.strip() and text != '该小节没有可提取的正文。' for text in excerpts)
        return ok, f'返回 {len(results)} 条，非空正文摘录 {sum(bool(x.strip()) and x != "该小节没有可提取的正文。" for x in excerpts)} 条。'
    if not results:
        return False, '没有返回首位结果。'
    doc_id, section, path = results[0]
    if kind == 'negation':
        ok = (doc_id == config['id'] and any(k in section for k in config['section_keywords'])
              and '示波器' not in path and '示波器' not in section)
        return ok, f'首位 {doc_id} / {section} / {path}。'
    if kind == 'suffix':
        ok = doc_id == config['id'] and path.startswith('skills/') and path.endswith('/SKILL.md')
        return ok, f'首位 {doc_id} / {section} / {path}。'
    raise ValueError(f'未知 CLI 断言：{kind}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="结果文件路径")
    parser.add_argument("--config", type=Path, default=CONFIG, help="答案配置路径")
    parser.add_argument("--queries", type=Path, default=QUERIES, help="题集路径")
    args = parser.parse_args()
    groups = read_queries(args.queries)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if set(groups) != set(config):
        raise ValueError("题集归属与答案配置不一致")
    for group, accepted in config.items():
        if isinstance(accepted, dict):
            if 'cli_assertion' in accepted:
                if accepted.get('cli_assertion') not in {'excerpts', 'negation', 'suffix'}:
                    raise ValueError(f'CLI 断言配置无效：{group}')
                continue
            if set(accepted) != {'route', 'accepted'} or accepted['route'] != 'exploratory':
                raise ValueError(f'路线配置无效：{group}')
            accepted = accepted['accepted']
        if not isinstance(accepted, list) or not accepted or any(not x.get("id") or not x.get("section_keywords") or
                               any(not isinstance(k, str) or not k for k in x["section_keywords"])
                               for x in accepted):
            raise ValueError(f"答案配置无效：{group}")
    lines = ["# 路线检索回归结果（指定文件日期 2026-12-03）", "",
             f"实际运行时间：{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S UTC}。", "",
             "方法：每条原句单独作为 `search` 的查询参数，取前 5 条；答案配置与题集分离，检索参数不含答案配置。新增 CLI 三题分别检查所有结果摘录、否定约束下首位及后缀查询首位；原有 30 题按前五条中最佳匹配判定：文档 ID 和该配置的全部小节关键词匹配为正确小节；只有可接受文档 ID 为命中文章但错小节；否则未命中。结果反映检索输出，不代表人工已经验证答案或故障原因。", "", "未命中表示未命中配置中的答案，并不表示知识库没有相关内容。原九题按阶段8/9三个问题组的前三条统计，其余为阶段9新增题；DMA 和 RTOS 组各前三条为阶段10子集，其后新增题单独统计；阶段12原有六题单独统计；Linux 组第四题为阶段13修复问法。阶段13两组为新增子集；全部旧回归包括旧23题及修复问法。", ""]
    counts = Counter()
    first_hits = 0
    exploratory_counts = Counter()
    cli_counts = Counter()
    cli_by_group = Counter()
    original_counts = Counter()
    added_counts = Counter()
    stage10_counts = Counter()
    stage11_counts = Counter()
    stage89_counts = Counter()
    stage10_groups = {"DMA 缓存旧数据", "RTOS 优先级反转"}
    stage12_groups = {"Linux 驱动无设备节点", "联网断连发送失败"}
    stage12_counts = Counter()
    stage13_counts = Counter()
    repair_counts = Counter()
    prior_counts = Counter()
    stage13_groups = {"电池待机电流过高", "量产现场偶发故障"}
    old_counts = Counter()
    batch2_counts = Counter()
    net01_counts = Counter()
    number = 0
    for group, questions in groups.items():
        for index, query in enumerate(questions):
            number += 1
            # 查询只有题集原文；答案配置只在子进程返回后用于判定。
            proc = subprocess.run([sys.executable, str(ROOT / "assistant/assistant.py"),
                                   "search", query, "--top", "5"], cwd=ROOT,
                                  text=True, capture_output=True, check=True)
            results = REFERENCE.findall(proc.stdout)
            if not results and "未找到" not in proc.stdout and "没有找到" not in proc.stdout:
                raise ValueError(f"无法解析检索输出：{proc.stdout!r}")
            if isinstance(config[group], dict) and 'cli_assertion' in config[group]:
                ok, reason = judge_cli(results, proc.stdout, config[group])
                cli_counts['通过' if ok else '失败'] += 1
                cli_by_group[group] = '通过' if ok else '失败'
                lines += [f'## 第 {number} 题：{group}', '', f'实际查询原句：{query}', '',
                          f'CLI 断言：**{"通过" if ok else "失败"}**。{reason}', '',
                          *[f'{rank}. `{doc_id}` / {section} / `{path}`'
                            for rank, (doc_id, section, path) in enumerate(results, 1)], '',
                          *[f'- 答案摘录：{item}' for item in EXCERPT.findall(proc.stdout)], '']
                continue
            exploratory = isinstance(config[group], dict)
            accepted = config[group]['accepted'] if exploratory else config[group]
            category, reason = judge(results, accepted)
            if exploratory:
                exploratory_counts[category] += 1
                lines += [f"## 第 {number} 题：{group}（探索性）", "", f"实际查询原句：{query}", "",
                          f"判定：**{category}**。{reason}", "", "返回小节（按检索顺序）：", "",
                          *[f"{rank}. `{doc_id}` / {section} / `{path}`"
                            for rank, (doc_id, section, path) in enumerate(results, 1)],
                          *([] if results else ["无返回小节。"]), ""]
                continue
            counts[category] += 1
            if judge(results[:1], accepted)[0] == "正确小节":
                first_hits += 1
            if group == "NET-01 离线缓存恢复不补发":
                net01_counts[category] += 1
            elif group == "Zephyr STM32 UART DMA 迁移案例":
                batch2_counts[category] += 1
            elif group in stage13_groups:
                stage13_counts[category] += 1
            elif group in stage12_groups:
                old_counts[category] += 1
                if group == "Linux 驱动无设备节点" and index >= 3:
                    repair_counts[category] += 1
                else:
                    stage12_counts[category] += 1
                    prior_counts[category] += 1
            elif group in stage10_groups:
                prior_counts[category] += 1
                old_counts[category] += 1
                (stage10_counts if index < 3 else stage11_counts)[category] += 1
            else:
                old_counts[category] += 1
                prior_counts[category] += 1
                stage89_counts[category] += 1
                (original_counts if index < 3 else added_counts)[category] += 1
            lines += [f"## 第 {number} 题：{group}", "", f"实际查询原句：{query}", "",
                      f"判定：**{category}**。{reason}", "", "返回小节（按检索顺序）：", ""]
            if results:
                for rank, (doc_id, section, path) in enumerate(results, 1):
                    lines.append(f"{rank}. `{doc_id}` / {section} / `{path}`")
            else:
                lines.append("无返回小节。")
            lines.append("")
    def distribution(label, counter):
        return f"{label}：正确小节 {counter['正确小节']} 题；命中文章但错小节 {counter['命中文章但错小节']} 题；未命中 {counter['未命中']} 题。"
    summaries = [distribution('承诺路线（失败计入门槛）', counts),
                 f"承诺路线首条命中正确小节 {first_hits}/{sum(counts.values())}（仅报告，前五条验收门槛不变）。",
                 distribution('探索性路线（不计入门槛）', exploratory_counts),
                 f"新增 CLI 三类：通过 {cli_counts['通过']} 题；失败 {cli_counts['失败']} 题。" + '；'.join(f'{name} {result}' for name, result in cli_by_group.items()) + '。',
                 distribution('NET-01 案例', net01_counts), distribution('本批迁移案例', batch2_counts), distribution('阶段13新增子集', stage13_counts), distribution('全部旧回归（含阶段13修复问法）', old_counts), distribution('旧23题', prior_counts), distribution('阶段13修复问法', repair_counts), distribution('阶段12子集', stage12_counts), distribution('阶段8/9子集', stage89_counts), distribution('原九题', original_counts), distribution('阶段9新增题', added_counts), distribution('阶段10子集', stage10_counts), distribution('阶段10组后续新增题', stage11_counts)]
    lines[8:8] = [*summaries, ""]
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print('\n'.join(summaries))
    print(f"结果已写入 {args.output}")
    return 1 if cli_counts['失败'] or counts['命中文章但错小节'] or counts['未命中'] else 0


if __name__ == "__main__":
    sys.exit(main())
