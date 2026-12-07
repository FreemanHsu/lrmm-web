#!/usr/bin/env python3
"""Build, never execute, a fixed freestanding i386 math-only probe (T335).

No ZoneServer code or arbitrary code/path input. clang is used only as an
assembler for the auditable adapter below. Original kernel bytes come from
the authenticated T277 archive. Generated ELF/profile belong in a new var dir.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from research_runtime_math_symbols import FIXTURE, verify, Image

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 't335-i386-original-pow-kernel-u16-12cw-v1'
LIBM_SHA = 'e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3'
MAGIC = b'LRMM-T335-X87\0\0\0'
CONTROL_WORDS = tuple(0x7f | pc | rc for pc in (0, 0x200, 0x300)
                      for rc in (0, 0x400, 0x800, 0xc00))
OUTPUT_HEADER = struct.pack('<16sIIII32s', MAGIC, 1, 16, 12, 65536,
                            bytes.fromhex(LIBM_SHA))
OUTPUT_SIZE = 64 + 12 * 65536 * 16
TEXT_BASE = 0x08048000
LIB_BASE = 0x10000000
MATH_OFFSET = 0x2000
MATH_SIZE = 0x26000
ELF_SIZE = MATH_OFFSET + MATH_SIZE
SLICES = ((0x85a5, 4), (0xfa40, 0x265), (0x202f0, 0x40))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def assembly():
    # These are adapter instructions, NOT original ZoneServer/wrapper bytes.
    header = ','.join(str(x) for x in OUTPUT_HEADER)
    cws = ','.join(str(x) for x in CONTROL_WORDS)
    return f'''.text
.global _start
.equ TEXT, {TEXT_BASE}
.equ CW, 0x30000000
.equ TRUNC_CW, 0x30000002
.equ BUFFER, 0x30001000
_start:
    cld
    movw $0x0c7f, TRUNC_CW
    movl $(TEXT + output_header - _start), %ecx
    movl $64, %edx
    call write_all
    xorl %ebx, %ebx
mode_loop:
    movzwl (TEXT + control_words - _start)(,%ebx,2), %eax
    movw %ax, CW
    xorl %edi, %edi
    movl $BUFFER, %esi
level_loop:
    fninit
    fldcw CW
    pushl $0x40200000
    pushl %edi
    fildl (%esp)
    fstps (%esp)
    movl ${LIB_BASE + 0xfa40}, %eax
    call *%eax
    addl $8, %esp
    fstps 4(%esi)
    flds 4(%esi)
    fldcw TRUNC_CW
    fistpll 8(%esi)
    fldcw CW
    fnstcw (%esi)
    movw CW, %ax
    cmpw %ax, (%esi)
    jne mode_error
    movw %di, 2(%esi)
    addl $16, %esi
    incl %edi
    cmpl $65536, %edi
    jne level_loop
    movl $BUFFER, %ecx
    movl $1048576, %edx
    call write_all
    incl %ebx
    cmpl $12, %ebx
    jne mode_loop
    xorl %ebx, %ebx
    jmp exit_process
mode_error:
    movl $75, %ebx
    jmp exit_process
write_all:
    pushl %ebx
    movl $1, %ebx
write_loop:
    movl $4, %eax
    int $0x80
    cmpl $-4, %eax
    je write_loop
    testl %eax, %eax
    jle write_error
    addl %eax, %ecx
    subl %eax, %edx
    jne write_loop
    popl %ebx
    ret
write_error:
    movl $74, %ebx
exit_process:
    movl $1, %eax
    int $0x80
    ud2
.balign 4
output_header:
    .byte {header}
control_words:
    .short {cws}
'''


def assemble():
    with tempfile.TemporaryDirectory(prefix='lrmm-t335-assemble-') as directory:
        asm = Path(directory) / 'probe.s'
        obj = Path(directory) / 'probe.o'
        asm.write_text(assembly())
        subprocess.run(['/usr/bin/clang', '--target=i386-linux-gnu', '-c',
                        str(asm), '-o', str(obj)], check=True, capture_output=True)
        data = obj.read_bytes()
    hdr = struct.unpack('<16sHHIIIIIHHHHHH', data[:52])
    if hdr[0][:7] != b'\x7fELF\x01\x01\x01' or hdr[1:4] != (1, 3, 1):
        raise ValueError('Assembler did not produce i386 relocatable ELF')
    sections = [struct.unpack_from('<10I', data, hdr[6] + n * 40)
                for n in range(hdr[12])]
    if any(s[1] in (4, 9) and s[5] for s in sections):
        raise ValueError('Unexpected assembler relocation')
    code = [data[s[4]:s[4] + s[5]] for s in sections if s[1] == 1 and s[2] & 4]
    if len(code) != 1 or not 0 < len(code[0]) < 4096:
        raise ValueError('Unexpected text section')
    return code[0]


def elf_header():
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    header = struct.pack('<16sHHIIIIIHHHHHH', ident, 2, 3, 1, TEXT_BASE,
                         52, 0, 0, 52, 32, 4, 0, 0, 0)
    # No interpreter, dynamic section, writable code or executable stack.
    segments = (
        (1, 0x1000, TEXT_BASE, TEXT_BASE, 0x1000, 0x1000, 5, 0x1000),
        (1, MATH_OFFSET, LIB_BASE, LIB_BASE, MATH_SIZE, MATH_SIZE, 5, 0x1000),
        (1, ELF_SIZE, 0x30000000, 0x30000000, 0, 0x101000, 6, 0x1000),
        (0x6474e551, 0, 0, 0, 0, 0, 6, 16),
    )
    return header + b''.join(struct.pack('<8I', *segment) for segment in segments)


def build_profile():
    verify()
    archive = json.loads(FIXTURE.read_bytes())
    lib = Image(archive['windows']['libm'])
    stub = assemble()
    literals = [{'offset': 0, 'hex': elf_header().hex()},
                {'offset': 0x1000, 'hex': stub.hex()}]
    slices = [{'source_offset': lib.va_offset(va, size),
               'offset': MATH_OFFSET + va, 'size': size,
               'sha256': sha(lib.va(va, size))} for va, size in SLICES]
    elf = bytearray(ELF_SIZE)
    for segment in literals:
        value = bytes.fromhex(segment['hex'])
        elf[segment['offset']:segment['offset'] + len(value)] = value
    for (va, size), segment in zip(SLICES, slices):
        elf[segment['offset']:segment['offset'] + size] = lib.va(va, size)
    return {
        'profile': PROFILE, 'libm_sha256': LIBM_SHA, 'libm_size': 206372,
        'elf_size': ELF_SIZE, 'elf_sha256': sha(elf),
        'stub_sha256': sha(stub), 'stub_size': len(stub),
        'literal_segments': literals, 'libm_slices': slices,
        'output_header_hex': OUTPUT_HEADER.hex(), 'output_size': OUTPUT_SIZE,
        'record_format': '<HHIQ', 'control_words': list(CONTROL_WORDS),
        'level_count': 65536, 'kernel_calls': 12 * 65536,
        'original_kernel_executed_by_builder': False,
        'original_wrapper_executed': False, 'original_server_executed': False,
        'wrapper_f32_store_and_server_truncation_are_adapter': True,
    }, bytes(elf)


def summarize_output(data):
    """Validate every record; summarize only real, externally executed bytes.

    This function neither generates nor accepts modeled substitutes for output.
    The record relation check validates actual FISTP against recorded binary32.
    It cannot establish which external process produced the bytes.
    """
    if len(data) != OUTPUT_SIZE or data[:64] != OUTPUT_HEADER:
        raise ValueError('Probe output size/header')
    rows = []
    for mode_index, cw in enumerate(CONTROL_WORDS):
        samples = []
        start = 64 + mode_index * 65536 * 16
        for level in range(65536):
            recorded_cw, recorded_level, bits, full = struct.unpack_from(
                '<HHIQ', data, start + level * 16)
            if (recorded_cw, recorded_level) != (cw, level):
                raise ValueError('Probe record ordering/mode')
            exponent = ((bits >> 23) & 255) - 127
            significand = (bits & 0x7fffff) | 0x800000
            if bits == 0:
                expected = 0
            elif bits >> 31 or not -126 <= exponent <= 62:
                raise ValueError('Pow result outside finite nonnegative int64')
            else:
                expected = (significand << (exponent - 23) if exponent >= 23
                            else significand >> (23 - exponent))
            if full != expected:
                raise ValueError('Actual FISTP differs from recorded binary32 truncation')
            if level in (0, 1, 16, 35, 38, 65535):
                samples.append({'level': level, 'powf_bits_hex': f'{bits:08x}',
                                'base_full': full, 'base_u32': full & 0xffffffff})
        rows.append({'control_word': cw, 'records': 65536,
                     'records_sha256': sha(data[start:start + 65536 * 16]),
                     'samples': samples})
    return {'profile': PROFILE, 'output_bytes': len(data), 'output_sha256': sha(data),
            'records_validated': 12 * 65536, 'rows': rows,
            'runtime_fpu_state_known': False, 'runtime_symbol_binding_proved': False,
            'exact_target_fee_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if not out.is_relative_to(ROOT / 'var') or out.exists():
        raise ValueError('Output must be a new directory under this checkout var')
    profile, elf = build_profile()
    out.mkdir(parents=True)
    (out / 'probe.elf').write_bytes(elf)
    (out / 'profile.json').write_text(json.dumps(profile, indent=2, sort_keys=True) + '\n')
    (out / 'adapter.s').write_text(assembly())
    print(json.dumps({k: profile[k] for k in ('profile', 'elf_size', 'elf_sha256',
                                             'stub_size', 'stub_sha256', 'output_size')},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
