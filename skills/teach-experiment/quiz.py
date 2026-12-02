#!/usr/bin/env python3
"""对精确匹配的单选题评分并输出讲解要点。"""
import json
import sys


def main(question_path, answer_path):
    questions = json.load(open(question_path, encoding='utf-8'))['questions']
    answers = json.load(open(answer_path, encoding='utf-8'))
    if not isinstance(questions, list) or not questions or not isinstance(answers, dict):
        raise ValueError('questions 须为非空数组，答案须为对象')
    ids, score = set(), 0
    for q in questions:
        ident, prompt, choices, correct, explanation = (q[k] for k in ('id', 'question', 'choices', 'answer', 'explanation'))
        if any(not isinstance(x, str) or not x.strip() for x in (ident, prompt, correct, explanation)) or ident in ids:
            raise ValueError('题目字段为空或 ID 重复')
        if not isinstance(choices, dict) or not choices or any(not isinstance(k, str) or not k or not isinstance(v, str) or not v.strip() for k, v in choices.items()) or correct not in choices:
            raise ValueError('选项或正确答案无效')
        ids.add(ident)
        given = answers.get(ident)
        if given is not None and (not isinstance(given, str) or given not in choices):
            raise ValueError(f'{ident} 的答案不是有效选项')
        ok = given == correct
        score += ok
        print(f"{ident} {prompt}：{'正确' if ok else '错误' if given is not None else '未作答'}；正确答案 {correct}（{choices[correct]}）；讲解：{explanation}")
    if set(answers) - ids:
        raise ValueError('答案包含未知题目 ID')
    print(f'得分：{score}/{len(questions)}；实际操作能力需另行观察。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 3:
            raise ValueError('用法：quiz.py 题目.json 答案.json')
        main(*sys.argv[1:])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
