#!/usr/bin/env python3
"""Check local Markdown link targets in the knowledge base."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re

ROOT = Path(__file__).resolve().parent.parent
INLINE = re.compile(r'!?\[[^\]]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+["\'][^)]*["\'])?\s*\)')
REF = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*(<[^>]+>|\S+)', re.M)

def main():
    broken = []
    for file in sorted(ROOT.rglob('*.md')):
        if any(p in {'.git', 'node_modules', '.venv'} for p in file.parts):
            continue
        content = file.read_text(encoding='utf-8')
        content = re.sub(r'(?ms)^\s*(`{3,}|~{3,}).*?^\s*\1\s*$', '', content)
        for match in list(INLINE.finditer(content)) + list(REF.finditer(content)):
            target = match.group(1).strip('<>')
            parts = urlsplit(target)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            path = unquote(parts.path)
            if not (file.parent / path).exists():
                line = content.count('\n', 0, match.start()) + 1
                broken.append((file.relative_to(ROOT), line, target))
    for file, line, target in broken:
        print(f'{file}:{line}: {target}')
    print(f'失效链接: {len(broken)}')
    return bool(broken)

if __name__ == '__main__':
    raise SystemExit(main())
