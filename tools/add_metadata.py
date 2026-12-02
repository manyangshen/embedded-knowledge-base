#!/usr/bin/env python3
"""Add missing v2 metadata to the existing knowledge-base documents.

The registry and existing front matter are the identity records: do not delete
or regenerate them when moving documents. Move a document with its front matter;
its registry path is then updated on the next run. Retired rows are retained.
No third-party YAML package is needed. Existing front matter is preserved byte
for byte; only missing top-level fields are appended before its closing marker.
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / 'docs/id-registry.md'
DATE = '2026-12-02'
TYPES = ('doc', 'concept', 'task', 'fault', 'experiment', 'platform',
         'toolchain', 'skill', 'workflow', 'project')
ID_RE = re.compile(r'^ekb-(' + '|'.join(TYPES) + r')-(\d{6})$')
KEY_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]|$)', re.M)
TERMS = ('STM32', 'ESP32', 'Linux', 'FreeRTOS', 'RT-Thread', 'GPIO', 'DMA',
         'I2C', 'SPI', 'UART', 'CAN', 'USB', 'ADC', 'PWM', 'Flash', 'OTA',
         'Bootloader', 'HardFault', 'PCB', 'GDB', 'GCC', 'RTOS', 'LED',
         '中断', '时钟', '低功耗', '电源', '调试', '测试', '驱动', '通信',
         '寄存器', '内存', '编译', '烧录', '故障', '传感器', '电机', '协议')


def q(value):
    return json.dumps(value, ensure_ascii=False)


def documents():
    paths = [ROOT / 'README.md']
    for directory in sorted(ROOT.iterdir()):
        if directory.is_dir() and (re.match(r'^0[0-8]-', directory.name) or directory.name == '索引'):
            paths.extend(directory.rglob('*.md'))
    # 深度文章和诊断路径属于内容实体；导航与其他设计文档不纳入分配范围。
    for directory in (ROOT / 'docs' / 'deep', ROOT / 'docs' / 'diagnosis'):
        if directory.is_dir():
            paths.extend(path for path in directory.rglob('*.md') if path.name != 'README.md')
    return sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix())


def split_header(text, path):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip('\r\n') != '---':
        return None, text
    for i in range(1, len(lines)):
        if lines[i].rstrip('\r\n') in ('---', '...'):
            return (''.join(lines[:i]), lines[i]), ''.join(lines[i + 1:])
    raise ValueError(f'{path}: front matter 缺少结束标记')


def scalar(header, key, path):
    # Identity fields must be single-line scalars so that they can be checked
    # without rewriting or interpreting the rest of a pre-existing YAML header.
    match = re.search(r'^' + re.escape(key) + r':[ \t]*(.*)$', header, re.M)
    if not match:
        return None
    value = match.group(1).strip()
    if value.startswith('"'):
        try:
            value, end = json.JSONDecoder().raw_decode(value)
            if not isinstance(value, str):
                raise ValueError
        except (ValueError, json.JSONDecodeError) as exc:
            raise ValueError(f'{path}: 无法读取 {key} 字符串') from exc
    elif value.startswith("'"):
        m = re.match(r"^'((?:[^']|'')*)'(?:\s*#.*)?$", value)
        if not m:
            raise ValueError(f'{path}: 无法读取 {key} 字符串')
        value = m.group(1).replace("''", "'")
    else:
        value = re.sub(r'\s+#.*$', '', value).strip()
        if not value or value[0] in '|>{[':
            raise ValueError(f'{path}: {key} 必须是单行字符串')
    return value


def title_of(body, path):
    in_fence = False
    for line in body.splitlines():
        if re.match(r'^\s*(```|~~~)', line):
            in_fence = not in_fence
        if not in_fence:
            m = re.match(r'^\s{0,3}#\s+(.+?)\s*#*\s*$', line)
            if m:
                return m.group(1).strip()
    return path.stem


def read_registry():
    rows = {}
    if not REGISTRY.exists():
        return rows
    for line in REGISTRY.read_text(encoding='utf-8').splitlines():
        if not line.startswith('| ekb-'):
            continue
        cells = [s.strip().replace('\\|', '|') for s in re.split(r'(?<!\\)\|', line)[1:-1]]
        if len(cells) != 3 or not ID_RE.fullmatch(cells[0]) or cells[0] in rows:
            raise ValueError(f'登记表含无效或重复行: {line}')
        rows[cells[0]] = (cells[1], cells[2])
    return rows


def metadata(path, body, title, ident):
    rel = path.relative_to(ROOT).as_posix()
    parent = path.parent.name if path.parent != ROOT else '嵌入式知识库'
    category = re.sub(r'^\d\d-', '', parent)
    # Names differing only by spacing and punctuation are exact title variants.
    norm = lambda s: re.sub(r'[\s\W_]+', '', s, flags=re.UNICODE).casefold()
    aliases = [path.stem] if path.stem != title and norm(path.stem) == norm(title) else []
    text = title + '\n' + body[:8000]
    matches = [(len(re.findall(re.escape(term), text, re.I)), term) for term in TERMS]
    matches.sort(key=lambda pair: (-pair[0], pair[1]))
    keywords = []
    for word in [title, category] + [term for count, term in matches if count]:
        if word and word.casefold() not in {v.casefold() for v in keywords}:
            keywords.append(word)
        if len(keywords) == 6:
            break
    if len(keywords) < 2:
        keywords.append('嵌入式开发')
    # Infer scope primarily from the subject, not incidental host examples.
    subject = rel + ' ' + title
    models = re.findall(r'\bSTM32[A-Z][A-Z0-9]{3,}\b', subject, re.I)
    if models:
        platforms = [models[0]]
    elif re.search(r'ESP32', subject, re.I):
        platforms = ['ESP32']
    elif re.search(r'STM32', subject, re.I):
        platforms = ['STM32']
    elif re.search(r'Linux', subject, re.I):
        platforms = ['嵌入式 Linux']
    elif parent.startswith('07-') and path.stem != 'README':
        models = re.findall(r'BL(?:616|808)', title, re.I)
        platforms = models or [title]
    else:
        platforms = ['通用']
    if parent.startswith('05-') and path.stem not in ('README', '症状索引', '故障排查模板'):
        form, lifecycle, task, depth = '操作指南', ['调试', '维护'], '排查' + title, '实践'
    elif parent.startswith('00-'):
        form, lifecycle, task, depth = '教程', ['学习', '开发'], '学习' + title, '入门'
    elif parent.startswith('03-'):
        form, lifecycle, task, depth = '操作指南', ['设计', '开发'], '完成' + title + '相关工作', '实践'
    else:
        form, lifecycle, task, depth = '参考', ['学习'], '查阅' + title, '实践'
    return {
        'id': ident, 'title': title, 'entity_type': ID_RE.fullmatch(ident).group(1),
        'content_form': form, 'aliases': aliases, 'keywords': keywords,
        'domain': ['嵌入式开发'], 'lifecycle': lifecycle, 'user_tasks': [task],
        'depth': depth, 'platforms': platforms,
        'versions': [{'component': '目标硬件和软件', 'scope': '未知'}],
        'sources': [{'location': rel, 'note': '原文定位；不代表独立验证证据'}],
        'verification': {'status': '待复核', 'basis': '适用版本及验证证据尚需复核'},
        'updated': DATE, 'relations': [],
    }


def emit(fields):
    # JSON values are also valid YAML, including nested mappings and arrays.
    return ''.join(f'{key}: {q(value)}\n' for key, value in fields.items())


def registry_text(rows):
    def cell(s):
        return s.replace('|', '\\|').replace('\n', ' ')
    lines = ['# 文档 ID 登记表\n', '\n',
             'ID 一经分配不复用；保留已不在当前路径的记录，迁移时以文档内 ID 更新路径。\n',
             '\n', '| ID | 文件路径 | 标题 |\n', '| --- | --- | --- |\n']
    lines.extend(f'| {ident} | {cell(path)} | {cell(title)} |\n'
                 for ident, (path, title) in sorted(rows.items()))
    return ''.join(lines)


def main():
    paths = documents()
    rows = read_registry()
    by_path = {}
    for ident, (path, _) in rows.items():
        if path in by_path:
            raise ValueError(f'登记表路径重复: {path}')
        by_path[path] = ident
    records = []
    claimed = {}
    # Inspect everything before allocating or writing, including existing IDs.
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        with path.open(encoding='utf-8', newline='') as f:
            original = f.read()
        header, body = split_header(original, rel)
        keys = [] if header is None else KEY_RE.findall(header[0])
        if len(keys) != len(set(keys)):
            raise ValueError(f'{rel}: front matter 含重复顶层字段')
        existing_id = scalar(header[0], 'id', rel) if header and 'id' in keys else None
        if existing_id and not ID_RE.fullmatch(existing_id):
            raise ValueError(f'{rel}: 无效 ID {existing_id}')
        if existing_id and 'entity_type' in keys and scalar(header[0], 'entity_type', rel) != ID_RE.fullmatch(existing_id).group(1):
            raise ValueError(f'{rel}: ID 类型和 entity_type 不一致')
        if existing_id and rel in by_path and by_path[rel] != existing_id:
            raise ValueError(f'{rel}: 文档 ID 与登记表冲突')
        ident = existing_id or by_path.get(rel)
        if ident and ident in claimed:
            raise ValueError(f'ID 重复: {ident}: {claimed[ident]}, {rel}')
        if ident:
            claimed[ident] = rel
        records.append([path, original, header, body, keys, ident])
    maximum = {kind: 0 for kind in TYPES}
    for existing in set(rows) | set(claimed):
        match = ID_RE.fullmatch(existing)
        maximum[match.group(1)] = max(maximum[match.group(1)], int(match.group(2)))
    new_headers = filled = changed = 0
    writes = []
    for path, original, header, body, keys, ident in records:
        rel = path.relative_to(ROOT).as_posix()
        if not ident:
            kind = scalar(header[0], 'entity_type', rel) if header and 'entity_type' in keys else 'doc'
            if kind not in TYPES:
                raise ValueError(f'{rel}: 无效 entity_type {kind}')
            maximum[kind] += 1
            if maximum[kind] > 999999:
                raise ValueError(f'{kind} 类型 ID 序号已耗尽')
            ident = f'ekb-{kind}-{maximum[kind]:06d}'
        title = title_of(body, path)
        if header and 'title' in keys:
            title = scalar(header[0], 'title', rel)
        fields = metadata(path, body, title, ident)
        missing = {k: v for k, v in fields.items() if k not in keys}
        if header is None:
            result = '---\n' + emit(missing) + '---\n' + body
            new_headers += 1
        else:
            prefix, closing = header
            if missing:
                # Match CRLF if used by the existing front matter.
                nl = '\r\n' if prefix.startswith('---\r\n') else '\n'
                additions = emit(missing).replace('\n', nl)
                result = prefix + additions + closing + body
                filled += len(missing)
            else:
                result = original
        rows[ident] = (rel, title)
        if result != original:
            changed += 1
            writes.append((path, result))
    registry = registry_text(rows)
    previous = REGISTRY.read_text(encoding='utf-8') if REGISTRY.exists() else None
    registry_changed = int(previous != registry)
    for path, result in writes:
        with path.open('w', encoding='utf-8', newline='') as f:
            f.write(result)
    if registry_changed:
        REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        REGISTRY.write_text(registry, encoding='utf-8')
    print(f'处理文件: {len(paths)}')
    print(f'新增头部: {new_headers}')
    print(f'补齐字段: {filled}')
    print(f'登记表行数: {len(rows)}')
    print(f'变更文件: {changed + registry_changed}（文档 {changed}，登记表 {registry_changed}）')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'错误: {exc}', file=sys.stderr)
        sys.exit(1)
