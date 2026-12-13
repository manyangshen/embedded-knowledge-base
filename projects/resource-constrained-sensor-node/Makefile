CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror -pedantic -O2
SOURCES = $(wildcard src/*.c) tests/main.c
.PHONY: all test test-net01 clean
all: test_runner
test_runner: $(SOURCES) $(wildcard src/*.h)
	$(CC) $(CFLAGS) -Isrc $(SOURCES) -o $@ -lm
test: test_runner
	./test_runner
# Keep the ordinary project test self-contained. The independent oracle lives in the knowledge base.
test-net01: src/node.c src/node.h ../../examples/net01/tests/net01_acceptance.c
	$(CC) $(CFLAGS) -Isrc src/node.c ../../examples/net01/tests/net01_acceptance.c -o test_net01
	./test_net01
clean:
	rm -f test_runner test_net01
