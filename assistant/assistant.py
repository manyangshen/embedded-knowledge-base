#!/usr/bin/env python3
"""嵌入式知识库的标准库检索、演示和工具入口。"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORD = re.compile(r'[a-z0-9_]+|[\u3400-\u9fff]+', re.I)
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
            if active in ('aliases', 'keywords', 'platforms'):
                if value.startswith('[') and value.endswith(']'):
                    data[active] = [scalar(x) for x in next(csv.reader([value[1:-1]], skipinitialspace=True)) if x.strip()]
                else:
                    data[active] = []
            elif active in ('id', 'title', 'content_form', 'depth', 'verification_status'):
                data[active] = scalar(value)
            elif active == 'verification':
                status = re.search(r'["\']?status["\']?\s*:\s*(["\']?)([^,}\"\']+)\1', value)
                if status:
                    data['status'] = status.group(2).strip()
        elif active in ('aliases', 'keywords', 'platforms'):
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
        heading = HEADING.match(line) if fence is None and not marker else None
        if heading:
            if any(line.strip() for line in lines):
                result.append((title, '\n'.join(lines)))
            title, lines = heading.group(1), []
        else:
            lines.append(line)
    result.append((title, '\n'.join(lines)))
    return result


def index():
    for path in sorted(ROOT.rglob('*.md')):
        # 评测题、批次日志及运行记录不是知识文档，也不能作为检索答案。
        relative = path.relative_to(ROOT)
        if (relative.parts[0] == 'eval' or
                (relative.parts[0] == 'docs' and path.name.startswith('batch-log-')) or
                any(part in {'.git', '.venv', 'node_modules', '__pycache__'} for part in path.parts)):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as exc:
            print(f'无法读取 {path.relative_to(ROOT)}：{exc}', file=sys.stderr)
            continue
        meta, body = metadata(text)
        parts = sections(body)
        title = meta.get('title') or next((h for h, _ in parts if h != '文首'), path.stem)
        yield path.relative_to(ROOT), meta, title, parts


def contains(text, term):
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
    original = list(dict.fromkeys(WORD.findall(query.lower())))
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


def search(query, top, documents):
    original, terms, expanded, core = query_terms(query, documents)
    if not original:
        print('没有可检索的词。建议换关键词，或查看覆盖矩阵 docs/coverage-matrix.md 中的缺口。')
        return
    # 中文长句先精确匹配，再用二元组匹配口语变体。
    bigrams = list(dict.fromkeys(t[i:i+2] for t in original if re.fullmatch(r'[\u3400-\u9fff]+', t) for i in range(len(t)-1)))
    trigrams = {t[i:i+3] for t in original if re.fullmatch(r'[\u3400-\u9fff]+', t) for i in range(len(t)-2)}
    learning_query = bool(re.search(r'零基础|入门|怎么学|如何学|学习路径|从零开始', query))
    fault_query = not learning_query and bool(re.search(r'错误|报错|异常|失败|不对|降不下来|没电|偶尔.{0,5}坏|不[了足起]|不出来|不工作|没有|找不到|没(?:有)?绑定|掉线|断连|发不出去|偶尔|偶发|卡住|拖住|拖慢|总被|挂死|振荡|噪声|电流.*高|变砖|丢|出错|读错|错数|缺口|无应答|定位|排查|先查|怎么判断|如何判断|迟到|抖动|先看哪一层|先查哪一层|从哪一层|旧数据|旧值|上一包|上一次.{0,6}(?:数据|序号|内容)|唤醒推迟|probe\s*(?:推迟|延迟|deferred)|中间.{0,8}任务.{0,6}(?:在跑|运行)|\b(?:0x[0-9a-f]+|[a-z]+[_-]?(?:err(?:or)?|fault|fail)\w*)\b', query, re.I))
    # 症状与判据的主题须同时匹配，避免把无关的热门标题普遍抬高。
    symptom_topics = [
        (r'关中断|临界区|迟到|抖动|唤醒推迟', r'关中断|临界区'),
        (r'上一包|上一次.{0,6}(?:数据|序号|内容)|旧数据|旧值|完成中断|完成计数', r'缓存维护方向|缓冲(?:区)?所有权|分支判据'),
        (r'优先级继承|优先级反转|持锁|中优先级|中间.{0,8}任务.{0,6}(?:在跑|运行)', r'三任务时序|分支判据'),
    ]
    results = []
    for path, meta, title, parts in documents:
        aliases = meta.get('aliases', [])
        keywords = meta.get('keywords', [])
        title_hits = term_hits(title, terms)
        if len(title) >= 2 and contains(query.lower(), title.lower()) and title.lower() not in title_hits:
            title_hits.append(title.lower())
        alias_hits = [a for a in aliases if len(a) >= 2 and contains(query.lower(), a.lower())]
        # 同时识别嵌在中文长句中的元数据术语，不把整句当成唯一词。
        keyword_hits = [k for k in keywords if term_hits(k, terms) or
                        (len(k) >= 2 and contains(query.lower(), k.lower()))]
        exact_keywords = [k for k in keywords if len(k) >= 2 and contains(query.lower(), k.lower())]
        ranked_sections = []
        for heading, text in parts:
            hits = term_hits(heading + '\n' + text, terms)
            grams = [b for b in bigrams if b in (heading + '\n' + text)]
            heading_core = [p for p in core if contains(heading.lower(), p)]
            body_core = [p for p in core if contains(text.lower(), p)]
            # 问题页判据须同时有查询元数据和小节正文证据，才获得额外优先级。
            problem_evidence = (path.as_posix().startswith('docs/problems/') and
                                any(contains(text.lower(), term.lower())
                                    for term in alias_hits + exact_keywords))
            score = (3 * len(hits) + min(len(grams), 8) + 3 * len(term_hits(heading, terms))
                     + min(4 * len(heading_core), 8) + min(len(body_core), 3))
            if score:
                if fault_query:
                    if re.search(r'分支|判据|下一步|检查|定位|验证|排查|排障|分层观测', heading):
                        score += 24
                    if problem_evidence and re.search(r'分支判据|分层判据', heading):
                        score += 18
                    if re.search(r'零基础|正向路径|项目检查要点', heading):
                        score -= 30
                    score += 18 * sum(bool(re.search(symptom, query, re.I) and re.search(topic, heading))
                                      for symptom, topic in symptom_topics)
                    if heading == title or re.search(r'现象与影响|背景|概述|简介|路径走查|导航', heading):
                        score -= 10
                elif learning_query and re.search(r'零基础|正向路径|学习地图|入门', heading):
                    score += 24
                ranked_sections.append((score, heading, hits, grams))
        ranked_sections.sort(key=lambda item: -item[0])
        body_hits = list(dict.fromkeys(hit for _, _, hits, _ in ranked_sections for hit in hits))
        all_grams = {g for _, _, _, grams in ranked_sections for g in grams}
        # 单个二元组不构成命中，降低中文偶然重合。
        if not (title_hits or alias_hits or keyword_hits or body_hits or len(all_grams) >= 2):
            continue
        score = (18 * len(title_hits) + 22 * min(len(alias_hits), 2)
                 + 8 * len(keyword_hits) + 3 * min(len(exact_keywords), 3))
        if query.lower() in title.lower():
            score += 20
        if ranked_sections:
            score += min(ranked_sections[0][0], 20)
            score += min(sum(min(section[0], 4) for section in ranked_sections[1:]), 4)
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
                    and any(contains(text.lower(), term.lower())
                            for heading, text in parts if heading == ranked_sections[0][1]
                            for term in alias_hits + exact_keywords)):
                score += 18
        if strong_match and principle_query:
            if path.as_posix().startswith('01-基础知识/'):
                score += 10
            elif category(path) == '深度文档':
                score += 3
        if strong_match and operation_query and not fault_query and category(path) in ('Skill', '工作流'):
            score += 3
        if strong_match and operation_query and not fault_query and meta.get('content_form') == '操作指南':
            score += 2
        if strong_match and fault_query and category(path) == '深度文档' and ranked_sections and re.search(r'故障|异常|排查|诊断|问题|排障', ranked_sections[0][1]):
            score += 4
        # 索引承担导航职责，除非用户直接点名其完整标题。
        broad = path.name.lower() == 'readme.md' or bool(re.search(r'索引|目录', title))
        if broad and not (len(title) >= 2 and contains(query.lower(), title.lower())):
            score *= 0.7

        results.append((score, path.as_posix(), meta, title, title_hits, alias_hits,
                        keyword_hits, body_hits, all_grams, ranked_sections))
    results.sort(key=lambda row: (-row[0], row[1]))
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
        reason.append('匹配小节：' + heading)
        print(f'{number}. {title}\n   命中原因：{"；".join(reason)}')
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
    sub.add_parser('demo-troubleshoot', help='串口丢字节多轮排障演示')
    tool = sub.add_parser('tool', help='执行工具')
    tool_sub = tool.add_subparsers(dest='tool', required=True)
    stack = tool_sub.add_parser('stack-analysis', help='GCC .su 单函数栈分析')
    stack.add_argument('--input', required=True, help='GCC .su 输入文件')
    stack.add_argument('--out', required=True, help='报告输出文件')
    stack.add_argument('--limit', type=int, default=100, help='单函数告警阈值（字节），默认 100')
    args = parser.parse_args()
    try:
        documents = list(index())
        if args.action == 'search':
            search(args.query, args.top, documents)
        elif args.action == 'demo-troubleshoot':
            demo()
        else:
            return stack_analysis(args.input, args.out, args.limit)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f'执行错误：{exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
