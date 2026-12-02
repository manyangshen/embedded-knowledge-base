import re, subprocess, sys, time
from pathlib import Path
root = Path(__file__).resolve().parent.parent
reg = (root/'docs/id-registry.md').read_text(encoding='utf-8')
docs = []
for line in reg.splitlines():
    m = re.search(r'(ekb-(?:doc|fault)-\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+)', line)
    if m:
        docs.append((m.group(1), m.group(2).strip(), m.group(3).strip()))
def fm(path):
    try:
        t = (root/path).read_text(encoding='utf-8')
    except Exception:
        return '', []
    dom = ''
    kws = []
    head = t[:3000]
    dm = re.search(r'(?:domain|领域)\s*[:：]\s*([^\n]+)', head)
    if dm:
        d2 = re.search(r'D(0[1-9]|1[0-4])', dm.group(1))
        if d2:
            dom = 'D'+d2.group(1)
    if not dom:
        d2 = re.search(r'\bD(0[1-9]|1[0-4])\b', head)
        if d2:
            dom = 'D'+d2.group(1)
    km = re.search(r'(?:keywords|关键词)\s*[:：]\s*\[([^\]]*)\]', head)
    if km:
        kws = [x.strip().strip('"\'') for x in km.group(1).split(',') if x.strip()]
    if not kws:
        km2 = re.search(r'(?:keywords|关键词)\s*[:：]\s*([^\n]+)', head)
        if km2:
            kws = [x.strip() for x in re.split(r'[,，、]', km2.group(1)) if x.strip()]
    return dom, kws
bydom = {}
for eid, path, title in docs:
    if not eid.startswith('ekb-doc-'):
        continue
    dom, kws = fm(path)
    if dom:
        bydom.setdefault(dom, []).append((eid, path, title, kws))
templates = [
    '想搞懂{title}，{k0}和{k1}到底怎么配合？',
    '{k0}偶尔出问题，怀疑是{k1}引起的，该按什么顺序排查？',
    '运行中报{k0}相关错误，日志提到{k1}，应该查哪篇？',
    '要做{k0}，{k1}该怎么配置和验证？',
]
questions = []
for n in range(1, 15):
    dom = f'D{n:02d}'
    cand = sorted(bydom.get(dom, []), key=lambda x: x[0])
    cand2 = [c for c in cand if c[0] >= 'ekb-doc-000124'] or cand
    if not cand2:
        continue
    eid, path, title, kws = cand2[n % len(cand2)]
    k0 = kws[0] if kws else title
    k1 = kws[1] if len(kws) > 1 else title
    q = templates[n % 4].format(title=title, k0=k0, k1=k1)
    questions.append((f'EV-V2-{len(questions)+1:03d}', q, eid))
faults = [(e,p,t) for e,p,t in docs if e.startswith('ekb-fault-')]
for eid, path, title in sorted(faults)[:4]:
    core = title.replace('诊断路径','').strip()
    q = f'{core}，该怎么一步步查？'
    questions.append((f'EV-V2-{len(questions)+1:03d}', q, eid))
outdir = root/'eval/holdout-v2'
outdir.mkdir(parents=True, exist_ok=True)
qlines = ['# 新保留集 v2', '', '生成方式：终端脚本 eval/run_holdout_v2.py 依据 docs/id-registry.md 与文档标题/关键词映射生成（14 领域各 1 题 + 跨领域诊断场景 4 题），题面为口语/报错/现象表述。本文件为保留集，不向内容作者公开。', '']
for qid, q, eid in questions:
    qlines += [f'## {qid}', '', f'问题原文：{q}', '', f'期望目标：{eid}', '']
(outdir/'questions.md').write_text('\n'.join(qlines), encoding='utf-8')
rows = []
for qid, q, eid in questions:
    t0 = time.monotonic()
    r = subprocess.run([sys.executable, str(root/'assistant/assistant.py'), 'search', q, '--top', '5'], capture_output=True, text=True, cwd=str(root))
    dt = time.monotonic() - t0
    got = []
    for x in re.findall(r'ekb-(?:doc|fault)-\d+', r.stdout):
        if x not in got:
            got.append(x)
    rank = got.index(eid)+1 if eid in got else None
    cat = '命中第1位' if rank == 1 else ('排序靠后' if rank else '未进前5')
    rows.append((qid, rank, cat, dt))
h1 = sum(1 for x in rows if x[1] == 1)
h5 = sum(1 for x in rows if x[1] is not None and x[1] <= 5)
avg = sum(x[3] for x in rows)/len(rows) if rows else 0
lines = ['# 新保留集 v2 评测结果 2026-12-02', '', '方法：检索逻辑冻结后，由终端脚本生成新保留集并逐题运行 assistant/assistant.py 检索；未使用 Codex，未据本结果再调参。本报告只记录汇总指标、逐题命中名次与失败类别。', '', f'- 题目总数：{len(rows)}', f'- Hit@1：{h1}/{len(rows)}（{h1/len(rows)*100:.2f}%）', f'- Hit@5：{h5}/{len(rows)}（{h5/len(rows)*100:.2f}%）', f'- 平均耗时：{avg:.3f} 秒/题', '', '| 题号 | 命中名次 | 类别 | 耗时（秒） |', '|---|---|---|---|']
for qid, rank, cat, dt in rows:
    lines.append(f'| {qid} | {rank if rank is not None else "-"} | {cat} | {dt:.3f} |')
cats = {}
for x in rows:
    cats[x[2]] = cats.get(x[2], 0) + 1
lines += ['', '失败类别汇总：' + '；'.join(f'{k} {v} 题' for k, v in cats.items())]
(root/'eval/holdout-v2-results-2026-12-02.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print(f'TOTAL={len(rows)} HIT1={h1} HIT5={h5} AVG={avg:.3f}')
print('CATS=' + ','.join(f'{k}:{v}' for k, v in cats.items()))
