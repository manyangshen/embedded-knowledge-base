#!/usr/bin/env python3
"""Build the knowledge base as a static site, using only the standard library."""
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
EXCLUDED_DIRS = {'.git', 'site', '__pycache__', 'node_modules', '.venv', '.agents', '.codex'}
EXCLUDED_FILE = Path('eval/holdout-corrected-results-2026-12-03.md')
INLINE = re.compile(r'(`+)(.+?)\1|(!?)\[([^\]]+)\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+["\'][^)]*["\'])?\s*\)|\*\*(.+?)\*\*|(?<!\*)\*([^*]+)\*')
HEADING = re.compile(r'^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$')
LIST = re.compile(r'^\s*(?:([-+*])|(\d+)[.)])\s+(.+)$')


def excluded(path):
    try:
        rel = path.relative_to(ROOT)
    except ValueError:
        return True
    return (any(part in EXCLUDED_DIRS for part in rel.parts)
            or rel.parts[:2] == ('eval', 'holdout') or rel == EXCLUDED_FILE)


def source_files():
    for directory, dirs, files in os.walk(ROOT, followlinks=False):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if not excluded(base / d) and not (base / d).is_symlink())
        for name in sorted(files):
            path = base / name
            if not excluded(path) and not path.is_symlink() and path.suffix.lower() == '.md':
                yield path


def target_for(path):
    return SITE / path.relative_to(ROOT).with_suffix('.html')


def strip_frontmatter(text):
    return re.sub(r'\A---\s*\n.*?\n---\s*\n', '', text, count=1, flags=re.S)


def slug(text):
    text = re.sub(r'<[^>]*>', '', text).lower()
    text = re.sub(r'[^\w\-\s]', '', text, flags=re.UNICODE)
    return re.sub(r'\s+', '-', text.strip())


def relative_url(source_output, target_output):
    return quote(os.path.relpath(target_output, source_output.parent).replace(os.sep, '/'), safe='/')


def rewrite_url(raw, source, output, assets):
    raw = raw.strip('<>')
    parts = urlsplit(raw)
    if parts.scheme or parts.netloc or raw.startswith('//'):
        return raw
    if not parts.path:
        return raw
    path = (ROOT / unquote(parts.path).lstrip('/') if parts.path.startswith('/')
            else source.parent / unquote(parts.path)).resolve()
    if excluded(path):
        return None
    if path.is_dir():
        path = path / 'README.md'
    if path.suffix.lower() == '.md':
        dest = target_for(path)
    else:
        dest = SITE / path.relative_to(ROOT)
        if path.is_file():
            assets.add(path)
    return urlunsplit(('', '', relative_url(output, dest), parts.query, parts.fragment))


def inline(text, source, output, assets):
    result, end = [], 0
    for match in INLINE.finditer(text):
        result.append(html.escape(text[end:match.start()]))
        if match.group(1):
            result.append('<code>' + html.escape(match.group(2)) + '</code>')
        elif match.group(4) is not None:
            image, label, raw = match.group(3), match.group(4), match.group(5)
            url = rewrite_url(raw, source, output, assets)
            if url is None:
                result.append(html.escape(label))
            elif image:
                result.append(f'<img src="{html.escape(url, quote=True)}" alt="{html.escape(label, quote=True)}">')
            else:
                result.append(f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>')
        elif match.group(6) is not None:
            result.append('<strong>' + inline(match.group(6), source, output, assets) + '</strong>')
        else:
            result.append('<em>' + html.escape(match.group(7)) + '</em>')
        end = match.end()
    result.append(html.escape(text[end:]))
    return ''.join(result)


def cells(line):
    # Pipes in inline code or escaped as \| are content, not cell boundaries.
    line = line.strip().strip('|')
    result, cell, in_code, escaped = [], [], False, False
    for char in line:
        if escaped:
            cell.append(char); escaped = False
        elif char == '\\':
            escaped = True
        elif char == '`':
            in_code = not in_code; cell.append(char)
        elif char == '|' and not in_code:
            result.append(''.join(cell).strip()); cell = []
        else:
            cell.append(char)
    if escaped: cell.append('\\')
    result.append(''.join(cell).strip())
    return result


def render(text, source, output, assets):
    lines = strip_frontmatter(text).splitlines()
    out, paragraph, code, fence, current_list = [], [], [], None, None
    heading_counts = {}
    def flush():
        if paragraph:
            out.append('<p>' + inline(' '.join(paragraph), source, output, assets) + '</p>')
            paragraph.clear()
    def close_list():
        nonlocal current_list
        if current_list:
            out.append(f'</{current_list}>')
            current_list = None
    i = 0
    while i < len(lines):
        line = lines[i]
        fm = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
        if fence:
            if fm and fm.group(1)[0] == fence[0] and len(fm.group(1)) >= len(fence):
                out.append('<pre><code>' + html.escape('\n'.join(code)) + '</code></pre>')
                code, fence = [], None
            else:
                code.append(line)
            i += 1
            continue
        if fm:
            flush(); close_list(); fence = fm.group(1); i += 1; continue
        if not line.strip():
            flush(); close_list(); i += 1; continue
        if line.strip() in ('<details>', '</details>'):
            flush(); close_list(); out.append(line.strip()); i += 1; continue
        summary = re.fullmatch(r'\s*<summary>(.*?)</summary>\s*', line)
        if summary:
            flush(); close_list()
            out.append('<summary>' + inline(summary.group(1), source, output, assets) + '</summary>')
            i += 1; continue
        heading = HEADING.match(line)
        if heading:
            flush(); close_list()
            level, label = len(heading.group(1)), heading.group(2)
            base = slug(re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', label))
            number = heading_counts.get(base, 0); heading_counts[base] = number + 1
            anchor = base + (f'-{number}' if number else '')
            out.append(f'<h{level} id="{html.escape(anchor, quote=True)}">{inline(label, source, output, assets)}</h{level}>')
            i += 1; continue
        if ('|' in line and i + 1 < len(lines)
                and re.match(r'^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$', lines[i + 1])):
            flush(); close_list()
            headers = cells(line)
            out.append('<div class="table-wrap"><table><thead><tr>' + ''.join('<th>' + inline(c, source, output, assets) + '</th>' for c in headers) + '</tr></thead><tbody>')
            i += 2
            while i < len(lines) and '|' in lines[i] and lines[i].strip():
                row = cells(lines[i])
                out.append('<tr>' + ''.join('<td>' + inline(c, source, output, assets) + '</td>' for c in row) + '</tr>')
                i += 1
            out.append('</tbody></table></div>'); continue
        item = LIST.match(line)
        if item:
            flush(); kind = 'ol' if item.group(2) else 'ul'
            if kind != current_list:
                close_list(); out.append(f'<{kind}>'); current_list = kind
            out.append('<li>' + inline(item.group(3), source, output, assets) + '</li>')
            i += 1; continue
        close_list()
        if re.match(r'^\s*(---+|\*\*\*+)\s*$', line):
            flush(); out.append('<hr>')
        elif line.lstrip().startswith('>'):
            flush(); out.append('<blockquote>' + inline(line.lstrip()[1:].strip(), source, output, assets) + '</blockquote>')
        else:
            paragraph.append(line.strip())
        i += 1
    flush(); close_list()
    if fence:
        out.append('<pre><code>' + html.escape('\n'.join(code)) + '</code></pre>')
    return '\n'.join(out)


def document(title, body, output, extra=''):
    home = relative_url(output, SITE / 'index.html')
    css = relative_url(output, SITE / 'style.css')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)} · 嵌入式知识库</title><link rel="stylesheet" href="{css}"></head>
<body><header class="site-header"><a href="{home}">嵌入式知识库</a><a href="{home}#search">搜索</a></header><main>{body}</main><footer>嵌入式学习与求职知识库</footer>{extra}</body></html>'''


STYLE = '''
:root { color-scheme: light; font-family: system-ui, -apple-system, "Noto Sans SC", sans-serif; line-height: 1.7; color: #203044; background: #f5f8fb; }
* { box-sizing: border-box; } body { margin: 0; } .site-header { background: #12334a; color: white; padding: 1rem max(1rem, calc((100% - 1050px) / 2)); display: flex; justify-content: space-between; gap: 1rem; } .site-header a { color: white; text-decoration: none; font-weight: 700; }
main { max-width: 1050px; margin: 1.5rem auto; padding: 1.5rem clamp(1rem, 4vw, 2.5rem); background: white; border-radius: 12px; } footer { text-align: center; color: #5a6875; padding: 1.5rem; } a { color: #075a93; overflow-wrap: anywhere; } a:hover { text-decoration-thickness: 2px; } h1, h2, h3 { line-height: 1.3; color: #14334b; } h2 { margin-top: 2em; } p, li { overflow-wrap: anywhere; } pre { overflow-x: auto; background: #102b3c; color: #ecf6ff; padding: 1rem; border-radius: 8px; line-height: 1.5; } code { font-family: ui-monospace, monospace; } :not(pre) > code { background: #edf2f6; padding: .1em .25em; border-radius: 3px; } .table-wrap { overflow-x: auto; } table { border-collapse: collapse; width: 100%; } th, td { border: 1px solid #cbd6df; text-align: left; vertical-align: top; padding: .5rem; } th { background: #eef5fa; } blockquote { border-left: 4px solid #6da8c8; margin-left: 0; padding-left: 1rem; } img { max-width: 100%; height: auto; } .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 1rem; } .card { display: block; border: 1px solid #d1dee7; border-radius: 10px; padding: 1rem; text-decoration: none; } .card strong { display: block; font-size: 1.1rem; } input { font: inherit; width: 100%; padding: .7rem; border: 1px solid #71899a; border-radius: 6px; } #results li { margin: .6rem 0; } @media (max-width: 600px) { main { margin: 0; border-radius: 0; } th, td { min-width: 8rem; } }
'''
SEARCH = '''<script>
(async () => {
  const field = document.getElementById('query'), results = document.getElementById('results'), status = document.getElementById('search-status');
  try {
    const response = await fetch('search-index.json');
    if (!response.ok) throw new Error('index');
    const pages = await response.json();
    function search() {
      const q = field.value.trim().toLocaleLowerCase(); results.replaceChildren();
      if (!q) { status.textContent = '输入关键词搜索全文'; return; }
      const found = pages.filter(page => (page.title + ' ' + page.text).toLocaleLowerCase().includes(q));
      status.textContent = `找到 ${found.length} 个页面`;
      for (const page of found.slice(0, 50)) {
        const li = document.createElement('li'), a = document.createElement('a');
        a.href = page.url; a.textContent = page.title; li.append(a); results.append(li);
      }
    }
    field.addEventListener('input', search);
  } catch (_) { status.textContent = '搜索索引加载失败，请通过网站服务器访问。'; }
})();
</script>'''


class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.ids = set()
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs: self.ids.add(attrs['id'])
        if tag == 'a' and 'href' in attrs: self.links.append(attrs['href'])
        if tag in ('img', 'link', 'script'):
            key = 'href' if tag == 'link' else 'src'
            if key in attrs: self.links.append(attrs[key])


def check_links():
    pages = {}
    for file in SITE.rglob('*.html'):
        parser = LinkCollector(); parser.feed(file.read_text(encoding='utf-8')); pages[file] = parser
    broken = []
    for file, parser in pages.items():
        for link in parser.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc: continue
            dest = (file.parent / unquote(parts.path)).resolve() if parts.path else file
            if not dest.is_file():
                broken.append((file, link, '目标不存在'))
            elif parts.fragment and dest in pages and unquote(parts.fragment) not in pages[dest].ids:
                broken.append((file, link, '锚点不存在'))
    return broken


def main():
    if SITE.is_symlink():
        raise SystemExit('site/ 不能是符号链接')
    if SITE.exists(): shutil.rmtree(SITE)
    SITE.mkdir()
    assets, index = set(), []
    for source in source_files():
        output = target_for(source)
        text = source.read_text(encoding='utf-8')
        body_text = strip_frontmatter(text)
        match = re.search(r'^#\s+(.+)$', body_text, re.M)
        title = match.group(1).strip() if match else source.stem
        body = render(text, source, output, assets)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(document(title, body, output), encoding='utf-8')
        index.append({'title': title, 'url': quote(output.relative_to(SITE).as_posix(), safe='/'), 'text': body_text})
    for source in sorted(assets):
        dest = SITE / source.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, dest)
    (SITE / 'style.css').write_text(STYLE, encoding='utf-8')
    (SITE / 'search-index.json').write_text(json.dumps(index, ensure_ascii=False), encoding='utf-8')
    problem_pages = [p for p in index if p['url'].startswith('docs/problems/')]
    problem_links = ''.join(f'<li><a href="{html.escape(p["url"], quote=True)}">{html.escape(p["title"])}</a></li>' for p in problem_pages)
    home = '''<h1>嵌入式学习与求职知识库</h1><p>从当前目标直接进入。</p><div class="cards"><a class="card" href="docs/routes/README.html"><strong>我要从零学习</strong>选择先修路线与实验</a><a class="card" href="docs/diagnosis/README.html"><strong>我带着故障来</strong>按症状查找诊断路径</a><a class="card" href="docs/decisions/uart-buffer-budget.html"><strong>我要比较方案</strong>比较 UART 缓冲预算与假设</a><a class="card" href="workflows/firmware-release.html"><strong>我要验证发版</strong>检查测试、升级与回滚证据</a></div><p><a href="assistant/README.html">助理：分析日志、配置或表格</a> · <a href="CONTRIBUTING.html">贡献一条线索</a> · <a href="README.html">知识库总览</a></p><h2 id="search">全文搜索</h2><label for="query">搜索知识库页面</label><input id="query" type="search" placeholder="输入关键词" autocomplete="off"><p id="search-status" role="status">输入关键词搜索全文</p><ul id="results"></ul><h2 id="problems">问题页入口</h2>''' + '<ul>' + problem_links + '</ul>'
    (SITE / 'index.html').write_text(document('首页', home, SITE / 'index.html', SEARCH), encoding='utf-8')
    broken = check_links()
    for file, link, reason in broken:
        print(f'{file.relative_to(SITE)}: {link} ({reason})')
    print(f'生成文件数: {sum(p.is_file() for p in SITE.rglob("*"))}；断链数: {len(broken)}')
    return 1 if broken else 0


if __name__ == '__main__':
    sys.exit(main())
