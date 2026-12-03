CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror -pedantic -O2
SOURCES = $(wildcard src/*.c) tests/main.c
.PHONY: all test clean
all: test_runner
test_runner: $(SOURCES) $(wildcard src/*.h)
	$(CC) $(CFLAGS) -Isrc $(SOURCES) -o $@ -lm
test: test_runner
	./test_runner
	python3 -m unittest discover -s tests -p "test_*.py"
clean:
	rm -f test_runner
