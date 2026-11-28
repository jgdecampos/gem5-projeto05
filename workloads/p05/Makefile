GEM5_ROOT ?= ../..
M5_LIB    = $(GEM5_ROOT)/util/m5/build/x86/out/libm5.a
BIN_DIR   = $(GEM5_ROOT)/bin

CC      = gcc
CFLAGS  = -O2 -Wall -static -pthread -DUSE_M5OPS -I$(GEM5_ROOT)/include -I.
LDLIBS  = $(M5_LIB) -lm

TARGETS = $(BIN_DIR)/triang $(BIN_DIR)/triang_ativa $(BIN_DIR)/pesos

all: $(TARGETS)

$(BIN_DIR):
	mkdir -p $(BIN_DIR)

$(BIN_DIR)/triang: triang.c barreira_ativa.h | $(BIN_DIR)
	$(CC) $(CFLAGS) triang.c $(LDLIBS) -o $@

$(BIN_DIR)/triang_ativa: triang.c barreira_ativa.h | $(BIN_DIR)
	$(CC) $(CFLAGS) -DBARREIRA_ATIVA triang.c $(LDLIBS) -o $@

$(BIN_DIR)/pesos: pesos.c barreira_ativa.h | $(BIN_DIR)
	$(CC) $(CFLAGS) pesos.c $(LDLIBS) -o $@

clean:
	rm -f $(TARGETS)

.PHONY: all clean
