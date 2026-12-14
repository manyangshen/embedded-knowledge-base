# 第三轮 D13、D14 原始证据

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 请求推理档 | `high`（跨文件） |
| 输入提交 | `1fabdb1`（`1fabdb1ed6b89fac9a2f97b9674984b85f0f3d63`） |
| 产物路径 | `docs/quality-upgrade-round3-d13d14-2026-12-04.md`、`evidence/d13d14-r3-20261204/` |
| 日期 | 2026-12-04（任务记录日期，证书和环境日志保留主机实际 UTC） |

| 文件 | 内容 |
| --- | --- |
| [lookup.log](lookup.log)、[input-excerpts.log](input-excerpts.log) | `git archive 1fabdb1` 解包后的检索、统计和带行号原文。 |
| [d13-tls.py](d13-tls.py)、[d13-before.log](d13-before.log)、[d13-after.log](d13-after.log) | TLS 1.3 服务端身份验证的重放脚本及条目修订前、后的完整命令输出。 |
| [d14-signature.sh](d14-signature.sh)、[d14-before.log](d14-before.log)、[d14-after.log](d14-after.log) | 合成镜像验签与安全计数器门槛的重放脚本及条目修订前、后的完整命令输出。 |
| [environment.log](environment.log)、[checks.log](checks.log)、[routes.log](routes.log) | 输入提交和工具版本，以及仓库和检索验收检查。 |

`.log` 保留标准输出和标准错误。从仓库根目录运行下列命令可独立复现。试件及临时密钥由脚本生成并在退出时清理。两条链路均未实板。 [链路步骤、来源、行号与处置](../../docs/quality-upgrade-round3-d13d14-2026-12-04.md)

```bash
python3 -B -u evidence/d13d14-r3-20261204/d13-tls.py
bash evidence/d13d14-r3-20261204/d14-signature.sh
```
