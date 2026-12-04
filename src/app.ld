/* DX4 app image: loaded at 0x2e0000; the 16-byte header {load, entry, init_size, total_size} is part of the image. */
ENTRY(main)
SECTIONS
{
  . = 0x2e0000;
  .header : { KEEP(*(.header)) }
  .text   : { *(.text.main) *(.text*) }
  .rodata : { *(.rodata*) }
  .data   : { *(.data*) }
  _end_init = .;
  .bss    : { *(.bss*) *(COMMON) }
  _end = .;
  _init_size = _end_init - 0x2e0000;
  _total_size = _end - 0x2e0000;
  /DISCARD/ : { *(.ARM.exidx*) *(.ARM.attributes) *(.comment) }
}
