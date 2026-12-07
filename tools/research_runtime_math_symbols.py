#!/usr/bin/env python3
"""T277 finite, offline ELF evidence; never execute a target library or quote fees.

Default reads only repository fixtures. --sources additionally authenticates the
 two fixed local T274 libraries. No arbitrary paths, native calls or host pow.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/t277-runtime-math-symbols/source-windows.json'
ARCHIVE_SHA256 = '100853963dc375f2df1bdbf26c8979400a8c1d46ea989dd146e3207134f12f64'
SOURCES = {
    'libm': ('var/t274-runtime-math-bytes-01/artifacts/libm-2.5.so', 206372,
             'e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3'),
    'libgcc_s': ('var/t274-runtime-math-bytes-01/artifacts/libgcc_s-4.1.2-20070626.so.1', 45064,
                 '49c890d780e19824f4f59a8bc13827bd9692a01aeb2a6abfab1b86c841e635b4'),
}
EVIDENCE = {
    'docs/evidence/t264-runtime-math-identity-04.json': '8365f9edb9b49dcf213cb8c5eba38e21a072162312bdadf1be36dae5c7e98334',
    'docs/evidence/t274-runtime-math-bytes-01.json': 'ef043c8376df27e828e53e5bcbeb70706501aa4aae89a289414d9407304a0e1e',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Image:
    """Read ELF file offsets from explicitly archived windows; never fill holes."""
    def __init__(self, windows):
        self.windows = windows
        self.header = struct.unpack('<16sHHIIIIIHHHHHH', self.read(0, 52))
        h = self.header
        need(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (3, 3, 1), 'ELF identity')
        need(h[8] == 52 and h[9] == 32 and h[11] == 40, 'ELF sizes')
        self.ph = [struct.unpack('<8I', self.read(h[5] + i*32, 32)) for i in range(h[10])]
        self.sh = [struct.unpack('<10I', self.read(h[6] + i*40, 40)) for i in range(h[12])]
        names = self.sh[h[13]]
        self.sections = {self.string(names[4] + s[0]): s for s in self.sh}

    def read(self, offset, size):
        need(type(offset) is int and type(size) is int and offset >= 0 and size >= 0, 'Read bounds')
        for w in self.windows:
            b = bytes.fromhex(w['hex'])
            start = w['offset']
            if start <= offset and offset + size <= start + len(b):
                return b[offset-start:offset-start+size]
        raise ValueError('Unarchived file window')

    def string(self, offset):
        data = bytearray()
        for i in range(256):
            b = self.read(offset+i, 1)
            if b == b'\0':
                return data.decode('ascii')
            data.extend(b)
        raise ValueError('Unbounded string')

    def va_offset(self, va, size):
        hits = [p[1]+va-p[2] for p in self.ph
                if p[0] == 1 and p[2] <= va and va+size <= p[2]+p[4]]
        need(len(hits) == 1, 'VA file mapping')
        return hits[0]

    def va(self, va, size):
        return self.read(self.va_offset(va, size), size)

    def symbol(self, table, index):
        s = self.sections[table]
        need(s[9] == 16 and 0 <= index < s[5]//16, 'Symbol index')
        name, value, size, info, other, section = struct.unpack('<IIIBBH', self.read(s[4]+index*16, 16))
        return {'name': self.string(self.sh[s[6]][4]+name), 'value': value, 'size': size,
                'binding': info >> 4, 'type': info & 15, 'visibility': other, 'section': section,
                'index': index}

    def dynamic_symbols(self):
        return [self.symbol('.dynsym', i) for i in range(self.sections['.dynsym'][5]//16)]

    def version(self, symbol):
        s = self.sections['.gnu.version']
        index, = struct.unpack('<H', self.read(s[4]+2*symbol['index'], 2))
        need(not index & 0x8000, 'Hidden symbol version')
        s = self.sections['.gnu.version_d']
        off = s[4]
        for _ in range(32):
            version, flags, ndx, count, hashed, aux, nxt = struct.unpack('<HHHHIII', self.read(off, 20))
            need(version == 1 and count >= 1, 'Version definition')
            if ndx == index:
                name, _ = struct.unpack('<II', self.read(off+aux, 8))
                return index, self.string(self.sections['.dynstr'][4]+name)
            if not nxt:
                break
            off += nxt
        raise ValueError('Missing version definition')

    def dynamic(self):
        s = self.sections['.dynamic']
        tags = {}
        for i in range(s[5]//8):
            tag, val = struct.unpack('<iI', self.read(s[4]+8*i, 8))
            if tag == 0:
                break
            tags.setdefault(tag, []).append(val)
        for tag, section in ((5, '.dynstr'), (6, '.dynsym'), (0x6ffffff0, '.gnu.version'),
                             (0x6ffffffc, '.gnu.version_d')):
            need(tags[tag] == [self.sections[section][3]], 'Dynamic pointer differs')
        need(tags[11] == [16], 'Dynamic symbol size')
        soname = self.string(self.sections['.dynstr'][4]+tags[14][0])
        return soname


def verify_windows(archive):
    need(archive['schema'] == 1 and set(archive['sources']) == set(SOURCES), 'Archive schema')
    need(archive['historical_evidence'] == EVIDENCE, 'Historical evidence identity')
    for kind, (path, size, digest) in SOURCES.items():
        need(archive['sources'][kind] == {'path': path, 'size': size, 'sha256': digest}, 'Source identity')
        windows = archive['windows'][kind]
        occupied = set()
        for w in windows:
            b = bytes.fromhex(w['hex'])
            need(len(b) == w['size'] and sha(b) == w['sha256'], 'Window digest')
            need(0 <= w['offset'] < w['offset'] + len(b) <= size, 'Window bounds')
            area = set(range(w['offset'], w['offset']+len(b)))
            need(not area & occupied, 'Overlapping windows')
            occupied |= area


def branch(image, va, opcode, target):
    b = image.va(va, 5)
    need(b[0] == opcode and va + 5 + struct.unpack('<i', b[1:])[0] == target, 'Relative branch')


def inspect_archive(archive):
    verify_windows(archive)
    images = {k: Image(archive['windows'][k]) for k in SOURCES}
    expected = [('libm', 'powf', 'GLIBC_2.0', 0x12130, 0x1cb, 2, 'libm.so.6'),
                ('libgcc_s', '__fixunsdfdi', 'GCC_3.0', 0x40f0, 0x66, 1, 'libgcc_s.so.1')]
    result = {}
    for kind, name, version, va, size, binding, soname in expected:
        im = images[kind]
        symbols = [s for s in im.dynamic_symbols() if s['name'] == name]
        need(len(symbols) == 1, 'Unique target dynamic symbol')
        s = symbols[0]
        need((s['value'], s['size'], s['binding'], s['type'], s['visibility']) ==
             (va, size, binding, 2, 0) and s['section'] != 0, 'Target symbol definition')
        need(im.sh[s['section']][2] & 4, 'Symbol executable section')
        index, actual_version = im.version(s)
        need(actual_version == version and im.dynamic() == soname, 'Symbol version/SONAME')
        im.va(va, size)
        result[name] = dict(s, version=version, version_index=index, soname=soname,
                            file_offset=im.va_offset(va, size))
    m, g = images['libm'], images['libgcc_s']
    aliases = [m.symbol('.symtab', i) for i in archive['local_symbol_indices']]
    need([(s['name'], s['value'], s['size'], s['binding'], s['type']) for s in aliases] ==
         [('__powf', 0x12130, 0x1cb, 0, 2), ('__ieee754_powf', 0xfa40, 0x265, 0, 2)], 'Local aliases')
    branch(m, 0x12157, 0xe8, 0xfa40)
    branch(m, 0xfa46, 0xe8, 0x85a5)
    branch(m, 0x1213c, 0xe8, 0x34d7)
    branch(g, 0x40f3, 0xe8, 0x3d22)
    anchors = {
        'libm': [(0x12162, 'd95dec'), (0x12185, 'd945ec'), (0x121d9, 'd95df0'),
                 (0x85a5, '8b0c24c3'), (0x34d7, '8b1c24c3'),
                 (0xfb23, 'd9f1d8c9ddd1d9fcdce9d9c9d9f0'),
                 (0xfb31, 'dc811ca3ffffd9fd83c404ddd9c3')],
        'libgcc_s': [(0x3d22, '8b0c24c3'), (0x4116, 'd8c9b40c668945f4d96df4df7de8d96df6'),
                     (0x4137, 'd88900d7ffff89fadec1d96df4df7de8d96df6')],
    }
    for kind, entries in anchors.items():
        for va, value in entries:
            need(images[kind].va(va, len(bytes.fromhex(value))) == bytes.fromhex(value), 'Instruction anchor')
    # PIC bases derive from return PCs plus encoded immediate, not ASLR guesses.
    need(0xfa4b + struct.unpack('<I', m.va(0xfa4d, 4))[0] == 0x25ff4, 'pow kernel PIC base')
    need(0x12141 + struct.unpack('<I', m.va(0x12143, 4))[0] == 0x25ff4, 'pow wrapper PIC base')
    need(0x40f8 + struct.unpack('<I', g.va(0x40fa, 4))[0] == 0xba24, 'conversion PIC base')
    need(m.va(0x20310, 24) == bytes.fromhex('000000000000f03f8fc2f5285c8fd23f000000000000e041'), 'pow constants')
    need(g.va(0x9120, 8) == bytes.fromhex('0000802f000080cf'), 'conversion scale constants')
    rel = m.sections['.rel.dyn']
    relocs = [struct.unpack('<II', m.read(rel[4]+i, 8)) for i in range(0, rel[5], 8)]
    version_symbol = [s for s in m.dynamic_symbols() if s['name'] == '_LIB_VERSION']
    need(len(version_symbol) == 1 and (0x25fd8, version_symbol[0]['index']*256+6) in relocs,
         '_LIB_VERSION GOT relocation')
    return {'symbols': result, 'local_symbols': aliases,
            'powf_returns_binary32_when_normal_return': True,
            'powf_correct_rounding_proved': False, 'runtime_symbol_binding_proved': False,
            'fpu_state_known': False, 'exact_target_fee_verified': False,
            'library_executed': False, 'static_analysis_only': True}


def round_fraction(value, precision, mode):
    """Exact normal-range x87 arithmetic model; not hardware emulation."""
    need(type(value) in (int, Fraction), 'Rational input required')
    need(type(precision) is int and precision in (24, 53, 64), 'Precision')
    need(mode in ('nearest', 'down', 'up', 'zero'), 'Rounding mode')
    value = Fraction(value)
    if value == 0:
        return value
    if value < 0:
        return -round_fraction(-value, precision, {'down': 'up', 'up': 'down'}.get(mode, mode))
    e = value.numerator.bit_length()-value.denominator.bit_length()
    power = lambda n: Fraction(2**n) if n >= 0 else Fraction(1, 2**-n)
    if value < power(e):
        e -= 1
    unit = power(e-precision+1)
    scaled = value/unit
    q, r = divmod(scaled.numerator, scaled.denominator)
    if (mode == 'up' and r) or (mode == 'nearest' and
            (2*r > scaled.denominator or (2*r == scaled.denominator and q & 1))):
        q += 1
    return q*unit


def fixunsdfdi_model(value, precision=64, mode='nearest'):
    """Archived instruction arithmetic, finite nonnegative binary64 only.

    Requires masked precision exceptions and normal completion; rejects FISTP
    signed overflow instead of pretending to emulate an exception/indefinite.
    """
    need(type(value) in (int, Fraction) and 0 <= value < 2**64, 'Conversion domain')
    value = Fraction(value)
    need(round_fraction(value, 53, 'nearest') == value and (not value or value >= Fraction(1, 2**1022)),
         'Normal binary64 input required')
    high = int(round_fraction(value / 2**32, precision, mode)) & 0xffffffff
    sub = round_fraction(-high*2**32, precision, mode)
    residual = round_fraction(value + sub, precision, mode)
    need(-2**63 <= residual < 2**63, 'FISTP residual outside model')
    return (high << 32) | (int(residual) & 0xffffffff)


def verify(sources=False):
    raw = FIXTURE.read_bytes()
    need(sha(raw) == ARCHIVE_SHA256, 'Archive digest')
    archive = json.loads(raw)
    result = inspect_archive(archive)
    if sources:
        for kind, (path, size, digest) in SOURCES.items():
            b = (ROOT/path).read_bytes()
            need(len(b) == size and sha(b) == digest, 'Full source digest')
            for w in archive['windows'][kind]:
                need(b[w['offset']:w['offset']+w['size']].hex() == w['hex'], 'Full source window')
        for path, digest in EVIDENCE.items():
            need(sha((ROOT/path).read_bytes()) == digest, 'Historical evidence digest')
    result['full_sources_authenticated'] = sources
    result['archived_bytes'] = sum(w['size'] for ws in archive['windows'].values() for w in ws)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--sources', action='store_true')
    args = p.parse_args()
    print(json.dumps(verify(args.sources), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
