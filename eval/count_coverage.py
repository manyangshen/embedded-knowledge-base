#!/usr/bin/env python3
"""统计带 front matter 的实体，主领域来自覆盖矩阵。"""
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
    row = re.match(r'\|\s*(ekb-(?:doc|fault)-\d+)\s*\|[^|]*\|([^|]*)\|', line)
    if not row:
        continue
    ident, domains = row.groups()
    if ident in primary:
        raise ValueError(f'重复领域映射: {ident}')
    first_domain = domains.split('、', 1)[0].strip()
    if first_domain.startswith('**') and first_domain.endswith('**'):
        first_domain = first_domain[2:-2]
    if not re.fullmatch(r'D(?:0[1-9]|1[0-4])', first_domain):
        raise ValueError(f'无效主领域: {ident}: {first_domain}')
    primary[ident] = first_domain
if set(primary) != set(knowledge):
    raise ValueError(f'领域映射与文档不一致: {sorted(set(primary) ^ set(knowledge))}')
print('知识文档：', len(knowledge), '（doc',sum(k.startswith('ekb-doc-') for k in knowledge),'fault',sum(k.startswith('ekb-fault-') for k in knowledge),'）')
print('知识文档验证状态：',dict(sorted(Counter(v[1] for v in knowledge.values()).items())))
print('全部实体验证状态：',dict(sorted(Counter(v[1] for v in entities.values()).items())))
domain_counts = Counter(primary.values())
for domain, count in sorted(domain_counts.items()):
    print(domain, count)
print('领域合计：', sum(domain_counts.values()))
print('深度文档：',sum(1 for p in (root/'docs/deep').glob('*.md') if p.relative_to(root) in [v[0] for v in knowledge.values()]))
print('诊断路径：',sum(k.startswith('ekb-fault-') for k in knowledge))
print('tools 脚本：',len(list((root/'tools').glob('*.py'))))
print('Skill 脚本：',len(list((root/'skills').glob('*/*.py'))))
print('Skill：',sum(k.startswith('ekb-skill-') for k in entities))
print('工作流：',sum(k.startswith('ekb-workflow-') for k in entities))
print('项目：',sum((p/'Makefile').is_file() for p in (root/'projects').iterdir() if p.is_dir()))
