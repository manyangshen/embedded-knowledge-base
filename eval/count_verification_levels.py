#!/usr/bin/env python3
"""统计 ID 登记表中知识文档与诊断路径的验证层级。"""

from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
LEVELS = ("host-compiled", "simulated", "source-listed", "pending")
registry = (ROOT / "docs/id-registry.md").read_text(encoding="utf-8")
entries = re.findall(
    r"^\| (ekb-(?:doc|fault)-\d+) \| ([^|]+?) \|", registry, re.M
)
if len(entries) != 195 or len({ident for ident, _ in entries}) != 195:
    raise ValueError("登记表必须包含 195 个不重复的文档和诊断路径 ID")
if sum(ident.startswith("ekb-doc-") for ident, _ in entries) != 189:
    raise ValueError("文档数量不是 189")

counts = Counter()
for ident, name in entries:
    path = (ROOT / name).resolve()
    relative = path.relative_to(ROOT)
    if relative.parts[:2] in (("eval", "holdout"), ("eval", "holdout-v2")):
        raise ValueError(f"登记表包含禁止读取的路径: {relative}")
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError(f"缺少 front matter: {relative}")
    head = text[4:].split("\n---\n", 1)[0]
    ids = re.findall(r'^id:\s*["\']?(ekb-(?:doc|fault)-\d+)["\']?\s*$', head, re.M)
    levels = re.findall(r'^verification_level:\s*["\']?([^\s"\']+)["\']?\s*$', head, re.M)
    if ids != [ident] or len(levels) != 1 or levels[0] not in LEVELS:
        raise ValueError(f"ID 或 verification_level 无效: {relative}")
    counts[levels[0]] += 1

for level in LEVELS:
    print(f"{level}: {counts[level]}")
print(f"合计: {sum(counts.values())}")
