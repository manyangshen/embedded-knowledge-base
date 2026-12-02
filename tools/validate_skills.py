#!/usr/bin/env python3
"""校验本库 Skill 的元数据；使用标准库及受限的 YAML 子集。

front matter 支持单行标量、双引号 JSON 字符串、单引号字符串，
以及 metadata 的缩进字符串映射；其他 YAML 表达方式会明确报错。
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
STANDARD = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
KB_FIELDS = {"id", "title", "entity_type", "content_form", "aliases", "keywords", "domain", "lifecycle", "user_tasks", "depth", "platforms", "versions", "sources", "verification", "updated", "relations"}
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
KEY = re.compile(r"([a-zA-Z][a-zA-Z0-9_-]*):(?:\s+(.*)|\s*)\Z")


def scalar(value):
    value = value.strip()
    if not value:
        raise ValueError("缺少标量值")
    if value.startswith('"'):
        try:
            result = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"双引号字符串格式错误：{exc.msg}") from exc
        if not isinstance(result, str):
            raise ValueError("字段必须是字符串")
        return result
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise ValueError("单引号字符串未闭合")
        inner = value[1:-1]
        if re.search(r"(?<!')'(?!')", inner):
            raise ValueError("单引号字符串转义错误")
        return inner.replace("''", "'")
    if value[0] in "[]{}&*!|>@`%#,-?:" or re.search(r"\s#|:\s", value):
        raise ValueError("不支持或无效的 YAML 标量")
    if value in {"null", "Null", "NULL", "~", "true", "false", "True", "False", "TRUE", "FALSE"} or re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value):
        raise ValueError("字段必须是字符串")
    return value


def front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("缺少 front matter 起始分隔符")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("缺少 front matter 结束分隔符") from exc
    fields = {}
    metadata = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("  ") and metadata is not None:
            match = KEY.fullmatch(line[2:])
            if not match or match.group(1) in metadata:
                raise ValueError(f"metadata 项格式错误或重复：{line}")
            metadata[match.group(1)] = scalar(match.group(2) or "")
            continue
        metadata = None
        match = KEY.fullmatch(line)
        if not match:
            raise ValueError(f"不支持或无效的 front matter 行：{line}")
        key, value = match.groups()
        if key in fields:
            raise ValueError(f"front matter 字段重复：{key}")
        if key not in STANDARD:
            raise ValueError(f"非标准字段：{key}")
        if key == "metadata":
            if value:
                raise ValueError("metadata 仅支持缩进字符串映射")
            metadata = fields[key] = {}
        else:
            fields[key] = scalar(value or "")
    if "metadata" in fields and not fields["metadata"]:
        raise ValueError("metadata 映射为空或格式不受支持")
    return fields


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"manifest 字段重复：{key}")
        result[key] = value
    return result


def validate(directory):
    errors = []
    try:
        fields = front_matter((directory / 'SKILL.md').read_text(encoding='utf-8'))
        name = fields.get('name', '')
        description = fields.get('description', '')
        if not NAME.fullmatch(name) or len(name) > 64 or name != directory.name:
            errors.append('name 须与目录名一致，且为最多 64 字符的小写字母、数字及单连字符')
        if not description.strip() or len(description) > 1024:
            errors.append('description 须非空且不超过 1024 字符')
        if 'compatibility' in fields and (not fields['compatibility'].strip() or len(fields['compatibility']) > 500):
            errors.append('compatibility 须非空且不超过 500 字符')
    except (OSError, UnicodeError, ValueError) as exc:
        errors.append(f'SKILL.md：{exc}')
    try:
        manifest = json.loads((directory / 'kb-manifest.json').read_text(encoding='utf-8'), object_pairs_hook=no_duplicate_keys)
        if not isinstance(manifest, dict):
            raise ValueError('manifest 须为 JSON 对象')
        missing = KB_FIELDS - manifest.keys()
        if missing:
            errors.append('manifest 缺少字段：' + '、'.join(sorted(missing)))
        if not isinstance(manifest.get('id'), str) or not manifest['id'].strip():
            errors.append('manifest 的 id 须为非空字符串')
        if manifest.get('entity_type') != 'skill':
            errors.append('manifest 的 entity_type 须为 skill')
        if not isinstance(manifest.get('relations'), list):
            errors.append('manifest 的 relations 须为数组')
    except (OSError, UnicodeError, ValueError) as exc:
        errors.append(f'kb-manifest.json：{exc}')
    return errors


def main():
    directories = sorted(p for p in (ROOT / 'skills').iterdir() if p.is_dir() and ((p / 'SKILL.md').exists() or (p / 'kb-manifest.json').exists()))
    if not directories:
        print('失败：未发现 Skill 目录')
        return 1
    passed = 0
    for directory in directories:
        errors = validate(directory)
        if errors:
            for error in errors:
                print(f'失败 {directory.relative_to(ROOT)}：{error}')
        else:
            passed += 1
    print(f'Skills 校验：{passed}/{len(directories)} 通过')
    return int(passed != len(directories))


if __name__ == '__main__':
    raise SystemExit(main())
