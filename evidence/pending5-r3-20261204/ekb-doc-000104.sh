#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

work_dir=$(mktemp -d)
trap 'rm -rf -- "$work_dir"' EXIT
cd "$work_dir"

cat > main.c <<'EOF'
#include <stdio.h>

int foo(void);

int main(void)
{
    int result = foo();
    printf("foo() = %d\n", result);
    return result != 42;
}
EOF

cat > foo.c <<'EOF'
int foo(void)
{
    return 42;
}
EOF

cat > Makefile <<'EOF'
CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror

example: main.o foo.o
	$(CC) $^ -o $@
EOF

PS4='+ '
set -x
make -n example
test ! -e main.o
test ! -e foo.o
test ! -e example
make example
./example

link_exit=0
gcc main.o -o missing-foo > missing-foo.txt 2>&1 || link_exit=$?
cat missing-foo.txt
printf 'missing foo.o: gcc exit=%d\n' "$link_exit"
test "$link_exit" -eq 1
test ! -e missing-foo
rg -Fq 'undefined reference to `foo' missing-foo.txt
