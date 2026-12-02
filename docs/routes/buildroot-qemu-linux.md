# 无板入门：Buildroot + QEMU Linux

目标是在 Linux 主机上生成一个 x86-64 最小 Linux 系统并用 QEMU 启动，在虚拟串口登录和运行命令。Buildroot 组织工具链、内核及根文件系统构建；QEMU 模拟目标机器。以下选择固定的 Buildroot 2024.02.11 和 `qemu_x86_64_defconfig`，用于可复现的入门演示，不代表最新版本或安全维护建议。

**验证状态：**仅下方主机检查实际运行。下载、安装依赖、配置、构建、QEMU 启动和登录均**未实际执行或验证**；预期输出只是成功时应观察的例子，不是实测记录。缺少 QEMU 及多项构建依赖时不能在本机直接照后续步骤跑通。无需实体开发板，也不能以此代替板级验证。

## 0. 检查主机与依赖（本机实测）

在普通用户终端运行，`command -v` 查找程序，版本命令检查工具链，`df` 检查剩余空间；输出会因机器而异。2026-12-02 在本仓库主机执行：

```text
$ uname -m
x86_64
$ gcc --version | head -n 1
gcc (Debian 14.2.0-19) 14.2.0
$ g++ --version | head -n 1
g++ (Debian 14.2.0-19) 14.2.0
$ make --version | head -n 1
GNU Make 4.4.1
$ git --version | head -n 1
git version 2.47.3
$ command -v qemu-system-x86_64
（无输出；未找到）
$ df -h .
（可用空间 16G）
```

另查 `command -v`：`g++` 为 `/usr/bin/g++`、`file` 为 `/usr/bin/file`；`cpio`、`rsync`、`bc`、`wget` 均未找到。以上结果不代表其余所有依赖齐全。构建需联网下载源码、数 GB 空间及较长时间；预留空间因配置和缓存而变。完整系统要求以[官方手册](https://buildroot.org/downloads/manual/manual.html#requirement)及所用版本源码为准。

## 1. 准备软件（未执行）

以下是 Debian/Ubuntu 家族示例，包名随发行版变化；`sudo` 会修改本机软件包，需有管理员权限和网络。在自己的环境中按需执行：

```sh
sudo apt-get update
sudo apt-get install build-essential git wget cpio rsync bc file unzip \
  python3 perl patch gzip bzip2 tar sed diffutils findutils gawk \
  libncurses-dev qemu-system-x86
qemu-system-x86_64 --version
```

作用：安装编译、下载、归档和 QEMU 工具；`libncurses-dev` 用于可选的配置界面。预期版本命令打印 QEMU 版本；如果包找不到，查发行版的软件仓库和官方依赖清单，不要把主机 GCC 当成目标交叉工具链。代理、证书、磁盘配额或下载限制也可能阻断构建。

## 2. 获取固定源码（未执行）

在有足够空间的工作目录执行；克隆会创建 `buildroot` 目录，若已有同名目录先选空目录：

```sh
git clone --branch 2024.02.11 --depth 1 https://gitlab.com/buildroot.org/buildroot.git buildroot
cd buildroot
git describe --tags --always
```

作用：取得固定版本，避免随上游分支变化；预期最后显示 `2024.02.11` 或该版本提交标识。失败时检查网络、证书和标签；记录 `git rev-parse HEAD` 以便别人复现。

## 3. 加载配置并构建（未执行）

以下命令均在 `buildroot` 目录：

```sh
make qemu_x86_64_defconfig
make
ls -lh output/images/
```

第一条加载 QEMU x86-64 的现成配置；`make` 下载源码并构建目标工具链、内核和根文件系统。预期构建成功退出码为 0，`output/images/` 出现 `bzImage` 和 `rootfs.ext2`；名称或启动参数应以该版本的 `board/qemu/x86_64/readme.txt` 为准。如果下载失败，保留首次报错并检查网络或镜像；如果依赖缺失，按报错和手册安装后重试；磁盘不足先扩容。未成功前不要继续启动。默认配置够入门；想查看配置可运行 `make menuconfig`，修改后需要重新构建，可能改变下述镜像和参数。

## 4. 启动与登录（未执行）

仍在 `buildroot` 目录，确认该版本的 `board/qemu/x86_64/readme.txt` 中的 QEMU 参数并以其为准；下列命令是对应内核与 virtio 根盘的入门示例：

```sh
qemu-system-x86_64 -M pc -m 256 -kernel output/images/bzImage \
  -drive file=output/images/rootfs.ext2,if=virtio,format=raw \
  -append 'rootwait root=/dev/vda console=ttyS0' -nographic
```

作用：加载内核、将根文件系统接成虚拟磁盘并把串口输出接到终端。预期看到 Linux 启动日志和 `buildroot login:`；输入 `root` 登录（默认配置通常无密码，以所用配置为准），提示符后运行：

```sh
uname -a
cat /etc/os-release
ls /dev
```

预期分别显示目标内核信息、系统标识和设备节点；这些命令在 **QEMU 内**执行。退出可先在客体执行 `poweroff`，如需强制退出，使用 QEMU `-nographic` 的 `Ctrl-a`、再按 `x`。QEMU 未找到时先安装；黑屏先核对 `console=ttyS0` 与启动方式；`can't open root device` 或 kernel panic 时核对镜像路径、虚拟磁盘、`root=/dev/vda` 与内核驱动；一直无登录提示时保存完整启动日志和配置。可延伸到[启动日志诊断脚本](../problems/linux_boot_log_diag.py)与[设备节点问题分支](../problems/linux-driver-no-dev-node.md#分支判据)，但它们不证明启动成功。

## 5. 保存证据（未执行）

记录主机系统、QEMU 与 GCC 版本、Buildroot 提交、`.config`、各命令退出码、构建完整日志和启动日志；登录后保存三条命令输出。重跑使用相同版本与配置；首次失败和修复后结果分别记录。虚拟 x86 的成功不能推断其他架构、真实外设或目标板可用。
