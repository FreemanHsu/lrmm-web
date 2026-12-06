"""T010 pinned static evidence; standard library, read-only, JSON to stdout.

No imports from application/build modules, no client execution or network.
Addresses are PE VAs; window ends are exclusive. Hashes pin the reviewed bytes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


WINDOWS = [
    (0x42f608, 0x42f614, "9e5f5c70d8b6a2c1c5cf6f136a912de9ddc461ad29ed513206023e912d9b7e35"),
    (0x44d740, 0x44d750, "005bcf8a278dfc193058a3a4662a90a3ea4fcb03afa7c0868e6c3fdb155a48ad"),
    (0x519aa0, 0x519aaa, "8e1ecfec51324e0b471a9db2dfa89cb12d64c5346867367736675935dfed2e97"),
    (0x42a9cd, 0x42a9d3, "b1f114f2c3a379070b230b3642e4082fbaea66b52f5c226cfe0d5148fcb06fc1"),
    (0x51c154, 0x51c164, "df7e6038a9047dac5904c64fc8fff8ea384f756600ed39dcb87eba478bdf55d0"),
    (0x40c461, 0x40c47a, "37da091ec8407103eed99f013f62e27bf4f62fbf8db842fa832105f3d086e0e0"),
    (0x44d750, 0x44d7e0, "1f538c4067bb2a3f22ddfe6e2b26e5b41b026659ec6855942190c31a4bac0677"),
    (0x47c85c, 0x47c8c0, "9e57d4af1e5909fdbd3da6bb276f518d59e2616bda4a7b0c539d42f262ef99b2"),
    (0x478e65, 0x478ea1, "73a41f8ce8b471a5494aaab4780551518b03455f3da40f2ffb5dc7411bd491e1"),
    (0x4193a0, 0x419481, "4a85b8496703859c168faae7068eff3852faeaff6333db69d1b397e91736e053"),
    (0x419620, 0x419721, "b53dbfc0288127c801bf4eecb68e158d930bba0b7f17718bc33aa2ad2766c14d"),
    (0x41a557, 0x41a575, "7626fdcb5b71900def46eae4470eb9dd8e9f5c9c401758c4d303d8f7e3be0d94"),
    (0x418869, 0x4188ab, "b118e828cb48dcda4cf5057408a0bede120ae975b521279a80e980eda07367b7"),
    (0x45ac19, 0x45ac62, "1614705f8b4ada7cf05eef96cabdc32c64efbc4dbcf77ed43b9a89e7ef4ec3d7"),
    (0x45ba85, 0x45bab0, "464baa71ada44539e8ada18fc9876feca76d6f5885c8fb6d19fbfd8af906c54c"),
    (0x454610, 0x454651, "cefe623828192172c61fa29f2428242ba7441248d108f05d9d0c4afa7e3d556c"),
    (0x454745, 0x454800, "50237a4e2950416d8b61f6e03ade595657beb65b2005d9bb87b3206ac4f091db"),
    (0x454ba5, 0x454c60, "8de74138ee9bf2f004ba0f3f34c9afaa64c908549ce90b6b6668d0aacdd803f3"),
    (0x418d07, 0x418d1b, "c9023fde1de0bf8ba01e9624f9b62df36afdacf607a5521fababec9ec7aa792d"),
    (0x51baf8, 0x51bb24, "ff9981328cd27223c2e0425caf3ffd96d1879af11479da9abef64f9f7be009e7"),
    (0x51bbd8, 0x51bc04, "70e7375451d0cb9d8d5fab594f6af2934457574be16bab7f6a13df0b9f30aa19"),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class PE:
    def __init__(self, data):
        self.data = data
        self.pe = struct.unpack_from('<I', data, 60)[0]
        assert data[self.pe:self.pe + 4] == b'PE\0\0'
        optional = struct.unpack_from('<H', data, self.pe + 20)[0]
        count = struct.unpack_from('<H', data, self.pe + 6)[0]
        self.base = struct.unpack_from('<I', data, self.pe + 24 + 28)[0]
        assert self.base == 0x400000
        self.sections = [struct.unpack_from('<IIII', data, self.pe + 24 + optional + i * 40 + 8)
                         for i in range(count)]

    def offset(self, va, size=1):
        for _, rva, length, raw in self.sections:
            delta = va - self.base - rva
            if 0 <= delta and delta + size <= length:
                return raw + delta
        raise ValueError(f'Unmapped raw VA {va:x}')

    def read(self, va, size):
        off = self.offset(va, size)
        return self.data[off:off + size]

    def u32(self, va):
        return struct.unpack('<I', self.read(va, 4))[0]

    def call_target(self, va):
        code = self.read(va, 5)
        assert code[0] == 0xe8
        return va + 5 + struct.unpack_from('<i', code, 1)[0]

    def import_at(self, target):
        rva = struct.unpack_from('<I', self.data, self.pe + 24 + 104)[0]
        pos = self.offset(self.base + rva)
        while any(descriptor := struct.unpack_from('<5I', self.data, pos)):
            lookup, _, _, name, iat = descriptor
            dll = self.data[self.offset(self.base + name):].split(b'\0', 1)[0].decode('ascii')
            index = 0
            while value := self.u32(self.base + (lookup or iat) + index * 4):
                if self.base + iat + index * 4 == target:
                    assert not value & 0x80000000
                    start = self.offset(self.base + value) + 2
                    return dll, self.data[start:].split(b'\0', 1)[0].decode('ascii')
                index += 1
            pos += 20
        raise ValueError('Import not found')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--disassembly', type=Path, required=True)
    args = parser.parse_args()
    data = (args.client_root / 'MixMaster.exe').read_bytes()
    text_bytes = args.disassembly.read_bytes()
    assert sha(data) == '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
    assert sha(text_bytes) == 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
    pe = PE(data)
    lines = text_bytes.decode().splitlines()
    windows = []
    for start, end, expected in WINDOWS:
        code = pe.read(start, end - start)
        assert sha(code) == expected, hex(start)
        excerpt = [line for line in lines if start <= int(line[:8], 16) < end]
        windows.append(dict(start=hex(start), end_exclusive=hex(end),
                            file_offset=hex(pe.offset(start)), sha256=expected,
                            raw_hex=code.hex(), disassembly=excerpt))
    assert pe.import_at(0x51b220) == ('KERNEL32.dll', 'GetTickCount')
    assert pe.call_target(0x42f60f) == 0x44d740
    assert pe.call_target(0x519aa5) == 0x42a9a0
    assert pe.u32(0x51c154 + 8) == 0x47c790
    assert pe.call_target(0x47c8bb) == 0x478da0
    assert pe.u32(0x51baf8 + 0x28) == pe.u32(0x51bbd8 + 0x28) == 0x419620
    # Independently decode the two immediate values that determine nominal tick duration.
    assert pe.read(0x42f608, 2) == bytes.fromhex('6a28')
    assert pe.read(0x44d740, 5) == bytes.fromhex('b8e8030000')
    assert 1000 // 40 == 25
    ina = (args.client_root / 'data/sprite/es017.ina').read_bytes()
    assert sha(ina) == '5b9b9f10301255a81b38529895e81bc7f0a72a577acc8e500179fcd6e52a6184'
    assert struct.unpack_from('<IIi', ina, 484) == (0, 80, 0)
    assert [struct.unpack_from('<h', ina, 496 + i * 74 + 11)[0] for i in range(80)] == [i // 4 for i in range(80)]
    # Color arithmetic: signed multiply-high with 0x84210843 divides nonnegative product by 31.
    for channel in range(32):
        for intensity in range(32):
            n = channel * intensity
            q = (((n * (0x84210843 - (1 << 32))) >> 32) + n) >> 4
            assert q == n // 31
    tint = 8569
    rgb5 = [(tint >> shift) & 31 for shift in (10, 5, 0)]
    assert rgb5 == [8, 11, 25]
    print(json.dumps(dict(scope='static, pinned EXE; no native runtime or visual measurement',
                         sources_sha256=dict(exe=sha(data), disassembly=sha(text_bytes), ina=sha(ina)),
                         clock_import=pe.import_at(0x51b220), tick_ms=25,
                         es017=dict(step_count=80, steps_per_frame=4, frame_ms=100, cycle_ms=2000),
                         tint_8569_rgb5=rgb5, windows=windows), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
