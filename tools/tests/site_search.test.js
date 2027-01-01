// Run after python3 tools/build_site.py. Uses the actual deployed JS and index.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {prepare, search} = require('../../site/search.js');
const site = path.resolve(__dirname, '../../site');
const home = fs.readFileSync(path.join(site, 'index.html'), 'utf8');
const embedded = home.match(/<script type="application\/json" id="search-data">(.*?)<\/script>/s);
const pages = prepare(embedded ? JSON.parse(embedded[1]) : require('../../site/search-index.json'));

test('搜索结果链接指向真实小节，摘要有正文', () => {
  for (const [query, page, section] of [
    ['UART ORE 队列满', 'uart-layer-loss', 'UART 的 ORE 和队列满怎么区分'],
    ['I²C最后一个字节 NACK', 'i2c-speedup-read-errors', 'I2C 最后一个字节的 NACK 是谁发的'],
    ['睡眠电流偏大', 'battery-standby-current', '电池设备待机电流过高与续航不足'],
    ['net-01 断网恢复', 'net01-offline-recovery', '零基础原理与最小实验'],
    ['RTOS 中断延迟 等锁', 'rtos-priority-inversion', 'RTOS 对照实验：分开量中断延迟和等锁时间'],
    ['DMA 共用缓存行', 'dma-cache-stale-data', 'DMA 与计数器共用缓存行会丢掉谁的写入'],
    ['QEMU 找不到 /dev/vda', 'linux-driver-no-dev-node', 'QEMU 没有 /dev/vda'],
    ['Linux sysfs 设备号', 'linux-driver-no-dev-node', 'Linux 主机实测：sysfs 有设备号，为什么 /dev 没有节点'],
    ['唤醒脉冲 平均电流', 'battery-standby-current', '唤醒脉冲和平均电流'],
    ['deferred probe pending', 'linux-driver-no-dev-node', 'deferred probe pending 与设备树匹配'],
    ['probe defer', 'linux-driver-no-dev-node', '分支判据'],
    ['Rx buffer should be placed in a nocache memory region',
      'zephyr-stm32-uart-dma-nocache', '上游现象与证据'],
  ]) {
    const [first] = search(pages, query);
    assert.ok(first?.url.startsWith('docs/problems/' + page + '.html#'), query);
    assert.equal(first.heading, section, query);
    assert.ok(first.snippet.length && first.evidence.length, query);
  }
});

test('检查每一页的搜索锚点，评测与批次日志不参加搜索', () => {
  assert.ok(fs.existsSync(path.join(site, 'eval/README.html')));
  assert.ok(!fs.readdirSync(path.join(site, 'eval')).some(name => name.startsWith('holdout')));
  for (const page of pages) {
    assert.doesNotMatch(page.url, /^(eval\/|docs\/batch-log-)/);
    const html = fs.readFileSync(path.join(site, decodeURIComponent(page.url)), 'utf8');
    for (const {id} of page.sections) {
      if (id) assert.ok(html.includes('id="' + id + '"'), page.url + '#' + id);
    }
  }
});

test('多关键词取交集，缩写按词匹配，标点按字面处理', () => {
  const sample = prepare([{
    title: '接口', url: 'x.html', aliases: ['通信'], keywords: ['总线'],
    sections: [{heading: '阶段', id: 'stage', text: 'NACK C++ core'}]
  }]);
  for (const query of ['', '   ', 'ack', 'ORE', '通信 未知', '.*', '[x]']) {
    assert.deepEqual(search(sample, query), [], query);
  }
  assert.equal(search(sample, '通信 总线 C++ nack')[0].url, 'x.html#stage');
});

test('从首页找到无板排障自测和对应实验', () => {
  const quiz = 'docs/routes/README.html#无板排障自测';
  assert.ok(home.includes('href="' + quiz + '"'));
  assert.equal(decodeURIComponent(search(pages, '无板排障自测')[0].url), quiz);
  const html = fs.readFileSync(path.join(site, quiz.split('#')[0]), 'utf8');
  const questions = [...html.matchAll(/<details>\s*<summary>[^<]+<\/summary>(.*?)<\/details>/gs)];
  assert.ok(questions.length >= 6);
  for (const [, answer] of questions) assert.match(answer, /<a href="[^"]+\.html#[^"]+">/);
  for (const [query, section] of [
    ['TPS3820', '新板上电不启动：先查电源、复位还是时钟'],
    ['OTA 校准值', '校准值能否通过确认'],
  ]) assert.equal(search(pages, query)[0]?.heading, section);
});

test('QEMU 启动问题与客体节点缺失分开定位', () => {
  for (const query of ['Waiting for root device', 'cannot use stdio by multiple character devices',
                       'Buildroot 串口登录']) {
    const [result] = search(pages, query);
    assert.equal(result?.heading, 'Buildroot 串口登录', query);
    assert.ok(result.url.startsWith('docs/routes/buildroot-qemu-linux.html#'));
  }
  assert.equal(search(pages, 'QEMU 启动')[0]?.heading, 'QEMU 两次启动实验');
  for (const query of ['Waiting for root device /dev/vda', '[  9.239500] Waiting for root device /dev/vda...']) {
    assert.equal(search(pages, query)[0]?.heading, '接了盘为什么也会等待根设备', query);
  }
  for (const query of ['Buildroot 找不到 start-qemu.sh', 'Buildroot 没有 start-qemu.sh']) {
    assert.equal(search(pages, query)[0]?.heading, 'Buildroot 找不到 start-qemu.sh 怎么排查', query);
  }
});

test('从根盘打开错误和登录前的网络超时找到独立对照', () => {
  const disk = '根盘与分区为什么有设备号却挂载失败';
  const login = 'Buildroot 有内核日志却没有登录提示怎么排查';
  for (const [query, heading] of [
    ['Buildroot 外部工具链', '用外部工具链构建 Buildroot 镜像'],
    ['Waiting for root device /dev/vdb...', disk],
    ['VFS: Cannot open root device "vda1" or unknown-block(254,1): error -6', disk],
    ['unknown-block(254,1)', disk],
    ['Waiting for interface eth0 to appear', login],
    ['Buildroot 有内核日志 没有登录提示', login],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, heading, query);
    assert.ok(first.url.startsWith('docs/routes/buildroot-qemu-linux.html#'));
  }
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-root-boot.txt'), 'utf8');
  for (const [prefix, heading] of [
    ['Kernel panic - not syncing:', disk],
    ['Starting network:', login],
    ['bochs-drm ', '图形窗口也停在早期日志怎么办'],
  ]) {
    const line = log.split('\n').find(s => s.startsWith(prefix));
    assert.ok(line, prefix);
    assert.equal(search(pages, line)[0]?.heading, heading, line);
  }
});

test('插盘后的事件、加载器原错与设备移除各自指向对应证据', () => {
  const trace = fs.readFileSync(path.join(site, 'tools/data/qemu-virtio-hotplug.txt'), 'utf8');
  const error = trace.split('\n').find(s => s.startsWith('modprobe:'));
  assert.ok(error);
  for (const [query, section] of [
    ['mdev 热插拔后没有 /dev/vda', 'mdev 热插拔后没有 /dev/vda'],
    ['mdev -s 热插拔', 'mdev -s 和 mdev -d 如何处理热插拔'],
    ['/proc/sys/kernel/hotplug 不存在', 'mdev -s 和 mdev -d 如何处理热插拔'],
    ['mdev 自动加载失败', 'mdev 自动加载失败怎么排查'],
    [error, 'modules.dep 不存在和查不到模块有什么区别'],
    ['拔掉设备 模块还在', '拔掉设备后模块还在，重插成功说明什么'],
    ['QEMU 热插拔', 'QEMU 热插拔与 mdev 实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('节点缺失、权限被拒与重载规则指向不同的核对步骤', () => {
  const trace = fs.readFileSync(path.join(site, 'tools/data/qemu-udev-access.txt'), 'utf8');
  const denied = [...new Set(trace.split('\n').filter(line => line.endsWith('Permission denied')))];
  assert.equal(denied.length, 2);
  const access = '设备节点存在却打不开，为什么 /dev/vda 报 Permission denied';
  for (const [query, section] of [
    ...denied.map(line => [line, access]),
    ['设备节点存在 但打不开', access],
    ['/dev/vda Permission denied', access],
    ['udev 规则不生效', 'udev 规则不生效，重载后还缺什么'],
    ['udevadm control --reload', 'udev 规则不生效，重载后还缺什么'],
    ['用户已加组 还是没权限', '用户已加组，旧进程为什么还是没权限'],
    ['nodev 挂载', '组和权限都对，为什么 nodev 挂载仍报 Permission denied'],
    ['nodev Permission denied', '组和权限都对，为什么 nodev 挂载仍报 Permission denied'],
    ['QEMU udev', 'QEMU udev 权限实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('内核行首时间不影响搜索，报错内数字仍用于匹配', () => {
  const warning = 'platform kb-keys: deferred probe pending: gpio-keys: failed to get gpio';
  const [first] = search(pages, warning);
  assert.equal(first.heading, '从内核警告回到设备');
  assert.equal(search(pages, '[   13.267451] ' + warning)[0]?.url, first.url);
  assert.deepEqual(search(pages, '[   13.267451] ' + warning + ' 9876543210123'), []);
  assert.equal(search(pages, 'ARM64 设备树 GPIO')[0]?.heading, 'ARM64 设备树与 GPIO 按键实验');
});

test('从按键加载报错、节点与键码定位到各自的检查步骤', () => {
  for (const [query, expected] of [
    ['modprobe: module of:Ngpio-keysT(null)Ckb,wrong-key not found in modules.dep',
      'gpio-keys 手动加载成功但自动加载失败'],
    ['gpio-keys 手动加载成功 自动加载失败', 'gpio-keys 手动加载成功但自动加载失败'],
    ['gpio-keys 已绑定 /dev/input/event0', 'gpio-keys 已绑定却没有 /dev/input/event0'],
    ['evdev 事件节点', 'gpio-keys 已绑定却没有 /dev/input/event0'],
    ['KEY_POWER KEY_VOLUMEUP', '有事件节点，为什么收不到电源键'],
  ]) {
    const [result] = search(pages, query);
    assert.equal(result?.heading, expected, query);
    assert.ok(result.url.startsWith('docs/problems/linux-driver-no-dev-node.html#'));
  }
  assert.ok(fs.readFileSync(path.join(site, 'tools/data/qemu-gpio-events.txt'), 'utf8')
    .includes('EVENT 1 116 0'));
});

test('设备路径约束落点，数字后缀、目录层级和内核省略号可区分', () => {
  const sample = prepare([{
    title: '系统', url: 'x.html', aliases: [], keywords: [],
    sections: [
      {heading: '启动 找不到', id: 'other', text: '启动时找不到 /dev/input/event10 或 /tmp/dev/vda1'},
      {heading: '按键', id: 'input', text: '/dev/input/event1'},
      {heading: '磁盘', id: 'disk', text: 'Waiting for root device /dev/vda1...'},
    ],
  }]);
  assert.equal(search(sample, '启动 找不到 /dev/input/event1')[0]?.heading, '按键');
  assert.equal(search(sample, '启动 找不到 /dev/vda1')[0]?.heading, '磁盘');
  assert.equal(search(sample, '/dev/vda1...')[0]?.heading, '磁盘');
  for (const q of ['/dev/input/event', '/dev/vda', '/dev/input', '/dev/input/event11']) {
    assert.deepEqual(search(sample, q), [], q);
  }
});

test('从服务报错、设备策略和主进程状态分别找到排查步骤', () => {
  const trace = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-access.txt'), 'utf8');
  const errors = [...new Set(trace.split('\n').filter(line => line.startsWith('dd:')))];
  assert.equal(errors.length, 2);
  const service = 'systemd 服务找不到设备，终端却能看到';
  for (const [query, section] of [
    ...errors.map(line => [line, service]),
    ['systemd 服务找不到设备', service],
    ['systemd 服务读不了设备', service],
    ['/dev/vda Operation not permitted', service],
    ['DevicePolicy=closed', 'DevicePolicy=auto 时 DeviceAllow 怎么影响设备读取'],
    ['DeviceAllow', 'DevicePolicy=auto 时 DeviceAllow 怎么影响设备读取'],
    ['PrivateDevices=yes', 'PrivateDevices=yes 时设备节点去了哪里'],
    ['MainPID=0', '服务显示 active，为什么 MainPID=0'],
    ['QEMU systemd', 'QEMU systemd 服务实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
  const other = prepare([{title: '服务状态', url: 'test', aliases: [], keywords: [],
    sections: [{heading: '相似字段', text: 'MainPID=01 NonMainPID=0 MainPID=0.5'}]}]);
  assert.equal(search(other, 'MainPID=0').length, 0);
});

test('重插时区分实例、空读和服务设备策略', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-replug.txt'), 'utf8');
  const refused = log.split('\n').find(line => line.endsWith('Operation not permitted'));
  assert.ok(refused);
  for (const [query, section] of [
    ['QEMU 重插', 'QEMU 重插实验'],
    ['设备重插后服务读不到数据', '设备重插后服务读不到数据'],
    ['设备重插后重新打开', '设备重插后服务读不到数据'],
    ['重插后 vda 变成 vdb', '重插后 vda 变成 vdb，怎么用 diskseq 核对'],
    ['diskseq', '重插后 vda 变成 vdb，怎么用 diskseq 核对'],
    ['旧文件描述符', '旧文件描述符为什么读到 0 字节'],
    ['rc=0 bytes=0', '旧文件描述符为什么读到 0 字节'],
    [refused, '设备别名没变，为什么 DeviceAllow 仍然拒绝'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
  const other = prepare([{title: '结果', url: 'test', aliases: [], keywords: [],
    sections: [{heading: '相似字段', text: 'rc=01 bytes=0'}]}]);
  assert.equal(search(other, 'rc=0 bytes=0').length, 0);
});

test('设备就绪、设备单元和服务启停分别定位到对应观测', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-lifecycle.txt'), 'utf8');
  assert.match(log, /^EVENT gate1 action=add ready=0 /m);
  assert.match(log, /^APP bound pid=\d+ seq=2 .* byte=Q$/m);
  for (const [query, section] of [
    ['拔掉设备后服务还在运行', '拔掉设备后服务还在运行，重插后服务没有重新启动'],
    ['重插后服务没有重新启动', '拔掉设备后服务还在运行，重插后服务没有重新启动'],
    ['SYSTEMD_WANTS', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'],
    ['Wants 为空', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'],
    ['Following', 'SYSTEMD_WANTS 已设置，为什么设备单元的 Wants 为空'],
    ['SYSTEMD_READY=0', 'SYSTEMD_READY=0 时节点已经出现，服务为什么没启动'],
    ['BindsTo', 'BindsTo 和 After 为什么要一起看'],
    ['BindsTo=dev-vda.device', 'BindsTo 和 After 为什么要一起看'],
    ['QEMU 服务自动启停', 'QEMU 服务自动启停实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('双盘服务保留实例名、说明符大小写和模板边界', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-multi.txt'), 'utf8');
  assert.match(log, /^APP B reader@vdb .* byte=B$/m);
  for (const [query, section] of [
    ['插入第二个设备只启动一个服务', '插入第二个设备只启动一个服务'],
    ['两台设备只启动一个服务', '插入第二个设备只启动一个服务'],
    ['拔掉一个设备另一个服务也停了', '拔掉一个设备另一个服务也停了'],
    ['systemd 多设备', 'systemd 多设备如何使用模板服务'],
    ['模板服务', 'systemd 多设备如何使用模板服务'],
    ['reader@vdb.service', 'systemd 多设备如何使用模板服务'],
    ['reader@%k.service', 'systemd 多设备如何使用模板服务'],
    ['path@.service', 'systemd 多设备如何使用模板服务'],
    ['reader@.service', '%k 和 %i 在哪一步替换'],
    ['dev-vdb.device', '拔掉一个设备另一个服务也停了'],
    ['reader@vda.service', '拔掉一个设备另一个服务也停了'],
    ['%k 和 %i', '%k 和 %i 在哪一步替换'],
    ['%i 和 %I', '模板里的 %i 和 %I 能直接当路径吗'],
    ['QEMU 双盘', 'QEMU 双盘实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
  const other = prepare([{title: '参数', url: 'test', aliases: [], keywords: [],
    sections: [{heading: '测试', text: '%%i %index %I I/O 和 backup-reader@vdb.service reader@vdb.service.bak'}]}]);
  for (const query of ['%i', '%i 和 %I', 'reader@vdb.service']) {
    assert.equal(search(other, query).length, 0, query);
  }
});

test('交换盘序后能从原始拒用记录和别名定位到配置核对步骤', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-disk-identity.txt'), 'utf8');
  const rejected = log.split('\n').find(line => line.startsWith('REJECT reason=duplicate '));
  assert.ok(rejected);
  for (const [query, section] of [
    ['交换接入顺序后读错配置', '交换接入顺序后读错配置'],
    ['盘符变了配置跟着错了', '盘符变了配置跟着错了，先查什么'],
    ['磁盘序列号重复', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'],
    ['设备序列号为空', '设备序列号为空，还是 ID_SERIAL 被规则改写了'],
    ['/dev/disk/by-id', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'],
    ['/dev/disk/by-id/virtio-LAB-A', '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'],
    ['ID_SERIAL=LAB-X', '设备序列号为空，还是 ID_SERIAL 被规则改写了'],
    [rejected, '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'],
    ['DEVLINKS', '盘符变了配置跟着错了，先查什么'],
    ['QEMU 设备身份', 'QEMU 设备身份实验'],
    ['交换两块盘的接入顺序', '交换两块盘的接入顺序，验证配置选择'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
  const reasons = [...log.matchAll(/^REJECT reason=(\w+) applied=0$/gm)].map(m => m[1]);
  assert.equal(new Set(reasons).size, 6);
  for (const reason of reasons) {
    const [first] = search(pages, 'REJECT reason=' + reason);
    assert.equal(first?.heading, ['duplicate', 'marker'].includes(reason)
      ? '磁盘序列号重复，为什么 /dev/disk/by-id 仍有链接'
      : '设备序列号为空，还是 ID_SERIAL 被规则改写了', reason);
  }
  const other = prepare([{title: '标识', url: 'test', aliases: [], keywords: [],
    sections: [{heading: '设备', text: 'ID_SERIAL=LAB-X1 ID_SERIAL=LAB-X-2 ID_SERIAL=LAB-X.old'}]}]);
  assert.equal(search(other, 'ID_SERIAL=LAB-X').length, 0);
});

test('换盘时从现象、实际返回长度和拒用记录分别定位到两种失败', () => {
  for (const name of ['qemu_fdseq.py', 'qemu_fdseq.c', 'qemu_virtio_lab.py', 'data/qemu-fdseq.txt']) {
    assert.deepEqual(fs.readFileSync(path.join(site, 'tools', name)),
      fs.readFileSync(path.join(site, '..', 'tools', name)), name);
  }
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-fdseq.txt'), 'utf8');
  const [changed, short] = log.split('\n').filter(line => line.startsWith('REJECT '));
  const guard = '打开设备后如何确认是同一块盘，用 BLKGETDISKSEQ 核对';
  for (const [query, section] of [
    ['核对身份后换盘', '核对身份后换盘，设备号没变却读错盘'],
    ['设备号没变却读错盘', '核对身份后换盘，设备号没变却读错盘'],
    ['打开设备后如何确认是同一块盘', guard],
    ['BLKGETDISKSEQ', guard],
    [changed, guard],
    [short, '换盘后读到零字节'],
    ['READ offset=0 bytes=0', '换盘后读到零字节'],
    ['换盘后读到零字节', '换盘后读到零字节'],
    ['QEMU 换盘', 'QEMU 换盘实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('两个事件重叠时区分节点出现、按设备等待和队列超时', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-udev-parallel.txt'), 'utf8');
  const timeouts = log.split('\n').filter(line => line.startsWith('SETTLE one rc=1 '));
  assert.equal(timeouts.length, 2);
  const order = '两块盘同时插入，为什么后插的设备先就绪';
  const wait = 'udevadm wait 和 udevadm settle 分别等什么';
  for (const [query, section] of [
    ['两块盘同时插入', order],
    ['后插的设备先就绪', order],
    ['设备节点有了但 udev 还没处理完', '设备节点有了但 udev 还没处理完，如何取证'],
    ['udevadm wait', wait],
    ['udevadm settle', wait],
    ['--initialized=no', wait],
    [timeouts[0].slice('SETTLE one rc=1 '.length), wait],
    ['SETTLE one rc=1', wait],
    ['QEMU 并发', 'QEMU 并发实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('双盘服务能从设备作业和程序自身的超时警告找到两种计时规则', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-wait.txt'), 'utf8');
  const messages = log.split('\n').filter(line => line.includes('timed out.'));
  assert.equal(messages.length, 2);
  const jobs = '服务一直等设备，先看 systemctl list-jobs';
  const limits = 'JobTimeoutSec 和 TimeoutStartSec 分别从何时计时';
  for (const [query, section] of [
    ['第二块盘晚到服务没启动', '服务等待两块盘，第二块盘晚到服务没启动'],
    ['服务等待两块盘', '服务等待两块盘，第二块盘晚到服务没启动'],
    ...['服务一直等设备', 'systemctl list-jobs', 'JobTimeoutUSec', 'JobRunningTimeoutUSec',
        'TimeoutStartUSec'].map(q => [q, jobs]),
    ...['JobTimeoutSec', 'JobRunningTimeoutSec', 'TimeoutStartSec', 'Timed out waiting for device',
        'Dependency failed for', ...messages].map(q => [q, limits]),
    ['服务等设备超时', '服务等设备超时，为什么作业限时显示 infinity'],
    ['DefaultDeviceTimeoutSec', '服务等设备超时，为什么作业限时显示 infinity'],
    ['设备到齐后怎样恢复服务', '设备到齐后怎样恢复服务'],
    ['QEMU 等待设备', 'QEMU 等待设备实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('采样中断时区分半条结果、完整旧值和替换前打开的描述符', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-sample.txt'), 'utf8');
  const stopped = log.split('\n').filter(row => /^VIEW stopped (direct|current) /.test(row));
  const held = log.split('\n').find(row => row.startsWith('VIEW completed held-fd '));
  assert.equal(stopped.length, 2);
  assert.ok(held);
  const interrupted = '采样途中拔盘，服务停止后还留下半条数据';
  const discard = '两块盘采样只读到一半，怎样丢弃不完整样本';
  const previous = '文件已替换，为什么仍读到旧样本';
  for (const [query, section] of [
    ['采样途中拔盘', interrupted], ['服务停止后还留下半条数据', interrupted],
    ...['两块盘采样只读到一半', '怎样丢弃不完整样本', 'ExecStopPost', ...stopped].map(q => [q, discard]),
    ['设备重插后如何恢复采样', '设备重插后如何恢复采样'],
    ['sampler.service', '设备重插后如何恢复采样'],
    ['为什么仍读到旧样本', previous], [held, previous],
    ['QEMU 采样', 'QEMU 采样实验'],
  ]) {
    const [first] = search(pages, query);
    assert.equal(first?.heading, section, query);
    assert.ok(first.snippet.length, query);
  }
});

test('相同读数下按服务会话、重载和子进程请求号定位旧样本', () => {
  const log = fs.readFileSync(path.join(site, 'tools/data/qemu-systemd-session.txt'), 'utf8');
  const decision = stage => {
    const row = log.split('\n').find(line => line.startsWith('DECISION ' + stage + ' '));
    assert.ok(row, stage);
    return row;
  };
  const session = '采集进程重启后读到旧样本';
  const restart = '服务重启后读到旧数据，先核对 InvocationID';
  const reload = 'systemctl reload 和 restart 有何区别';
  const next = '同一会话里读到上一轮结果';
  const worker = '主进程没重启，子进程重启后序号重复';
  for (const [section, queries] of [
    [session, [session, '轮次从 1 重新计数']],
    [restart, ['服务重启后读到旧数据', 'InvocationID', 'INVOCATION_ID', decision('restarted'), decision('stripped')]],
    [reload, ['systemctl restart', 'systemctl reload', 'systemctl daemon-reload', 'ExecReload']],
    [next, [next, decision('next')]],
    [worker, ['子进程重启后序号重复', decision('collision'), decision('protected')]],
    ['QEMU 会话实验', ['QEMU 会话']],
  ]) {
    for (const query of queries) {
      const [first] = search(pages, query);
      assert.equal(first?.heading, section, query);
      assert.ok(first.snippet.length, query);
    }
  }
});

test('并行采样按完成顺序、锁对象和无效请求定位主机对照', () => {
  const problem = '并行采样时旧数据覆盖新数据';
  const split = '采样序号倒退，先检查再替换为什么还会回退';
  const lock = 'flock 加在结果文件上为什么失效';
  const invalid = '新请求失败后还能发布旧结果吗';
  for (const [section, queries] of [
    [problem, [problem, '旧结果覆盖新结果', '晚完成的请求覆盖了新样本']],
    [split, ['采样序号倒退', '先检查再替换为什么还会回退', 'os.replace',
             'STEP request=9 split=9 seen=10 action=stale current=10']],
    [lock, ['flock', 'LOCK_NB', 'publish.lock',
            'LOCK target=current before=blocked same_inode=0 after=acquired released=acquired']],
    [invalid, [invalid, 'CHECK request=10 seen=8 action=invalid current=8',
               'CHECK request=9 seen=9 action=duplicate current=9']],
    ['写者异常退出，没收到确认能直接重试吗', [
      '写者退出后锁还在吗', '没收到确认能直接重试吗',
      'EXIT point=before code=23 lock=acquired pending=1 seen=8 retry=publish current=9',
      'EXIT point=after code=23 lock=acquired pending=0 seen=9 retry=duplicate current=9',
    ]],
  ]) {
    for (const query of queries) {
      const [first] = search(pages, query);
      assert.equal(first?.heading, section, query);
      assert.ok(first.url.startsWith('docs/problems/linux-driver-no-dev-node.html#'), query);
      assert.ok(first.snippet.length, query);
    }
  }
});
