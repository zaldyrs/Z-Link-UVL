"""Compare a synthetic Cortex-M4 UI link with native host frames. No radio I/O."""
from pathlib import Path
import sys
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC

size = 240*320*2
reference = Path(sys.argv[2]).read_bytes()
if len(reference) != 24*size:
    raise ValueError("Expected 24 host frames")
cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
# Only the engineering linker script's artificial code and data windows.
cpu.mem_map(0x10000000, 2*1024*1024)
cpu.mem_map(0x30000000, 512*1024)
with open(sys.argv[1], "rb") as f:
    elf = ELFFile(f)
    for segment in elf.iter_segments():
        if segment["p_type"] == "PT_LOAD" and segment["p_filesz"]:
            cpu.mem_write(segment["p_vaddr"], segment.data())
    entry = elf.get_section_by_name(".symtab").get_symbol_by_name("review_frame")[0]["st_value"]
stop = 0x101ffff0
for i in range(24):
    cpu.reg_write(UC_ARM_REG_SP, 0x30080000)
    cpu.reg_write(UC_ARM_REG_LR, stop | 1)
    cpu.reg_write(UC_ARM_REG_R0, i)
    cpu.emu_start(entry | 1, stop, count=15000000)
    if cpu.reg_read(UC_ARM_REG_PC) != stop:
        raise RuntimeError(f"Frame {i} failed to return")
    ptr = cpu.reg_read(UC_ARM_REG_R0)
    if not 0x30000000 <= ptr <= 0x30080000-size:
        raise ValueError("Invalid framebuffer")
    frame = cpu.mem_read(ptr, size)
    expected = reference[i*size:(i+1)*size]
    if frame != expected:
        diff = [j//2 for j in range(0,size,2) if frame[j:j+2] != expected[j:j+2]]
        raise ValueError(f"Frame {i}: {len(diff)} different pixels, first at {diff[0]%240},{diff[0]//240}")
print("PASS 24 host/ARM RGB565 frames, 1843200 pixels")
