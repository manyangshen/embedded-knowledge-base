#!/usr/bin/env python3
"""嵌入式知识库的标准库检索、演示和工具入口。"""
import argparse
import csv
import json
import io
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
ABS_PATH = re.compile(r'(?<![a-zA-Z0-9_./:-])(?:/[a-zA-Z0-9_+-]+){2,}(?![a-zA-Z0-9_./+-])')
COMPOUND_ID = re.compile(r'(?<![\w-])[a-z][a-z0-9_]*(?:-[a-z0-9_]+)+(?![\w-])', re.ASCII)
# 保留服务实例整体和区分大小写的单字母说明符，避免把 %i 拆成 I/O 的 i。
WORD = re.compile(r'(?<![a-z0-9_.@-])[a-z0-9_.-]+(?:@[a-z0-9_%.-]*\.service|\.device)(?![a-z0-9_.@-])|'
                  r'(?<!%)%[a-z](?![a-z0-9_])|[a-z0-9_]+|[\u3400-\u9fff]+', re.I)
HEADING = re.compile(r'^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$')


def scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
        if value[0] == '"':
            try:
                return json.loads(value)
            except ValueError:
                pass
        return value[1:-1].replace("''", "'")
    return value


def metadata(text):
    """读取仓库元数据中使用的简单标量、字符串数组和 verification.status。"""
    match = re.match(r'\A---\s*\n(.*?)\n---\s*(?:\n|\Z)', text, re.S)
    if not match:
        return {}, text
    data, active = {}, None
    for line in match.group(1).splitlines():
        top = re.match(r'^([\w-]+):\s*(.*)$', line)
        if top:
            active, value = top.groups()
            if active in ('aliases', 'keywords', 'platforms', 'requires'):
                if value.startswith('[') and value.endswith(']'):
                    data[active] = [scalar(x) for x in next(csv.reader([value[1:-1]], skipinitialspace=True)) if x.strip()]
                else:
                    data[active] = []
            elif active in ('id', 'title', 'content_form', 'depth', 'verification_level', 'verification_status'):
                data[active] = scalar(value)
            elif active == 'verification':
                status = re.search(r'["\']?status["\']?\s*:\s*(["\']?)([^,}\"\']+)\1', value)
                if status:
                    data['status'] = status.group(2).strip()
        elif active in ('aliases', 'keywords', 'platforms', 'requires'):
            item = re.match(r'^\s+-\s+(.+?)\s*$', line)
            if item:
                data[active].append(scalar(item.group(1)))
        elif active == 'verification':
            status = re.match(r'^\s+status:\s*(.+?)\s*$', line)
            if status:
                data['status'] = scalar(status.group(1))
    if not data.get('status') and data.get('verification_status'):
        data['status'] = data['verification_status']
    return data, text[match.end():]


def sections(body):
    result, title, lines, fence = [], '文首', [], None
    for line in body.splitlines():
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if marker:
            char, size = marker.group(1)[0], len(marker.group(1))
            if fence is None:
                fence = (char, size)
            elif char == fence[0] and size >= fence[1]:
                fence = None
        # 锚点会重复目标小节标题，不属于当前正文。保留链接文字、文件名和代码示例。
        if fence is None and not marker and '](' in line and '#' in line:
            line = re.sub(r'(`+)(.+?)\1|(\]\([^#)\s]*)#[^)\s]+(?=\))',
                          lambda m: m[3] or m[0], line)
        heading = HEADING.match(line) if fence is None and not marker else None
        if heading:
            if any(line.strip() for line in lines):
                result.append((title, '\n'.join(lines)))
            title, lines = heading.group(1), []
        else:
            lines.append(line)
    result.append((title, '\n'.join(lines)))
    return result


def document_metadata(path, text):
    """CLI 和站点共用同一份文档或 Skill 元数据。"""
    relative = path.relative_to(ROOT)
    meta, body = metadata(text)
    if len(relative.parts) == 3 and relative.parts[0] == 'skills' and path.name == 'SKILL.md':
        manifest = path.with_name('kb-manifest.json')
        if manifest.is_file():
            data = json.loads(manifest.read_text(encoding='utf-8'))
            for key in ('id', 'title', 'aliases', 'keywords', 'platforms', 'content_form', 'depth', 'verification_level'):
                if key in data:
                    meta[key] = data[key]
            if isinstance(data.get('verification'), dict) and data['verification'].get('status'):
                meta['status'] = data['verification']['status']
    return meta, body


def searchable(relative):
    """公开题集和维护批次日志可按链接查阅，不参与读者检索。"""
    return relative.parts[0] != 'eval' and not (
        relative.parts[0] == 'docs' and relative.name.startswith('batch-log-'))


def index():
    paths = []
    for directory, dirs, files in os.walk(ROOT):
        relative_dir = Path(directory).relative_to(ROOT)
        dirs[:] = [d for d in dirs if d not in {'.git', '.venv', 'node_modules', '__pycache__'}
                   and not (relative_dir == Path('.') and d in {'eval', 'site'})]
        paths.extend(Path(directory) / name for name in files if name.endswith('.md'))
    for path in sorted(paths):
        if not searchable(path.relative_to(ROOT)):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as exc:
            print(f'无法读取 {path.relative_to(ROOT)}：{exc}', file=sys.stderr)
            continue
        meta, body = document_metadata(path, text)
        parts = sections(body)
        title = meta.get('title') or next((h for h, _ in parts if h != '文首'), path.stem)
        yield path.relative_to(ROOT), meta, title, parts


def contains(text, term):
    if term.startswith('%') and len(term) == 2:
        return bool(re.search(r'(?<!%)' + re.escape(term) + r'(?![a-zA-Z0-9_])', text))
    if term.endswith('.device') or ('@' in term and term.endswith('.service')):
        return bool(re.search(r'(?<![a-zA-Z0-9_.@-])' + re.escape(term) + r'(?![a-zA-Z0-9_.@-])', text))
    if re.fullmatch(r'[a-z0-9_]+', term):
        return bool(re.search(r'(?<![a-z0-9_])' + re.escape(term) + r'(?![a-z0-9_])', text, re.I))
    return term in text.lower()


def vocabulary(documents):
    """只从文档元数据提取词汇及有明确对应关系的别名。"""
    phrases, synonyms = set(), {}
    for _, meta, title, _ in documents:
        aliases = [a.lower().strip() for a in meta.get('aliases', []) if len(a.strip()) >= 2]
        names = [title.lower().strip(), *aliases]
        # 深度是内容类型后缀，去掉后可对齐“缓存一致性 / Cache 一致性”形式。
        comparable_names = [re.sub(r'深度$', '', name).strip() for name in names]
        phrases.update(x.lower().strip() for x in [title, *meta.get('aliases', []),
                                                     *meta.get('keywords', [])] if len(x.strip()) >= 2)
        for name in names:
            synonyms.setdefault(name, set()).update(other for other in names if other != name)
        # 只有共享相同后缀的中英文名称才拆出缩写关系，避免把同文档的关键词误作同义词。
        for name in comparable_names:
            for other in comparable_names:
                a = re.fullmatch(r'([a-z][a-z0-9-]+)\s+([\u3400-\u9fff]{2,})', name)
                if a and other.endswith(a.group(2)):
                    prefix = other[:-len(a.group(2))].strip()
                    if re.fullmatch(r'[\u3400-\u9fff]{2,}', prefix):
                        synonyms.setdefault(a.group(1), set()).add(prefix)
                        synonyms.setdefault(prefix, set()).add(a.group(1))
        for term in [*meta.get('aliases', []), *meta.get('keywords', [])]:
            pair = re.fullmatch(r'\s*([^()（）]+)\s*[（(]([^()（）]+)[）)]\s*', term.lower())
            if pair:
                left, right = (part.strip() for part in pair.groups())
                if left and right:
                    synonyms.setdefault(left, set()).add(right)
                    synonyms.setdefault(right, set()).add(left)
    return phrases, synonyms


def query_terms(query, documents):
    original = list(dict.fromkeys(t if '%' in t or '@' in t or t.endswith('.device') else t.lower()
                                  for t in WORD.findall(query)))
    if len(original) > 1:
        meaningful = [t for t in original if not re.fullmatch(r'[\u3400-\u9fff]', t)]
        original = meaningful or original
    terms = list(original)
    expanded = set()
    phrases, synonyms = vocabulary(documents)
    core = [p for p in phrases if len(p) >= 2 and contains(query.lower(), p)]
    for term in sorted(synonyms):
        if contains(query.lower(), term):
            for item in sorted(synonyms[term]):
                if item not in terms and item not in core:
                    terms.append(item)
                    expanded.add(item)
    # 口语表达扩展为可检索概念；推断总线类型须同时具备速率、读取和总线/传感器线索。
    lower = query.lower()
    patterns = [
        (r'(?<![a-z0-9])100\s*k(?:hz)?(?![a-z0-9])|标准模式|低速', ['100khz', '标准模式']),
        (r'(?<![a-z0-9])400\s*k(?:hz)?(?![a-z0-9])|提速|加快|高速|快速模式', ['400khz', '快速模式', '提速']),
        (r'读错|错数|读回(?:值|数据)?(?:错|不对|异常)|数据(?:读回|读取|内容|值)?(?:有|出现|发生|是)?(?:错误|错|不对|异常)|读数异常', ['读错', '读回错误', '数据错误']),
        (r'哪一拍|应答位|第九位|地址应答|\back\b', ['应答位', 'ACK', '第九位', '地址应答']),
        (r'/?dev\s*(?:下面|下|目录|中|里)', ['/dev', '设备节点']),
        (r'找不到(?:我的)?设备|设备(?:节点)?(?:找不到|不见|缺失)|没有(?:设备)?节点|/dev\s*找不到', ['设备节点', '设备节点缺失']),
        (r'(?:能|可以|已经|已)?进(?:入)?系统', ['启动后', '用户空间']),
        (r'先看哪一层|先查哪一层|从哪一层(?:开始|查|看)', ['分层判据', '分支判据']),
        (r'拉低.{0,6}不释放|一直.{0,4}低|低电平.{0,6}(?:保持|不释放)', ['低电平', '总线挂死']),
        (r'发热|发烫|过热|温升', ['发热', '过热', '温升']),
        (r'上一帧|前一帧|上帧', ['旧数据', '上一包数据']),
        (r'长线|短线|线(?:缆|路)?(?:变长|变短|较长|较短)|线长', ['线长']),
        (r'双缓冲|乒乓缓冲|ping[ -]?pong', ['缓冲切半', '半满', '全满']),
        (r'旧半区|上一(?:个)?半区|前一次半区', ['旧数据', '旧值', '半满']),
        (r'(?:缓冲|半区).{0,8}(?:切换|交替|交接)|(?:切换|交替|交接).{0,8}(?:缓冲|半区)', ['缓冲切半', '所有权']),
        (r'毛刺|尖峰|窄脉冲', ['毛刺', '噪声', '误触发']),
    ]
    for pattern, additions in patterns:
        if re.search(pattern, lower, re.I):
            for item in additions:
                item = item.lower()
                if item not in terms:
                    terms.append(item)
                    expanded.add(item)
    if (re.search(r'100\s*k|400\s*k|提速|加快|高速|低速|快速模式|标准模式', lower)
            and re.search(r'读|数据', lower) and re.search(r'总线|传感器', lower)):
        if 'i2c' not in terms:
            terms.append('i2c')
            expanded.add('i2c')
    return original, terms, expanded, core


def term_hits(text, terms):
    return [term for term in terms if contains(text, term)]


def branch_matches(query, text, exact_keywords, terms, expanded):
    """问题页判据必须同时命中主题和另一个独立的现场线索。"""
    text = text.lower()
    observed = re.findall(r'上拉|下拉|电阻|电容|电压|电流|波形|总线|时钟|复位|缓存|队列|唤醒|数据|帧|噪声|毛刺|[a-z][a-z0-9_]{1,}', query.lower())
    anchors = {x.lower() for x in [*exact_keywords, *observed]
               if len(x) >= 2 and contains(text, x.lower())}
    clues = anchors | {x for x in terms if x in expanded and len(x) >= 2
                       and x not in {'分支判据', '分层判据'} and contains(text, x)}
    return any(a != b and a not in b and b not in a for a in anchors for b in clues)


def category(path):
    p = path.as_posix()
    if p.startswith(('docs/diagnosis/', 'docs/problems/')):
        return '诊断路径'
    if p.startswith('skills/'):
        return 'Skill'
    if p.startswith('workflows/'):
        return '工作流'
    if p.startswith('projects/'):
        return '项目'
    if p.startswith('sources/'):
        return '来源索引'
    if p.startswith(('docs/deep/', '02-进阶知识/', '08-工具链与调试/')):
        return '深度文档'
    return '领域文档'


# 后缀对应概念而非目标路径；仍需正文或元数据提供关联证据。
SUFFIX_TOPICS = {
    '.su': ('栈', 'stack', 'fstack-usage'),
    '.map': ('map', '链接', '内存', '符号'),
    '.elf': ('elf', '符号', '调试', '链接'),
    '.log': ('日志', 'log', '故障'),
    '.dts': ('设备树', 'dts', '驱动'),
    '.dtb': ('设备树', 'dtb', '驱动'),
}
TOOL_PATTERN = r'逻辑分析仪|示波器|万用表|仪器|电流表|电压表|频谱仪|调试器|仿真器'


def constraints(query):
    """只把与否定词同一短语中的工具视为不可用。"""
    found = set()
    pattern = rf'(?:没有|无|不用|不能用|无法使用|不能使用|没(?:有)?)(?:任何|可用的?|一台|一个|使用|用)?\s*({TOOL_PATTERN})(?:\s*[、和及与]\s*({TOOL_PATTERN}))*'
    for match in re.finditer(pattern, query, re.I):
        found.update(re.findall(TOOL_PATTERN, match.group(0), re.I))
    return found


def has_suffix(text, suffix):
    return bool(re.search(re.escape(suffix) + r'(?![a-z0-9_])', text, re.I))


def excerpt(text, terms, bigrams, forbidden):
    """从小节中选信息量较高的正文或表格行，保留相邻语境。"""
    text = re.sub(r'(?ms)^\s*(`{3,}|~{3,}).*?^\s*\1[^\n]*(?:\n|$)', '', text)
    candidates = []
    for block in re.split(r'\n\s*\n', text):
        for line in (block.splitlines() if re.match(r'\s*(?:\||[-+]\s|\d+\.\s)', block) else [block]):
            # 去掉页内链接留下的空括号，保留代码里的 Markdown 示例。
            line = re.sub(r'(`+)(.+?)\1|!?\[([^]]+)\]\([^)]*\)', lambda m: m[3] or m[0], line)
            # 保留 /sys/class/<类>/<设备>/dev 等占位符，避免删掉路径分量。
            line = re.sub(r'</?(?:details|summary|br|strong|em|code|kbd|sup|sub)\s*/?>', '', line, flags=re.I)
            # 清理强调标记，但保留行内代码里的文件通配符、别名模式和指针。
            line = re.sub(r'(`+)(.+?)\1|[`*]', lambda m: m[2] or '', line)
            line = re.sub(r'^\s*(?:[-+]|\d+\.)\s+', '', line)
            line = re.sub(r'\s*\|\s*', '；', line).strip('； \n')
            line = re.sub(r'\s+', ' ', line)
            if len(line) < 12 or re.fullmatch(r'[-:； ]+', line):
                continue
            sentences = re.split(r'(?<=[。！？；])', line)
            for i, sentence in enumerate(sentences):
                if len(sentence.strip()) < 8:
                    continue
                hits = len(term_hits(sentence, terms)) + min(3, sum(g in sentence for g in bigrams))
                penalty = sum(tool in sentence for tool in forbidden)
                alternative = bool(forbidden and re.search(r'日志|计数|统计|NACK|ACK|超时|比较|计算|脚本|万用表|LED', sentence, re.I))
                named_check = bool(forbidden and i == 0 and re.search(r'数\s*[：:]|计数\s*[：:]', sentence))
                candidates.append((hits * 5 - penalty * 5 + 7 * alternative + 10 * named_check + min(len(sentence), 100) / 100,
                                   sentence.strip(), i, sentences))
    if not candidates:
        return '该小节没有可提取的正文。'
    _, sentence, i, sentences = max(candidates, key=lambda item: item[0])
    # 多留一句上下文，有助于保留条件与限制。
    if i > 0 and len(sentences[i - 1].strip()) + len(sentence) <= 180:
        sentence = sentences[i - 1].strip() + sentence
    if len(sentence) < 130 and i + 1 < len(sentences):
        sentence += sentences[i + 1].strip()
    return sentence if len(sentence) <= 220 else sentence[:219] + '…'


def negated_requirement(query, term):
    """识别紧邻术语的否定；只约束文档声明的必要条件。"""
    escaped = re.escape(term)
    return bool(re.search(r'(?:没有使用|没有启用|未使用|未启用|不使用|不启用|无需|没有|不用|无|非)\s*' + escaped + r'(?![a-z0-9_])', query, re.I)
                or re.search(r'(?<![a-z0-9_])' + escaped + r'\s*(?:未启用|未使用|没有启用|没有使用|已关闭|关闭)', query, re.I))


def log_phrases(value):
    """Extract overlapping three-word phrases, preserving word boundaries."""
    return set(re.findall(r'(?=\b([a-z]\w* [a-z]\w* [a-z]\w*)\b)', value.lower(), re.ASCII))


def evidence_pattern(literal, phrases):
    """整项赋值或带路径的日志优先于零散词命中，不能只凭数字或路径前缀。"""
    field = r'[a-z][a-z0-9_]+=[a-z0-9_]+(?:-[a-z0-9_]+)*'
    assignment = re.fullmatch(rf'(?:[a-z][a-z0-9_]* )?{field}(?: {field})*', literal)
    if not assignment:
        literal = re.sub(r'\.\.\.$', '', literal)
        if not phrases or not ABS_PATH.search(literal):
            return None
        path, _, error = literal.partition(' ')
        if ABS_PATH.fullmatch(path) and error:
            # 允许从 dd 原文中只摘出路径和连续错误文本，省略中间的引号和冒号。
            return re.compile(r'(?<![a-z0-9_./+-])' + re.escape(path) + r"""['"]?:?\s+"""
                              + re.escape(error) + r'(?![a-z0-9_])', re.I)
    return re.compile(r'(?<![a-z0-9_])' + re.escape(literal) + r'(?![a-z0-9_/+-]|\.[a-z0-9_])', re.I)


def search(query, top, documents):
    query = re.sub(r'^\s*\[\s*\d+\.\d+\]\s+(?=\S)', '', query)
    forbidden = constraints(query)
    positive_query = re.sub(r'(?:没有|无|不用|不能用|无法使用|不能使用|没(?:有)?)(?:任何|可用的?|一台|一个|使用|用)?\s*(?=' + TOOL_PATTERN + ')', '', query)
    for tool in forbidden:
        positive_query = positive_query.replace(tool, ' ')
    # 已否定的前提不作为正向关键词扩展；前提来自文档元数据。
    requirements = {term for _, meta, _, _ in documents for term in meta.get('requires', [])}
    for term in requirements:
        if negated_requirement(query, term):
            positive_query = re.sub(re.escape(term), ' ', positive_query, flags=re.I)
    original, terms, expanded, core = query_terms(positive_query, documents)
    suffixes = set(re.findall(r'(?<!\.)\.[a-z][a-z0-9]{0,9}(?![a-z0-9_])', query.lower()))
    if not original:
        print('没有可检索的词。建议换关键词，或查看覆盖矩阵 docs/coverage-matrix.md 中的缺口。')
        return
    # 中文长句先精确匹配，再用二元组匹配口语变体。
    bigrams = list(dict.fromkeys(t[i:i+2] for t in original if re.fullmatch(r'[\u3400-\u9fff]+', t) for i in range(len(t)-1)))
    trigrams = {t[i:i+3] for t in original if re.fullmatch(r'[\u3400-\u9fff]+', t) for i in range(len(t)-2)}
    learning_query = bool(re.search(r'零基础|入门|怎么学|如何学|学习路径|从零开始', query))
    fault_query = not learning_query and bool(re.search(r'超时|错误|报错|异常|失败|不对|降不下来|没电|偶尔.{0,5}坏|不[了足起]|不出来|不工作|没有|找不到|没(?:有)?绑定|掉线|断连|发不出去|偶尔|偶发|卡住|拖住|拖慢|总被|挂死|振荡|噪声|电流.*高|变砖|丢|出错|读错|错数|缺口|无应答|定位|排查|先查|怎么判断|如何判断|迟到|抖动|先看哪一层|先查哪一层|从哪一层|旧数据|旧值|旧半区|上一(?:个)?半区|上一包|上一帧|前一帧|上帧|上一次.{0,6}(?:数据|序号|内容)|发热|发烫|过热|毛刺|尖峰|窄脉冲|拉低.{0,6}不释放|一直.{0,4}低|唤醒推迟|probe\s*(?:推迟|延迟|defer(?:red)?(?![a-z0-9_]))|中间.{0,8}任务.{0,6}(?:在跑|运行)|\b(?:0x[0-9a-f]+|[a-z]+[_-]?(?:err(?:or)?|fault|fail)\w*)\b', query, re.I))
    identifiers = {term for term in original if re.fullmatch(r'[a-z][a-z0-9_]{2,}', term)}
    # 保留多级绝对路径的边界，避免把 /dev/vda1 或 /dev 整体指向 /dev/vda。
    paths = set(ABS_PATH.findall(positive_query)) if fault_query and not forbidden and not suffixes else set()
    phrases = log_phrases(positive_query) if len(identifiers) >= 3 and not (paths or forbidden or suffixes) else set()
    literal = positive_query.strip().lower()
    message = None if forbidden or suffixes else evidence_pattern(literal, phrases)
    # 带连字符的设备名和完整症状同时出现在标题中时，保留设备名的边界。
    fault_sentence = (fault_query and not (paths or forbidden or suffixes)
                      and any(re.fullmatch(r'[\u3400-\u9fff]{4,}', t) for t in original))
    names = set(COMPOUND_ID.findall(literal)) if fault_sentence else set()
    clause = query.strip().rstrip('？?')
    chinese_clause = not forbidden and re.fullmatch(r'[\u3400-\u9fff]{4,}', clause)
    # 只比较说明符时，要求同一小节有全部参数。
    compare_specs = len(original) > 1 and all(t.startswith('%') for t in original)
    # 症状与判据的主题须同时匹配，避免把无关的热门标题普遍抬高。
    symptom_topics = [
        (r'关中断|临界区|迟到|抖动|唤醒推迟', r'关中断|临界区'),
        (r'上一包|上一帧|前一帧|上帧|上一次.{0,6}(?:数据|序号|内容)|旧数据|旧值|旧半区|上一(?:个)?半区|完成中断|完成计数', r'缓存维护方向|缓冲(?:区)?所有权|分支判据'),
        (r'优先级继承|优先级反转|持锁|中优先级|中间.{0,8}任务.{0,6}(?:在跑|运行)', r'三任务时序|分支判据'),
    ]
    results = []
    exact_matches = set()
    for path, meta, title, parts in documents:
        # 明确排除与用户所述条件矛盾的专门案例；缺少条件不等于否定。
        if any(negated_requirement(query, term) for term in meta.get('requires', [])):
            continue
        aliases = meta.get('aliases', [])
        keywords = meta.get('keywords', [])
        title_hits = term_hits(title, terms)
        if len(title) >= 2 and contains(query.lower(), title.lower()) and title.lower() not in title_hits:
            title_hits.append(title.lower())
        alias_hits = [a for a in aliases if len(a) >= 2 and contains(query.lower(), a.lower())]
        # 同时识别嵌在中文长句中的元数据术语，不把整句当成唯一词。
        keyword_hits = [k for k in keywords if term_hits(k, terms) or
                        (len(k) >= 2 and contains(positive_query.lower(), k.lower()))]
        exact_keywords = [k for k in keywords if len(k) >= 2 and contains(positive_query.lower(), k.lower())]
        ranked_sections = []
        specific_headings = set()
        for heading, text in parts:
            hits = term_hits(heading + '\n' + text, terms)
            if compare_specs and not all(t in hits for t in original):
                continue
            grams = [b for b in bigrams if b in (heading + '\n' + text)]
            heading_core = [p for p in core if contains(heading.lower(), p)]
            body_core = [p for p in core if contains(text.lower(), p)]
            # 问题页判据须同时有查询元数据和小节正文证据，才获得额外优先级。
            problem_evidence = (path.as_posix().startswith('docs/problems/') and
                                any(contains(text.lower(), term.lower())
                                    for term in alias_hits + exact_keywords))
            # 正文中需要同时出现查询的主题线索和第二个独立线索；泛化
            # 口语可以作为第二线索，但不能仅凭“分支判据”标题抬升无关页。
            branch_evidence = (fault_query and path.as_posix().startswith('docs/problems/')
                               and '分支判据' in heading and not forbidden and not suffixes
                               and branch_matches(query, text, exact_keywords, terms, expanded))
            score = 3 * len(hits) + min(len(grams), 8) + min(len(body_core), 3)
            # 文档名已在整页计分，长问句不能再靠同名一级标题压过正文小节。
            if heading != title or query.strip().lower() == title.lower():
                score += 3 * len(term_hits(heading, terms)) + min(4 * len(heading_core), 8)
            if forbidden and score:
                if any(tool in heading for tool in forbidden) or ('仪器' in forbidden and re.search(TOOL_PATTERN, heading)):
                    score -= 35
                if re.search(r'日志|计数|统计|脚本|计算|替代|无仪器', heading):
                    score += 75
                elif re.search(r'分支判据|分层判据', heading):
                    score += 22
                if re.search(r'万用表|LED', heading, re.I) and not any(t in heading for t in forbidden) and '仪器' not in forbidden:
                    score += 10
            if suffixes and any(has_suffix(text + heading, suffix) for suffix in suffixes):
                score += 15
            if suffixes and re.search(r'判断|结果|执行步骤|运行什么', heading) and any(
                    topic in (heading + text).lower() for suffix in suffixes for topic in SUFFIX_TOPICS.get(suffix, (suffix[1:],))):
                score += 12
            if score:
                if fault_query:
                    if re.search(r'分支|判据|下一步|检查|定位|验证|排查|排障|分层观测', heading):
                        score += 24
                    if problem_evidence and re.search(r'分支判据|分层判据', heading):
                        score += 18
                    if branch_evidence:
                        score += 55
                    if re.search(r'零基础|正向路径|项目检查要点', heading):
                        score -= 30
                    score += 18 * sum(bool(re.search(symptom, query, re.I) and re.search(topic, heading))
                                      for symptom, topic in symptom_topics)
                    if heading == title or re.search(r'现象与影响|背景|概述|简介|路径走查|导航', heading):
                        score -= 10
                elif learning_query and re.search(r'零基础|正向路径|学习地图|入门', heading):
                    score += 24
                if message and message.search(text):
                    specific_headings.add(heading)
                # 完整中文分句须有正文印证。保留此命中用于跨页排序，避免被局部同义词压过。
                if (chinese_clause and heading != title and clause in re.split(r'[，。！？：]', heading)
                        and any(gram in text for gram in trigrams)):
                    specific_headings.add(heading)
                # 组件名同时出现于标题和正文，且完整问法命中时，优先于页内通用判据。
                if (fault_sentence and identifiers and not names and heading != title
                        and (literal in heading.lower() or literal in text.lower())
                        and all(contains(heading.lower(), t) and contains(text.lower(), t) for t in identifiers)):
                    specific_headings.add(heading)
                # 只有标题和正文都写明完整路径时，才优先于通用排查小节。
                if (paths and heading != title and paths.issubset(ABS_PATH.findall(heading))
                        and paths.issubset(ABS_PATH.findall(text))):
                    specific_headings.add(heading)
                # 标题直接覆盖完整问法，且正文确实在讨论同名设备。
                elif (names and heading != title and all(contains(heading, t) for t in original)
                      and names.issubset(COMPOUND_ID.findall(heading.lower()))
                      and names.issubset(COMPOUND_ID.findall(text.lower()))):
                    specific_headings.add(heading)
                # 同一段原始警告同时出现在标题与正文时，优先于分散的通用关键词。
                elif phrases and heading != title:
                    matched = phrases.intersection(log_phrases(heading))
                    if matched and not matched.isdisjoint(log_phrases(text)):
                        specific_headings.add(heading)
                ranked_sections.append((score, heading, hits, grams))
        ranked_sections.sort(key=lambda item: (item[1] not in specific_headings, -item[0]))
        body_hits = list(dict.fromkeys(hit for _, _, hits, _ in ranked_sections for hit in hits))
        all_grams = {g for _, _, _, grams in ranked_sections for g in grams}
        # 单个二元组不构成命中，降低中文偶然重合。
        if not (title_hits or alias_hits or keyword_hits or body_hits or len(all_grams) >= 2):
            continue
        # 避免返回只有标题或代码块的小节，保证每条结果有正文可摘录。
        ranked_sections = [item for item in ranked_sections if any(
            excerpt(text, terms, bigrams, forbidden) != '该小节没有可提取的正文。'
            for heading, text in parts if heading == item[1])]
        if not ranked_sections:
            fallback = next((heading for heading, text in parts
                             if excerpt(text, terms, bigrams, forbidden) != '该小节没有可提取的正文。'), None)
            if fallback is None:
                continue
            ranked_sections = [(0, fallback, [], [])]
        score = (18 * len(title_hits) + 22 * min(len(alias_hits), 2)
                 + 8 * len(keyword_hits) + 3 * min(len(exact_keywords), 3))
        if query.lower() in title.lower():
            score += 20
        if ranked_sections:
            score += min(ranked_sections[0][0], 20)
            score += min(sum(min(section[0], 4) for section in ranked_sections[1:]), 4)
            # 小节加分有上限。保留原问明确提到的标识符和同一小节的连续中文证据，
            # 避免只凭“失败”“连接”等常用词和内容类型把不相关的故障排到前面。
            _, best_heading, best_hits, _ = ranked_sections[0]
            score += 12 * min(len(identifiers.intersection(best_hits)), 2)
            best_text = next(text for heading, text in parts if heading == best_heading)
            score += 3 * min(sum(gram in best_text for gram in trigrams), 6)
        # 标题中的连续中文片段比正文中分散的二元组更能体现主题。
        title_grams = {b for b in bigrams if b in title}
        score += 4 * min(len(title_grams), 5)
        if len(title) >= 2 and contains(query.lower(), title.lower()):
            score += 15
        # 具体现象优先故障速查；只有相关候选才应用内容类型权重。
        principle_query = bool(re.search(r'为什么|为啥|原理|区别|机制|基础|作用', query))
        operation_query = bool(re.search(r'怎么|怎样|如何|步骤|配置|实现', query))
        strong_match = bool(title_hits or alias_hits or keyword_hits or body_hits or
                            any(gram in text for _, text in parts for gram in trigrams))
        if strong_match and fault_query and path.as_posix().startswith('05-问题速查/'):
            score += 12
        if strong_match and fault_query and category(path) == '诊断路径':
            score += 10
            if len(title_grams) >= 2 or len(exact_keywords) >= 2:
                score += 14
            if (path.as_posix().startswith('docs/problems/') and (alias_hits or exact_keywords)
                    and ranked_sections and re.search(r'分支判据|分层判据', ranked_sections[0][1])
                    and any(branch_matches(query, text, exact_keywords, terms, expanded)
                            for heading, text in parts if heading == ranked_sections[0][1])):
                score += 18
            if (path.as_posix().startswith('docs/problems/') and not forbidden and not suffixes
                    and ranked_sections and '分支判据' in ranked_sections[0][1]):
                branch_text = next(text.lower() for heading, text in parts if heading == ranked_sections[0][1])
                if branch_matches(query, branch_text, exact_keywords, terms, expanded):
                    score += 45
        if strong_match and principle_query:
            if path.as_posix().startswith('01-基础知识/'):
                score += 10
            elif category(path) == '深度文档':
                score += 3
        if strong_match and operation_query and not fault_query and category(path) in ('Skill', '工作流'):
            score += 3
        if strong_match and operation_query and not fault_query and meta.get('content_form') == '操作指南':
            score += 2
        if forbidden:
            if any(tool in title for tool in forbidden) or ('仪器' in forbidden and re.search(TOOL_PATTERN, title)):
                score -= 65
            if ranked_sections and re.search(r'日志|计数|统计|脚本|计算|分支判据|分层判据|替代|无仪器', ranked_sections[0][1]):
                score += 20
        if suffixes:
            body = '\n'.join(text for _, text in parts).lower()
            for suffix in suffixes:
                if has_suffix(body, suffix) and any(term in (title.lower() + body) for term in SUFFIX_TOPICS.get(suffix, (suffix[1:],))):
                    score += 25 + (35 if category(path) == 'Skill' and path.name == 'SKILL.md' else 0)
        if strong_match and fault_query and category(path) == '深度文档' and ranked_sections and re.search(r'故障|异常|排查|诊断|问题|排障', ranked_sections[0][1]):
            score += 4
        # 索引承担导航职责，除非用户直接点名其完整标题。
        broad = path.name.lower() == 'readme.md' or bool(re.search(r'索引|目录', title))
        if broad and not (len(title) >= 2 and contains(query.lower(), title.lower())):
            score *= 0.7

        if ranked_sections and ((message and message.search(best_text))
                                or (chinese_clause and (title == clause or best_heading in specific_headings))):
            exact_matches.add(path.as_posix())
        results.append((score, path.as_posix(), meta, title, title_hits, alias_hits,
                        keyword_hits, body_hits, all_grams, ranked_sections))
    results.sort(key=lambda row: (row[1] not in exact_matches, -row[0], row[1]))
    if not results:
        print('没有找到匹配结果。建议换关键词、缩写或报错原文，或查看覆盖矩阵 docs/coverage-matrix.md 中的缺口。')
        return
    for number, (_, path, meta, title, th, ah, kh, bh, grams, secs) in enumerate(results[:top], 1):
        heading = secs[0][1] if secs else '文首'
        reason = []
        if th:
            reason.append('标题命中：' + '、'.join(th))
        if ah:
            reason.append('元数据别名：' + '、'.join(ah))
        if kh:
            reason.append('关键词：' + '、'.join(kh))
        if bh:
            reason.append('正文词：' + '、'.join(bh))
        if grams:
            reason.append('中文二元组：' + '、'.join(sorted(grams)))
        used_expansions = [x for x in terms if x in expanded and x in set(th + bh)]
        if used_expansions:
            reason.append('同义词或模式扩展：' + '、'.join(used_expansions))
        if forbidden:
            reason.append('不可用工具：' + '、'.join(sorted(forbidden)))
        if suffixes:
            reason.append('文件后缀：' + '、'.join(sorted(suffixes)))
        reason.append('匹配小节：' + heading)
        print(f'{number}. {title}\n   命中原因：{"；".join(reason)}')
        section_text = next((text for h, text in next(p for pth, _, _, p in documents if pth.as_posix() == path) if h == heading), '')
        print(f'   答案摘录：{excerpt(section_text, terms, bigrams, forbidden)}')
        print(f'   适用平台：{"、".join(meta.get("platforms", [])) or "未知（无元数据）"}')
        print(f'   内容类型：{category(Path(path))}；验证状态：{meta.get("status", "未知（无元数据）")}')
        print(f'   引用：{meta.get("id", "未登记 ID")} / {heading} / {path}')
        print('   下一步：打开引用小节核对适用平台、版本和验证依据，再结合现场证据执行。')


def demo():
    source = ROOT / 'assistant/examples/02-troubleshoot-serial/input.txt'
    data = json.loads(source.read_text(encoding='utf-8'))
    ref = 'ekb-fault-000001 / {} / docs/diagnosis/serial-byte-loss.md'
    print('串口丢字节多轮排障演示（以下用户输入均为模拟数据，未在目标硬件验证）')
    rounds = [
        ('第 1 轮：缺什么信息', '请提供两端芯片、板卡、收发器及手册版本、接线和共地；波特率、时钟源与实测频率、数据位、校验、停止位和采样设置；收发方向、RS485 DE/RE 与 RTS/CTS 接线和配置；中断优先级、最长关中断时间、FIFO 深度、DMA 配置及缓冲区；发送速率、突发长度、复现概率、负载和最近改动；UART 错误/溢出与 DMA 标志、缓冲高水位及带序号原始收发记录；编译器、驱动、固件版本和应用处理代码。', '缺什么信息', '日志'),
        ('第 2 轮：选择检查项', '突发时 ORE 上升，优先比较最长中断服务延迟、FIFO 剩余容量和字节到达周期；同时记录分层计数。', '分支决策表', '检查结果'),
        ('第 3 轮：缩小范围', '模拟结果支持接收溢出与服务延迟有关，但尚非已确认根因。一次只调整一个因素，保留前后证据并检查其他层。', '可执行实验', '对照结果'),
    ]
    for label, prompt, section, key in rounds:
        print(f'\n{label}\n助理：{prompt}\n引用：{ref.format(section)}\n用户（模拟{key}）：{data[key]}')
    print(f'\n第 4 轮：验证办法\n助理：按项目预设数据量和时长回归原始触发场景、不同帧长和启停恢复；按项目上限测试最大突发、并发中断及流控切换，在规定温度、供电和负载下长稳运行。记录总字节、丢失/错误及溢出数和持续时间，核对收发序号、校验及各层计数一致，错误和溢出计数为零，实测电气时序符合手册限值。达到预设数据量、时长和覆盖条件才可在所测范围内判通过；零错误不代表未测范围通过。\n引用：{ref.format("修复后验证")}；{ref.format("可执行实验")}')


def stack_analysis(input_path, output_path, limit):
    source, output = Path(input_path), Path(output_path)
    if source.resolve() == output.resolve():
        print('输入错误：报告路径不能与输入文件相同。', file=sys.stderr)
        return 2
    command = [sys.executable, str(ROOT / 'skills/analyze-resources/stack.py'), '--limit', str(limit), str(source)]
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        print(result.stderr.rstrip() or '栈分析失败。', file=sys.stderr)
        return result.returncode
    report = (f'栈占用分析报告\n输入：{source}\n单函数告警阈值：{limit} B（仅大于阈值告警）\n'
              '分析脚本：skills/analyze-resources/stack.py\n\n' + result.stdout
              + '\n范围：仅分析输入中的单函数栈帧；动态栈上界、调用链、目标环境及硬件需另行核实。退出码 0 不代表工程合格。\n')
    try:
        output.write_text(report, encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        print(f'无法写入报告：{exc}', file=sys.stderr)
        return 2
    print(f'已生成栈占用分析报告：{output}\n单函数告警阈值：{limit} B；请检查报告中的限制与告警。')
    return 0


def analyze_uart(text):
    from docs.problems.uart_layer_diag import FIELDS, findings, next_probe, parse_counts

    counts = parse_counts(text)
    clues = list(findings(counts))
    missing = [key for key in FIELDS if key not in counts]
    print('引用位置：docs/problems/uart-layer-loss.md / UART 的 ORE 和队列满怎么区分 / 分层观测')
    print('适用条件：同一接收链路、同一窗口内的非负整数增量。事件数不能换算成丢失字节数。')
    print('当前判断：' + (''.join(obs for obs, _ in clues) or '现有计数未定位丢失层。'))
    if 'sequence_gaps' in counts:
        print(f'  序号缺口 {counts["sequence_gaps"]} 帧。')
    if missing:
        print('  未采集或未知（不能按零处理）：' + '、'.join(missing))
    print('仍缺的证据：证据不足以确定根因。需核实计数器启用、回绕和复位，按时间与序号对齐首个缺口。')
    print('成本最低的下一次验证：' + (''.join(step for _, step in clues) if clues else next_probe(counts)))


def analyze_i2c(text):
    from docs.problems.i2c_ack import analyze_trace

    segments = analyze_trace(text)
    print('引用位置：docs/problems/i2c-speedup-read-errors.md / I2C 最后一个字节的 NACK 是谁发的')
    print('适用条件：单主机、普通七位地址。拍号从 S 后第一个地址位起连续计数，Sr 不清零。')
    print('当前判断：')
    for observation, _ in segments:
        print('  ' + observation)
    print('仍缺的证据：解码记录证据不足以判断电气裕量和根因，还需预期帧长、器件手册及原始 SDA/SCL 波形。')
    checks = dict.fromkeys(check for _, check in segments)
    print('成本最低的下一次验证：' + ''.join(checks))


def analyze_linux(text):
    from docs.problems.linux_boot_log_diag import (
        ACCESS_OBSERVATIONS, BOOT_OBSERVATIONS, INDEX_OPEN_ERROR, SERVICE_OBSERVATIONS, findings,
    )

    clues = list(findings(text))
    observations = {obs for _, obs, _ in clues}
    if observations & BOOT_OBSERVATIONS:
        print('引用位置：docs/routes/buildroot-qemu-linux.md / Buildroot 串口登录 / 根盘与分区为什么有设备号却挂载失败 / Buildroot 有内核日志却没有登录提示怎么排查')
    if INDEX_OPEN_ERROR in observations:
        print('引用位置：docs/problems/linux-driver-no-dev-node.md / modules.dep 不存在和查不到模块有什么区别')
    if observations & ACCESS_OBSERVATIONS:
        print('引用位置：docs/problems/linux-driver-no-dev-node.md / 设备节点存在却打不开，为什么 /dev/vda 报 Permission denied')
    if observations & SERVICE_OBSERVATIONS:
        print('引用位置：docs/problems/linux-driver-no-dev-node.md / systemd 服务找不到设备，终端却能看到')
    if not clues or observations - BOOT_OBSERVATIONS - ACCESS_OBSERVATIONS - SERVICE_OBSERVATIONS - {INDEX_OPEN_ERROR}:
        print('引用位置：docs/problems/linux-driver-no-dev-node.md / 分支判据 / deferred probe pending 与设备树匹配 / gpio-keys 手动加载成功但自动加载失败 / 合成日志与主机模拟')
    print('适用条件：Linux 启动日志或人工状态摘要，仅识别有限短语。')
    checks = {}
    print('当前判断：')
    for number, observation, check in clues:
        print(f'  第 {number} 行 {observation}')
        checks[check] = None
    if not checks:
        print('  没有识别出明确线索。')
    print('仍缺的证据：证据不足以确定根因。请按同一次启动、同一设备和时间核实，不能把各行直接关联。')
    print('成本最低的下一次验证：' + (''.join(checks) or '先确认接口是否应有设备节点，保存 sysfs 设备与 driver 链接。'))


def analyze_input(text, input_format):
    """Conservative, bounded triage for supplied evidence, never a root-cause oracle."""
    if not text.strip():
        raise ValueError('输入为空，请按所选格式提供证据。')
    if input_format == 'linux':
        return analyze_linux(text)
    if input_format == 'uart':
        return analyze_uart(text)
    if input_format == 'i2c':
        return analyze_i2c(text)
    if input_format == 'csv':
        reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
        fields = reader.fieldnames
        if not fields or any(not f or not f.strip() for f in fields) or len(set(fields)) != len(fields):
            raise ValueError('CSV 需要非空且不重复的表头。')
        rows = list(reader)
        if not rows or any(None in row or None in row.values() for row in rows):
            raise ValueError('CSV 需要至少一行且每行列数必须与表头一致。')
        from tools import current_trace, repair_groups
        if set(fields) == set(current_trace.FIELDS):
            duration, charge, _ = current_trace.analyze(rows)
            print('引用位置：docs/problems/battery-standby-current.md / 唤醒脉冲和平均电流')
            print('适用条件：同一测点连续记录，时间单位 µs，电流为区间均值 µA。')
            print('当前判断：' + current_trace.summary(duration, charge))
            print('仍缺的证据：证据不足以推算续航。请确认完整周期、供电路径、仪表带宽和量程切换。')
            print('成本最低的下一次验证：保持负载不变，改变采样相位或提高带宽和采样率，对比每周期电荷。')
        elif repair_groups.REQUIRED.issubset(fields):
            window, groups, totals = repair_groups.analyze_rows(rows)
            print('引用位置：docs/decisions/repair-analysis.md / 示例记录（合成数据）；docs/problems/production-intermittent-fault.md / 分支判据')
            print('适用条件：各行是同一观察期内、固件和硬件组合唯一的设备数与返修设备数；还需核实去重及随访。')
            print(f'当前判断：输入有 {len(groups)} 组，观察期 {window[0]} 至 {window[1]}；描述性比例如下：')
            for (fw, hw), (returns, n) in sorted(groups.items()):
                print(f'  固件={fw} 硬件={hw}: {returns}/{n} ({100*returns/n:.1f}%)')
            for fw, (returns, n) in sorted(totals.items()):
                print(f'  固件={fw} 总体: {returns}/{n} ({100*returns/n:.1f}%)')
            print(repair_groups.mix_summary(groups))
            print('仍缺的证据：证据不足以归因；缺少随访、暴露时长、批次、失效模式和其他混杂因素。')
            print('成本最低的下一次验证：先核对各组分母、去重和观察期，并按硬件逐层比较，再补小组样本。')
        else:
            print('引用位置：docs/problems/production-intermittent-fault.md / 日志回收与复现矩阵模板')
            print('适用条件：该模板用于现场故障记录；尚未确认此表是否属于现场故障。')
            print(f'当前判断：已读取 {len(rows)} 行、{len(fields)} 列；不认识此表结构，未推断数据含义。')
            print('仍缺的证据：证据不足；需要字段定义、单位、采样条件、版本及故障现象。')
            print('成本最低的下一次验证：补充表头含义和一行对应的原始现象，再按模板核对记录。')
        return
    lower = text.lower()
    if 'rx buffer should be placed in a nocache memory region' in lower:
        print('引用位置：docs/problems/zephyr-stm32-uart-dma-nocache.md / 上游现象与证据；迁移核对表')
        print('适用条件：上游案例为 STM32F7、Zephyr 3.6.0 至 3.7.0-rc1 的异步 UART DMA 与 D-Cache；本输入的条件须核实。')
        print('当前判断：原始报错与上游缓冲区缓存属性检查一致，是排查线索；不能仅凭报错认定现场根因或堆崩溃同因。')
        print('仍缺的证据：证据不足；缺少精确版本、最终配置、DMA 路径、缓冲地址和内存属性及 API 返回值。')
        print('成本最低的下一次验证：先保存最终 .config 和报错处的接收缓冲地址，再与 map、MPU 属性和 DMA 可达区核对。')
    elif re.search(r'CONFIG_(?:DCACHE|NOCACHE_MEMORY|UART_ASYNC_API)', text, re.I):
        print('引用位置：docs/problems/zephyr-stm32-uart-dma-nocache.md / 迁移核对表')
        print('适用条件：仅当使用相关 Zephyr STM32 异步 UART DMA 路径时可参考；片段不代表最终配置。')
        print('当前判断：输入包含相关配置项；单个配置片段不能证明 DMA 缓冲的实际位置或属性。')
        print('仍缺的证据：证据不足；缺少目标型号、精确版本、最终 .config、缓冲地址、MPU 属性及故障现象。')
        print('成本最低的下一次验证：对照构建目录的最终 .config 和现场报错，记录运行时缓冲地址。')
    else:
        print('引用位置：docs/diagnosis/README.md / 写法说明')
        print('适用条件：通用故障排查入口；具体平台与症状尚待确认。')
        print('当前判断：证据不足，无法定位故障或确定根因。')
        print('仍缺的证据：原始报错、型号和版本、触发条件、预期与实际现象及复现记录。')
        print('成本最低的下一次验证：保留一次完整原始报错和触发前后的日志，补充设备型号及版本。')

def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError('必须为正整数')
    return number


def main():
    parser = argparse.ArgumentParser(description='嵌入式知识库最小助理')
    sub = parser.add_subparsers(dest='action', required=True)
    find = sub.add_parser('search', help='关键词检索')
    find.add_argument('query', help='查询文本')
    find.add_argument('--top', type=positive, default=5, help='最多返回条数，默认 5')
    triage = sub.add_parser('analyze', help='分析文本、CSV、UART 计数、I2C 事务或 Linux 启动日志')
    triage.add_argument('--input', default='-', help='UTF-8 文件；- 或省略表示标准输入')
    triage.add_argument('--format', choices=('text', 'csv', 'uart', 'i2c', 'linux'), default='text',
                        help='默认 text。uart 为单窗口计数 JSON，i2c 为单笔解码记录，linux 为启动日志')
    sub.add_parser('demo-troubleshoot', help='串口丢字节多轮排障演示')
    tool = sub.add_parser('tool', help='执行工具')
    tool_sub = tool.add_subparsers(dest='tool', required=True)
    stack = tool_sub.add_parser('stack-analysis', help='GCC .su 单函数栈分析')
    stack.add_argument('--input', required=True, help='GCC .su 输入文件')
    stack.add_argument('--out', required=True, help='报告输出文件')
    stack.add_argument('--limit', type=int, default=100, help='单函数告警阈值（字节），默认 100')
    args = parser.parse_args()
    try:
        if args.action == 'analyze':
            text = sys.stdin.read() if args.input == '-' else Path(args.input).read_text(encoding='utf-8-sig')
            analyze_input(text, args.format)
        elif args.action == 'search':
            search(args.query, args.top, list(index()))
        elif args.action == 'demo-troubleshoot':
            demo()
        else:
            return stack_analysis(args.input, args.out, args.limit)
    except (OSError, UnicodeError, ValueError, KeyError, csv.Error) as exc:
        print(f'执行错误：{exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
