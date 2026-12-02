#!/usr/bin/env python3
"""公开题集检索评测；按阶段更新报告，保留其他阶段及人工分析。"""
import argparse
import datetime
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / 'eval/public/questions.md'
REPORT = ROOT / 'eval/retrieval-run-2026-12-02.md'
ID = re.compile(r'ekb-[a-z]+-\d+')
TIMEOUT = 60


def parse_questions():
    questions = []
    for line in QUESTIONS.read_text(encoding='utf-8').splitlines():
        if not re.match(r'^\|\s*EV-P-\d+\s*\|', line):
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) != 7:
            raise ValueError(f'题目表格列数不符：{line}')
        number, _, _, question, target, _, _ = cells
        ids = list(dict.fromkeys(ID.findall(target)))
        gap = '期望识别缺口' in target
        if not question or gap == bool(ids):
            raise ValueError(f'{number} 题目或期望目标无法识别')
        questions.append((number, question, ids, gap))
    if not questions or len({q[0] for q in questions}) != len(questions):
        raise ValueError('未发现题目或题号重复')
    return questions


def run_question(question):
    start = time.perf_counter()
    try:
        result = subprocess.run(
            ['python3', 'assistant/assistant.py', 'search', question, '--top', '5'],
            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=TIMEOUT,
        )
        elapsed = time.perf_counter() - start
        if result.returncode:
            return [], elapsed, f'退出码 {result.returncode}：{result.stderr.strip() or "无错误信息"}'
        # 保留没有登记 ID 的结果位置，防止后续文档被误算为第一名。
        ids = []
        for line in result.stdout.splitlines():
            match = re.match(r'^\s*引用：(' + ID.pattern + r'|未登记 ID)\s*/', line)
            if match and (match.group(1) == '未登记 ID' or match.group(1) not in ids):
                ids.append(match.group(1))
        if not ids and not any(message in result.stdout for message in ('没有找到匹配结果', '没有可检索的词')):
            return [], elapsed, '解析失败：未找到预期引用行'
        return ids[:5], elapsed, '正常'
    except subprocess.TimeoutExpired:
        return [], time.perf_counter() - start, f'超时（{TIMEOUT} 秒）'
    except (OSError, UnicodeError) as exc:
        return [], time.perf_counter() - start, f'执行失败：{exc}'


def cell(value):
    return str(value).replace('|', r'\|').replace('\n', ' ')


def generate(phase):
    rows = []
    for number, question, targets, gap in parse_questions():
        ids, elapsed, status = run_question(question)
        matches = [item for item in ids if item in targets]
        hit1 = bool(ids and ids[0] in targets)
        hit5 = bool(matches)
        rows.append((number, question, targets, gap, ids, matches, hit1, hit5, elapsed, status))
        print(f'{number}: {"缺口题" if gap else ("命中" if hit5 else "未命中")} ({elapsed:.3f}s)', flush=True)
    scored = [row for row in rows if not row[3]]
    h1 = sum(row[6] for row in scored)
    h5 = sum(row[7] for row in scored)
    n = len(scored)
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    title = '修复前基线' if phase == 'baseline' else '修复后复测'
    lines = [f'## {title}', '', f'运行时间：{now}；每题独立进程，超时 {TIMEOUT} 秒。',
             f'有目标题：{n}；缺口题：{len(rows)-n}；共 {len(rows)} 题。',
             f'Hit@1：{h1}/{n}（{h1/n:.2%}）；Hit@5：{h5}/{n}（{h5/n:.2%}）。',
             f'平均耗时：{sum(row[8] for row in rows)/len(rows):.3f} 秒/题（含缺口题及失败）。', '',
             '| 题号 | 问题原文 | 期望目标 | 返回结果的文档 ID（顺序；保留未登记位置） | 命中文档 ID | Hit@1 | Hit@5 | 耗时（秒） | 状态 |',
             '| --- | --- | --- | --- | --- | --- | --- | ---: | --- |']
    for number, question, targets, gap, ids, matches, hit1, hit5, elapsed, status in rows:
        values = [number, question, '缺口题' if gap else '、'.join(targets), '、'.join(ids) or '无',
                  '、'.join(matches) or '—', '—' if gap else ('是' if hit1 else '否'),
                  '—' if gap else ('是' if hit5 else '否'), f'{elapsed:.3f}', status]
        lines.append('| ' + ' | '.join(cell(v) for v in values) + ' |')
    lines += ['', '缺口题只记录检索结果，不据此判定是否识别缺口或任务成功。', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('baseline', 'after'), default='after', help='写入基线或复测区段，默认复测')
    args = parser.parse_args()
    content = generate(args.phase)
    start, end = f'<!-- {args.phase}:start -->', f'<!-- {args.phase}:end -->'
    old = REPORT.read_text(encoding='utf-8') if REPORT.exists() else (
        '# 检索评测记录（2026-12-02）\n\n'
        '题集：eval/public/questions.md；检索命令：`python3 assistant/assistant.py search "问题原文" --top 5`。'
        '有目标题按前五条返回结果中的不同文档 ID 计分，未登记 ID 的结果保留其原位置；失败或超时计未命中。\n\n')
    section = f'{start}\n{content}{end}'
    pattern = re.compile(re.escape(start) + r'.*?' + re.escape(end), re.S)
    if start in old or end in old:
        if len(pattern.findall(old)) != 1:
            raise ValueError(f'{args.phase} 报告标记损坏或重复')
        new = pattern.sub(lambda _: section, old)
    else:
        new = old.rstrip() + '\n\n' + section + '\n'
    REPORT.write_text(new, encoding='utf-8')
    print(f'已更新 {REPORT.relative_to(ROOT)}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'评测失败：{exc}', file=sys.stderr)
        sys.exit(1)
