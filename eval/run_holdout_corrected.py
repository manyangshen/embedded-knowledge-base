import re, subprocess, sys, time
from pathlib import Path
root = Path(__file__).resolve().parents[1]
text = (root/'eval/holdout/questions-holdout.md').read_text(encoding='utf-8')
rows=[]
for line in text.splitlines():
    m=re.match(r'\|\s*(EV-H-\d+)\s*\|', line)
    if not m:
        continue
    qid=m.group(1)
    cells=[c.strip() for c in line.strip().strip('|').split('|')]
    q=cells[3] if len(cells)>3 else ''
    rest=' '.join(cells[4:]) if len(cells)>4 else ''
    expected=sorted(set(re.findall(r'ekb-(?:doc|fault)-\d+', rest)))
    gap=('期望识别缺口' in line) or (not expected)
    t0=time.monotonic()
    r=subprocess.run([sys.executable, str(root/'assistant/assistant.py'), 'search', q, '--top', '5'], capture_output=True, text=True, cwd=str(root))
    dt=time.monotonic()-t0
    got=[]
    for out_line in r.stdout.splitlines():
        mm=re.search(r'(ekb-(?:doc|fault|skill)-\d+)\s*/', out_line) if ('docs/' in out_line or 'skills/' in out_line) else None
        if mm and mm.group(1) not in got:
            got.append(mm.group(1))
    rank=None
    if not gap:
        hits=[got.index(e)+1 for e in expected if e in got]
        rank=min(hits) if hits else None
    cat='缺口题（不计分母）' if gap else ('命中第1位' if rank==1 else ('排序靠后' if rank is not None else '未进前5'))
    rows.append((qid,rank,cat,dt))
scored=[x for x in rows if '缺口题' not in x[2]]
h1=sum(1 for x in scored if x[1]==1); h5=sum(1 for x in scored if x[1] is not None and x[1]<=5)
avg=sum(x[3] for x in rows)/len(rows) if rows else 0
lines=['# 保留集修正测量结果 2026-12-03','','方法：终端脚本 eval/run_holdout_corrected.py 直接读取保留集运行 assistant/assistant.py 检索；未使用 Codex 参与评测，未据此结果修改检索逻辑或元数据。修正口径：查询只传问题原文；按实际引用位置计分（只取结果引用行中的引用 ID 顺序，不计摘录/命中原因/下一步中出现的 ID）；缺口题单列不计分母。本报告只记录汇总指标、逐题命中名次与失败类别，不复制题目原文与期望目标。','',f'- 题目总数：{len(rows)}',f'- 计入 Hit 分母：{len(scored)}（缺口题 {len(rows)-len(scored)} 题不计）',f'- Hit@1：{h1}/{len(scored)}（{h1/len(scored)*100:.2f}%）',f'- Hit@5：{h5}/{len(scored)}（{h5/len(scored)*100:.2f}%）',f'- 平均耗时：{avg:.3f} 秒/题','','| 题号 | 实际引用名次 | 类别 | 耗时（秒） |','|---|---:|---|---:|']
for qid,rank,cat,dt in rows:
    lines.append(f'| {qid} | {rank if rank is not None else "-"} | {cat} | {dt:.3f} |')
lines += ['','## 与旧口径并列记录','','- 旧口径（阶段7复测，eval/holdout-results-2026-12-02.md）：Hit@1 45.45%（5/11），Hit@5 100.00%（11/11），平均耗时 0.283 秒/题。',f'- 修正口径（本报告）：Hit@1 {h1/len(scored)*100:.2f}%（{h1}/{len(scored)}），Hit@5 {h5/len(scored)*100:.2f}%（{h5}/{len(scored)}），平均耗时 {avg:.3f} 秒/题。','- 差异原因：旧脚本从渲染输出全文提取 ekb ID（摘录、命中原因、下一步中出现的 ID 也计入），可能高估命中；修正口径只按结果引用行的实际引用位置计分。两者查询均只传问题原文、缺口题均不计分母；差异来自计分位置口径与当前检索版本变化，不据此调参。']
(root/'eval/holdout-corrected-results-2026-12-03.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print(f'corrected Hit@1={h1}/{len(scored)} Hit@5={h5}/{len(scored)} avg={avg:.3f}')
for qid,rank,cat,dt in rows: print(qid,rank,cat)
