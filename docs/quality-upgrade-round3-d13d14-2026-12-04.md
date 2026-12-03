# 第三轮覆盖补证 · D13 与 D14

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 请求推理档 | `high`（跨文件） |
| 输入提交 | `1fabdb1`（`1fabdb1ed6b89fac9a2f97b9674984b85f0f3d63`） |
| 产物路径 | `docs/quality-upgrade-round3-d13d14-2026-12-04.md`、`evidence/d13d14-r3-20261204/` |
| 日期 | 2026-12-04（任务记录日期，证据保留主机实际 UTC） |

## 输入覆盖状态

矩阵第 96–97 行将 **D13 物联网、边缘计算与嵌入式 AI** 评为 **M3**，已有 MQTT QoS 0 主机编解码；将 **D14 安全与容错** 评为 **M2**，已有回滚模型，网关未执行签名校验。两域各有 4 篇主属专题，以输入提交运行 `python3 -B eval/count_coverage.py` 核实。首轮清单第 22、29–30 行及 L10、L11（第 171–191 行）记录了相邻场景的离线补发和 OTA 配置恢复，已有证据止于主机。本轮增加两条限定场景的主机证据，矩阵评级沿用输入提交。 [覆盖矩阵](coverage-matrix.md#阶段-3-成熟度重评当前) [首轮审计](quality-upgrade-round1-audit-2026-12-04.md#覆盖清单) [输入原文及检索统计](../evidence/d13d14-r3-20261204/README.md)

## D13 物联网安全接入与证书管理

| 步骤 | 文件行号、命令和结果 |
| --- | --- |
| 1. 定位条目 | `docs/id-registry.md:180` 和 `docs/coverage-matrix.md:378` 登记 `ekb-doc-000174`。输入条目第 45–48、67、133–136 行要求验证证书链与预期名称，列出名称错误和不受信 CA 等反例。运行 `python3 -B assistant/assistant.py search '物联网安全接入与证书管理' --top 1`，退出 0，首条命中该 ID。助理入口在 `assistant/assistant.py:602–607,623–624`。 [检索输出](../evidence/d13d14-r3-20261204/lookup.log) |
| 2. 核对原始依据 | 输入条目第 17–18、179 行链接 TLS 1.3 规范。RFC 8446 §4.4.2.4、§4.4.3 分别涉及证书验证和私钥持有证明。服务身份匹配另查 RFC 9525 §4.1、§6.1.1、§6.3、§6.6，预期 DNS 名称独立于服务端证书取得，名称取证书 SAN。OpenSSL 3.5 将 `-verify_hostname` 列为单独选项，CLI 仍有 CN 兼容行为，握手测试关闭该回退。 [RFC 8446 §4.4.2.4](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.2.4) [RFC 9525 §4.1](https://www.rfc-editor.org/rfc/rfc9525.html#section-4.1) [RFC 9525 §6](https://www.rfc-editor.org/rfc/rfc9525.html#section-6) [OpenSSL 校验选项](https://docs.openssl.org/3.5/man1/openssl-verification-options/) |
| 3. 固定输入并执行 | `d13-tls.py:21–40` 创建两张独立测试 CA 证书和一张由 `test-ca` 签发、SAN 仅含 `gateway.example.test` 的服务证书。第 66–98 行先跑 `openssl verify -trusted test-ca.pem -purpose sslserver` 的链验证对照，再加 `-verify_hostname` 校验正确、错误名称。第 43–63、77–97 行用 Python `ssl.MemoryBIO` 传输真实 TLS 握手字节，服务端固定提供同一证书。运行 `python3 -B -u evidence/d13d14-r3-20261204/d13-tls.py`。 [脚本](../evidence/d13d14-r3-20261204/d13-tls.py) [修订前原始输出](../evidence/d13d14-r3-20261204/d13-before.log) [Python MemoryBIO 文档](https://docs.python.org/3.13/library/ssl.html#memory-bio-support) |
| 4. 处置并复跑 | 仅查链时，即使待验证的是 `other.example.test`，仍返回 `leaf.pem: OK`（退出 0），因为调用未传预期名称。加入名称校验后正确名称退出 0，错误名称报 `hostname mismatch`、退出 2。原条目给了验收目标，缺少这个能识别误判的检查。修订条目第 47、133–144、182 行，明确预期名称来源、名称失败的处理并加入可执行对照。相同命令复跑退出 0，握手三项均符合预期。 [修订条目](../02-进阶知识/物联网安全接入与证书管理.md#验证方法) [复跑原始输出](../evidence/d13d14-r3-20261204/d13-after.log) |

| TLS 握手输入 | 复跑观察（`d13-after.log:35–41`） |
| --- | --- |
| 正确名称、签发 CA | 完成 TLS 1.3 握手 |
| 错误名称、签发 CA | 客户端拒绝，错误码 62（名称不匹配） |
| 正确名称、无关 CA | 客户端拒绝，错误码 20（找不到本地签发者） |

本次验证覆盖主机单向 TLS 服务端认证。沙箱禁止创建网络 socket，因此握手经内存传输。真实 TCP/DNS、MQTT 主题授权、客户端证书认证、过期或撤销、部署轮换和目标板资源均待补。

## D14 安全启动链设计

| 步骤 | 文件行号、命令和结果 |
| --- | --- |
| 1. 定位条目 | `docs/id-registry.md:182` 和 `docs/coverage-matrix.md:380` 登记 `ekb-doc-000176`。输入条目第 45–54、81–90、150–159 行给出受保护元数据、验签和防回滚方案。运行 `python3 -B assistant/assistant.py search '安全启动链设计' --top 1`，退出 0，首条命中该 ID。 [检索输出](../evidence/d13d14-r3-20261204/lookup.log) |
| 2. 核对原始依据 | 输入条目第 17–18、196 行引用 MCUboot 设计。固定查阅 `v2.2.0` 的 `docs/design.md:1100–1106,1120–1139,1151–1162,1218–1233`。验证公钥来自设备配置的信任根。硬件防回滚是可选检查，比较签名覆盖的安全计数器与设备可信非易失值。相等的安全计数器可以通过该门槛，安全计数器独立于发行版本。 [MCUboot 验证密钥](https://github.com/mcu-tools/mcuboot/blob/v2.2.0/docs/design.md#L1100-L1139) [受保护的 TLV](https://github.com/mcu-tools/mcuboot/blob/v2.2.0/docs/design.md#L1151-L1162) [硬件防回滚](https://github.com/mcu-tools/mcuboot/blob/v2.2.0/docs/design.md#L1218-L1233) |
| 3. 固定输入并执行 | `d14-signature.sh:10–23` 生成两个临时 P-256 密钥和含 `security-counter` 首行及载荷的合成字节。第 26–46 行以独立指定的 `release.pub` 运行 `openssl dgst -sha256 -verify release.pub -signature …`，验签成功才读取同一试件的计数器，与固定门槛 2 比较。第 48–64 行断言六个分支。运行 `bash evidence/d13d14-r3-20261204/d14-signature.sh`。 [脚本](../evidence/d13d14-r3-20261204/d14-signature.sh) [修订前原始输出](../evidence/d13d14-r3-20261204/d14-before.log) [OpenSSL dgst 文档](https://docs.openssl.org/3.5/man1/openssl-dgst/) |
| 4. 处置并复跑 | 原条目第 90 行把“公钥泄露”列作密钥迁移触发条件，第 154 行未要求先证明旧镜像签名有效，容易把验签拒绝当作防回滚通过。新第 90 行明确签名私钥泄露触发撤销与信任迁移，验证公钥的授权和完整性应受保护。第 154、161 行补上合法旧镜像和实际命令。相同命令复跑退出 0，六项均符合预期。 [修订条目](../02-进阶知识/安全启动链设计.md#验证方法) [复跑原始输出](../evidence/d13d14-r3-20261204/d14-after.log) |

| 合成镜像及输入 | 复跑观察（`d14-after.log:30–73`） |
| --- | --- |
| 授权签名，计数器 2、3 | OpenSSL `Verified OK`，两组均通过版本门槛（退出 0） |
| 授权签名，计数器 1 | 同一镜像单验签输出 `Verified OK`，完整检查由版本门槛拒绝（退出 11） |
| 分别改动已签载荷、已签计数器，另用第二把密钥签同一镜像 | 三组均由验签拒绝（退出 10） |

主机实际执行了签名和验签，门槛 2 为试件常量。MCUboot 集成、目标启动链、可信计数器存储与推进、Flash 断电恢复、产品密钥轮换和功能安全验证均待补。两域均未实板。

## 复现与交付核对

在仓库根目录用 Bash 运行。`before` 和 `after` 使用相同脚本、固定测试条件及不同轮次生成的临时密钥，分别对应条目修订前后，判定结果一致。证书起止时刻、密钥摘要和 OpenSSL 错误栈前缀会随运行变化。

```bash
evidence_dir="$PWD/evidence/d13d14-r3-20261204"
python3 -B -u "$evidence_dir/d13-tls.py" > /tmp/d13-tls-replay.log 2>&1
bash "$evidence_dir/d14-signature.sh" > /tmp/d14-signature-replay.log 2>&1
```

两篇仍为待复核，`verification_level` 按 `docs/knowledge-model.md:76–83` 标为 `simulated`。首轮审计第 22 行仅追加三轮覆盖状态，去除该标注后与输入提交逐字节一致。覆盖统计、证据层级统计和 `git diff --check` 均通过。检索验收命中正确小节 36/36，CLI 断言 3/3。链接检查在基线和工作区均报告同样的 7 条既有 ERC 跨仓路径问题。产物留在工作区，未提交、未推送。 [校验输出](../evidence/d13d14-r3-20261204/checks.log) [检索验收输出](../evidence/d13d14-r3-20261204/routes.log) [执行环境](../evidence/d13d14-r3-20261204/environment.log)
