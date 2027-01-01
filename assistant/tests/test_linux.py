"""日志线索与设备号对照只验证可观测事实。"""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock
import unittest

from assistant.assistant import evidence_pattern, excerpt, index, log_phrases, search
from docs.problems.linux_boot_log_diag import findings
from docs.problems.linux_device_check import compare, inspect

ROOT = Path(__file__).resolve().parents[2]


class LinuxLogTests(unittest.TestCase):
    def test_separate_devices_do_not_form_one_diagnosis(self):
        data = 'sensor0 probe success\nsensor1 /dev node missing'
        for args in (['docs/problems/linux_boot_log_diag.py'],
                     ['assistant/assistant.py', 'analyze', '--format', 'linux']):
            result = subprocess.run([sys.executable, *args], input=data, cwd=ROOT,
                                    text=True, check=True, capture_output=True)
            self.assertIn('第 1 行 驱动 probe 层', result.stdout)
            self.assertIn('第 2 行 用户接口层', result.stdout)
            self.assertNotIn('probe 成功但', result.stdout)

    def test_negation_and_near_matches(self):
        for message in ['no compatible mismatch', '未见 compatible 不匹配', '没有compatible 不匹配',
                        'incompatible mismatch', 'module loaded', 'no probe success',
                        'probe not -517', 'error -517', 'probe error -5170', 'probe -517.5',
                        'probe -EPROBE_DEFERRED', 'probe success; sensor2: error -517']:
            with self.subTest(message=message):
                clues = list(findings(message))
                if message.startswith('probe success;'):
                    self.assertEqual(len(clues), 1)
                    self.assertIn('探测成功', clues[0][1])
                else:
                    self.assertEqual(clues, [])

    def test_defer_and_retry_are_independent(self):
        for reason in ('probe error -517', 'probe failed with error -517', '-EPROBE_DEFER'):
            clues = list(findings(f'foo {reason}\nfoo probe success'))
            self.assertEqual([c[0] for c in clues], [1, 2])
            self.assertIn('延迟探测', clues[0][1])
            self.assertIn('探测成功', clues[1][1])

    def test_multiple_observations_survive(self):
        clues = list(findings('sysfs: compatible mismatch; module not loaded'))
        self.assertEqual(len(clues), 2)
        self.assertIn('不匹配', clues[0][1])
        self.assertIn('未加载', clues[1][1])


class AccessLogTests(unittest.TestCase):
    def test_denied_device_open_and_denied_tool_path(self):
        trace = ROOT / 'tools/data/qemu-udev-access.txt'
        log = trace.read_text(encoding='utf-8')
        lines = log.splitlines()
        clues = list(findings(log))
        self.assertEqual([n for n, _, _ in clues], [
            i for i, row in enumerate(lines, 1) if row.endswith('Permission denied')])
        devices = [(obs, check) for n, obs, check in clues if lines[n - 1].startswith('dd:')]
        self.assertEqual(len(devices), 5)
        for observation, check in devices:
            self.assertIn('dd 打开 /dev 路径时被拒绝', observation)
            self.assertIn('Groups', check)
            self.assertIn('nodev', check)
        [(tool, advice)] = [(obs, check) for n, obs, check in clues if not lines[n - 1].startswith('dd:')]
        self.assertIn('不能据此认定设备打开失败', tool)
        self.assertIn('工具路径', advice)
        result = subprocess.run([sys.executable, 'assistant/assistant.py', 'analyze', '--format',
                                 'linux', '--input', str(trace)], cwd=ROOT, check=True,
                                text=True, capture_output=True)
        self.assertIn('设备节点存在却打不开', result.stdout)
        self.assertNotIn('节点缺失提示', result.stdout)
        self.assertEqual(result.stdout.count('Groups'), 1)

    def test_denied_alone_is_ambiguous(self):
        for msg in ['Permission denied', 'EXEC rc=126', 'READ rc=1 byte=',
                    "dd: can't open '/tmp/log': Permission denied",
                    "dd: can't open '/dev/vda': No such file or directory",
                    "not dd: can't open '/dev/vda': Permission denied",
                    '/probe: line 10: /tool: Permission denied (expected)']:
            with self.subTest(msg=msg):
                self.assertEqual(list(findings(msg)), [])
        [(line, observation, check)] = findings("dd: failed to open '/dev/input/event0': Permission denied")
        self.assertIn('设备访问层', observation)


class ServiceLogTests(unittest.TestCase):
    def test_policy_is_a_clue_not_a_cause(self):
        trace = ROOT / 'tools/data/qemu-systemd-access.txt'
        log = trace.read_text(encoding='utf-8')
        clues = list(findings(log))
        self.assertEqual([n for n, _, _ in clues], [
            n for n, row in enumerate(log.splitlines(), 1)
            if row == 'PrivateDevices=yes' or row.endswith('Operation not permitted')])
        self.assertEqual(len(clues), 3)
        for _, observation, check in clues[:2]:
            self.assertIn('不能据此认定', observation)
            self.assertIn('DeviceAllow', check)
        self.assertIn('配置线索', clues[-1][1])
        result = subprocess.run([sys.executable, 'assistant/assistant.py', 'analyze',
                                 '--format', 'linux', '--input', str(trace)],
                                cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertIn('systemd 服务找不到设备', result.stdout)
        self.assertEqual(result.stdout.count('DevicePolicy'), 1)
        self.assertNotIn('分支判据', result.stdout)
        self.assertNotIn('节点缺失提示', result.stdout)

    def test_generic_errors_and_disabled_setting_do_not_diagnose_service(self):
        for msg in ['PrivateDevices=no', '#PrivateDevices=yes', 'not PrivateDevices=yes',
                    'Result=success', 'Operation not permitted', 'READ rc=1 byte=',
                    "dd: can't open '/tmp/data': Operation not permitted",
                    "dd: can't open '/dev/vda': Operation not permitted (example)"]:
            with self.subTest(msg=msg):
                self.assertEqual(list(findings(msg)), [])


class DeviceNumberTests(unittest.TestCase):
    def test_number_and_type_must_both_match(self):
        node = SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=os.makedev(1, 3))
        self.assertIn('一致', compare('1:3', node, False))
        self.assertIn('与 sysfs 不符', compare('1:5', node, False))
        self.assertIn('类型不符', compare('1:3', node, True))
        node.st_mode = stat.S_IFBLK
        self.assertIn('一致', compare('1:3', node, True))

    def test_absent_and_permission_denied_are_distinct(self):
        attr, node = Mock(), Mock()
        attr.read_text.return_value = '4:64\n'
        node.stat.side_effect = FileNotFoundError
        output = StringIO()
        with redirect_stdout(output):
            inspect(attr, node, False)
            node.stat.side_effect = PermissionError
            with self.assertRaises(PermissionError):
                inspect(attr, node, False)
        self.assertIn('当前视图中不存在', output.getvalue())
        attr.read_text.side_effect = FileNotFoundError
        node.reset_mock()
        with redirect_stdout(output):
            inspect(attr, node, False)
        node.stat.assert_not_called()
        self.assertIn('缺少 sysfs', output.getvalue())


class LinuxSearchTests(unittest.TestCase):
    def test_complete_device_path_prefers_specific_section(self):
        documents = list(index())
        for query, expected in [
            ('QEMU 没有 /dev/vda', 'QEMU 没有 /dev/vda'),
            ('QEMU 找不到 /dev/vda', 'QEMU 没有 /dev/vda'),
            ('QEMU 没有 /dev/vda1', '分支判据'),
            ('Linux /dev 节点找不到', '分支判据'),
            ('udev 规则不生效', 'udev 规则不生效，重载后还缺什么'),
            ('udevadm control --reload', 'udev 规则不生效，重载后还缺什么'),
            ('用户已加组 还是没权限', '用户已加组，旧进程为什么还是没权限'),
            ('/dev/vda Permission denied', '设备节点存在却打不开，为什么 /dev/vda 报 Permission denied'),
            ("dd: can't open '/dev/vda': Permission denied", '设备节点存在却打不开，为什么 /dev/vda 报 Permission denied'),
            ('设备节点存在 但打不开', '设备节点存在却打不开，为什么 /dev/vda 报 Permission denied'),
            ('nodev 挂载', '组和权限都对，为什么 nodev 挂载仍报 Permission denied'),
            ('nodev Permission denied', '组和权限都对，为什么 nodev 挂载仍报 Permission denied'),
            ('QEMU udev', 'QEMU udev 权限实验'),
            ('QEMU systemd', 'QEMU systemd 服务实验'),
            ('QEMU 重插', 'QEMU 重插实验'),
            ('拔掉设备后服务还在运行', '拔掉设备后服务还在运行，重插后服务没有重新启动'),
            ('重插后服务没有重新启动', '拔掉设备后服务还在运行，重插后服务没有重新启动'),
            ('SYSTEMD_WANTS', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'),
            ('Wants 为空', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'),
            ('Following', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'),
            ('SYSTEMD_READY=0', 'SYSTEMD_READY=0 时节点已经出现，服务为什么没启动'),
            ('BindsTo', 'BindsTo 和 After 为什么要一起看'),
            ('BindsTo=dev-vda.device', 'BindsTo 和 After 为什么要一起看'),
            ('QEMU 服务自动启停', 'QEMU 服务自动启停实验'),
            ('插入第二个设备只启动一个服务', '插入第二个设备只启动一个服务'),
            ('两台设备只启动一个服务', '插入第二个设备只启动一个服务'),
            ('拔掉一个设备另一个服务也停了', '拔掉一个设备另一个服务也停了'),
            ('systemd 多设备', 'systemd 多设备如何使用模板服务'),
            ('模板服务', 'systemd 多设备如何使用模板服务'),
            ('reader@vdb.service', 'systemd 多设备如何使用模板服务'),
            ('reader@%k.service', 'systemd 多设备如何使用模板服务'),
            ('path@.service', 'systemd 多设备如何使用模板服务'),
            ('reader@.service', '%k 和 %i 在哪一步替换'),
            ('dev-vdb.device', '拔掉一个设备另一个服务也停了'),
            ('reader@vda.service', '拔掉一个设备另一个服务也停了'),
            ('%k 和 %i', '%k 和 %i 在哪一步替换'),
            ('%i 和 %I', '模板里的 %i 和 %I 能直接当路径吗'),
            ('两块盘同时插入', '两块盘同时插入，为什么后插的设备先就绪'),
            ('后插的设备先就绪', '两块盘同时插入，为什么后插的设备先就绪'),
            ('设备节点有了但 udev 还没处理完', '设备节点有了但 udev 还没处理完，如何取证'),
            ('udevadm wait', 'udevadm wait 和 udevadm settle 分别等什么'),
            ('udevadm settle', 'udevadm wait 和 udevadm settle 分别等什么'),
            ('--initialized=no', 'udevadm wait 和 udevadm settle 分别等什么'),
            ('Timed out while waiting for udev queue to empty.', 'udevadm wait 和 udevadm settle 分别等什么'),
            ('SETTLE one rc=1', 'udevadm wait 和 udevadm settle 分别等什么'),
            ('QEMU 并发', 'QEMU 并发实验'),
            ('第二块盘晚到服务没启动', '服务等待两块盘，第二块盘晚到服务没启动'),
            ('服务等待两块盘', '服务等待两块盘，第二块盘晚到服务没启动'),
            ('服务一直等设备', '服务一直等设备，先看 systemctl list-jobs'),
            ('systemctl list-jobs', '服务一直等设备，先看 systemctl list-jobs'),
            ('JobTimeoutUSec', '服务一直等设备，先看 systemctl list-jobs'),
            ('JobRunningTimeoutUSec', '服务一直等设备，先看 systemctl list-jobs'),
            ('TimeoutStartUSec', '服务一直等设备，先看 systemctl list-jobs'),
            ('JobTimeoutSec', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('JobRunningTimeoutSec', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('TimeoutStartSec', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('Timed out waiting for device', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('Dependency failed for', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('dev-vdb.device: Job dev-vdb.device/start timed out.', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('only-a.service: start operation timed out. Terminating.', 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时'),
            ('服务等设备超时', '服务等设备超时，为什么作业限时显示 infinity'),
            ('DefaultDeviceTimeoutSec', '服务等设备超时，为什么作业限时显示 infinity'),
            ('设备到齐后怎样恢复服务', '设备到齐后怎样恢复服务'),
            ('QEMU 等待设备', 'QEMU 等待设备实验'),
            ('采样途中拔盘', '采样途中拔盘，服务停止后还留下半条数据'),
            ('服务停止后还留下半条数据', '采样途中拔盘，服务停止后还留下半条数据'),
            ('两块盘采样只读到一半', '两块盘采样只读到一半，怎样丢弃不完整样本'),
            ('怎样丢弃不完整样本', '两块盘采样只读到一半，怎样丢弃不完整样本'),
            ('ExecStopPost', '两块盘采样只读到一半，怎样丢弃不完整样本'),
            ('VIEW stopped direct value=2:B verdict=partial', '两块盘采样只读到一半，怎样丢弃不完整样本'),
            ('VIEW stopped current value=1:BA verdict=stale', '两块盘采样只读到一半，怎样丢弃不完整样本'),
            ('设备重插后如何恢复采样', '设备重插后如何恢复采样'),
            ('sampler.service', '设备重插后如何恢复采样'),
            ('为什么仍读到旧样本', '文件已替换，为什么仍读到旧样本'),
            ('VIEW completed held-fd value=1:BA verdict=stale', '文件已替换，为什么仍读到旧样本'),
            ('QEMU 采样', 'QEMU 采样实验'),
            ('采集进程重启后读到旧样本', '采集进程重启后读到旧样本'),
            ('轮次从 1 重新计数', '采集进程重启后读到旧样本'),
            ('服务重启后读到旧数据', '服务重启后读到旧数据，先核对 InvocationID'),
            ('INVOCATION_ID', '服务重启后读到旧数据，先核对 InvocationID'),
            ('InvocationID', '服务重启后读到旧数据，先核对 InvocationID'),
            ('DECISION restarted round_only=accept session_only=reject verdict=old-session',
             '服务重启后读到旧数据，先核对 InvocationID'),
            ('DECISION stripped round_only=accept session_only=reject verdict=missing-session',
             '服务重启后读到旧数据，先核对 InvocationID'),
            ('systemctl restart', 'systemctl reload 和 restart 有何区别'),
            ('systemctl reload', 'systemctl reload 和 restart 有何区别'),
            ('systemctl daemon-reload', 'systemctl reload 和 restart 有何区别'),
            ('ExecReload', 'systemctl reload 和 restart 有何区别'),
            ('同一会话里读到上一轮结果', '同一会话里读到上一轮结果'),
            ('DECISION next round_only=reject session_only=accept verdict=old-round',
             '同一会话里读到上一轮结果'),
            ('子进程重启后序号重复', '主进程没重启，子进程重启后序号重复'),
            ('DECISION collision round_only=accept session_only=accept verdict=accept',
             '主进程没重启，子进程重启后序号重复'),
            ('DECISION protected round_only=reject session_only=accept verdict=old-round',
             '主进程没重启，子进程重启后序号重复'),
            ('QEMU 会话', 'QEMU 会话实验'),
            ('旧结果覆盖新结果', '并行采样时旧数据覆盖新数据'),
            ('晚完成的请求覆盖了新样本', '并行采样时旧数据覆盖新数据'),
            ('并行采样时旧数据覆盖新数据', '并行采样时旧数据覆盖新数据'),
            ('采样序号倒退', '采样序号倒退，先检查再替换为什么还会回退'),
            ('先检查再替换为什么还会回退', '采样序号倒退，先检查再替换为什么还会回退'),
            ('os.replace', '采样序号倒退，先检查再替换为什么还会回退'),
            ('STEP request=9 split=9 seen=10 action=stale current=10', '采样序号倒退，先检查再替换为什么还会回退'),
            ('flock', 'flock 加在结果文件上为什么失效'),
            ('LOCK_NB', 'flock 加在结果文件上为什么失效'),
            ('publish.lock', 'flock 加在结果文件上为什么失效'),
            ('LOCK target=current before=blocked same_inode=0 after=acquired released=acquired',
             'flock 加在结果文件上为什么失效'),
            ('新请求失败后还能发布旧结果吗', '新请求失败后还能发布旧结果吗'),
            ('CHECK request=10 seen=8 action=invalid current=8', '新请求失败后还能发布旧结果吗'),
            ('CHECK request=9 seen=9 action=duplicate current=9', '新请求失败后还能发布旧结果吗'),
            ('写者退出后锁还在吗', '写者异常退出，没收到确认能直接重试吗'),
            ('没收到确认能直接重试吗', '写者异常退出，没收到确认能直接重试吗'),
            ('EXIT point=before code=23 lock=acquired pending=1 seen=8 retry=publish current=9',
             '写者异常退出，没收到确认能直接重试吗'),
            ('EXIT point=after code=23 lock=acquired pending=0 seen=9 retry=duplicate current=9',
             '写者异常退出，没收到确认能直接重试吗'),
            ('QEMU 双盘', 'QEMU 双盘实验'),
            ('核对身份后换盘', '核对身份后换盘，设备号没变却读错盘'),
            ('设备号没变却读错盘', '核对身份后换盘，设备号没变却读错盘'),
            ('打开设备后如何确认是同一块盘', '打开设备后如何确认是同一块盘，用 BLKGETDISKSEQ 核对'),
            ('BLKGETDISKSEQ', '打开设备后如何确认是同一块盘，用 BLKGETDISKSEQ 核对'),
            ('REJECT reason=changed applied=0', '打开设备后如何确认是同一块盘，用 BLKGETDISKSEQ 核对'),
            ('REJECT reason=short applied=0', '换盘后读到零字节'),
            ('READ offset=0 bytes=0', '换盘后读到零字节'),
            ('换盘后读到零字节', '换盘后读到零字节'),
            ('QEMU 换盘', 'QEMU 换盘实验'),
            ('交换接入顺序后读错配置', '交换接入顺序后读错配置'),
            ('盘符变了配置跟着错了', '盘符变了配置跟着错了，先查什么'),
            ('磁盘序列号重复', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'),
            ('设备序列号为空', '设备序列号为空，还是 ID_SERIAL 被规则改写了'),
            ('/dev/disk/by-id', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'),
            ('/dev/disk/by-id/virtio-LAB-A', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'),
            ('ID_SERIAL=LAB-X', '设备序列号为空，还是 ID_SERIAL 被规则改写了'),
            ('REJECT reason=duplicate applied=0', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'),
            ('DEVLINKS', '盘符变了配置跟着错了，先查什么'),
            ('QEMU 设备身份', 'QEMU 设备身份实验'),
            ('交换两块盘的接入顺序', '交换两块盘的接入顺序，验证配置选择'),
            ('设备重插后服务读不到数据', '设备重插后服务读不到数据'),
            ('设备重插后重新打开', '设备重插后服务读不到数据'),
            ('重插后 vda 变成 vdb', '重插后 vda 变成 vdb，怎么用 diskseq 核对'),
            ('diskseq', '重插后 vda 变成 vdb，怎么用 diskseq 核对'),
            ('旧文件描述符', '旧文件描述符为什么读到 0 字节'),
            ('rc=0 bytes=0', '旧文件描述符为什么读到 0 字节'),
            ("dd: can't open '/dev/lab-disk': Operation not permitted", '设备别名没变，为什么 DeviceAllow 仍然拒绝'),
            ('systemd 服务找不到设备', 'systemd 服务找不到设备，终端却能看到'),
            ('systemd 服务读不了设备', 'systemd 服务找不到设备，终端却能看到'),
            ('/dev/vda Operation not permitted', 'systemd 服务找不到设备，终端却能看到'),
            ("dd: can't open '/dev/vda': No such file or directory", 'systemd 服务找不到设备，终端却能看到'),
            ('DevicePolicy=closed', 'DevicePolicy=auto 时 DeviceAllow 怎么影响设备读取'),
            ('PrivateDevices', 'PrivateDevices=yes 时设备节点去了哪里'),
            ('MainPID=0', '服务显示 active，为什么 MainPID=0'),
            ('mdev 热插拔后没有 /dev/vda', 'mdev 热插拔后没有 /dev/vda'),
            ('mdev -s 热插拔', 'mdev -s 和 mdev -d 如何处理热插拔'),
            ('/proc/sys/kernel/hotplug 不存在', 'mdev -s 和 mdev -d 如何处理热插拔'),
            ('mdev 自动加载失败', 'mdev 自动加载失败怎么排查'),
            ("modprobe: can't open 'modules.dep': No such file or directory", 'modules.dep 不存在和查不到模块有什么区别'),
            ('拔掉设备 模块还在', '拔掉设备后模块还在，重插成功说明什么'),
            ('QEMU 热插拔', 'QEMU 热插拔与 mdev 实验'),
            ('gpio-keys 手动加载成功 自动加载失败', 'gpio-keys 手动加载成功但自动加载失败'),
            ('modprobe: module of:Ngpio-keysT(null)Ckb,wrong-key not found in modules.dep',
             'gpio-keys 手动加载成功但自动加载失败'),
            ('gpio-keys 已绑定 /dev/input/event0', 'gpio-keys 已绑定却没有 /dev/input/event0'),
            ('evdev 事件节点', 'gpio-keys 已绑定却没有 /dev/input/event0'),
            ('KEY_POWER KEY_VOLUMEUP', '有事件节点，为什么收不到电源键'),
            ('probe defer', '分支判据'),
            ('deferred probe pending', 'deferred probe pending 与设备树匹配'),
            ('[   13.267451] platform kb-keys: deferred probe pending: gpio-keys: failed to get gpio',
             'deferred probe pending 与设备树匹配'),
            ('Buildroot start-qemu.sh 找不到', 'Buildroot 找不到 start-qemu.sh 怎么排查'),
            ('Waiting for root device', 'Buildroot 串口登录'),
            ('[   3.123400] Waiting for root device /dev/vda...', '接了盘为什么也会等待根设备'),
            ('Buildroot 外部工具链', '用外部工具链构建 Buildroot 镜像'),
            ('Waiting for root device /dev/vdb...', '根盘与分区为什么有设备号却挂载失败'),
            ('VFS: Cannot open root device "vda1" or unknown-block(254,1): error -6',
             '根盘与分区为什么有设备号却挂载失败'),
            ('Buildroot 有内核日志 没有登录提示', 'Buildroot 有内核日志却没有登录提示怎么排查'),
            ('Waiting for interface eth0 to appear', 'Buildroot 有内核日志却没有登录提示怎么排查'),
            ('cannot use stdio by multiple character devices', 'Buildroot 串口登录'),
        ]:
            with self.subTest(query=query):
                output = StringIO()
                with redirect_stdout(output):
                    search(query, 1, documents)
                self.assertIn(' / ' + expected + ' / ', output.getvalue())

    def test_specifiers_and_instance_names_cannot_match_lookalikes(self):
        text = '字段包括 %%i、%index、%I、I/O、backup-reader@vdb.service 和 reader@vdb.service.bak。'
        docs = [(Path('a.md'), {}, '说明', [('测试', text)])]
        for query in ('%i', '%i 和 %I', 'reader@vdb.service'):
            with self.subTest(query=query):
                output = StringIO()
                with redirect_stdout(output):
                    search(query, 1, docs)
                self.assertIn('没有找到匹配结果', output.getvalue())

    def test_tagged_records_and_hyphenated_values_are_not_prefixes(self):
        for query in ('id_serial=lab-x', 'reject reason=duplicate applied=0'):
            with self.subTest(query=query):
                pattern = evidence_pattern(query, set())
                self.assertIsNotNone(pattern)
                self.assertRegex(query.upper(), pattern)
                for bad in ('pre' + query, query + '-backup', query + '1', query + '.old'):
                    self.assertNotRegex(bad, pattern)

    def test_log_path_is_not_a_prefix(self):
        docs = [(Path('a.md'), {'keywords': ['mmcblk0']}, '存储设备',
                 [('分区', 'Waiting for root device /dev/mmcblk0p1... 应检查分区是否存在。')]),
                (Path('b.md'), {}, '等待记录',
                 [('整盘', 'Waiting for root device /dev/mmcblk0... 先检查枚举。')])]
        output = StringIO()
        with redirect_stdout(output):
            search('Waiting for root device /dev/mmcblk0...', 1, docs)
        self.assertIn(' / 整盘 / ', output.getvalue())

    def test_exact_property_and_path_errors_keep_their_boundaries(self):
        pattern = evidence_pattern('mainpid=0', set())
        self.assertRegex('MainPID=0', pattern)
        for text in ['NonMainPID=0', 'MainPID=01', 'MainPID=0.5', 'MainPID=0x10']:
            self.assertNotRegex(text, pattern)
        pair = evidence_pattern('rc=0 bytes=0', set())
        self.assertRegex('fd=3 rc=0 bytes=0 hex=', pair)
        for text in ['rc=0 bytes=01', 'src=0 bytes=0', 'rc=0 error=1 bytes=0', 'rc=1 bytes=0']:
            self.assertNotRegex(text, pair)
        query = '/dev/vda operation not permitted'
        pattern = evidence_pattern(query, log_phrases(query))
        msg = "dd: can't open '/dev/vda': Operation not permitted"
        self.assertRegex(msg, pattern)
        for path in ['/dev/vda1', '/dev/vda-part', '/run/dev/vda', '/dev/vda/data']:
            self.assertNotRegex(msg.replace('/dev/vda', path), pattern)

    def test_device_names_keep_their_boundaries(self):
        doc = (Path('docs/problems/sample.md'), {}, '驱动测试', [
            ('分支判据', 'demo-key 启动失败时，先核对实际使用的加载机制和设备。'),
            ('demo-key-extra 自动加载失败', '查看 demo-key-extra 的完整设备名与模块别名。'),
        ])
        for name, section in [('demo-key', '分支判据'), ('demo-key-extra', 'demo-key-extra 自动加载失败')]:
            output = StringIO()
            with redirect_stdout(output):
                search(name + ' 自动加载失败', 1, [doc])
            self.assertIn(' / ' + section + ' / ', output.getvalue())

    def test_excerpt_keeps_globs_in_inline_code(self):
        line = '**先看** `input*/event*/dev` 和 `of:N*T*Cgpio-keys` 的匹配结果。'
        self.assertEqual(excerpt(line, [], [], set()),
                         '先看 input*/event*/dev 和 of:N*T*Cgpio-keys 的匹配结果。')

    def test_excerpt_preserves_sysfs_placeholders(self):
        snippet = excerpt('<summary>先读取 `/sys/class/<类>/<设备>/dev` 中的设备号。</summary>',
                          ['dev'], [], set())
        self.assertIn('/sys/class/<类>/<设备>/dev', snippet)
        self.assertNotIn('summary', snippet)


class DeferredProbeTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-gpio-probe.txt'

    def test_actual_warning_and_missing_evidence(self):
        log = self.trace.read_text(encoding='utf-8')
        lines = log.splitlines()
        warnings = [i for i, line in enumerate(lines, 1) if 'deferred probe pending:' in line]
        self.assertEqual(len(warnings), 2)
        article = (ROOT / 'docs/problems/linux-driver-no-dev-node.md').read_text(encoding='utf-8')
        self.assertIn(lines[warnings[0] - 1], article)
        clues = list(findings(log))
        self.assertEqual([c[0] for c in clues], warnings)
        self.assertIn('当前状态未知', clues[0][1])
        self.assertIn('devices_deferred', clues[0][2])
        # A GPIO error alone says nothing about whether a retry was scheduled.
        for number in reversed(warnings):
            self.assertIn('platform kb-keys:', lines.pop(number - 1))
        self.assertIn('failed to get gpio', '\n'.join(lines))
        self.assertEqual(list(findings('\n'.join(lines))), [])

    def test_same_warning_different_outcome_within_one_boot(self):
        log = self.trace.read_text(encoding='utf-8')
        cases = {case.splitlines()[0]: case for case in log.split('RUN ')[1:]}
        for name in ('defer', 'retry'):
            self.assertIn('OBS after module=yes driver=none deferred=yes', cases[name])
            self.assertEqual(len(list(findings(cases[name]))), 1)
        self.assertNotIn('OBS restored', cases['defer'])
        warning = cases['retry'].index('deferred probe pending:')
        rebound = cases['retry'].index('STEP pl061 rebound')
        restored = cases['retry'].index('OBS restored module=yes driver=gpio-keys deferred=no')
        self.assertLess(warning, rebound)
        self.assertLess(rebound, restored)

    def test_pending_does_not_mean_permanent_failure(self):
        clues = list(findings('platform foo: deferred probe pending: supplier unavailable\n'
                              'foo probe success'))
        self.assertEqual([c[0] for c in clues], [1, 2])
        self.assertIn('延迟探测', clues[0][1])
        self.assertIn('探测成功', clues[1][1])
        self.assertEqual(len(list(findings('probe failed with error -517.'))), 1)
        for msg in ('no deferred probe pending', 'not deferred probe pending: foo',
                    '未见 deferred probe pending', 'deferred probe pending list empty',
                    'deferred_probe_timeout=3', 'error -517', 'probe error -517.2'):
            with self.subTest(msg=msg):
                self.assertEqual(list(findings(msg)), [])

    def test_both_log_entry_points_handle_the_guest_trace(self):
        for command in (['docs/problems/linux_boot_log_diag.py', str(self.trace)],
                        ['assistant/assistant.py', 'analyze', '--format', 'linux', '--input', str(self.trace)]):
            p = subprocess.run([sys.executable, *command], cwd=ROOT, text=True,
                               check=True, capture_output=True)
            self.assertIn('当前状态未知', p.stdout)
            self.assertIn('devices_deferred', p.stdout)


class ModprobeTests(unittest.TestCase):
    def test_alias_and_name_errors_are_observations_not_root_causes(self):
        trace = ROOT / 'tools/data/qemu-gpio-events.txt'
        data = trace.read_text(encoding='utf-8')
        expected = [i for i, row in enumerate(data.splitlines(), 1) if row.startswith('modprobe:')]
        self.assertEqual(len(expected), 3)
        clues = list(findings(data))
        self.assertEqual([n for n, _, _ in clues], expected)
        for _, observation, check in clues:
            self.assertIn('不能判断模块文件是否缺失', observation)
            self.assertIn('modules.alias', check)
        result = subprocess.run([sys.executable, 'assistant/assistant.py', 'analyze', '--format',
                                 'linux', '--input', str(trace)], cwd=ROOT, check=True,
                                text=True, capture_output=True)
        self.assertEqual(result.stdout.count('modprobe 未找到'), 3)
        self.assertEqual(result.stdout.count('modules.alias'), 1)

    def test_unreadable_dependency_index_is_not_an_alias_miss(self):
        trace = ROOT / 'tools/data/qemu-virtio-hotplug.txt'
        log = trace.read_text(encoding='utf-8')
        [(line, observation, check)] = findings(log)
        msg = "modprobe: can't open 'modules.dep': No such file or directory"
        self.assertEqual(log.splitlines()[line - 1], msg)
        self.assertIn('打不开依赖索引', observation)
        self.assertIn('不能判断模块文件是否缺失', observation)
        self.assertIn('uname -r', check)
        result = subprocess.run([sys.executable, 'assistant/assistant.py', 'analyze', '--format',
                                 'linux', '--input', str(trace)], cwd=ROOT, check=True,
                                text=True, capture_output=True)
        self.assertIn('modules.dep 不存在和查不到模块有什么区别', result.stdout)
        self.assertNotIn('modprobe 未找到', result.stdout)
        self.assertEqual(len(list(findings('[ 12.300] ' + msg))), 1)
        for other in ['not ' + msg, msg + ' (expected)', msg.split(': No')[0],
                      msg.replace('modules.dep', 'modules.alias'),
                      msg.replace('No such file or directory', 'Permission denied')]:
            self.assertEqual(list(findings(other)), [])

    def test_incomplete_negated_and_other_messages(self):
        msg = 'modprobe: module gpio_keys not found in modules.dep'
        self.assertEqual(len(list(findings('[   1.500] ' + msg))), 1)
        for line in ['未见 ' + msg, 'not ' + msg, msg + '.bin', msg + ' was expected',
                     msg.replace('gpio_keys', ''), 'modprobe: module gpio_keys not found',
                     'gpio_keys.ko:', 'module not found in modules.dep']:
            with self.subTest(line=line):
                self.assertEqual(list(findings(line)), [])


class RootBootTests(unittest.TestCase):
    def test_same_wait_with_and_without_pci_disk(self):
        path = ROOT / 'tools/data/qemu-root-boot.txt'
        off, on = path.read_text(encoding='utf-8').split('RUN ')[1:3]
        self.assertNotIn('[1af4:1001]', off)
        self.assertIn('[1af4:1001]', on)
        for log in (off, on):
            [(line, obs, check)] = findings(log)
            self.assertIn('Waiting for root device /dev/vda...', log.splitlines()[line - 1])
            self.assertIn('后续是否挂载未知', obs)
            self.assertIn('initramfs', check)
            self.assertEqual(list(findings(log.split('Waiting for root device')[0])), [])

    def test_buildroot_disk_and_console_controls(self):
        path = ROOT / 'tools/data/qemu-root-boot.txt'
        logs = {run.splitlines()[0].split('case=')[1]: run
                for run in path.read_text(encoding='utf-8').split('RUN ') if 'case=' in run}
        for case, expected in [
            ('serial', ['挂载成功', '等待接口超时', '无法据此认定登录成功']),
            ('video', ['挂载成功']),
            ('wrongdisk', ['等待根设备']),
            ('partition', ['不能证明分区存在', '挂载失败']),
        ]:
            with self.subTest(case=case):
                log = logs[case]
                self.assertIn('[vda]', log)
                observed = [obs for _, obs, _ in findings(log)]
                self.assertEqual(len(observed), len(expected))
                for fragment, obs in zip(expected, observed):
                    self.assertIn(fragment, obs)
        self.assertIn('buildroot login: root', logs['serial'])
        self.assertNotIn('buildroot login:', logs['video'])

    def test_boot_messages_require_evidence(self):
        for log in ['VFS: Cannot open root device "test"',
                    'VFS: Cannot open root device "test" or unknown-block(8,1): error',
                    'Starting network: Waiting for interface eth0 to appear...',
                    'Starting network: OK', 'FAIL', 'no buildroot login:', 'buildroot login: not seen']:
            with self.subTest(log=log):
                self.assertEqual(list(findings(log)), [])
        for prompt in ('buildroot login:', 'buildroot login: alice'):
            [(line, obs, check)] = findings(prompt)
            self.assertIn('无法据此认定登录成功', obs)

    def test_wait_can_be_followed_by_mount(self):
        log = ('Waiting for root device /dev/vda...\n'
               '[    3.006532] VFS: Mounted root (ext4 filesystem) readonly on device 254:0.\n'
               'sensor0 probe error -517\n')
        result = subprocess.run([sys.executable, 'assistant/assistant.py', 'analyze', '--format', 'linux'],
                                input=log, text=True, check=True, cwd=ROOT, capture_output=True)
        for term in ('第 1 行 根设备层', '第 2 行 根文件系统层', '登录状态未知',
                     '第 3 行 驱动 probe 层', 'buildroot-qemu-linux.md', 'linux-driver-no-dev-node.md'):
            self.assertIn(term, result.stdout)

    def test_mount_failure_and_missing_fields(self):
        panic = 'Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(254,1)'
        [(line, obs, check)] = findings(panic)
        self.assertIn('挂载失败', obs)
        self.assertIn('整盘还是分区', check)
        for msg in ['Waiting for root device', 'Waiting for root device /dev/...',
                    'not Waiting for root device /dev/vda...', 'Waiting for root device /dev/vda timed out',
                    'VFS: Unable to mount root fs on', 'no ' + panic,
                    'VFS: Mounted root (ext4 filesystem)', 'VFS: Mounted root does not appear']:
            with self.subTest(msg=msg):
                self.assertEqual(list(findings(msg)), [])
