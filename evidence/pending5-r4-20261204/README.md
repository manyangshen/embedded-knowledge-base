# 第四轮主机验证证据

脚本使用 Python 3 标准库，在仓库根目录运行。同名文本包含 stdout、stderr 和退出码。 [条目与范围](../../docs/quality-upgrade-round4-pending5-2026-12-04.md) · [执行环境](environment.txt)

```bash
for script in evidence/pending5-r4-20261204/ekb-doc-*.py; do
    python3 "$script" || exit
done
python3 eval/count_verification_levels.py
python3 -m unittest discover -s eval -p 'test_*.py'
python3 -m unittest discover -s tools/tests -p 'test_*.py'
python3 eval/run_route_acceptance.py --output evidence/pending5-r4-20261204/eval-route-details.txt
python3 tools/check_links.py
```

[基线计数](count-before.txt) · [复跑计数](count-after.txt) · [层级差异](level-delta.txt) · [eval 单测](eval-unittest.txt) · [工具单测](tools-unittest.txt) · [路线摘要](eval-route.txt) · [路线逐题输出](eval-route-details.txt) · [链接基线](links-before.txt) · [链接复跑](links-after.txt) · [签核原归档校验](signoff-sha256.txt)
