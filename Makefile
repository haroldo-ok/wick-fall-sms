# WICKFALL - build with `make`, test with `make test`.
DEVKIT  ?= $(HOME)/.devkitsms
PROG    := wickfall
CC      := sdcc
CFLAGS  := -mz80 -I$(DEVKIT)/include --peep-file $(DEVKIT)/include/peep-rules.txt -Isrc --max-allocs-per-node 5000

ENGINE  := main world player weapons enemies render sound save
FIXED   := $(addsuffix .rel,$(ENGINE)) fixed.rel content.rel
DATA    := 2 3 4 6 7 8 9 10 11 12 13
PAGES   := screens.rel pagetext.rel pagedata.rel
BANKNOS := 2 3 4 5 6 7 8 9 10 11 12 13
LDFLAGS := -mz80 --no-std-crt0 --data-loc 0xC000 $(foreach b,$(BANKNOS),-Wl-b_BANK$(b)=$(shell printf '0x%X8000' $(b)))

GENERATED := src/gen.h src/fixed.c src/content.h src/content.c src/pagetext.c src/pagedata.c $(foreach b,$(DATA),src/bank$(b).c)
HEADERS := src/game.h src/config.h src/gen.h src/content.h

all: $(PROG).sms

# tools/gen.py writes every file in src/ that says "generated" at the top
$(GENERATED) &: $(wildcard tools/*.py)
	python3 tools/gen.py $(GENFLAGS)

$(PAGES): %.rel: src/%.c $(HEADERS)
	$(CC) $(CFLAGS) --codeseg BANK5 --constseg BANK5 -c $< -o $@
bank%.rel: src/bank%.c src/gen.h
	$(CC) -mz80 --constseg BANK$* -Isrc -c $< -o $@
# the per-frame hot spots get a slower, harder-working compile
enemies.rel render.rel: CFLAGS += --opt-code-speed --max-allocs-per-node 40000
%.rel: src/%.c $(HEADERS)
	$(CC) $(CFLAGS) -c $< -o $@

# ihx2sms numbers banks in the order they appear, so link them in order
BANKOBJ := bank2.rel bank3.rel bank4.rel $(PAGES) $(foreach b,6 7 8 9 10 11 12 13,bank$(b).rel)
$(PROG).ihx: $(FIXED) $(BANKOBJ) Makefile
	$(CC) -o $@ $(LDFLAGS) $(DEVKIT)/lib/crt0_sms.rel $(FIXED) $(DEVKIT)/lib/SMSlib.lib $(BANKOBJ)

$(PROG).sms: $(PROG).ihx
	ihx2sms $< $@
	@python3 -c "p='$@'; d=open(p,'rb').read(); open(p,'wb').write(d.ljust(262144, b'\xff'))"   # pad to 256 KB for flash carts

# quick art iteration: regenerate without the route check
fast:
	python3 tools/gen.py --fast --preview
	$(MAKE)
preview:
	python3 tools/gen.py --fast --preview

test: $(PROG).sms
	python3 tests/run.py

clean:
	rm -f *.rel *.ihx *.sym *.lst *.map *.noi *.lk *.asm *.rst
.PHONY: all clean fast preview test
