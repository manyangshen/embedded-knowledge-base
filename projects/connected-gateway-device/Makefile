CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror -pedantic -O2
SOURCES = $(wildcard src/*.c) tests/main.c
.PHONY: all test clean
all: test_runner
test_runner: $(SOURCES) $(wildcard src/*.h)
	$(CC) $(CFLAGS) -Isrc $(SOURCES) -o $@ -lm
test: test_runner
	./test_runner
clean:
	rm -f test_runner
