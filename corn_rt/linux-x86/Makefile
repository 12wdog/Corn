NASM      ?= nasm
AR        ?= ar
ARFLAGS   ?= rcs

SRCDIR    := src
BUILDDIR  := build
LIB       := $(BUILDDIR)/corn_rt.a

ASM_SOURCES := $(wildcard $(SRCDIR)/*.asm)
OBJECTS     := $(patsubst $(SRCDIR)/%.asm,$(BUILDDIR)/%.o,$(ASM_SOURCES))

.PHONY: all clean

all: $(LIB)

$(BUILDDIR):
	mkdir -p $@

$(BUILDDIR)/%.o: $(SRCDIR)/%.asm | $(BUILDDIR)
	$(NASM) -f elf64 -o $@ $<

$(LIB): $(OBJECTS)
	$(AR) $(ARFLAGS) $@ $^
	rm -f $(OBJECTS)

clean:
	rm -rf $(BUILDDIR)