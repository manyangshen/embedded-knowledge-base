#!/usr/bin/env python3
"""从标准输入或文件读取 Linux 启动日志及人工状态摘要。"""
import argparse
import re
import sys
from pathlib import Path


# 仅识别肯定的短语，保留原始行号。不能靠两条消息推断它们属于同一设备。
KERNEL_PREFIX = r'^\s*(?:\[\s*\d+\.\d+\]\s+)?'
BOOT_RULES = (
    (KERNEL_PREFIX + r'Waiting for root device\s+(?:/dev/(?:[\w+.-]+/)*[\w+-](?:[\w+.-]*[\w+-])?|PARTUUID=[\w-]+)(?:\.\.\.)?\s*$',
     '根设备层：打印时内核正在等待根设备，后续是否挂载未知。',
     '先看后续 VFS 挂载记录，再对照 root=、磁盘枚举、内建驱动和 initramfs。单行不能判断是否接盘。'),
    (KERNEL_PREFIX + r'VFS: Cannot open root device "[^"]+" or unknown-block\(\d+,\d+\): error -\d+\s*$',
     '根设备层：打开指定的根设备失败。消息里的设备号不能证明分区存在。',
     '对照内核列出的可用分区和实际镜像布局，区分整盘文件系统与分区中的文件系统。'),
    (KERNEL_PREFIX + r'(?:Kernel panic - not syncing:\s*)?VFS: Unable to mount root fs on (?:unknown-block\(\d+,\d+\)|[\w./+-]+)\s*$',
     '根文件系统层：内核报告根文件系统挂载失败，具体原因未知。',
     '保存此前的打开错误、可用分区和文件系统列表，核对 root= 指向整盘还是分区及内核文件系统支持。'),
    (KERNEL_PREFIX + r'VFS: Mounted root \([\w.-]+ filesystem\)(?: readonly)? on device \d+:\d+\.\s*$',
     '根文件系统层：已记录根文件系统挂载成功，登录状态未知。',
     '若仍看不到登录提示，检查 init、getty 和 console= 的顺序。'),
    (r'^\s*Starting network: Waiting for interface [\w.:-]+ to appear\.+ timeout!\s*$',
     '用户空间网络层：启动脚本等待接口超时，后续登录状态未知。',
     '核对虚拟网卡与接口名，查看网络脚本退出后是否出现登录提示。'),
    (r'^\s*buildroot login:(?:\s+[\w.-]+)?\s*$',
     '用户空间登录层：记录中已有 Buildroot 登录提示，无法据此认定登录成功。',
     '核对登录后客体内的 uname 和 /proc/cmdline 读回。'),
)
BOOT_OBSERVATIONS = {obs for _, obs, _ in BOOT_RULES}
INDEX_OPEN_ERROR = '驱动加载层：modprobe 打不开依赖索引，报告路径不存在。不能判断模块文件是否缺失。'
ACCESS_RULES = (
    (r"^\s*dd: (?:can't|failed to) open '/dev/[^']+': Permission denied\s*$",
     '设备访问层：dd 打开 /dev 路径时被拒绝，不能据此确定哪项权限检查失败。',
     '核对实际访问路径、目录搜索权限、节点属组与模式，再查访问进程的 Gid、Groups、所在挂载点的 nodev 选项和设备访问限制。'),
    (r'^\s*/[\w./+-]+: line \d+: /[\w./+-]+: Permission denied\s*$',
     '命令执行层：脚本报告路径访问被拒，不能据此认定设备打开失败。',
     '查看报错行要执行的命令、重定向和退出码，检查工具路径及其父目录的搜索权限。'),
)
ACCESS_OBSERVATIONS = {obs for _, obs, _ in ACCESS_RULES}
SERVICE_RULES = (
    (r"^\s*dd: (?:can't|failed to) open '/dev/[^']+': Operation not permitted\s*$",
     '设备访问层：dd 报告打开操作不被允许，不能据此认定由 systemd 拒绝。',
     '先核对访问路径、设备号和进程凭据。如果是系统服务，再比较 DevicePolicy、DeviceAllow 和上级控制组限制。'),
    (r'^\s*PrivateDevices=yes\s*$',
     '服务配置线索：记录中出现 PrivateDevices=yes，不能仅凭配置确定哪个路径缺失。',
     '核对生效的单元属性和访问进程实际看到的 /dev 挂载及节点。允许读取设备不会自动创建节点。'),
)
SERVICE_OBSERVATIONS = {obs for _, obs, _ in SERVICE_RULES}
RULES = BOOT_RULES + ACCESS_RULES + SERVICE_RULES + (
    (KERNEL_PREFIX + r"modprobe: can't open 'modules\.dep': No such file or directory\s*$",
     INDEX_OPEN_ERROR,
     '先核对 uname -r、实际根文件系统和对应 /lib/modules 目录中的 modules.dep，再查模块打包和索引生成步骤。'),
    (r'(?<![a-z0-9_])compatible\s*(?:mismatch\b|不匹配)',
     '设备树匹配层：出现 compatible 不匹配提示。',
     '比较运行中的设备树、驱动匹配表及绑定文档，按总线核对其他匹配方式和当前 driver 链接。'),
    (r'\bdeferred\s+probe\s+pending\b(?=\s*(?:[:：]|$))',
     '驱动 probe 层：打印这条警告时设备仍在延迟探测队列中，当前状态未知。',
     '按同一设备核对后续日志和 driver 链接。若可读，查看 /sys/kernel/debug/devices_deferred，再按原始原因查资源供应者。'),
    (r'(?<![\w-])-EPROBE_DEFER\b|\bprobe\b[ :]*(?:(?:failed|error|err|with|returned|ret)[ :=]*)*-517(?!\w|[.,]\d)',
     '驱动 probe 层：出现延迟探测提示。',
     '检查同一设备后续是否重试成功，再核对 deferred 列表和资源供应者。'),
    (r'^\s*(?:\[\s*\d+\.\d+\]\s+)?modprobe:\s+module\s+\S+\s+not found in modules\.dep\s*$',
     '驱动加载层：modprobe 未找到请求的模块名或别名。仅凭此行不能判断模块文件是否缺失。',
     '先核对运行内核配置和版本，再比较设备 modalias、modules.alias、modules.dep 和对应目录中的模块文件。'),
    (r'(?:\bmodule\b|模块)\s*(?:[\w.-]+\s+)?(?:not loaded\b|未加载|未自动加载)',
     '驱动加载层：出现模块未加载提示。',
     '确认驱动是否内建，再核对模块版本、modalias 和自动加载机制。'),
    (r'(?<![a-z0-9_])probe\s*(?:success(?:ful)?\b|succeeded\b|成功)',
     '驱动 probe 层：出现探测成功提示。',
     '核对这一设备当前的 driver 链接和后续解绑记录。'),
    (r'(?:/dev(?:/[\w./-]+)?\s*(?:node\s+|节点)?(?:missing\b|absent\b|不存在|缺失)'
     r'|(?:\bmissing\b|\babsent\b|不存在|缺失)\s*/dev\b)',
     '用户接口层：出现 /dev 节点缺失提示。',
     '确认该接口是否应有节点，再比较同一视图下的设备号、挂载和设备管理规则。'),
)
NEGATION = re.compile(r'\b(?:no|not|without|never|false)\s+(?:a\s+)?$|(?:没有|未见|未发现|排除|不是|并非|无)\s*$', re.I)


def findings(data):
    for number, line in enumerate(data.splitlines(), 1):
        for pattern, observation, check in RULES:
            for match in re.finditer(pattern, line, re.I):
                if NEGATION.search(line[:match.start()]):
                    continue
                yield number, observation, check
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', type=Path, help='日志文本文件；省略时读标准输入')
    args = parser.parse_args()
    try:
        data = args.file.read_text(encoding='utf-8-sig') if args.file else sys.stdin.read()
    except (OSError, UnicodeError) as error:
        print(f'读取失败：{error}', file=sys.stderr)
        return 2
    clues = list(findings(data))
    for number, observation, check in clues:
        print(f'第 {number} 行 {observation}下一步：{check}')
    if clues:
        print('以上是独立文本线索。请按同一次启动、同一设备和时间核实，不能直接串成因果。')
    else:
        print('证据不足：依次保存启动日志、实际设备树、总线设备与 driver 链接、模块状态和用户接口。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
