import re, subprocess, sys, time
from pathlib import Path
root = Path(__file__).resolve().parent.parent
text = (root / 'eval/holdout/questions-holdout.md').read_text(encoding='utf-8')
heads = list(re.finditer(r'EV-[A-Za-z]+-\d+', text))
rows = []
for i, m in enumerate(heads):
    qid = m.group(0)
    block = text[m.start():(heads[i+1].start() if i+1 < len(heads) else len(text))]
    q = None
    for pat in [r'问题原文\s*[：:]\s*(.+)', r'问题\s*[：:]\s*(.+)', r'原文\s*[：:]\s*(.+)', r'「([^」]{4,})」', r'“([^”]{4,})”']:
        mm = re.search(pat, block)
        if mm:
            q = mm.group(1).strip().strip('`')
            break
    if not q:
        first = block.splitlines()[0] if block.splitlines() else ''
        q = re.sub(r'[#\s]*' + re.escape(qid) + r'[：:\s-]*', '', first).strip()
    seg_m = re.search(r'期望(.*?)((任务成功判据|成功判据|难度)|$)', block, re.S)
    seg = seg_m.group(1) if seg_m else block
    expected = sorted(set(re.findall(r'ekb-(?:doc|fault)-\d+', seg)))
    gap = ('期望识别缺口' in block) or (not expected)
    t0 = time.monotonic()
    r = subprocess.run([sys.executable, str(root/'assistant/assistant.py'), 'search', q, '--top', '5'], capture_output=True, text=True, cwd=str(root))
    dt = time.monotonic() - t0
    got = []
    for x in re.findall(r'ekb-(?:doc|fault)-\d+', r.stdout):
        if x not in got:
            got.append(x)
    rank = None
    if not gap:
        hits = [got.index(e)+1 for e in expected if e in got]
        rank = min(hits) if hits else None
    if gap:
        cat = '缺口题（不计分母）'
    elif rank == 1:
        cat = '命中第1位'
    elif rank is not None:
        cat = '排序靠后'
    else:
        cat = '未进前5'
    rows.append((qid, rank, cat, dt))
scored = [x for x in rows if '缺口题' not in x[2]]
h1 = sum(1 for x in scored if x[1] == 1)
h5 = sum(1 for x in scored if x[1] is not None and x[1] <= 5)
avg = sum(x[3] for x in rows) / len(rows) if rows else 0
lines = []
lines.append('# 保留集评测结果 2026-12-02')
lines.append('')
lines.append('方法：终端脚本 eval/run_holdout_eval.py 直接读取保留集逐题运行 assistant/assistant.py 检索；未使用 Codex 参与评测，未据此结果修改检索逻辑或元数据。本报告只记录汇总指标、逐题命中名次与失败类别，不复制题目原文与期望目标。')
lines.append('')
lines.append(f'- 题目总数：{len(rows)}')
lines.append(f'- 计入 Hit 分母：{len(scored)}（缺口题 {len(rows)-len(scored)} 题不计）')
lines.append(f'- Hit@1：{h1}/{len(scored)}（{h1/len(scored)*100:.2f}%）' if scored else '- Hit@1：无计分题')
lines.append(f'- Hit@5：{h5}/{len(scored)}（{h5/len(scored)*100:.2f}%）' if scored else '- Hit@5：无计分题')
lines.append(f'- 平均耗时：{avg:.3f} 秒/题')
lines.append('')
lines.append('| 题号 | 命中名次 | 类别 | 耗时（秒） |')
lines.append('|---|---|---|---|')
for qid, rank, cat, dt in rows:
    lines.append(f'| {qid} | {rank if rank is not None else "-"} | {cat} | {dt:.3f} |')
lines.append('')
cats = {}
for x in rows:
    cats[x[2]] = cats.get(x[2], 0) + 1
lines.append('失败类别汇总：' + '；'.join(f'{k} {v} 题' for k, v in cats.items()))
(root/'eval/holdout-results-2026-12-02.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print(f'TOTAL={len(rows)} SCORED={len(scored)} HIT1={h1} HIT5={h5} AVG={avg:.3f}')
print('CATS=' + ','.join(f'{k}:{v}' for k, v in cats.items()))
