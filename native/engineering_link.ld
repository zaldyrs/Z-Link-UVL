/* NOT a TYT memory map. No vectors, startup, interrupt handlers or flash image.
 * Synthetic addresses deliberately differ from conventional MCU application
 * locations. This file is for link and size analysis only. */
ENTRY(zlink_link_probe)
MEMORY {
 CODE (rx) : ORIGIN = 0x10000000, LENGTH = 2M
 DATA (rw) : ORIGIN = 0x30000000, LENGTH = 512K
}
SECTIONS {
 .text : { *(.text .text.*) *(.rodata .rodata.*) } > CODE
 .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } > CODE
 .ARM.exidx : { __exidx_start = .; *(.ARM.exidx* .gnu.linkonce.armexidx.*) __exidx_end = .; } > CODE
 .preinit_array : { PROVIDE_HIDDEN(__preinit_array_start = .); KEEP(*(.preinit_array*)) PROVIDE_HIDDEN(__preinit_array_end = .); } > CODE
 .init_array : { PROVIDE_HIDDEN(__init_array_start = .); KEEP(*(.init_array*)) PROVIDE_HIDDEN(__init_array_end = .); } > CODE
 .fini_array : { PROVIDE_HIDDEN(__fini_array_start = .); KEEP(*(.fini_array*)) PROVIDE_HIDDEN(__fini_array_end = .); } > CODE
 .data : { *(.data .data.*) *(.sdata .sdata.*) } > DATA AT > CODE
 .bss (NOLOAD) : { *(.bss .bss.*) *(.sbss .sbss.*) *(COMMON) . = ALIGN(8); } > DATA
 PROVIDE(end = .);
 PROVIDE(_end = .);
}
