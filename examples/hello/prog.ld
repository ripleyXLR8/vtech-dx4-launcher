/* Linker script for launcher programs: loaded by the launcher at 0x3c1100, at most 0xC0000 bytes (768 KiB)
 * including bss. The 16-byte header {load, entry, init_size, total_size} is the first thing in the image. */
ENTRY(main)
SECTIONS
{
  . = 0x3c1100;
  .header : { KEEP(*(.header)) }
  .text   : { *(.text.main) *(.text*) }
  .rodata : { *(.rodata*) }
  .data   : { *(.data*) }
  . = ALIGN(4);
  _end_init = .;
  .bss (NOLOAD) : { *(.bss*) *(COMMON) }
  . = ALIGN(4);
  _end = .;
  _init_size = _end_init - 0x3c1100;
  _total_size = _end - 0x3c1100;
  ASSERT(_end <= 0x3c1100 + 0xc0000, "program larger than the launcher pool (0xC0000)")
  /DISCARD/ : { *(.ARM.exidx*) *(.ARM.attributes) *(.comment) }
}
