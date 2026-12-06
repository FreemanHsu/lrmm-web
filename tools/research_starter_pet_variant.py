#!/usr/bin/env python3
"""T206 fixed-source static evidence verification; no game/config/network IO."""
import hashlib
import struct

from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read


# VA ranges, end exclusive. Expected hashes are fixed, never learned at runtime.
RANGES = (
    ('client', 0x4839db, 0x483a0c, 'edcb7ec5ed58442ab542c3cd8ba5ad43611eeb65be1d63d3f5e6ffbdf82f68c0'),
    ('client', 0x48b0d7, 0x48b0fb, '9f63d4623f99ba650c262da04b01aff181e743e4b80c72bc37ea48d698a22713'),
    ('client', 0x413cb8, 0x413cc6, '8aa8645a9d802ff0bf41f247eee03f064233e920335a4cb64943da3257411c87'),
    ('client', 0x413fb0, 0x414075, '6f7b91442eb76d972dbf111da9ff73c591041d7b57330a9122432ec9e0d52554'),
    ('client', 0x404200, 0x404236, '6da0608c85d040561799afd31d6b0cde4f312985d4294b0d54f6f0d81c536592'),
    ('client', 0x41d360, 0x41d4c2, '918c5dc0417eac862e642e546a7e906615e1598622bbd31892a9d421b277fcf2'),
    ('client', 0x48b463, 0x48b5fc, '08e08ffdbb0f032106fe366937801ea9a6456ba404d84250c180833f23043cb2'),
    ('client', 0x48c825, 0x48c934, '1b0176a315edb03926e4bc2bf57d6c82f81adcaaf659e2d58e456d6b847e379e'),
    ('client', 0x48c934, 0x48ca03, '344780a4067ce66a300f1f487df7ccf29df682de507e354a387faf415a73ab42'),
    ('client', 0x41c597, 0x41c5f6, 'c8d6e95781388cbb9c7b92adb5e7f5451f09556ec0c8413e98b319e52db6062e'),
    ('server', 0x8099e00, 0x8099e1a, '79f68284c61281d10f49a62598aaef162896323bcae85692c3ee69793942495d'),
    ('server', 0x80b7798, 0x80b77d1, '7f1fe2de2b8b470f7caa2ff2ea24dc837ec614cd1779aff07efbcb840ff22980'),
    ('server', 0x809a1e0, 0x809a29e, '98068150d4e9f0e13b5c2915fb5e5ef0b5641dbf0d55c2699d1602723719a592'),
    ('server', 0x8095261, 0x8095277, '72cd01771081f6dc8ec6b09c9d288befe21ea8a0d8de51ffdb1cfc84e8e07a60'),
    ('server', 0x80b3c70, 0x80b3d40, '204e34f5e62140c0ab86db6b5e60caf0a9599c0a42cf1eebd0057640c56aa854'),
    ('server', 0x80b3d5c, 0x80b3dba, '2b83c427fd0cce849362de98db63fa05333e57baeb3c0b09e7a38d4a3ff5d60d'),
    ('server', 0x809c2c0, 0x809c349, 'cf7405422266040e1716db960d225a00d8480d8904c8820b6b19f2ca646b591e'),
    ('server', 0x80c95e0, 0x80c96d8, '5c9c989bbb3d024e17ed86e83ef39488997dc0581db83250b5531204e653f58c'),
    ('server', 0x80df950, 0x80dfab3, 'ecb1f7e96176226b64b97eb69d0f1fe27c73e68c479e7473bfad498fa9c79b15'),
    ('server', 0x80c9210, 0x80c93bc, '3ec1d546a30ceb8f646202f9e681a47c885c49c3a01cdaf83e0ebff3834c629b'),
    ('server', 0x80cdb70, 0x80cdbc0, '52afe83dde28441c587a759e923851007eb897738cb8ceb1155b7e81145bd3af'),
    ('server', 0x809c6b0, 0x809c711, 'd0b478f51fb1ae18fbb801df04accaa1b65d51ed7a9b5b1417b34713b5717e48'),
    ('server', 0x80e114b, 0x80e119d, '8f529b56b8f53392e92e5355f4cb8b5054a6d4351d86276c354e657609354e5f'),
    ('server', 0x80a9940, 0x80a9eb0, '87c08865f3f96952920865c725c20045482e44a8b2f28a772bc289c37386768a'),
)

CALLS = (
    ('client', 0x414b3c, 0x404200),
    ('client', 0x414b1e, 0x413fb0),
    ('server', 0x808891d, 0x80e0170),
    ('server', 0x80889be, 0x80df950),
    ('server', 0x8088b27, 0x80df8b0),
    ('server', 0x80c96af, 0x809c2c0),
)


def require_hash(data, expected, label):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f'{label}: source differs from fixed baseline')
    return digest


def main():
    paths = dict(client=CLIENT, server=SERVER, client_asm=CLIENT_ASM, server_asm=SERVER_ASM)
    data = {}
    for name, path in paths.items():
        data[name] = path.read_bytes()
        print(name, require_hash(data[name], HASHES[name], name))
    for name, start, end, expected in RANGES:
        chunk = virtual_read(data[name], start, end - start)
        print(name, f'{start:08x}..{end:08x}', require_hash(chunk, expected, name))
    for name, address, target in CALLS:
        raw = virtual_read(data[name], address, 5)
        if raw[0] != 0xe8 or address + 5 + struct.unpack('<i', raw[1:])[0] != target:
            raise ValueError('Direct call differs')
        print(name, f'call {address:08x}->{target:08x}', raw.hex())
    for opcode, stub in ((0x8f, 0x414b19), (0xa4, 0x414b37)):
        index = virtual_read(data['client'], 0x415024 + opcode, 1)[0]
        actual = struct.unpack('<I', virtual_read(data['client'], 0x414e3c + index * 4, 4))[0]
        if actual != stub:
            raise ValueError('Client dispatch differs')
    for opcode, stub in ((0x8d, 0x8088910), (0x9f, 0x80889b1), (0xc7, 0x8088b1a)):
        actual = struct.unpack('<I', virtual_read(data['server'], 0x812cdd8 + 4 * (opcode - 0x3f), 4))[0]
        if actual != stub:
            raise ValueError('Server dispatch differs')
    # Verify fail-closed checking in memory only; never mutate source files.
    name, start, end, expected = RANGES[0]
    chunk = bytearray(virtual_read(data[name], start, end - start))
    chunk[0] ^= 1
    try:
        require_hash(chunk, expected, 'negative in-memory mutation')
    except ValueError:
        pass
    else:
        raise ValueError('Corruption was not rejected')
    print('PASS: four source hashes, 24 ranges, six calls, five dispatches, corruption rejection.')
    print('Static evidence only; no packets sent, binaries executed, or files written.')


if __name__ == '__main__':
    main()
