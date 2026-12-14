"""Reproduce T338's full math output using only pinned repository fixtures.

Optional, offline, no guest OS, host service, user disk, network or console.
The same three 681-byte-total original math slices run in an isolated TCG
process. The T335 iteration loop is retained, with fixed addresses adapted for
flat RAM and the Linux write/exit calls replaced by copying into private output
RAM and terminating the emulator. Only the T338 full digest admits results.
"""
from pathlib import Path
import json
import shutil
import struct
import subprocess
import tempfile

import build_revive_math_probe as probe
from research_revive_tax_modes import possible_fees

ROOT = Path(__file__).resolve().parents[1]
PROFILE_SHA = '25f156e637547dd52ad4370bd77f20453ae67287b9fb5313f34dbed9691c21ec'
OBSERVED_SHA = '32230f31c96b8b537b3b67a5d86d290290600d1b99993f095b6175ebf2024f69'
OUTPUT_SHA = '35ca8644ad7223b577742b83da283b5f2d37d2f540134695a1f83db33c59bd6c'
IMAGE_SHA = '9c05fbeb2bd24658a0809c9be9a2f2b5ea32bc326ba043222057e680f8d1ddfa'
LOAD = 0x100000
OUTPUT = 0x500000


def check(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(relative, digest):
    raw = (ROOT / relative).read_bytes()
    check(probe.sha(raw) == digest, 'Archived digest mismatch')
    return json.loads(raw)


def original():
    report = pinned('docs/evidence/t338-revive-math-probe-02.json', OBSERVED_SHA)
    profile = pinned('tests/fixtures/t335-revive-math-probe/profile.json', PROFILE_SHA)
    generated, elf = probe.build_profile()  # T277 archived windows only
    check(generated == profile and report['profile_sha256'] == PROFILE_SHA and
          report['elf_sha256'] == probe.sha(elf) and report['libm_sha256'] == probe.LIBM_SHA and
          report['full_domain_verified'] and report['output_sha256'] == OUTPUT_SHA and
          report['control_words'] == list(probe.CONTROL_WORDS), 'Original math profile mismatch')
    return report, elf[probe.MATH_OFFSET:]


def flat_image(directory, math):
    # QEMU's multiboot flat loader provides protected mode and flat segments.
    # Only the stack, buffers and write/exit adapters differ from T335.
    source, tail = probe.assembly().split('write_all:\n')
    source = (source.replace(f'TEXT, {probe.TEXT_BASE}', f'TEXT, {LOAD+32}')
              .replace('0x30000000', '0x200000').replace('0x30000002', '0x200002')
              .replace('0x30001000', '0x201000')
              .replace(f'${probe.LIB_BASE + 0xfa40}', f'${LOAD + 0x1000 + 0xfa40}')
              .replace('_start:\n', f'_start:\n    cli\n    movl $0x400000, %esp\n    movl ${OUTPUT}, 0x200008\n'))
    adapter = '''write_all:
    movl %ecx, %esi
    movl 0x200008, %edi
    movl %edx, %ecx
    rep movsb
    movl %edi, 0x200008
    ret
exit_process:
    movl %ebx, %eax
    outl %eax, $0xf4
    hlt
.balign 4
'''
    asm, obj = directory/'math.s', directory/'math.o'
    asm.write_text(source + adapter + tail[tail.index('output_header:'):])
    subprocess.run(['/usr/bin/clang', '--target=i386-linux-gnu', '-c', str(asm), '-o', str(obj)],
                   check=True, timeout=10, capture_output=True)
    data = obj.read_bytes()
    hdr = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(hdr[0][:7] == b'\x7fELF\x01\x01\x01' and hdr[1:4] == (1, 3, 1), 'Assembler format')
    sections = [struct.unpack_from('<10I', data, hdr[6] + 40*i) for i in range(hdr[12])]
    check(not any(s[1] in (4, 9) and s[5] for s in sections), 'Unexpected relocation')
    text, = [data[s[4]:s[4]+s[5]] for s in sections if s[1] == 1 and s[2] & 4]
    check(0 < len(text) <= 4096-32 and len(math) == probe.MATH_SIZE, 'Unexpected math image')
    magic, flags = 0x1badb002, 1 << 16
    header = struct.pack('<8I', magic, flags, (-magic-flags) & 0xffffffff,
                         LOAD, LOAD, LOAD + 4096 + len(math), 0, LOAD + 32)
    return (header + text).ljust(4096, b'\0') + math


def replay(math):
    emulator = shutil.which('qemu-system-i386')
    check(emulator, 'Local qemu-system-i386 required')
    with tempfile.TemporaryDirectory(prefix='lrmm-math-') as temp:
        directory = Path(temp)
        ram, image = directory/'private.ram', directory/'math.bin'
        flat = flat_image(directory, math)
        check(probe.sha(flat) == IMAGE_SHA, 'Changed offline math adapter or library bytes')
        image.write_bytes(flat)
        result = subprocess.run([
            emulator, '-no-user-config', '-nodefaults', '-no-reboot', '-accel', 'tcg',
            '-display', 'none', '-monitor', 'none', '-serial', 'none', '-nic', 'none',
            '-m', '32M', '-machine', 'pc,memory-backend=private',
            '-object', 'memory-backend-file,id=private,size=32M,mem-path=private.ram,share=on',
            '-device', 'isa-debug-exit,iobase=0xf4,iosize=4', '-kernel', str(image)
        ], cwd=directory, stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        # isa-debug-exit encodes (exit_code << 1) | 1.
        check(result.returncode == 1 and not result.stderr, f'Math replay exit {result.returncode}: {result.stderr[:256]!r}')
        with ram.open('rb') as handle:
            handle.seek(0x200008)
            check(struct.unpack('<I', handle.read(4))[0] == OUTPUT+probe.OUTPUT_SIZE, 'Truncated replay')
            handle.seek(OUTPUT)
            return handle.read(probe.OUTPUT_SIZE)


def verify(report, data):
    summary = probe.summarize_output(data)
    check(summary['output_sha256'] == OUTPUT_SHA == report['output_sha256'], 'T338 full output mismatch')
    check(summary['records_validated'] == report['records_checked'] == 786432, 'Incomplete domain')
    bases, gaps = {}, {}
    for level in range(1, 51):
        fees = [struct.unpack_from('<Q', data, 64+16*(mode*65536+level)+8)[0] for mode in range(12)]
        if len(set(fees)) != 1:
            gaps[level] = fees
            continue
        base = fees[0]
        check(0 < base <= 0xffffffff and possible_fees(base, 100) == (base,), 'Unsupported tax')
        bases[level] = base
    return dict(output_sha256=OUTPUT_SHA, records=786432, tax=100, bases=bases, gaps=gaps)


if __name__ == '__main__':
    report, math = original()
    print(json.dumps(verify(report, replay(math)), separators=(',', ':')))
