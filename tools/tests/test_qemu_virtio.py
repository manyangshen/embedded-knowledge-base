"""Check real QEMU traces and negative controls, without requiring QEMU in CI."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import (qemu_disk_identity, qemu_fdseq, qemu_systemd_access,
                   qemu_systemd_lifecycle, qemu_systemd_multi, qemu_systemd_sample,
                   qemu_systemd_session, qemu_systemd_wait,
                   qemu_udev_access, qemu_udev_parallel)
from tools.qemu_virtio_lab import verify, verify_hotplug

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / 'tools/data/qemu-virtio.txt'


class VirtioTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = TRACE.read_text(encoding='utf-8')

    def test_replay_never_boots(self):
        result = subprocess.run([sys.executable, 'tools/qemu_virtio_lab.py',
                                 '--replay', str(TRACE), '--qemu', 'no-such-qemu'],
                                cwd=ROOT, check=True, text=True, capture_output=True)
        self.assertIn('记录核对通过（未启动虚拟机）', result.stderr)
        self.assertIn('254:0', result.stderr)

    def test_numbers_are_not_fixed(self):
        changed = self.log.replace('virtio0', 'virtio12').replace('254:0', '252:16')
        self.assertEqual(verify(changed), '252:16')

    def test_missing_duplicate_and_swapped_observations(self):
        lines = self.log.splitlines()
        target = next(i for i, line in enumerate(lines) if line.startswith('OBS loaded bus=virtio'))
        loaded, mounted = lines[target:target+2]
        for pair in ([mounted], [loaded, loaded, mounted], [mounted, loaded]):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                verify('\n'.join(lines[:target] + pair + lines[target+2:]))

    def test_mismatched_evidence(self):
        for old, new in [('node=254:0', 'node=254:1'), ('driver=virtio_blk', 'driver=none'),
                         ('loaded bus=none module=1', 'loaded bus=none module=0'),
                         ('mounted bus=virtio0', 'mounted bus=virtio1'),
                         ('fs=devtmpfs node=254:0', 'fs=tmpfs node=254:0'),
                         ('GUEST kernel=', 'GUEST kernel=different-'),
                         ('END virtio', 'Kernel panic')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                verify(self.log.replace(old, new, 1))

    def test_qemu_exit_code_alone_is_not_evidence(self):
        for trace in ('', 'reboot: Power down\n', self.log.split('RUN disk=on')[0]):
            with self.assertRaises(ValueError):
                verify(trace)


class HotplugTraceTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-virtio-hotplug.txt'
    log = trace.read_text(encoding='utf-8')

    def test_replay_does_not_require_qemu(self):
        result = subprocess.run([sys.executable, 'tools/qemu_virtio_lab.py', '--hotplug',
                                 '--replay', str(self.trace), '--qemu', 'no-such-qemu'],
                                cwd=ROOT, check=True, text=True, capture_output=True)
        self.assertIn('未启动虚拟机', result.stderr)
        self.assertIn('重插', result.stderr)
        with self.assertRaises(ValueError):
            verify_hotplug(TRACE.read_text(encoding='utf-8'))
        with self.assertRaises(ValueError):
            verify(self.log)

    def test_replug_can_change_bus_and_number(self):
        before, after = self.log.split('READY reinsert\n')
        verify_hotplug(before + 'READY reinsert\n' + after.replace('virtio0', 'virtio14')
                       .replace('254:0', '252:16'))

    def test_incomplete_or_mixed_runs_fail(self):
        for row in self.log.splitlines(keepends=True):
            if row.startswith('['):
                continue
            with self.subTest(row=row), self.assertRaises(ValueError):
                verify_hotplug(self.log.replace(row, '', 1))
        for trace in [self.log + 'END hotplug\n', self.log + 'Kernel panic',
                      self.log.replace('READY remove', 'READY reinsert'),
                      self.log.replace('SCAN again', 'SCAN again\nSCAN again')]:
            with self.assertRaises(ValueError):
                verify_hotplug(trace)

    def test_event_is_not_binding_and_unplug_is_not_unloading(self):
        for old, new in [
            ('GUEST kernel=', 'GUEST kernel=other-'),
            ('READY add helper=0', 'READY add helper=1'),
            ('INDEX ko=1 alias=1 dep=0', 'INDEX ko=0 alias=1 dep=0'),
            ('EVENT action=add bus=virtio0', 'EVENT action=remove bus=virtio0'),
            ('EVENT action=add bus=virtio0', 'EVENT action=add bus=virtio8'),
            ('v00001AF4 modprobe=1', 'v00001234 modprobe=1'),
            ('modprobe=skipped', 'modprobe=0'),
            ('modprobe=1', 'modprobe=skipped'),
            ('driver=virtio_blk', 'driver=none'),
            ('node=254:0', 'node=254:1'),
            ('removed bus=none module=1', 'removed bus=none module=0'),
            ('reinserted bus=virtio0', 'reinserted bus=virtio1'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                verify_hotplug(self.log.replace(old, new, 1))


class UdevAccessTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-udev-access.txt'
    log = trace.read_text(encoding='utf-8')

    def test_replay_works_without_guest_binaries(self):
        command = [sys.executable, 'tools/qemu_virtio_lab.py', '--udev', '--replay', str(self.trace),
                   '--qemu', 'no-such-qemu']
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
        self.assertIn('未启动虚拟机', result.stderr)
        result = subprocess.run(command + ['--hotplug'], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_downloaded_script_keeps_the_original_replay_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'qemu_virtio_lab.py'
            script.write_bytes((ROOT / 'tools/qemu_virtio_lab.py').read_bytes())
            for flags, trace in [([], TRACE), (['--hotplug'], HotplugTraceTests.trace)]:
                subprocess.run([sys.executable, str(script), *flags, '--replay', str(trace)],
                               cwd=tmp, check=True, capture_output=True)
            result = subprocess.run([sys.executable, str(script), '--udev', '--replay', str(self.trace)],
                                    cwd=tmp, text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('同版本的 qemu_udev_access.py', result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_mount_flags_namespace_and_device_are_independent_evidence(self):
        child, _, parent = re.findall(r'VIEW \w+ ns=mnt:\[(\d+)\]', self.log)
        changed = self.log.replace(child, '820').replace(parent, '830')
        qemu_udev_access.verify(changed.replace('ro,nodev,relatime', 'ro,relatime,nodev'))
        for old, new in [
            ('VIEW nodev ns=mnt:[820]', 'VIEW nodev ns=mnt:[821]'),
            ('VIEW parent ns=mnt:[830]', 'VIEW parent ns=mnt:[820]'),
            ('ro,relatime', 'ro,nodev,relatime'),
            ('ro,nodev,relatime', 'ro,relatime'),
            ('ro,nodev,relatime', 'ro,nodev,nosuid,relatime'),
            ('rw,relatime', 'rw,nodev,relatime'),
            ('dev=254:0', 'dev=254:1'),
            ('dev=254:0 uid=0 gid=1900 mode=640', 'dev=254:0 uid=0 gid=1900 mode=600'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, changed)
                qemu_udev_access.verify(changed.replace(old, new, 1))

    def test_variable_numbers_and_unrelated_events(self):
        log = self.log.replace('virtio0', 'virtio2').replace('254:0', '253:0')
        log = log.replace('seq=694', 'seq=42').replace('seq=695', 'seq=47').replace('seq=696', 'seq=100')
        qemu_udev_access.verify(log.replace('pid=191', 'pid=921'))

    def test_missing_duplicate_or_out_of_order_observations(self):
        for row in self.log.splitlines(keepends=True):
            if row.startswith(('[', 'Starting ')):
                continue
            with self.subTest(row=row), self.assertRaises(ValueError):
                qemu_udev_access.verify(self.log.replace(row, '', 1))
        for bad in [self.log + 'END access\n', self.log + 'Kernel panic', self.log.replace('old', 'fresh')]:
            with self.assertRaises(ValueError):
                qemu_udev_access.verify(bad)

    def test_event_process_and_read_are_independent_evidence(self):
        for old, new in [
            ('node=254:0', 'node=254:1'),
            ('reload last=add seq=694', 'reload last=add seq=695'),
            ('last=change', 'last=add'),
            ('seq=696', 'seq=694'),
            ('mode=640', 'mode=666'),
            ('gid=1900', 'gid=1100'),
            ('APP retained pid=191', 'APP retained pid=192'),
            ('APP fresh pid=204', 'APP fresh pid=191'),
            ('groups=1100 1900', 'groups=1100'),
            ('ACCOUNT after groups=1100 1900', 'ACCOUNT after groups=1100'),
            ('READ rc=0 byte=Q', 'READ rc=0 byte='),
            ("can't open '/dev/vda'", "can't open '/dev/vda1'"),
            ('/restricted/busybox: Permission denied', '/dev/vda: Permission denied'),
            ('EXEC rc=126', 'EXEC rc=1'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_udev_access.verify(self.log.replace(old, new, 1))


class SystemdAccessTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-systemd-access.txt'
    log = trace.read_text(encoding='utf-8')

    def test_replay_needs_only_the_matching_module_and_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'qemu_virtio_lab.py'
            script.write_bytes((ROOT / 'tools' / script.name).read_bytes())
            command = [sys.executable, str(script), '--systemd', '--replay', str(self.trace),
                       '--qemu', 'no-such-qemu']
            result = subprocess.run(command, cwd=tmp, text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('同版本的 qemu_systemd_access.py', result.stderr)
            module = Path(tmp) / 'qemu_systemd_access.py'
            module.write_bytes((ROOT / 'tools' / module.name).read_bytes())
            result = subprocess.run(command, cwd=tmp, text=True, capture_output=True, check=True)
            self.assertIn('未启动虚拟机', result.stderr)
            for other in ['--udev', '--hotplug']:
                result = subprocess.run(command + [other], cwd=tmp, capture_output=True)
                self.assertEqual(result.returncode, 2)

    def test_dynamic_ids_and_property_order(self):
        log = self.log.replace('virtio0', 'virtio3').replace('254:0', '253:16')
        log = re.sub(r'mnt:\[(\d+)\]', lambda m: f'mnt:[{int(m[1]) + 42}]', log)
        log = log.replace('ExecMainStatus=0\nDevicePolicy=auto', 'DevicePolicy=auto\nExecMainStatus=0')
        qemu_systemd_access.verify(log)

    def test_every_observation_is_required_once(self):
        for row in self.log.splitlines(keepends=True):
            for replacement in ['', row + row]:
                with self.subTest(row=row, replacement=replacement), self.assertRaises(ValueError):
                    qemu_systemd_access.verify(self.log.replace(row, replacement, 1))

    def test_active_unit_does_not_prove_device_access(self):
        shared, *_, private, again = re.findall(r'ns=mnt:\[\d+\]', self.log)
        self.assertEqual(shared, again)
        for old, new in [
            ('pid1=systemd', 'pid1=sh'),
            ('cgroup=cgroup2', 'cgroup=tmpfs'),
            ('Result=success', 'Result=exit-code'),
            ('MainPID=0', 'MainPID=155'),
            ('ExecMainStatus=0', 'ExecMainStatus=1'),
            ('DevicePolicy=closed', 'DevicePolicy=auto'),
            ('DeviceAllow=/dev/null r', 'DeviceAllow=none'),
            ('DeviceAllow=/dev/vda r', 'DeviceAllow=/dev/vda rw'),
            ('PrivateDevices=yes', 'PrivateDevices=no'),
            ('groups=1100 1900', 'groups=1100'),
            (private, shared),
            ('MOUNT fs=tmpfs', 'MOUNT fs=devtmpfs'),
            ('NODE dev=254:0', 'NODE dev=254:1'),
            ('mode=640', 'mode=600'),
            ('Operation not permitted', 'Permission denied'),
            ('No such file or directory', 'Operation not permitted'),
            ('READ rc=1 byte=', 'READ rc=0 byte=Q'),
            ('READ rc=0 byte=Q', 'READ rc=0 byte='),
            ('END systemd', 'END systemd\nKernel panic'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_access.verify(self.log.replace(old, new, 1))


class ReplugTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-systemd-replug.txt'
    log = trace.read_text(encoding='utf-8')

    def test_replay_requires_both_boots_and_no_qemu(self):
        command = [sys.executable, 'tools/qemu_virtio_lab.py', '--replug', '--replay',
                   str(self.trace), '--qemu', 'no-such-qemu']
        result = subprocess.run(command, cwd=ROOT, check=True, text=True, capture_output=True)
        self.assertIn('未启动虚拟机', result.stderr)
        for other in ['--systemd', '--hotplug', '--udev']:
            result = subprocess.run(command + [other], cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 2)
        with self.assertRaises(ValueError):
            qemu_systemd_access.verify_replug(SystemdAccessTests.log)
        with self.assertRaises(ValueError):
            qemu_systemd_access.verify(self.log)

    def test_numbers_can_change_between_boots(self):
        release, hold = self.log.split('RUN replug=hold')
        hold = hold.replace('254:', '252:').replace('seq=1 ', 'seq=9 ').replace('seq=2 ', 'seq=17 ')
        hold = re.sub(r'pid=(\d+)', lambda m: f'pid={int(m[1]) + 10}', hold)
        qemu_systemd_access.verify_replug(release + 'RUN replug=hold' + hold)

    def test_no_missing_duplicate_or_spliced_observations(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_access.verify_replug(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        release, marker, hold = self.log.partition('RUN replug=hold')
        for bad in [marker + hold + release, release + release, release + marker + hold.replace(
                'kernel=6.12', 'kernel=6.13'), self.log + 'Kernel panic']:
            with self.assertRaises(ValueError):
                qemu_systemd_access.verify_replug(bad)

    def test_old_descriptor_is_not_the_new_disk_or_a_valid_sample(self):
        for old, new in [
            ('seq=2 ', 'seq=1 '),
            ('vdb dev=254:16', 'vdb dev=254:0'),
            ('serial=LAB-Q', 'serial=unknown'),
            ('link=vdb', 'link=vda'),
            ('fd=/dev/vda (deleted)', 'fd=closed'),
            ('OFFSET fd=3 pos=0', 'OFFSET fd=3 pos=1'),
            ('path=fd3 rc=0 bytes=0 hex=', 'path=fd3 rc=0 bytes=1 hex=51'),
            ('rc=0 bytes=1 hex=51', 'rc=0 bytes=0 hex='),
            ('Operation not permitted', 'Permission denied'),
            ('allow=/dev/lab-disk r', 'allow=/dev/vda r'),
            ('groups=1100 1900', 'groups=1100'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_access.verify_replug(self.log.replace(old, new, 1))
        # A coherent but unchanged PID cannot prove a restart.
        before, same, after = re.findall(r'UNIT scoped pid=(\d+)', self.log)[-3:]
        self.assertEqual(before, same)
        with self.assertRaises(ValueError):
            qemu_systemd_access.verify_replug(self.log.replace(f'pid={after} ', f'pid={same} '))


class DownloadTests(unittest.TestCase):
    def test_replay_from_downloaded_scripts_without_qemu(self):
        for mode in ('lifecycle', 'multi', 'identity', 'fdseq', 'parallel', 'wait', 'sample', 'session'):
            with self.subTest(mode=mode):
                self.check_download(mode)

    def check_download(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'qemu_virtio_lab.py'
            script.write_bytes((ROOT / 'tools' / script.name).read_bytes())
            stem, deps = {
                'identity': ('disk_identity', ['qemu_udev_access.py']),
                'fdseq': ('fdseq', []),
                'parallel': ('udev_parallel', ['qemu_udev_access.py']),
            }.get(mode, (f'systemd_{mode}', ['qemu_systemd_access.py']))
            trace = ROOT / 'tools/data' / ('qemu-' + stem.replace('_', '-') + '.txt')
            command = [sys.executable, str(script), f'--{mode}', '--replay', str(trace),
                       '--qemu', 'no-such-qemu']
            for module in [f'qemu_{stem}.py', *deps]:
                result = subprocess.run(command, cwd=tmp, text=True, capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn('同版本的 ' + module, result.stderr)
                (Path(tmp) / module).write_bytes((ROOT / 'tools' / module).read_bytes())
            result = subprocess.run(command, cwd=tmp, text=True, capture_output=True, check=True)
            self.assertIn('未启动虚拟机', result.stderr)
            for other in ('--replug', '--systemd', '--udev', '--hotplug',
                          '--lifecycle', '--multi', '--identity', '--fdseq', '--parallel', '--wait', '--sample', '--session'):
                if other == f'--{mode}':
                    continue
                result = subprocess.run(command + [other], cwd=tmp, capture_output=True)
                self.assertEqual(result.returncode, 2)


class LifecycleTests(unittest.TestCase):
    trace = ROOT / 'tools/data/qemu-systemd-lifecycle.txt'
    log = trace.read_text(encoding='utf-8')

    def test_dynamic_identifiers_and_unordered_dependencies(self):
        log = re.sub(r'pid=([1-9]\d*)', lambda m: f'pid={int(m[1]) + 100}', self.log)
        log = log.replace('seq=1 ', 'seq=8 ').replace('seq=2 ', 'seq=15 ')
        log = log.replace('254:0', '252:0').replace('virtio0', 'virtio3')
        log = re.sub(r'^(PRIMARY \S+ wants=)(.+)$', lambda m: m[1] + ' '.join(reversed(m[2].split())),
                     log, flags=re.M)
        qemu_systemd_lifecycle.verify(log)

    def test_each_event_snapshot_and_sample_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            if row.startswith('Starting '):  # Unstructured daemon message.
                continue
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_lifecycle.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        with self.assertRaises(ValueError):
            qemu_systemd_lifecycle.verify(self.log + 'Kernel panic')

    def test_failure_names_the_stage_or_missing_sample(self):
        for old, new, expected in [
            ('ready=0', 'ready=1', 'EVENT gate1 action=add ready=0'),
            ('removed device=inactive', 'removed device=active', 'STATE removed device=inactive'),
            ('runs=2', 'runs=1', 'live2 的 UNIT bound state=active runs=2'),
        ]:
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, expected):
                qemu_systemd_lifecycle.verify(self.log.replace(old, new, 1))
        missing = re.sub(r'^APP bound .* seq=2 .*$', '', self.log, flags=re.M)
        with self.assertRaisesRegex(ValueError, r'预期 APP bound pid=\d+ seq=2'):
            qemu_systemd_lifecycle.verify(missing)

    def test_ready_dependency_stop_and_sample_are_independent(self):
        for old, new in [
            ('live1 action=change', 'live1 action=add'),
            ('ready=1 dev=254:0', 'ready=1 dev=254:16'),
            ('following=sys-devices', 'following=sys-other'),
            ('.device wants=sticky.service', '.device wants=bound.service'),
            ('bound.service late.service', 'bound.service'),
            ('after=1', 'after=0'),
            ('binds=none', 'binds=dev-vda.device'),
            ('pid=0 runs=1', 'pid=1 runs=1'),
            ('seq=2 uid=', 'seq=1 uid='),
            ('groups=1100 1900', 'groups=1100'),
            ('byte=Q', 'byte='),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_lifecycle.verify(self.log.replace(old, new, 1))
        first, second = re.findall(r'APP bound pid=(\d+)', self.log)
        sticky = re.search(r'APP sticky pid=(\d+)', self.log)[1]
        for bad in [self.log.replace(f'pid={second} ', f'pid={first} '),
                    self.log.replace(f'pid={sticky} ', 'pid=9999 ', 1),
                    self.log.replace('seq=2 ', 'seq=1 ')]:
            with self.assertRaises(ValueError):
                qemu_systemd_lifecycle.verify(bad)


class MultiDiskTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-systemd-multi.txt').read_text(encoding='utf-8')

    def test_dynamic_devices_pids_and_wants_order(self):
        log = re.sub(r'pid=([1-9]\d*)', lambda m: f'pid={int(m[1]) + 30}', self.log)
        log = re.sub(r'seq=(\d+)', lambda m: f'seq={int(m[1]) * 3}', log)
        log = log.replace('254:', '252:').replace('virtio1', 'virtio7')
        log = re.sub(r'^(PRIMARY \S+ wants=)(.+)$', lambda m: m[1] + ' '.join(reversed(m[2].split())),
                     log, flags=re.M)
        qemu_systemd_multi.verify(log)

    def test_each_disk_unit_and_sample_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            if row.startswith('Starting '):
                continue
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_multi.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', LifecycleTests.log):
            with self.assertRaises(ValueError):
                qemu_systemd_multi.verify(bad)
        with self.assertRaises(ValueError):
            qemu_systemd_lifecycle.verify(self.log)

    def test_device_request_binding_and_actual_read_must_agree(self):
        for old, new in [
            ('dev=254:16', 'dev=254:0'),
            ('serial=LAB-C', 'serial=LAB-A'),
            ('reader@vdb.service path@.service', 'reader@vda.service path@.service'),
            ('path@sys-', 'path@dev-'),
            ('/virtio1/block/vdb', '/virtio0/block/vdb'),
            ('unescaped=sys/', 'unescaped=/sys/'),
            ('sys=/sys/devices/', 'sys=sys/devices/'),
            ('ordered=1', 'ordered=0'),
            ('binds=dev-vdb.device', 'binds=dev-vda.device'),
            ('allow=/dev/vdb r', 'allow=/dev/vda r'),
            ('inactive pid=0', 'inactive pid=19'),
            ('uid=1100', 'uid=0'),
            ('disk=vdb seq=2', 'disk=vda seq=1'),
            ('byte=B', 'byte=A'),
            ('byte=C', 'byte=A'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_multi.verify(self.log.replace(old, new, 1))

    def test_healthy_state_cannot_replace_fresh_sample_or_continuity(self):
        missing = re.sub(r'^APP B reader@vdb .*$', '', self.log, flags=re.M)
        with self.assertRaisesRegex(ValueError, 'APP B reader@vdb'):
            qemu_systemd_multi.verify(missing)
        b = re.search(r'APP B reader@vdb pid=(\d+)', self.log)[1]
        a, c = re.findall(r'APP (?:A|CB) reader@vda pid=(\d+)', self.log)
        before, marker, after = self.log.partition('READY remove')
        for bad in (before + marker + after.replace(f'pid={b} ', 'pid=9999 '),
                    self.log.replace(f'pid={c} ', f'pid={a} '),
                    self.log.replace('seq=3 ', 'seq=1 ')):
            with self.assertRaises(ValueError):
                qemu_systemd_multi.verify(bad)


class DiskIdentityTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-disk-identity.txt').read_text(encoding='utf-8')

    def test_numbers_are_per_boot_and_either_duplicate_claimant_may_win(self):
        before, duplicate = self.log.split('RUN identity=duplicate')
        middle, after = duplicate.split('RUN identity=missing')
        for winner in ('vda', 'vdb'):
            changed = re.sub(r'link=/dev/vd[ab]', f'link=/dev/{winner}', middle)
            changed = changed.replace('254:', '252:').replace('seq=1 ', 'seq=17 ').replace('seq=2 ', 'seq=19 ')
            qemu_disk_identity.verify(before + 'RUN identity=duplicate' + changed + 'RUN identity=missing' + after)

    def test_every_observation_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_disk_identity.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', self.log + self.log, MultiDiskTests.log):
            with self.assertRaises(ValueError):
                qemu_disk_identity.verify(bad)

    def test_serial_alias_application_and_rejection_must_agree(self):
        for old, new in [
            ('groups=1100 1900', 'groups=1100'),
            ('dev=254:16', 'dev=254:0'),
            ('seq=2 ', 'seq=1 '),
            ('action=add', 'action=change'),
            ('link=/dev/vda', 'link=/dev/vdb'),
            ('data=B3 slot=LAB-A', 'data=A3 slot=LAB-A'),
            ('slot=LAB-A gain=2 result=6', 'slot=LAB-A gain=5 result=15'),
            ('serial=none id=none', 'serial=LAB-B id=none'),
            ('serial=LAB-B id=LAB-X', 'serial=LAB-X id=LAB-X'),
            ('id=LAB-B link=none', 'id=LAB-B link=/dev/vdb'),
            ('id=LAB-X link=none devlinks=/dev/disk/by-id/virtio-LAB-B', 'id=LAB-X link=none devlinks=none'),
            ('reason=marker', 'reason=duplicate'),
            ('reason=duplicate', 'reason=link'),
            ('applied=0', 'applied=1'),
            ('rc=2', 'rc=0'),
            ('REJECT reason=missing', 'APPLY vda profile=LAB-A gain=2 result=6\nREJECT reason=missing'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_disk_identity.verify(self.log.replace(old, new, 1))

    def test_correct_total_does_not_prove_correct_assignment(self):
        before, marker, after = self.log.partition('RUN identity=ba')
        correct = 'APPLY vda profile=LAB-B gain=5 result=15\nAPPLY vdb profile=LAB-A gain=2 result=6'
        wrong = 'APPLY vda profile=LAB-A gain=2 result=6\nAPPLY vdb profile=LAB-B gain=5 result=15'
        self.assertIn(correct, after)
        with self.assertRaisesRegex(ValueError, 'ba 组预期 APPLY vda'):
            qemu_disk_identity.verify(before + marker + after.replace(correct, wrong, 1))


class FdSequenceTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-fdseq.txt').read_text(encoding='utf-8')

    def test_numbers_only_correlate_within_each_boot(self):
        first, marker, second = self.log.partition('RUN fdseq=after-open')
        # Values can exceed UINT32_MAX and need not be consecutive.
        changed = re.sub(r'(seq|expected|actual)=([12])\b',
                         lambda m: f'{m[1]}={2**40 + int(m[2])*8}', first)
        qemu_fdseq.verify(changed.replace('254:', '253:') + marker + second)

    def test_every_observation_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_fdseq.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', self.log + self.log, DiskIdentityTests.log):
            with self.assertRaises(ValueError):
                qemu_fdseq.verify(bad)

    def test_reject_misleading_success_or_wrong_failure(self):
        for old, new in [
            ('expected=1 actual=2', 'expected=1 actual=1'),
            ('RECHECK actual=2', 'RECHECK actual=1'),
            ('CONTROL data=B3', 'CONTROL data=A3'),
            ('REJECT reason=changed', 'READ offset=0 bytes=2\nREJECT reason=changed'),
            ('REJECT reason=short', 'REJECT reason=changed'),
            ('bytes=0', 'bytes=2'),
            ('offset=0 bytes=0', 'offset=2 bytes=0'),
            ('RESULT rc=2', 'RESULT rc=0'),
            ('RETRY fd=/dev/vda (deleted)', 'RETRY fd=/dev/vdb'),
            ('APPLY data=B3 gain=5 result=15', 'APPLY data=B3 gain=2 result=6'),
        ]:
            self.assertIn(old, self.log)
            with self.subTest(old=old), self.assertRaises(ValueError):
                qemu_fdseq.verify(self.log.replace(old, new, 1))
        for bad in (self.log.replace('254:16', '254:0'),
                    re.sub(r'(seq|expected|actual)=2\b', r'\g<1>=1', self.log)):
            with self.assertRaises(ValueError):
                qemu_fdseq.verify(bad)

    @unittest.skipUnless(sys.platform == 'linux' and shutil.which('gcc'), '需要 Linux 和 gcc')
    def test_regular_file_is_not_a_disk_even_with_the_right_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / 'fdseq'
            subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                            str(ROOT / 'tools/qemu_fdseq.c'), '-o', str(binary)], check=True)
            data = Path(tmp) / 'ordinary'
            data.write_bytes(b'A3')
            with data.open('rb') as source:
                run = subprocess.run([str(binary), 'guard', '1', 'LAB-A'],
                                     stdin=source, text=True, capture_output=True)
                self.assertEqual(source.tell(), 0)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, 'REJECT reason=type applied=0\n')


class ParallelUdevTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-udev-parallel.txt').read_text(encoding='utf-8')

    def test_event_numbers_can_skip_and_names_do_not_imply_event_order(self):
        # Make vdb the earlier event and associate it with A. Keep all per-device
        # observations together when exchanging the observation order.
        first, sep, last = self.log.partition('RUN parallel=later')
        first = re.sub(r'seq=(\d+)', lambda m: f'seq={int(m[1])*100}', first)
        first = re.sub(r'vd[ab]', lambda m: 'vdb' if m[0] == 'vda' else 'vda', first)
        first = re.sub(r'(?m)^((PENDING|NODE|READ) vdb .*\n)(\2 vda .*\n)', r'\3\1', first)
        qemu_udev_parallel.verify(first + sep + last)

    def test_every_observation_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_udev_parallel.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', self.log + self.log, DiskIdentityTests.log):
            with self.assertRaises(ValueError):
                qemu_udev_parallel.verify(bad)

    def test_success_at_the_end_cannot_hide_a_false_ready_signal(self):
        for old, new in [
            ('NODES rc=0', 'NODES rc=1'),
            ('gid:mode=0:600', 'gid:mode=1900:640'),
            ('APP one uid=1100', 'APP one uid=0'),
            ('Permission denied', 'No such file or directory'),
            ('serial=LAB-B', 'serial=LAB-A'),
            ('SETTLE one rc=1', 'SETTLE one rc=0'),
            ('Timed out while waiting for udev queue to empty.', 'command not found'),
            ('SETTLE both rc=0', 'SETTLE both rc=1'),
            ('data=A3', 'data=B3'),
        ]:
            self.assertIn(old, self.log)
            with self.subTest(old=old), self.assertRaises(ValueError):
                qemu_udev_parallel.verify(self.log.replace(old, new, 1))
        for bad in (self.log.replace('earlier', 'later'),
                    re.sub(r'seq=\d+', 'seq=15', self.log),
                    re.sub(r'DONE (vd.) seq=\d+', r'DONE \1 seq=999', self.log)):
            with self.assertRaises(ValueError):
                qemu_udev_parallel.verify(bad)
        # The groups have identical final bytes. Replaying the first one twice
        # under the correct headings must still fail on the first DONE.
        first, sep, _ = self.log.partition('RUN parallel=later')
        with self.assertRaisesRegex(ValueError, 'later 组预期 DONE'):
            qemu_udev_parallel.verify(first + sep + first.split('RUN parallel=earlier')[1])


class WaitForDisksTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-systemd-wait.txt').read_text(encoding='utf-8')

    def test_numbers_are_not_constants_and_wants_is_unordered(self):
        changed = re.sub(r'(\d+):start:', lambda m: f'{int(m[1])+70}:start:', self.log)
        changed = re.sub(r'uptime=(\d+\.\d+)', lambda m: f'uptime={float(m[1])+2:.2f}', changed)
        changed = changed.replace('wants=only-a.service either.service',
                                  'wants=either.service only-a.service')
        qemu_systemd_wait.verify(changed)

    def test_each_observation_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_wait.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', self.log + self.log, MultiDiskTests.log):
            with self.assertRaises(ValueError):
                qemu_systemd_wait.verify(bad)

    def test_job_timeout_and_application_timeout_are_not_interchangeable(self):
        for old, new in [
            ('device=8s', 'device=1s'),
            ('serial=LAB-B wants=either.service', 'serial=LAB-B wants=only-a.service either.service'),
            ('start:running', 'start:waiting'),
            ('state=inactive result=success pids=none', 'state=inactive result=success pids=79'),
            ('state=failed result=timeout', 'state=failed result=exit-code'),
            ('MANUAL only-a rc=0', 'MANUAL only-a rc=1'),
            ('vda=A3 vdb=B3', 'vda=A3 vdb=A3'),
            ('uid=1100', 'uid=0'),
            ('Job dev-vdb.device/start timed out.', 'Job only-a.service/start timed out.'),
        ]:
            self.assertIn(old, self.log)
            with self.subTest(old=old), self.assertRaises(ValueError):
                qemu_systemd_wait.verify(self.log.replace(old, new, 1))
        with self.assertRaises(ValueError):
            qemu_systemd_wait.verify(re.sub(r'\d+:start:waiting', '999:start:waiting', self.log, count=1))

    def test_samples_must_span_strictly_more_than_one_second(self):
        # Binary floats can make 8.05 - 7.05 slightly greater than one.
        for end in ('7.55', '8.05', '8.06'):
            log = re.sub(r'STAGE queued uptime=\S+', 'STAGE queued uptime=7.05', self.log, count=1)
            log = re.sub(r'STAGE waiting uptime=\S+', f'STAGE waiting uptime={end}', log, count=1)
            if end == '8.06':
                qemu_systemd_wait.verify(log)
            else:
                with self.subTest(end=end), self.assertRaisesRegex(ValueError, '1 秒'):
                    qemu_systemd_wait.verify(log)

    def test_unplanned_timeout_identifies_group_even_during_snapshot(self):
        head, sep, slow = self.log.partition('RUN wait=slow-app')
        for warning in ('dev-vdb.device: Job dev-vdb.device/start timed out.',
                        'either.service: start operation timed out. Terminating.'):
            bad = slow.replace('JOB either.service', warning + '\nJOB either.service', 1)
            with self.subTest(warning=warning), self.assertRaisesRegex(ValueError, 'slow-app 组.*单独重跑'):
                qemu_systemd_wait.verify(head + sep + bad)

    def test_manual_recovery_needs_a_new_pid_and_must_not_restart_healthy_reader(self):
        head, sep, retry = self.log.rpartition('STAGE recovered')
        failed, fresh = re.search(r'pids=(\d+) (\d+)', retry).groups()
        healthy = re.search(r'APP either pid=(\d+)', retry)[1]
        for old, new in [(fresh, failed), (healthy, '999')]:
            with self.assertRaises(ValueError):
                qemu_systemd_wait.verify(head + sep + retry.replace(old, new))


class SampleTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-systemd-sample.txt').read_text(encoding='utf-8')

    def test_dynamic_processes_sequences_and_binding_order(self):
        log = re.sub(r'pid=([1-9]\d*)', lambda m: f'pid={int(m[1])+50}', self.log)
        log = re.sub(r'seq=(\d+)', lambda m: f'seq={int(m[1])*3}', log)
        log = log.replace('binds=dev-vda.device dev-vdb.device', 'binds=dev-vdb.device dev-vda.device')
        qemu_systemd_sample.verify(log)

    def test_each_observation_is_required_once(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_sample.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for bad in (self.log + 'Kernel panic', self.log + self.log, MultiDiskTests.log):
            with self.assertRaises(ValueError):
                qemu_systemd_sample.verify(bad)

    def test_stop_does_not_prove_cleanup_or_freshness(self):
        for old, new in [
            ('ordered=1', 'ordered=0'),
            ('binds=dev-vda.device dev-vdb.device', 'binds=dev-vdb.device'),
            ('state=inactive pid=0', 'state=inactive pid=77'),
            ('DISCARD pending=2:B', 'DISCARD pending=1:BA'),
            ('READY reinsert', "sampler.service: Failed with result 'exit-code'.\nREADY reinsert"),
            ('stopped pending absent', 'stopped pending value=2:B verdict=partial'),
            ('stopped current value=1:BA verdict=stale', 'stopped current value=1:BA verdict=fresh'),
            ('paused current value=1:BA', 'paused current value=2:B'),
            ('completed held-fd value=1:BA', 'completed held-fd value=3:BC'),
            ('completed current value=3:BC', 'completed current value=1:BA'),
        ]:
            self.assertIn(old, self.log)
            with self.subTest(old=old), self.assertRaises(ValueError):
                qemu_systemd_sample.verify(self.log.replace(old, new, 1))

    def test_successful_last_line_cannot_hide_reused_process_or_mixed_reads(self):
        head, sep, tail = self.log.partition('READY reinsert')
        pid = re.search(r'UNIT sampler.service state=active pid=(\d+)', head)[1]
        for changed in [
            re.sub(r'pid=\d+', f'pid={pid}', tail),
            re.sub(r'seq=\d+ serial=LAB-B', 'seq=999 serial=LAB-B', tail),
            re.sub(r'seq=\d+ serial=LAB-C', 'seq=1 serial=LAB-C', tail),
            re.sub(r'disk=vdb seq=\d+', 'disk=vdb seq=999', tail),
            tail.replace('uid=1100', 'uid=0'),
            tail.replace('byte=C', 'byte=A'),
            tail.replace('READ round=3', 'READ round=2', 1),
        ]:
            self.assertNotEqual(tail, changed)
            with self.assertRaises(ValueError):
                qemu_systemd_sample.verify(head + sep + changed)


class SessionTests(unittest.TestCase):
    log = (ROOT / 'tools/data/qemu-systemd-session.txt').read_text(encoding='utf-8')
    (first, x), (second, y) = re.findall(r'APP pid=(\d+) uid=1100 INVOCATION_ID=(\w+)', log)

    def test_identifiers_vary_between_runs(self):
        log = self.log.replace(self.x, 'e1' * 16).replace(self.y, '03' * 16)
        log = re.sub(r'((?:pid|MainPID|seq|parent)=)(\d+)', lambda m: m[1] + str(int(m[2]) + 50), log)
        qemu_systemd_session.verify(log)

    def test_decisions_alone_cannot_replace_observations(self):
        rows = self.log.splitlines(keepends=True)
        for i, row in enumerate(rows):
            for copies in (0, 2):
                with self.subTest(i=i, copies=copies), self.assertRaises(ValueError):
                    qemu_systemd_session.verify(''.join(rows[:i] + [row] * copies + rows[i+1:]))
        for extra in ('Kernel panic', 'TIMEOUT collector', 'collector.service: Failed'):
            with self.assertRaises(ValueError):
                qemu_systemd_session.verify(self.log + extra)

    def test_restart_must_change_the_session_without_changing_disks(self):
        for old, new in [(self.y, self.x), (self.x, '0' * 32), (self.y, 'abcd'),
                         ('=' + self.second + ' ', '=' + self.first + ' '),
                         ('seq=2 ', 'seq=1 ')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_session.verify(self.log.replace(old, new))
        before, after = self.log.split('UNIT restart ')
        for old, new in [('seq=1 ', 'seq=3 '), ('LAB-B', 'LAB-C')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, after)
                qemu_systemd_session.verify(before + 'UNIT restart ' + after.replace(old, new))

    def test_wrong_writer_reload_or_stale_record_cannot_pass(self):
        helper = re.search(r'RELOAD pid=(\d+)', self.log)[1]
        for old, new in [
            ('uid=1100', 'uid=0'),
            ('ActiveState=active', 'ActiveState=activating'),
            ('INVOCATION_ID=' + self.x, 'INVOCATION_ID=' + self.y),
            ('InvocationID=' + self.y, 'InvocationID=' + self.x),
            ('READ pid=' + self.second, 'READ pid=' + self.first),
            ('bytes=B3', 'bytes=A3'),
            ('got=:1:', f'got={self.y}:1:'),
            (f'want={self.y}:1 got={self.x}', f'want={self.x}:1 got={self.x}'),
            (f'want={self.y}:2 got={self.y}:1', f'want={self.y}:2 got={self.y}:2'),
            ('ExecReload=absent', 'ExecReload=present'),
            (f'RELOAD pid={helper}', f'RELOAD pid={self.second}'),
            (f'RELOAD pid={helper} INVOCATION_ID={self.y}', f'RELOAD pid={helper} INVOCATION_ID={self.x}'),
            ('restarted round_only=accept', 'restarted round_only=reject'),
            ('next round_only=reject session_only=accept', 'next round_only=reject session_only=reject'),
            ('verdict=old-session', 'verdict=accept'),
            ('verdict=missing-session', 'verdict=accept'),
            ('verdict=old-round', 'verdict=accept'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_session.verify(self.log.replace(old, new, 1))

    def test_child_restart_requires_distinct_requests_and_fresh_reads(self):
        first, second = re.findall(r'WORKER pid=(\d+)', self.log)
        for old, new in [
            (f'pid={second} ', f'pid={first} '),
            (f'parent={self.second} ', f'parent={self.first} '),
            (f'parent={self.second} INVOCATION_ID={self.y}', f'parent={self.second} INVOCATION_ID={self.x}'),
            ('request=4 local=1', 'request=3 local=1'),
            ('request=4 local=1', 'request=4 local=2'),
            ('request=3 status=0', 'request=3 status=1'),
            ('file=local', 'file=current'),
            (f'READ pid={second} round=4', f'READ pid={first} round=4'),
            ('round=4 disk=vdb', 'round=3 disk=vdb'),
            ('protected round_only=reject session_only=accept verdict=old-round',
             'protected round_only=reject session_only=accept verdict=accept'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.assertIn(old, self.log)
                qemu_systemd_session.verify(self.log.replace(old, new))
