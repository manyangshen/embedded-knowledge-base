CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Werror -pedantic -O2
BIN = build/sensor-node-benchmark

.PHONY: all test clean
all: $(BIN)
$(BIN): src/main.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@
test: $(BIN)
	$(BIN) none
	$(BIN) uart-loss
	$(BIN) i2c-error
	$(BIN) queue-full
	@if $(BIN) invalid >/dev/null 2>&1; then echo 'invalid mode unexpectedly succeeded'; exit 1; else code=$$?; test $$code -eq 2; fi
clean:
	rm -rf build
