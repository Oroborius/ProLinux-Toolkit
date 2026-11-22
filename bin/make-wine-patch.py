#!/usr/bin/env python3
"""Make xeondev's Genshin encryption patch (Astrolabe.dll) work under Wine.

The stock patch overwrites ntdll!NtProtectVirtualMemory with a direct-syscall stub
(anti-detection). Wine doesn't execute raw `syscall` the Windows way, so the stub is
dead: the very next VirtualProtect (which internally calls NtProtectVirtualMemory) fails,
the Rust unwrap() panics while holding the loader lock, and the game deadlocks.

Fix: NOP the single instruction that writes the stub (`mov [r14], rdx`, 49 89 16) at
VA 0x180004708. NtProtectVirtualMemory then stays intact, the restore VirtualProtect
succeeds, init completes, and the dispatch-redirect + RSA key-swap work normally.

Usage: make-wine-patch.py <stock Astrolabe.dll> <output Astrolabe.dll>
"""
import sys, struct

CLOBBER_VA   = 0x180004708
EXPECT_BYTES = bytes.fromhex('498916')      # mov QWORD PTR [r14], rdx
PATCH_BYTES  = b'\x90\x90\x90'              # nop; nop; nop

def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    # sanity: must be the known patch build (ImageBase 0x180000000, PE64)
    pe = struct.unpack('<I', d[0x3c:0x40])[0]
    assert d[pe:pe+4] == b'PE\0\0', "not a PE file"
    base = struct.unpack('<Q', d[pe+24+24:pe+24+32])[0]
    assert base == 0x180000000, f"unexpected ImageBase {hex(base)} (not this patch build)"
    foff = CLOBBER_VA - 0x180000c00          # .text: VA 0x180001000 at file 0x400
    if bytes(d[foff:foff+3]) == PATCH_BYTES:
        print("already patched")
    else:
        assert bytes(d[foff:foff+3]) == EXPECT_BYTES, \
            f"bytes @{hex(CLOBBER_VA)} = {d[foff:foff+3].hex()}, expected {EXPECT_BYTES.hex()} — wrong build"
        d[foff:foff+3] = PATCH_BYTES
        print(f"NOP'd NtProtectVirtualMemory clobber @ {hex(CLOBBER_VA)}")
    open(dst, 'wb').write(d)
    print("wrote", dst)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    main(sys.argv[1], sys.argv[2])
