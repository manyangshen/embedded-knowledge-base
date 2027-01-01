#!/usr/bin/env python3
"""Linux 主机实验。用两个写者控制采样提交顺序，文件和锁只放在临时目录内。"""
from contextlib import contextmanager
import multiprocessing
import os
from pathlib import Path
import re
import sys
import tempfile

if sys.platform == 'linux':
    import fcntl


def sample(number):
    return f'Y:{number}:A3B3\n'


def number_in(path):
    # 单一已知会话，两个固定读数。缺字段、跨会话或半条记录都不能猜成 0。
    match = re.fullmatch(rb'Y:([1-9][0-9]*):A3B3\n', path.read_bytes())
    if not match:
        raise ValueError('无法确认会话、请求号或完整读数')
    return int(match[1])


@contextmanager
def publish_lock(root):
    # 每个写者独立打开同一个锁文件。退出时关闭，整个实验期间不删除或替换它。
    with (root / 'publish.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def publish(root, candidate, expected, *, replace=os.replace):
    """写者独占候选文件。锁内重新打开当前结果，只允许同一会话的请求号前进。"""
    current = root / 'current'
    with publish_lock(root):
        previous = number_in(current)
        try:
            request = number_in(candidate)
        except ValueError:
            return previous, 'invalid'
        if request != expected:
            return previous, 'mismatch'
        if request <= previous:
            return previous, 'duplicate' if request == previous else 'stale'
        replace(candidate, current)
        return previous, 'publish'


def receive(pipe):
    if not pipe.poll(15):
        raise TimeoutError('等待实验进程超时')
    return pipe.recv()


def writer(root, request, pipe):
    with pipe:
        early = root / f'early.{request}'
        candidate = root / f'candidate.{request}'
        for path in (early, candidate):
            path.write_text(sample(request), encoding='ascii')
        # 反例。检查和替换分别持锁，但两次持锁之间有空隙。
        with publish_lock(root):
            snapshot = number_in(root / 'split')
            approved = number_in(early) > snapshot
        pipe.send((os.getpid(), snapshot, approved))
        if receive(pipe) != request:
            raise ValueError('放行信号与请求不符')
        with publish_lock(root):
            if approved:
                os.replace(early, root / 'split')
        pipe.send(publish(root, candidate, request))


@contextmanager
def paused_writer(root, request):
    ctx = multiprocessing.get_context('spawn')
    parent, child = ctx.Pipe()
    process = ctx.Process(target=writer, args=(root, request, child))
    process.start()
    child.close()
    try:
        pid, snapshot, approved = receive(parent)
        if pid != process.pid or snapshot != 8 or not approved:
            raise RuntimeError('两个写者必须先看到同一条初始记录并通过预检')
        print(f'READY request={request} pid={pid} snapshot={snapshot}')
        yield parent
        process.join(15)
        if process.exitcode != 0:
            raise RuntimeError(f'请求 {request} 的写者未正常退出')
    finally:
        parent.close()
        if process.is_alive():
            process.terminate()
        process.join()


def run_order(order):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ('split', 'current'):
            (root / name).write_text(sample(8), encoding='ascii')
        print(f'ORDER {order[0]} then {order[1]}')
        with paused_writer(root, 9) as first, paused_writer(root, 10) as second:
            pipes = {9: first, 10: second}
            previous = 8
            for request in order:
                pipes[request].send(request)
                seen, action = receive(pipes[request])
                split = number_in(root / 'split')
                current = number_in(root / 'current')
                print(f'STEP request={request} split={split} seen={seen} action={action} current={current}')
                expected = 'publish' if request > previous else 'stale'
                if (split, seen, action, current) != (request, previous, expected, max(previous, request)):
                    raise RuntimeError('文件读回或发布判据与指定顺序不符')
                previous = current


def missing_number():
    """分配了 10 不代表已经发布 10。独立验证同一组候选的拒用和恢复。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        current = root / 'current'
        current.write_text(sample(8), encoding='ascii')
        for request, record, expected in [
            (10, 'Y::A3B3\n', ('invalid', 8)),
            (9, sample(9), ('publish', 9)),
            (9, sample(9), ('duplicate', 9)),
        ]:
            candidate = root / f'candidate.{request}'
            candidate.write_text(record, encoding='ascii')
            seen, action = publish(root, candidate, request)
            actual = number_in(current)
            print(f'CHECK request={request} seen={seen} action={action} current={actual}')
            if (action, actual) != expected:
                raise RuntimeError('缺号或重复请求的处理不符')


def try_lock(path):
    with path.open('a') as other:
        try:
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 'blocked'
        return 'acquired'


def lock_probe(name):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        current, target = root / 'current', root / name
        current.write_text(sample(8), encoding='ascii')
        with target.open('a') as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            before = try_lock(target)
            pending = root / 'pending'
            pending.write_text(sample(9), encoding='ascii')
            os.replace(pending, current)
            same = os.path.samestat(os.fstat(held.fileno()), target.stat())
            after = try_lock(target)
        released = try_lock(target)
        print(f'LOCK target={name} before={before} same_inode={int(same)} after={after} released={released}')
        return before, same, after, released


def exit_writer(root, point):
    # 仅在实验子进程中退出，不执行 Python 清理或向父进程确认。
    def interrupt(src, dst):
        if point == 'after':
            os.replace(src, dst)
        if try_lock(root / 'publish.lock') != 'blocked':
            raise RuntimeError('没有在持锁期间中断')
        os._exit(23)

    publish(root, root / 'pending', 9, replace=interrupt)


def lost_ack(point):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        current, pending = root / 'current', root / 'pending'
        current.write_text(sample(8), encoding='ascii')
        pending.write_text(sample(9), encoding='ascii')
        worker = multiprocessing.get_context('spawn').Process(target=exit_writer, args=(root, point))
        worker.start()
        worker.join(15)
        if worker.is_alive():
            worker.terminate()
            worker.join()
            raise TimeoutError('等待中断实验超时')
        lock = try_lock(root / 'publish.lock')
        if worker.exitcode != 23 or lock != 'acquired':
            raise RuntimeError('写者未在指定位置退出或锁仍被占用')
        # 重发同一请求的相同结果，不信任或重用遗留的临时文件。
        remains = pending.exists()
        retry = root / 'retry'
        retry.write_text(sample(9), encoding='ascii')
        seen, action = publish(root, retry, 9)
        actual = number_in(current)
        print(f'EXIT point={point} code={worker.exitcode} lock={lock} pending={int(remains)} '
              f'seen={seen} retry={action} current={actual}')
        expected = (True, 8, 'publish') if point == 'before' else (False, 9, 'duplicate')
        if (remains, seen, action) != expected or actual != 9:
            raise RuntimeError('写者退出后读回或重复请求的处理不符')


def main():
    if sys.platform != 'linux':
        sys.exit('本实验需要 Linux 和支持 flock 的本地文件系统')
    run_order((9, 10))
    run_order((10, 9))
    missing_number()
    if lock_probe('current') != ('blocked', False, 'acquired', 'acquired'):
        raise RuntimeError('结果文件的替换对照不符')
    if lock_probe('publish.lock') != ('blocked', True, 'blocked', 'acquired'):
        raise RuntimeError('独立锁文件未能维持互斥')
    lost_ack('before')
    lost_ack('after')


if __name__ == '__main__':
    main()
