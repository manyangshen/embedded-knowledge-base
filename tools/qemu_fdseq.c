// Guest only. stdin is a duplicate of the read-only descriptor held by PID 1.
#define _GNU_SOURCE
#include <errno.h>
#include <linux/fs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

static int reject(const char *reason)
{
    printf("REJECT reason=%s applied=0\n", reason);
    return 2;
}

static int io_error(const char *operation)
{
    perror(operation);
    return reject(operation);
}

int main(int argc, char **argv)
{
    const int fd = STDIN_FILENO;
    struct stat st;
    __u64 seq;
    char data[2];
    ssize_t n;

    if (argc != 4 || (strcmp(argv[1], "guard") && strcmp(argv[1], "control")) ||
        (strcmp(argv[3], "LAB-A") && strcmp(argv[3], "LAB-B")) ||
        strspn(argv[2], "0123456789") != strlen(argv[2]))
        return 1;
    errno = 0;
    __u64 expected = strtoull(argv[2], NULL, 10);
    if (errno || !expected)
        return 1;
    int guard = !strcmp(argv[1], "guard");
    int gain = argv[3][4] == 'A' ? 2 : 5;
    if (fstat(fd, &st))
        return io_error("fstat");
    if (!S_ISBLK(st.st_mode))
        return reject("type");
    if (ioctl(fd, BLKGETDISKSEQ, &seq))
        return io_error("ioctl");
    printf("FD %s dev=%u:%u expected=%llu actual=%llu profile=%s\n",
           argv[1], major(st.st_rdev), minor(st.st_rdev), expected, seq, argv[3]);
    // Only the deliberately wrong control ignores a changed sequence and marker.
    if (guard && seq != expected)
        return reject("changed");
    do {
        n = pread(fd, data, sizeof data, 0);
    } while (n < 0 && errno == EINTR);
    if (n < 0)
        return io_error("pread");
    printf("READ offset=0 bytes=%zd\n", n);
    if (n != sizeof data)
        return reject("short");
    if ((data[0] != 'A' && data[0] != 'B') || data[1] < '0' || data[1] > '9')
        return reject("format");
    if (guard) {
        if (ioctl(fd, BLKGETDISKSEQ, &seq))
            return io_error("ioctl");
        printf("RECHECK actual=%llu\n", seq);
        if (seq != expected)
            return reject("changed");
        if (argv[3][4] != data[0])
            return reject("marker");
    }
    printf("%s data=%c%c gain=%d result=%d\n", guard ? "APPLY" : "CONTROL",
           data[0], data[1], gain, gain * (data[1] - '0'));
    return 0;
}
