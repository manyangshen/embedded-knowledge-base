#!/usr/bin/env python3
"""统计带 front matter 的实体；领域主属沿用覆盖矩阵并补跨域实体主属。"""
from collections import Counter
from pathlib import Path
import re
root = Path(__file__).resolve().parent.parent
entities = {}
for path in root.rglob('*.md'):
    if '.git' in path.parts:
        continue
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---\n'):
        continue
    parts = text.split('---\n', 2)
    if len(parts) < 3:
        continue
    head = parts[1]
    match = re.search(r'^id:\s*["\']?(ekb-(?:doc|fault|skill|workflow)-\d+)', head, re.M)
    if not match:
        continue
    ident = match.group(1)
    if ident in entities:
        raise ValueError(f'重复 ID: {ident}')
    status = re.search(r'(?:^\s*status:\s*|verification:\s*\{["\']?status["\']?:\s*)([^,}\n]+)', head, re.M)
    entities[ident] = (path.relative_to(root), status.group(1).strip(' "\'') if status else '缺失')
knowledge = {k:v for k,v in entities.items() if k.startswith(('ekb-doc-', 'ekb-fault-'))}
matrix = (root/'docs/coverage-matrix.md').read_text(encoding='utf-8')
primary = {}
for line in matrix.splitlines():
    m = re.match(r'\| (ekb-doc-\d+) \|.*?\|\s*(?:\*\*)?(D\d{2})(?:\*\*)?', line)
    if m and int(m.group(1)[-6:]) <= 179:
        primary[m.group(1)] = m.group(2)
# 矩阵将深度文档与诊断路径单列；这里只为完整计数指定一个主属，不改变矩阵评级。
extra = {'ekb-doc-000180':'D04','ekb-doc-000181':'D04','ekb-doc-000182':'D07','ekb-doc-000183':'D06','ekb-doc-000184':'D03','ekb-doc-000185':'D08','ekb-doc-000186':'D09','ekb-doc-000187':'D04','ekb-doc-000188':'D06','ekb-doc-000189':'D07','ekb-fault-000001':'D06','ekb-fault-000002':'D02','ekb-fault-000003':'D09','ekb-fault-000004':'D04','ekb-fault-000005':'D06','ekb-fault-000006':'D09'}
primary.update(extra)
if set(primary) != set(knowledge):
    raise ValueError(f'领域映射与文档不一致: {set(primary) ^ set(knowledge)}')
print('知识文档：', len(knowledge), '（doc',sum(k.startswith('ekb-doc-') for k in knowledge),'fault',sum(k.startswith('ekb-fault-') for k in knowledge),'）')
print('知识文档验证状态：',dict(Counter(v[1] for v in knowledge.values())))
print('全部实体验证状态：',dict(Counter(v[1] for v in entities.values())))
for domain, count in sorted(Counter(primary.values()).items()): print(domain, count)
print('深度文档：',sum(1 for p in (root/'docs/deep').glob('*.md') if p.relative_to(root) in [v[0] for v in knowledge.values()]))
print('诊断路径：',sum(k.startswith('ekb-fault-') for k in knowledge))
print('tools 脚本：',len(list((root/'tools').glob('*.py'))))
print('Skill 脚本：',len(list((root/'skills').glob('*/*.py'))))
print('Skill：',sum(k.startswith('ekb-skill-') for k in entities))
print('工作流：',sum(k.startswith('ekb-workflow-') for k in entities))
print('项目：',sum((p/'Makefile').is_file() for p in (root/'projects').iterdir() if p.is_dir()))
