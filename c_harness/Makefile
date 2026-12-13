CC ?= gcc
CFLAGS = -std=c99 -O2 -Wall -Wextra -Werror

all: libpqc_ops.so pqc_timing_bench

libpqc_ops.so: pqc_ops.c pqc_ops.h
	$(CC) $(CFLAGS) -fPIC -shared pqc_ops.c -o libpqc_ops.so

pqc_timing_bench: pqc_timing_bench.c pqc_ops.c pqc_ops.h
	$(CC) $(CFLAGS) pqc_timing_bench.c pqc_ops.c -o pqc_timing_bench

clean:
	rm -f libpqc_ops.so pqc_timing_bench *.o

.PHONY: all clean
